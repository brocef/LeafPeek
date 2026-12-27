"""Where the Market Analyzer keeps its visits, listings and sales: an SQLite database on a file in the plugin's data
folder, or in memory for a run only (`Store(":memory:")`). Seller names and shop titles are other players' words, so
they stay here, never in the repository or the plugin's log."""

from __future__ import annotations

import json
import math
import sqlite3
import time
import traceback
from collections import Counter, defaultdict
from collections.abc import Callable, Collection, Iterable, Iterator, Mapping, Sequence, Set
from contextlib import closing, contextmanager, suppress
from dataclasses import replace
from pathlib import Path
from typing import Any, NamedTuple, TypeVar

from leafpeek.plugin import set_aside
from leafpeek.plugins.market_analyzer import names
from leafpeek.plugins.market_analyzer.checks import PAGE, Check
from leafpeek.plugins.market_analyzer.later import NOT_STORED, Earlier, Shown, name_of
from leafpeek.plugins.market_analyzer.names import Name, Names
from leafpeek.plugins.market_analyzer.slot_sales import Place, Sight, most_sold
from leafpeek.plugins.market_analyzer.sold import Piece, Priced, Seen, sales
from leafpeek.plugins.market_analyzer.stacks import priced_as, whole_stack
from leafpeek.plugins.market_analyzer.visits import WRITE_EVERY, Record, Row, Sale, Visit, sold_since
from leafpeek.plugins.market_analyzer.worlds import Worlds, counts_for

# `rows` of a listing: how many such rows one picture showed. 0 for a row that the own shop opened with, of an item of which not all rows were read since
# (`Visit.list_stocked`): it is there for the player's last price (`own_listings`) and for `compare`, and is no listing for all else
# `stocked`: the player's own shops that were seen being stocked and not seen open since. It is no visit and counts nowhere: the next visit of such a shop is its
# opening, also when LeafPeek was started again meanwhile. An older LeafPeek leaves the table alone
# `counted`: of each record since the own shop's opening was seen, when that was (`opened`), and all that had sold since then as this record knows it, those before it
# included (`sold`: each item, its price for one, and how many). By it two LeafPeeks on one database count a sale once (`Store._shared`). An older LeafPeek leaves it alone
# `places`: what each place of the shop surely showed last (`Visit.sight`), by which its sales are found: the pages, and of each place its number, item, price, bundle, count, whether
# it is sold and whether it is a stack that sells whole. A visit without it was written by an older LeafPeek, which leaves the table alone
SCHEMA = """
create table if not exists visits (id integer primary key, seller text not null, server text, channel integer, map text,
    title text, started real not null, seen real not null, finished integer not null, own integer, pages integer);
create table if not exists listings (visit integer not null references visits(id), name text not null, item_id integer,
    category text, price integer not null, per_bundle integer not null, count integer not null, sold integer not null,
    rows integer not null, was real);
create table if not exists sales (visit integer not null references visits(id), name text not null, item_id integer,
    category text, each real not null, items integer not null, time real not null);
create table if not exists checks (visit integer not null references visits(id), name text not null, item_id integer,
    price integer not null, per_bundle integer not null, stats text not null, slots integer not null, improved integer, gender text,
    type text, read real not null, ended real, sold integer not null, slot integer);
create table if not exists slots (visit integer not null references visits(id), slot integer not null, certain integer not null, name text,
    item_id integer, price integer, per_bundle integer, count integer, sold integer, seen real not null, read real,
    primary key (visit, slot));
create table if not exists stocked (seller text not null, server text);
create table if not exists counted (visit integer primary key references visits(id), opened real not null, sold text not null);
create table if not exists places (visit integer primary key references visits(id), pages integer, shown text not null);
create index if not exists sales_by_name on sales(name);
create index if not exists checks_by_name on checks(name);
create index if not exists checks_by_visit on checks(visit);
create index if not exists visits_by_shop on visits(seller, server, finished);
"""
# What the queries below find their records by, however many there are. Made after all else, since it is all a database with no room for them lacks. The first does
# the work of the one dropped after it, which goes at once: it would take the room of the next
INDEXES = ("create index if not exists listings_by_item on listings(name, visit)", "drop index if exists listings_by_name",
           "create index if not exists listings_by_visit on listings(visit)", "create index if not exists visits_by_seen on visits(seen)")
IN_MEMORY = "pragma temp_store = memory"  # large sorts: written to a file, as SQLite would, no read that sorts works while the disk is full
# Columns added after the first databases were made, with their type: added to an older database when it is opened
ADDED = {"visits": {"own": "integer",  # 1 the player's own shop, 0 another's, null not known
                    "pages": "integer"},  # how many pages the slots' numbers were counted with (`ShopSlots.pages`), which can be too few; null not known
         "checks": {"slot": "integer"}}  # the slot's number in the shop, from 1; null not certain
LISTING = """select l.name, l.item_id, l.category, l.price, l.per_bundle, l.count, l.sold, l.rows, l.was, v.id, v.seller, v.title,
    v.server, v.channel, v.map, v.seen, v.own from listings l join visits v on v.id = l.visit"""
BY_VISIT = LISTING.replace("from listings l join visits v on v.id = l.visit", "from visits v cross join listings l on l.visit = v.id")  # the visits first
SUMMED = "min(l.item_id), max(l.item_id), max(coalesce(l.category, '')), max(v.seen), count(*), sum(l.rows)"  # of one name, as `Name` takes them
CHECK = "c.name, c.item_id, c.price, c.per_bundle, c.stats, c.slots, c.improved, c.gender, c.type, c.read, c.sold"  # as `_check` takes them


def _check(name: str, item: int | None, price: int, bundle: int, stats: str, slots: int, improved: int | None, gender: str | None, kind: str | None,
           read: float, sold: int) -> Check:
    return Check(name, item, price, bundle, tuple(tuple(stat) for stat in json.loads(stats)), slots, improved, gender, kind, read, bool(sold))


def _one_of(column: str, servers: Sequence[str | None]) -> str:
    """What finds the visits with one of these servers, of which one can be None."""
    return f"({' or '.join([f'{column} is ?'] * len(servers))})"


COMPANIONS = ("-journal", "-wal", "-shm")  # files SQLite keeps beside a database, which belong with it
DAMAGED = {"SQLITE_NOTADB", "SQLITE_CORRUPT"}  # what SQLite says of a file that is not a database, or a broken one


def _is_lock(error: Exception) -> bool:
    """Whether another program holds the database: SQLITE_BUSY or SQLITE_LOCKED, with whatever detail SQLite adds in the higher bits."""
    return getattr(error, "sqlite_errorcode", 0) & 0xFF in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED)


def _text(raw: bytes) -> str | None:
    """A text of the database read as its bytes, None where it is no valid text: read as a text, one such would refuse the whole question."""
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return None


def _drop_broken_worlds(db: sqlite3.Connection) -> None:
    """A stored world that is no valid text says nothing, and no question that reads it is answered. So its visits have none from now on."""
    broken = [(raw,) for raw, in db.execute("select distinct cast(server as blob) from visits where server is not null").fetchall() if _text(raw) is None]
    if broken:
        with db:
            db.executemany("update visits set server = null where cast(server as blob) = ?", broken)


def _columns(db: sqlite3.Connection, table: str) -> set[str]:
    return {row[1] for row in db.execute(f"pragma table_info({table})")}


def _present(db: sqlite3.Connection, table: str) -> set[str]:
    """A table's columns, for the check that a database is whole. Its own function, not `_columns`, so that a test may
    replace `_columns` to show the adding of a column without this check taking the database for a damaged one."""
    return {row[1] for row in db.execute(f"pragma table_info({table})")}


def _required() -> dict[str, set[str]]:
    """Each table's columns as SCHEMA makes them, less those added later, which an older database lacks."""
    db = sqlite3.connect(":memory:")
    try:
        db.executescript(SCHEMA)
        return {table: _present(db, table) - set(ADDED.get(table, {})) for table in ("visits", "listings", "sales")}
    finally:
        db.close()


REQUIRED = _required()


class Damaged(Exception):
    """The file is not a database the Market Analyzer can use. It is moved aside, never deleted."""


class NotRollbackMode(Exception):
    """The database is in WAL mode (or a later format), which a read-only connection could change: SQLite would make its -wal
    and -shm files beside it. LeafPeek never sets that mode."""


class NeedsRecovery(Exception):
    """The database has a journal left by an interrupted write, which only a connection that may write can roll back."""


@contextmanager
def _numbered_once_kept(visit: Visit) -> Iterator[None]:
    """Around a transaction that may give a visit its number: when an error leaves it, the visit has the number it had before. The
    database takes the visit back then, and gives the same number to the next shop."""
    number = visit.number
    try:
        yield
    except BaseException:
        visit.number = number
        raise


LONGEST_GAP = 7 * 86400.0  # seconds between two visits of a seller, beyond which the shop counts as another one
USUAL_WAIT = 5000  # milliseconds another program's lock is waited for at most
SHORT_WAIT = 1000  # milliseconds another program's lock is waited for at most, after `Store.hurry`
SAME_OPENING = 5.0  # seconds within which two LeafPeeks see one opening of the own shop. Nobody opens a shop, closes it, and stocks and opens another so fast
HEADER = 100  # bytes: the database file's header, where bytes 18 and 19 say its journal mode (1 rollback, 2 WAL)

Given = TypeVar("Given")


def asked(read: Callable[..., Given], *given: Any, refused: Given) -> Given:
    """What `read` gives of the records, or `refused` while the database cannot be read (`Store.unread`)."""
    try:
        return read(*given)
    except sqlite3.OperationalError:
        return refused


Counts = Counter[tuple[str, float]]  # how many of each item were sold, by its name and its price for one


def _counts(sales: Iterable[Sale]) -> Counts:
    found: Counts = Counter()
    for sale in sales:
        found[sale.name, sale.each] += sale.items
    return found


def _as_of(mine: Sight, theirs: Sight, sold: Counts) -> Counts:
    """What another record says was sold, less the most that it can have seen sold after a visit had this sight of the shop: the next visit finds that against this one once more.
    So a sale can be left out, and none counts twice. Where nobody can tell how the one sight became the other, the other record says nothing."""
    after = most_sold(mine, theirs)
    if after is None:
        return Counter()
    left = Counter(sold)
    for (name, price, bundle), count in after.items():
        left[name, price / bundle] -= count if any(p is not None and p.kind == (name, price, bundle) and p.whole for p in mine.places.values()) else count * bundle
    return +left


def _shown(sight: Sight) -> str:
    """As the table `places` has them."""
    return json.dumps([[number, *(() if one is None else (*one.kind, one.count, int(one.sold), int(one.whole)))] for number, one in sight.places.items()], ensure_ascii=False)


def _number(value: object) -> int | None:
    return value if isinstance(value, int) else None


def _sight(pages: object, shown: object) -> Sight:
    """What a row of `places` says. One that is damaged says nothing."""
    try:
        return Sight({int(number): Place((str(one[0]), float(one[1]), int(one[2])), _number(one[3]), bool(one[4]), bool(one[5])) if one else None for number, *one in json.loads(shown)}, _number(pages))
    except (ValueError, TypeError, IndexError):
        return Sight({}, None)


class Beside(NamedTuple):
    """Another record of the same shop since the same opening."""
    started: float
    seen: float
    since: Since | None


def _amount(wanted: Mapping[tuple[str, float], int], sales: Iterable[Sale], stored: Iterable[Sale]) -> list[Sale]:
    """So many sold of each item, as sales. They are those of `sales`, else those that were `stored`, the last one with fewer or more in it."""
    found = []
    for one, left in wanted.items():
        of_it = [sale for sale in sales if (sale.name, sale.each) == one] or [sale for sale in stored if (sale.name, sale.each) == one]
        for number, sale in enumerate(of_it, 1):
            items = left if number == len(of_it) else min(left, sale.items)
            if items > 0:
                found.append(replace(sale, items=items))
                left -= items
    return found


class Since(NamedTuple):
    """What a record of the own shop says of the time since its opening (the table `counted`)."""
    opened: float
    sold: Counts


def _since(opened: float, sold: str) -> Since:
    """As the table `counted` has it."""
    return Since(opened, Counter({(name, each): items for name, each, items in json.loads(sold)}))


Visited = tuple[int, str | None, str | None, float, float]  # a visit's number, its title and map as read, when it began and when it was last seen


class Dates:
    """What the dates of a seller's visits say of the time between them, though the computer's clock can have been wrong for some. They stand in the order they
    were written in. Where a date steps back, or more than `LONGEST_GAP` forward, nobody saw the shop for long or the clock was set. The visits between two such
    steps are a stretch, and its `off` is the sum of all such steps before it. Two stretches whose sums differ by no more than `LONGEST_GAP` go by the same clock,
    and nobody was away for longer between them: the steps from one to the other were the clock's. So a gap ends a shop only where no two such
    stretches stand on its two sides (`near`). A visit whose title was not read makes no stretch, since it can be another shop's."""

    def __init__(self, visits: Sequence[Visited], now: float) -> None:
        """`visits`: all of the seller's, the last one first. `now` counts as a visit after them: so a last date that is too late is known for wrong."""
        self._stretches: list[tuple[float, float, float]] = []  # the numbers of its first and its last visit, and its `off`
        self._off: dict[float, float] = {}  # each visit's, when it began
        self._reaches: dict[float, tuple[float, float] | None] = {}  # what `_reach` found
        off, before = 0.0, None
        for number, title, _, started, seen in (*reversed(visits), (math.inf, "now", None, now, now)):
            for date in (started, seen):  # the clock can be set during a visit too
                step = 0.0 if before is None else date - before
                here = off if 0 <= step <= LONGEST_GAP else off + step
                self._off.setdefault(number, here)
                if not title:
                    break
                if self._stretches and self._stretches[-1][2] == here:
                    self._stretches[-1] = self._stretches[-1][0], number, here
                else:
                    self._stretches.append((number, number, here))
                off, before = here, date

    def near(self, number: float, later: float) -> bool:
        """Whether two visits, one up to `number` and one from `later` on, show that there was no gap between these two, whatever their own dates say."""
        return any(abs(one - other) <= LONGEST_GAP for first, _, one in self._stretches if first <= number for _, last, other in self._stretches if last >= later)

    def right(self, number: float, started: float) -> float:
        """When a visit began that is dated `started`. The clock was wrong where all visits that go by it stand between visits that go by another one: then it is
        the date by that other clock, as if nobody had been away when the clock changed."""
        off = self._off[number]
        begins, ends = self._reach(off) or (number, number)
        for first, _, other in reversed(self._stretches):
            if first < number and abs(other - off) > LONGEST_GAP:
                its_first, its_last = self._reach(other)
                if its_first < begins and its_last > ends:
                    return started + other - off
        return started

    def _reach(self, off: float) -> tuple[float, float] | None:
        """The first and the last visit that go by a clock, None where no visit with a title does."""
        if off not in self._reaches:
            same = [(first, last) for first, last, other in self._stretches if abs(other - off) <= LONGEST_GAP]
            self._reaches[off] = (same[0][0], same[-1][1]) if same else None
        return self._reaches[off]


def same_shop(visits: Iterable[Visited], title: str | None, place: str | None, began: float, dates: Dates) -> Iterator[Visited]:
    """Those of a seller's visits, the last one first, that are of the same shop still as one with this title and map that began then. Another title or map
    ends them, since the shop was set up anew then, and so does a gap of more than `LONGEST_GAP` between two neighbouring ones, unless `dates` say that the
    clock was wrong. What was not read says nothing. A visit whose title was not read does not count for the gap."""
    later = math.inf  # the number of the visit that began then
    for visit in visits:
        number, its_title, its_place, started, seen = visit
        if began - seen > LONGEST_GAP and not dates.near(number, later):
            return
        if (title and its_title and its_title != title) or (place and its_place and its_place != place):
            return
        yield visit
        title, place = title or its_title, place or its_place
        if its_title:
            began, later = started, number


class Store:
    until = ""  # said beside what is kept: until when, where no file holds it (`_for_now`)
    stocked: Set[tuple[str, str | None]] = frozenset()  # the table of that name, as it was when the file was opened; none when it is only read
    unread: str | None = None  # why the database last refused to be read, until it answers again
    clock: Callable[[], float] = time.time  # the Market Analyzer sets its own
    _unread_since: float | None = None  # when it refused last; None: it is asked at the next read
    _usual_wait: int | None = None  # milliseconds a lock is waited for otherwise, while `hurry` holds
    _every: Names | None = None  # what is kept of all visits (`_all`), None until they are read
    _version: int | None = None  # what SQLite counted of other programs' writes when they were read
    _worlds_kept: Worlds | None = None  # in which worlds each seller was seen (`_worlds`), None until that is read
    _worlds_version: int | None = None  # as `_version`, of these

    _awaited: Path | None = None  # the file, while another program has held it locked since the start (`_locked`)
    late: str | None = None  # what `opened` had to tell of a file that was locked at first, once it is open; None again when the Market Analyzer has taken it

    def __init__(self, path: Path | str, wait: float = USUAL_WAIT) -> None:
        """Raises Damaged when the file is not a database it can use, and any other sqlite3.Error when it cannot be opened.
        The file is closed before any error leaves. `wait`: how many milliseconds another program's lock is waited for."""
        self._db = sqlite3.connect(str(path), check_same_thread=False, timeout=wait / 1000)
        self._db.execute(IN_MEMORY)
        try:
            self._check()
            self._db.executescript(SCHEMA)
        except sqlite3.DatabaseError as error:
            self._db.close()  # so that the file can be moved (Windows)
            if getattr(error, "sqlite_errorname", "") in DAMAGED:
                raise Damaged(str(error)) from error
            raise
        except Damaged:
            self._db.close()
            raise
        try:
            with self._db:
                for table, columns in ADDED.items():
                    for name, kind in columns.items():
                        if name not in _columns(self._db, table):
                            try:
                                self._db.execute(f"alter table {table} add column {name} {kind}")
                            except sqlite3.OperationalError as error:  # another program opening the same database added it first
                                if "duplicate column name" not in str(error):
                                    raise
            found = [(_text(seller), server and _text(server)) for seller, server in self._db.execute("select cast(seller as blob), cast(server as blob) from stocked")]
            self.stocked = {(seller, server) for seller, server in found if seller is not None}
            with self._db:  # a visit left open by a crash has its sales already, so the next visit is compared with it
                self._db.execute("update visits set finished = 1 where finished = 0")
            with suppress(sqlite3.OperationalError):  # no room, or another program holds it: all works without them, only slower
                for index in INDEXES:
                    self._db.execute(index)
            with suppress(sqlite3.OperationalError):  # the same: then only the questions that read such a world are refused
                _drop_broken_worlds(self._db)
        except BaseException:
            self._db.close()  # Store.opened then uses memory, and nothing else would close it
            raise
        self._begin()

    def _begin(self) -> None:
        self.changes = 0  # counts writes, so that what is built from the store can tell when to build it again
        self._written: Counter = Counter()  # and how many of them were of each seller
        self._mine: set[int] = set()  # the visits written in this run; the others are of runs before it, or of another LeafPeek on the same database
        self._last: dict[str, int] = {}  # which write was each seller's last, the newest at the end
        self._names: defaultdict[str, set[str]] = defaultdict(set)  # the items each seller was ever written with in this run, those of rows since corrected too
        self._listing, self._by_visit, self._read_only, self._marked, self._checked = LISTING, BY_VISIT, False, True, True

    @classmethod
    def read_only(cls, path: Path | str) -> Store:
        """The database at `path`, opened so that nothing in its folder changes: no file is made, written or removed, and an
        open visit stays open (the scrolled-item price item's spec, decision 7). It is opened only in SQLite's rollback mode,
        read from its header with a plain file read first: a read-only connection to a database in WAL mode makes its -wal
        and -shm files. Raises FileNotFoundError when there is no database (no file, or an empty one), Damaged when it is
        not one the Market Analyzer can read (too short, or a table or column its queries read is missing), NotRollbackMode,
        and NeedsRecovery when a journal left by a crash would have to be rolled back. A column added after the first
        databases were made (`ADDED`) is read as null where it is missing; nothing is added."""
        path = Path(path)
        if not path.is_file():
            raise FileNotFoundError(f"no database at {path}")
        with open(path, "rb") as file:
            header = file.read(HEADER)
        if not header:
            raise FileNotFoundError(f"{path.name} is empty")
        if len(header) < HEADER or not header.startswith(b"SQLite format 3\x00"):
            raise Damaged(f"{path.name} is not a database")
        if (header[18], header[19]) != (1, 1):
            raise NotRollbackMode(f"{path.name} is in a mode this command does not read")
        store = cls.__new__(cls)
        store._db = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True, check_same_thread=False)
        store.changes, store._written, store._last, store._names, store._read_only = 0, Counter(), {}, defaultdict(set), True
        store._db.execute(IN_MEMORY)
        try:
            tables = {name for (name,) in store._db.execute("select name from sqlite_master where type = 'table'")}
            for table, columns in REQUIRED.items():
                if table not in tables or (missing := columns - _present(store._db, table)):
                    raise Damaged(f"its table {table} is missing" if table not in tables else f"its table {table} has no {', '.join(sorted(missing))}")
            listing, by_visit = LISTING, BY_VISIT
            for table, added in ADDED.items():
                for name in set(added) - _present(store._db, table):
                    listing, by_visit = (query.replace(f"{table[0]}.{name}", f"null as {name}") for query in (listing, by_visit))
            store._listing, store._by_visit = listing, by_visit
            store._marked = "own" in _present(store._db, "visits")
            store._checked = "slots" in tables and "slot" in _present(store._db, "checks")
        except sqlite3.DatabaseError as error:
            store._db.close()
            if getattr(error, "sqlite_errorname", "") == "SQLITE_READONLY_ROLLBACK":
                raise NeedsRecovery(str(error)) from error
            if getattr(error, "sqlite_errorname", "") in DAMAGED:
                raise Damaged(str(error)) from error
            raise
        except BaseException:
            store._db.close()
            raise
        return store

    def _check(self) -> None:
        """Before the schema, which would fail on a table made without its columns with an error that does not say the
        file is damaged. Reads every page of the file, so a few hundred megabytes would take about a second."""
        found = self._db.execute("pragma quick_check").fetchall()
        if found != [("ok",)]:
            raise Damaged(f"SQLite finds it damaged ({str(found[0][0])[:100] if found else 'no answer'})")
        tables = {name for (name,) in self._db.execute("select name from sqlite_master where type = 'table'")}
        for table, columns in REQUIRED.items():
            if table in tables and (missing := columns - _present(self._db, table)):
                raise Damaged(f"its table {table} has no {', '.join(sorted(missing))}")

    @classmethod
    def _for_now(cls) -> Store:
        """In memory, in place of a file that cannot be used."""
        store = cls(":memory:")
        store.until = " until the Market Analyzer stops"
        return store

    @classmethod
    def _locked(cls, path: Path, why: str) -> Store:
        """In place of a file that another program holds locked: it refuses every read and write as a database does that was locked later, and with the same waits
        between two tries (`_ask`), until the file can be opened."""
        store = cls.__new__(cls)
        store._begin()
        store._db, store._awaited, store.unread, store._unread_since = None, path, why, store.clock()
        return store

    def ready(self) -> None:
        """Raises sqlite3.OperationalError while the file has been locked since the start. Else it does nothing."""
        if self._awaited is not None:
            self._ask("select 1 from visits limit 1").fetchall()

    def _open_awaited(self) -> None:
        """Opens the file that was locked at the start, as `opened` would have then, or raises sqlite3.OperationalError while it still is."""
        path = self._awaited
        try:  # the lock first, since `opened` reads the whole file before it needs it
            with closing(sqlite3.connect(str(path), timeout=SHORT_WAIT / 1000, isolation_level=None)) as probe:
                probe.execute("begin immediate")
        except sqlite3.DatabaseError as error:
            if _is_lock(error):
                raise  # what else is wrong with the file, `opened` finds and tells
        store, self.late = self.opened(path, SHORT_WAIT)
        if store._awaited is not None:
            self.late = None
            raise sqlite3.OperationalError(store.unread)
        self._db, self.stocked, self.until, self._awaited = store._db, store.stocked, store.until, None
        self._usual_wait = USUAL_WAIT  # as after any refusal, until a write is taken (`unhurry`)
        self.changes += 1

    @classmethod
    def opened(cls, path: Path, wait: float = USUAL_WAIT) -> tuple[Store, str]:
        """The store to use, and what to tell the player ("" when all is well). A file that is not a database it can use is
        moved aside with the files SQLite keeps beside it, and a new one is begun; if it cannot be moved, it is left as it is
        and nothing is recorded this run. One that another program holds locked is waited for (`_locked`): the store says so itself (`unread`). One that cannot be
        opened for another reason (it may not be read, a folder is in its place) is left as it is, and nothing is recorded this run. A new database is begun only once every file of the old one has moved: begun beside the old one's
        journal, it would have that journal played back into it."""
        path = Path(path)
        try:
            return cls(path, wait), ""
        except Damaged:
            pass
        except (sqlite3.Error, OSError) as error:
            if _is_lock(error):
                return cls._locked(path, str(error)), ""
            return cls._for_now(), f"{path.name} could not be opened ({error}); nothing is saved until the Market Analyzer starts again"
        try:
            kept = set_aside(path, COMPANIONS)
        except OSError as error:
            return cls._for_now(), (f"{path.name} is damaged and could not be moved aside ({error.strerror or error}); it is left as it "
                                     "is, and nothing is saved until the Market Analyzer starts again")
        try:
            return cls(path, wait), f"{path.name} could not be read, so a new one was begun; the old one is kept as {kept.name}"
        except (sqlite3.Error, OSError, Damaged) as error:
            return cls._for_now(), (f"{path.name} could not be read and is kept as {kept.name}; a new one could not be begun ({error}), "
                                     "so nothing is saved until the Market Analyzer starts again")

    def close(self) -> None:
        if self._db is not None:
            self._db.close()

    def hurry(self) -> None:
        """From now on another program's lock is waited for 1 second at most, not the usual 5. For the tries after a refusal, since
        the plugin draws nothing meanwhile, and for the last writes, since the host gives a plugin 2 seconds to end."""
        if self._usual_wait is None and self._db is not None:
            self._usual_wait = self._db.execute("pragma busy_timeout").fetchone()[0]
            self._db.execute(f"pragma busy_timeout = {min(SHORT_WAIT, self._usual_wait)}")

    def unhurry(self) -> None:
        """A lock is waited for as long as before `hurry` again."""
        if self._usual_wait is not None and self._db is not None:
            self._db.execute(f"pragma busy_timeout = {self._usual_wait}")
            self._usual_wait = None

    def _ask(self, query: str, given: Any = ()) -> sqlite3.Cursor:
        """Every read but those made while the file is opened, which one that was locked at the start is here. When the database refuses one (another program holds it, say), every read fails at once
        for `WRITE_EVERY` seconds, without asking: each try can wait for the lock, and the plugin draws nothing meanwhile. Then the next read asks again."""
        if self.unread is not None and self._unread_since is not None and abs(self.clock() - self._unread_since) < WRITE_EVERY:
            raise sqlite3.OperationalError(self.unread)
        try:
            if self._awaited is not None:
                self._open_awaited()
            found = self._db.execute(query, given)
        except sqlite3.OperationalError as error:
            self.unread, self._unread_since = str(error), self.clock()
            self.hurry()
            raise
        self.unread = None
        return found

    def ask_again(self) -> None:
        """The next read asks the database, however short ago it refused."""
        self._unread_since = None

    def write(self, visit: Visit, finished: bool, sales: list[Sale], was: dict[tuple[str, float], float]) -> None:
        """Writes a visit with its listings, sales, checks (what was read of its equipment under the mouse) and slots (what each showed last), replacing what was written of it before. A sale's time is when the
        visit began, the first sight of the shop since the visit it is compared with, or when it was seen (`Sale.time`)."""
        if self._read_only:
            raise sqlite3.OperationalError("this store was opened read-only")
        self._ask("select 1 from visits limit 1").fetchall()  # one that cannot be read takes no write either, and is waited for once, not twice
        servers = self._servers(visit.seller, visit.server)
        with _numbered_once_kept(visit), self._db:
            stocked = (visit.opened or visit.missed) and self._opened(visit)
            if visit.opened and visit.number is None and not stocked:
                self._opened_before(visit)
            mine = None if visit.own is None else int(visit.own)
            fields = (visit.seller, visit.server, visit.channel, visit.map, visit.title, visit.started, visit.seen, int(finished), mine, visit.checks.pages)
            stored: list[Sale] = []  # the sales that its record has until now
            if visit.number is None:
                visit.number = self._db.execute("insert into visits (seller, server, channel, map, title, started, seen, finished, own, pages) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                                                fields).lastrowid
            else:
                self._db.execute("update visits set seller = ?, server = ?, channel = ?, map = ?, title = ?, started = ?, seen = ?, finished = ?, own = ?, pages = ? where id = ?",
                                 (*fields, visit.number))
                stored = [Sale(*one) for one in self._db.execute("select name, item_id, category, each, items, time from sales where visit = ? order by rowid", (visit.number,))]
                self._db.execute("delete from listings where visit = ?", (visit.number,))
                self._db.execute("delete from sales where visit = ?", (visit.number,))
                self._db.execute("delete from checks where visit = ?", (visit.number,))
                self._db.execute("delete from slots where visit = ?", (visit.number,))
            sales = self._shared(visit, servers, sales, stored)
            sight = visit.sight()
            self._db.execute("insert or replace into places values (?, ?, ?)", (visit.number, sight.pages, _shown(sight)))
            self._db.executemany("insert into listings values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                                 [(visit.number, r.name, r.id, r.category, r.price, r.per_bundle, r.count, int(r.sold), n, was.get((r.name, r.each)))
                                  for r, n in visit.rows.items()])
            self._db.executemany("insert into sales values (?, ?, ?, ?, ?, ?, ?)",
                                 [(visit.number, s.name, s.id, s.category, s.each, s.items, visit.started if s.time is None else s.time) for s in sales])
            self._db.executemany("""insert into checks (visit, name, item_id, price, per_bundle, stats, slots, improved, gender, type, read, ended, sold, slot)
                                 values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                                 [(visit.number, c.name, c.id, c.price, c.per_bundle, json.dumps(c.stats, ensure_ascii=False), c.slots, c.improved, c.gender,
                                   c.type, c.read, c.ended, int(c.sold), visit.checks.slot(c)) for c in visit.checks])
            self._db.executemany("insert into slots values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",  # `read`: of the check that holds there
                                 [(visit.number, slot, int(certain), *((r.name, r.id, r.price, r.per_bundle, r.count, int(r.sold)) if r else (None,) * 6), seen, c and c.read)
                                  for slot, certain, r, seen, c in visit.checks.slots()])
            kept = None if self._every is None else self._names_of("l.visit = ?", visit.number)
        self._mine.add(visit.number)
        if kept is not None:  # only now, since the database can take back what is written above
            every, self._every = self._every, None  # the visit is stored: whatever goes wrong with the sums, they are read from the file again
            try:
                self._every = every if every.write(visit.number, kept.get(visit.number, {})) else None
            except Exception as error:
                # To the plugin's log: where it was, but not what the error says, which can hold a seller's words
                where = ", ".join(f"{Path(at.filename).name}:{at.lineno}" for at in traceback.extract_tb(error.__traceback__, limit=-5))
                print(f"the sums of the records are read again: {type(error).__name__} at {where}")
        if self._worlds_kept is not None and visit.server is not None:
            self._worlds_kept.add(visit.seller, visit.server, visit.number)
        self.changes += 1
        self._written[visit.seller] += 1
        self._last.pop(visit.seller, None)
        self._last[visit.seller] = self.changes
        self._names[visit.seller].update(r.name for r in (*visit.rows, *visit.checks, *(r for _, _, r, _, _ in visit.checks.slots() if r is not None)))

    def _opened(self, visit: Visit) -> bool:
        """The shop is stocked no more. Whether the database said that it was: no LeafPeek has written a record of this opening then."""
        return self._db.execute("delete from stocked where seller = :seller and (server is :server or server is null or :server is null)", {"seller": visit.seller, "server": visit.server}).rowcount > 0

    def _others_opening(self, visit: Visit, until: float) -> float | None:
        """When the shop opened as another LeafPeek has it, if that was since this one last knew it to be stocked (`Visit.shut`), and no later than `until`."""
        if visit.shut is None:
            return None
        found = self._db.execute("""select v.id, c.opened from counted c join visits v on v.id = c.visit where v.seller = ? and (v.server is ? or v.server is null or ? is null)
                                       and c.opened = v.started and c.opened between ? and ?""", (visit.seller, visit.server, visit.server, visit.shut, until))
        return max((opened for number, opened in found if number not in self._mine), default=None)

    def _opened_before(self, visit: Visit) -> None:
        """Before the first record of an opening is written: this LeafPeek may have looked at the open shop only long after another one did. Then the record begins when
        the shop opened, by which all records of the opening are known (`_evening`), and what had sold until this one looked is known from the other's."""
        opened = self._others_opening(visit, visit.seen)
        if opened is None or abs(opened - visit.started) <= SAME_OPENING:
            return
        if visit.seen <= visit.started:  # else the write comes late, and the other can have counted what this one saw sold as well
            visit.before = Counter()
            for one in self._evening(visit, opened).values():
                visit.before |= one.since.sold if one.since is not None else Counter()
        visit.started = opened

    def _shared(self, visit: Visit, servers: Sequence[str | None], sales: list[Sale], stored: list[Sale]) -> list[Sale]:
        """The sales to store with a record of the own shop, where the shop's opening was seen. Two LeafPeeks on one database see the same shop, so what one of them has
        counted, the other leaves out: all records since the opening have together what the one that knows most does, in whatever order the two write, close and look
        again. For that each record keeps all that sold since the opening as it knows it (`Since`), also what it leaves out. `sales`: what this LeafPeek alone would store,
        and it stores just that where no other one writes. `stored`: what the record has until now. It is asked while the visit is being written, when no other program can write.

        The first record since the opening never gives up a sale that it has stored: the other LeafPeek has left it out."""
        if visit.opened:
            its = Since(visit.started, visit.before + _counts(sales))
            others = self._evening(visit, visit.started).keys() - self._mine
            if others:
                had, have = self._stored(others), _counts(stored)
                sales = _amount({one: max(its.sold[one] - had[one], have[one]) for one in its.sold | have}, sales, stored)
        else:
            before = self._compared_with(visit, servers)
            last = None if before is None else self._since(before)
            if last is None:  # nobody saw the opening
                return self._without_others(visit, before, sales)
            evening = self._evening(visit, last.opened)
            openings = [number for number, one in evening.items() if one.since is not None and one.since.opened == one.started]
            its, known, seen = Since(last.opened, Counter()), Counter(), {}  # what any record knows of; the sales against a record that this visit can be compared with
            for one in evening.values():
                known |= one.since.sold if one.since is not None else Counter()
            for number in dict.fromkeys([before, *(openings if len(openings) > 1 else ())]):  # more than one: another LeafPeek saw the opening too, and can know more
                record = self._record(number)
                new = sold_since(record, visit)
                sold = self._since(number).sold + _counts(new)
                if number in evening and number not in self._mine and evening[number].seen > (visit.started if visit.first is None else visit.first):  # another LeafPeek's, which can have seen a place later than this one did
                    sold = _as_of(visit.sight(), record.sight, sold)
                its = Since(last.opened, its.sold | sold)
                seen |= {(sale.name, sale.each): sale for sale in new}
            total = known | its.sold
            total.subtract(self._stored(evening))
            sales = _amount(dict(sorted(total.items())), seen.values(), stored)
        self._db.execute("insert or replace into counted values (?, ?, ?)",
                         (visit.number, its.opened, json.dumps([[*one, items] for one, items in its.sold.items()], ensure_ascii=False)))
        return sales

    def _without_others(self, visit: Visit, before: int | None, sales: list[Sale]) -> list[Sale]:
        """The sales of a visit of a shop whose opening nobody saw, less what another LeafPeek has counted in a visit of its own at the same time: both can be compared with one earlier record,
        and find the same sales. A sale that only one of them can have seen is left out at times too, since nothing tells the two apart."""
        beside = {number for number, in self._db.execute("""select id from visits where seller = ? and (server is ? or server is null or ? is null) and id is not ? and id is not ?
                                                                and seen > ? and started <= ?""", (visit.seller, visit.server, visit.server, visit.number, before, visit.started, visit.seen))} - self._mine
        if not beside:
            return sales
        left = _counts(sales)
        left.subtract(self._stored(beside))  # and nothing is kept only because the record has it already: a sale that was none would then stay for good
        return _amount(left, sales, ())

    def _since(self, number: int) -> Since | None:
        """What a record keeps of the time since the opening, None where nobody saw it, or an older LeafPeek wrote the record."""
        found = self._db.execute("select opened, sold from counted where visit = ?", (number,)).fetchone()
        return found and _since(*found)

    def _evening(self, visit: Visit, opened: float) -> dict[int, Beside]:
        """All other records of the shop since an opening at that time, whoever wrote them. One that began with the opening is
        among them though it keeps nothing of it: another LeafPeek can have started just then, or be an older one."""
        found = self._db.execute("""select v.id, v.started, v.seen, c.opened, c.sold from visits v left join counted c on c.visit = v.id where v.seller = ? and (v.server is ? or v.server is null or ? is null)
                                       and v.id is not ? and (abs(c.opened - ?) <= ? or (v.own = 1 and abs(v.started - ?) <= ?)) order by v.id""",
                                 (visit.seller, visit.server, visit.server, visit.number, opened, SAME_OPENING, opened, SAME_OPENING)).fetchall()
        return {number: Beside(started, seen, None if sold is None else _since(its, sold)) for number, started, seen, its, sold in found}

    def _stored(self, visits: Collection[int]) -> Counts:
        """The sales that these records have together. The table is gone through once, however many they are."""
        found: Counts = Counter()
        for visit, name, each, items in self._db.execute("select visit, name, each, items from sales where visit >= ?", (min(visits, default=0),)):
            if visit in visits:
                found[name, each] += items
        return found

    def stocks(self, visit: Visit) -> None:
        """Keeps that a shop is being stocked, until the first record since its opening is written. Nothing that is shown is built from it, so it is no change."""
        self.ready()
        with self._db:
            if self._others_opening(visit, self.clock()) is not None:  # old news: another LeafPeek has seen it open since
                return
            self._opened(visit)
            self._db.execute("insert into stocked values (?, ?)", (visit.seller, visit.server))

    def place(self, visits: list[Visit]) -> None:
        """Writes the channel of visits that were stored without one."""
        self.ready()
        with self._db:
            self._db.executemany("update visits set channel = ? where id = ? and channel is null", [(visit.channel, visit.number) for visit in visits if visit.number is not None])
        self.changes += 1

    def changes_of_others(self, seller: str | None) -> int:
        """The writes of all sellers but this one: what is built without a seller's own rows stays as it is while only that one's shop is written."""
        return self.changes - self._written[seller]

    def written_of(self, name: str, changes: int) -> bool:
        """Whether, since there were so many `changes`, a seller was written who ever had this item. Else the item's records are as they were: what sold is worked
        out from all visits of the sellers who had it, also from those without it. A visit written again can have lost its row of the item, so what this run
        wrote is remembered, and only of earlier runs the tables are asked."""
        for seller, last in reversed(self._last.items()):
            if last <= changes:
                return False
            if name in self._names[seller] or self._had(seller, name):
                return True
        return False

    def _had(self, seller: str, name: str) -> bool:
        """Whether any stored visit of a seller has this item, in its listings, its checks or its slots: each can have one that the others lack."""
        return bool(self._ask("""select exists (select 1 from visits v cross join slots s on s.visit = v.id where v.seller = :seller and s.name = :name)
                                        or exists (select 1 from checks c cross join visits v on v.id = c.visit where c.name = :name and v.seller = :seller)
                                        or exists (select 1 from visits v cross join listings l on l.visit = v.id where v.seller = :seller and l.name = :name)""",
                                     {"seller": seller, "name": name}).fetchone()[0])

    def _worlds(self) -> Worlds:
        """In which worlds each seller was seen: read once, and again only after another program wrote to the database, as in `_all`. Every visit that is saved asks
        this, so a world or a seller that is no valid text counts as none, whoever wrote it."""
        version = self._ask("pragma data_version").fetchone()[0]
        if self._worlds_kept is None or version != self._worlds_version:
            self._worlds_kept = None
            found = [(_text(seller), _text(server), number) for seller, server, number in self._ask(
                "select cast(seller as blob), cast(server as blob), max(id) from visits where server is not null group by seller, server")]
            self._worlds_kept, self._worlds_version = Worlds(one for one in found if None not in one), version
        return self._worlds_kept

    def worlds_of(self, seller: str) -> frozenset[str]:
        """The worlds in which a seller was seen."""
        return self._worlds().of(seller)

    def worlds(self) -> frozenset[str]:
        """All worlds that a visit has."""
        return frozenset(self._worlds().every)

    def newest_world(self) -> str | None:
        """The world of the last visit that has one, None where none has."""
        return self._worlds().newest

    def _servers(self, seller: str, server: str | None) -> tuple[str | None, ...]:
        """What the visits of one shop can have as their server: a world, None, or both. The shop is that of a visit of `seller` with this `server`, stored or not."""
        known = self.worlds_of(seller) | ({server} - {None})
        world = counts_for(server, known)
        return (world, None) if world is not None and len(known) == 1 else (world,)

    def _last_finished(self, seller: str, server: str | None, which: str, number: int | None, servers: Sequence[str | None] | None = None) -> int | None:
        """The number of a shop's last finished visit of those that `which` allows. `servers`: the shop's (`_servers`), where they are known already. Each kind of server is asked for by itself, since the index then gives the last at once."""
        found = [self._ask(f"select id from visits where seller = ? and server is ? and finished = 1 and {which} order by id desc limit 1", (seller, one, number)).fetchone()
                 for one in servers or self._servers(seller, server)]
        return max((one[0] for one in found if one is not None), default=None)

    def _compared_with(self, visit: Visit, servers: Sequence[str | None] | None = None) -> int | None:
        """The number of the visit that this one is compared with: the shop's last one before it (`_last_before`), but not one that knows no place of the shop, as after a glimpse or a crash. Such a
        one has counted no sale, so what sold until then is found against the one before it. Of two openings of the own shop none is compared with the other."""
        found = self._last_before(visit, servers)
        while found is not None and self._ask("select shown = '[]' from places where visit = ?", (found,)).fetchone() == (1,):
            older = self._last_finished(visit.seller, visit.server, "id < ?", found, servers)
            its, theirs = self._since(found), None if older is None else self._since(older)
            if older is None or its is not None and (theirs is None or abs(its.opened - theirs.opened) > SAME_OPENING):
                break
            found = older
        if found is not None and self._since(found) is None:  # nobody saw the opening
            return self._before_it(visit, found, servers)
        return found

    def _before_it(self, visit: Visit, last: int, servers: Sequence[str | None] | None) -> int:
        """The last of the shop's records, from this one back, that is no other LeafPeek's of the time of this visit: what such a one has counted is left out here (`_without_others`), so that it must
        not be what this visit is compared with as well. It is, where there is none before it."""
        found: int | None = last
        while found is not None:
            seen, started, empty = self._ask("select seen, started, exists (select 1 from places where visit = visits.id and shown = '[]') from visits where id = ?", (found,)).fetchone()
            if not empty and (found in self._mine or seen <= visit.started or started > visit.seen):
                return found if self._since(found) is None else last
            found = self._last_finished(visit.seller, visit.server, "id < ?", found, servers)
        return last

    def _last_before(self, visit: Visit, servers: Sequence[str | None] | None = None) -> int | None:
        """The number of the shop's last finished visit before this one. A LeafPeek that starts marks as finished also what another one has only begun and has no rows of
        yet, by which no sale could be told. Then it is the last one with rows that saw the shop at the same time as that. Two visits of one LeafPeek never do, unless the computer's
        clock was set back between them: so where one of the two knows its shop's opening, the other must know the same."""
        last = self._last_finished(visit.seller, visit.server, "id is not ?", visit.number, servers)
        if last is None or self._ask("select exists (select 1 from listings where visit = ?)", (last,)).fetchone()[0]:
            return last
        started, seen = self._ask("select started, seen from visits where id = ?", (last,)).fetchone()
        beside = f"id is not ? and seen > {started!r} and started <= {seen!r} and exists (select 1 from listings where visit = visits.id)"
        other = self._last_finished(visit.seller, visit.server, beside, visit.number, servers)
        its, theirs = self._since(last), None if other is None else self._since(other)
        if other is None or its is not None and (theirs is None or abs(its.opened - theirs.opened) > SAME_OPENING):
            return last
        return other

    def previous(self, visit: Visit) -> Record | None:
        """The record of the same shop's last finished visit before this one, or None when there is none. The last by its number, as for `earlier`: one dated
        later than now, before the computer's clock was set back, would be compared with every visit until that date, and a sale since counted each time."""
        found = self._compared_with(visit)
        return None if found is None else self._record(found)

    def _record(self, number: int) -> Record:
        """What is stored of a visit for the comparison with a later one. An older LeafPeek kept what each slot showed last, though perhaps in one picture alone: the best there is."""
        listed = self._ask("select name, item_id, category, price, per_bundle, count, sold, rows from listings where visit = ?", (number,))
        rows = Counter({Row(n, i, c, p, b, k, bool(s)): times for n, i, c, p, b, k, s, times in listed})
        found = self._ask("select pages, shown from places where visit = ?", (number,)).fetchone()
        if found is not None:
            return Record(rows, _sight(*found), True)
        slots = self._ask("select slot, name, item_id, price, per_bundle, count, sold from slots where visit = ? order by slot", (number,)).fetchall()
        shown = {slot: None if name is None else Row(name, item, "", price, bundle, count, bool(sold)) for slot, name, item, price, bundle, count, sold in slots}
        pages, = self._ask("select pages from visits where id = ?", (number,)).fetchone()
        return Record(rows, Sight({slot: row and Place(row.kind, _number(row.count), row.sold, whole_stack(row.id)) for slot, row in shown.items()}, _number(pages)), False)

    def earlier(self, visit: Visit) -> list[Earlier]:
        """What the finished visits of the same shop before this one saw, the last one first (`same_shop`): none without a title. They go by their numbers,
        the order they were written in, since the computer's clock can have been set back. One dated later than this one gives no check, since nobody knows
        how long ago it was, and neither does one whose title was not read; both speak against a check like any other."""
        servers = self._servers(visit.seller, visit.server) if visit.title else ()
        rows = self._ask(f"""select id, title, map, started, seen from visits where seller = ? and {_one_of("server", servers)} and finished = 1 and id is not ?
                            order by id desc""", (visit.seller, *servers, visit.number)).fetchall() if visit.title else []
        return [self._saw(number, started) if title and started <= visit.started else replace(self._saw(number, started), gives=False)
                for number, title, _, started, _ in same_shop(rows, visit.title, visit.map, visit.started, Dates(rows, visit.started))]

    def _saw(self, number: int, started: float) -> Earlier:
        """What one visit's own slots showed and what was hovered in it. A slot names its check by the time that was read. A check that no slot names is
        without one, unless the visit only took it over, which it did when the check is older than the visit. Where slots were stored, a sold check
        without one is left out: its piece can be gone from the shop, which nothing stored would say. Of both the visit still says that they were `sold`."""
        rows = self._ask("select slot, certain, name, price, per_bundle, sold, read from slots where visit = ? order by slot", (number,)).fetchall()
        named = {(name, price, bundle, read) for _, _, name, price, bundle, _, read in rows if read is not None}
        held: dict[tuple, Check] = {}
        loose, ended, gone = [], set(), set()
        for name, item, price, bundle, stats, slots, improved, gender, kind, read, end, sold in self._ask(
                "select name, item_id, price, per_bundle, stats, slots, improved, gender, type, read, ended, sold from checks where visit = ?", (number,)):
            at = name, price, bundle, read
            here = end is None and at in named and at not in held
            check = Check(name, item, price, bundle, tuple(tuple(stat) for stat in json.loads(stats)), slots, improved, gender, kind, read, bool(sold))
            if sold:
                gone.add(name_of(check))
            if end is None and not here and (read < started or (rows and sold)):
                continue
            if end is not None:
                ended.add(name_of(check))
            elif here:
                held[at] = check
            else:
                loose.append(check)
        shown = {slot: Shown(None if name is None else ((name, price, bundle), bool(sold)), bool(certain), held.get((name, price, bundle, read)))
                 for slot, certain, name, price, bundle, sold, read in rows}
        listed: Counter = Counter()
        if all(one.what is None for one in shown.values()):
            for name, price, bundle, times in self._ask("select name, price, per_bundle, rows from listings where visit = ? and rows > 0", (number,)):
                listed[name, price, bundle] += times
        pages, = self._ask("select pages from visits where id = ?", (number,)).fetchone()
        if pages is None and any(slot > PAGE and one.certain for slot, one in shown.items()):
            pages = NOT_STORED
        return Earlier(shown, tuple(loose), listed, frozenset(ended), frozenset(gone), pages)

    def _names_of(self, which: str, *given: Any) -> dict[int, dict[str, Name]]:
        """What each of these visits has of each name."""
        found: defaultdict[int, dict[str, Name]] = defaultdict(dict)
        for visit, name, *summed in self._db.execute(f"select v.id, l.name, {SUMMED} from visits v cross join listings l on l.visit = v.id where l.rows > 0 and {which} group by v.id, l.name", given):
            found[visit][name] = Name(*summed)
        return found

    def _all(self) -> Names:
        """What is kept of all visits. They are read once, and again only after another program wrote to the database, or when a visit is written again so late
        that it is summed up already. Each time SQLite is asked for other programs' writes, which it also refuses while one holds the database."""
        version = self._ask("pragma data_version").fetchone()[0]  # before the visits: what is written meanwhile makes them be read again
        if self._every is None or version != self._version:
            self._every = None
            newest = [visit for visit, in self._ask("select id from visits order by id desc limit ?", (names.APART,))]
            first = newest[-1] if newest else 0
            # "not indexed": the records as they lie in the file. By name, as SQLite would take them, takes five times as long
            older = {name: Name(*summed) for name, *summed in self._ask(f"select l.name, {SUMMED} from listings l not indexed join visits v on v.id = l.visit where v.id < ? and l.rows > 0 group by l.name", (first,))}
            theirs = self._names_of("v.id >= ?", first)
            self._every, self._version = Names(older, {visit: theirs.get(visit, {}) for visit in reversed(newest)}, self._ask("select count(*) from visits").fetchone()[0]), version
        return self._every

    def counts(self) -> tuple[int, int]:
        """How many visits there are, and how many rows they saw."""
        every = self._all()
        return every.visits, every.rows

    def listing_count(self) -> int:
        """How many records `listings` gives in all: alike rows of one visit are one of them."""
        return self._all().records

    def last_seen(self) -> float | None:
        """When a shop was last seen, or None before the first."""
        return self._ask("select max(seen) from visits").fetchone()[0]

    def items(self, since: float) -> list[dict[str, Any]]:
        """Every recorded name, the one listed most since then first: its item's ID (None when it is not known, or the records give more than one),
        its category ("" when not known), when it was last seen, and how many rows listed it since."""
        every = self._all().every()
        lately = dict(self._ask("select l.name, sum(l.rows) from visits v cross join listings l on l.visit = v.id where v.seen >= ? group by l.name", (since,)))
        found = [{"name": name, "id": one.id, "category": one.category, "seen": one.seen, "listings": lately.get(name, 0)} for name, one in every.items()]
        return sorted(found, key=lambda one: (-one["listings"], -one["seen"], one["name"]))

    def _of_world(self, world: str | None, found: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Those of the records, each with its `seller` and `server`, that count for the prices of a world (`Worlds.within`): all where no `world` is given."""
        if world is None:
            return found
        worlds = self._worlds()
        return [one for one in found if worlds.within(world, one["seller"], one["server"])]

    def listings(self, name: str | None = None, since: float = 0.0, newest: int | None = None, offset: int = 0, world: str | None = None) -> list[dict[str, Any]]:
        """Listings with their visit, newest first: of one item, or of all. `newest` is how many to give, after the first `offset`. `world`: only those that count
        for its prices, as in the readings below; not together with `newest`."""
        # Of one item only the visits from the first one seen since then on, by their numbers: none seen since then has a lower one, whatever the clock did
        query = (self._listing if name is not None else self._by_visit) + " where l.rows > 0 and v.seen >= ?"
        query += " and l.name = ? and l.visit >= (select min(+id) from visits where seen >= ?)" if name is not None else ""
        query += " order by v.seen desc, l.rowid"
        query += f" limit {int(newest)} offset {int(offset)}" if newest is not None else ""
        given = (since, name, since) if name is not None else (since,)
        keys = ("name", "id", "category", "price", "per_bundle", "count", "sold", "rows", "was", "visit", "seller", "title", "server", "channel", "map", "time", "own")
        found = [{**dict(zip(keys, row)), "sold": bool(row[6]), "each": row[3] / priced_as(row[1], row[4]), "own": None if row[16] is None else bool(row[16])}
                 for row in self._ask(query, given)]
        found = self._of_world(world, found)
        for row in found:
            if row["was"] is not None and whole_stack(row["id"]):
                row["was"] = self._stack_was(row)
        return found

    def _stack_was(self, row: Mapping[str, Any]) -> float | None:
        """The old price of a listing of throwing stars, as `compare` finds it. The stored one can be the price of a single star, by which an older LeafPeek
        compared: it also took a stack with fewer stars for a new price."""
        earlier = self._last_finished(row["seller"], row["server"], "id < ?", row["visit"])
        before, now = ({price for price, in self._ask("select price from listings where visit = ? and name = ?", (visit, row["name"]))}
                       for visit in (earlier, row["visit"]))
        return float(min(before)) if before and not before & now else None

    def checked_listings(self, name: str, since: float = 0.0, world: str | None = None) -> list[dict[str, Any]]:
        """As `listings`, of one item, each with its `checks`: what was read of its pieces and did not end, each with its slot's number, None where that
        is not certain. `alike` is how many such rows the visit saw, on all pages, where `rows` is the most that one picture showed. Of rows for sale it
        leaves out those that sold during the visit: 0 when none is left."""
        checks, alike = defaultdict(list), {}
        if self._checked:
            for visit, slot, *fields in self._ask(f"""select c.visit, c.slot, {CHECK} from checks c join visits v on v.id = c.visit
                                                         where c.name = ? and v.seen >= ? and c.ended is null order by c.slot is null, c.slot, c.read""", (name, since)):
                check = _check(*fields)
                checks[visit, check.price, check.per_bundle, check.sold].append((check, slot))
            alike = {(visit, price, bundle, bool(sold)): times for visit, price, bundle, sold, times in self._ask(
                "select s.visit, s.price, s.per_bundle, s.sold, count(*) from visits v cross join slots s on s.visit = v.id where v.seen >= ? and s.name = ? group by 1, 2, 3, 4",
                (since, name))}
        found = self.listings(name, since, world=world)
        listed: Counter = Counter()
        for row in found:
            listed[row["visit"], row["price"], row["per_bundle"], row["sold"]] += row["rows"]
        for row in found:  # alike rows that differ in their count are two listings: the first has the checks
            key = row["visit"], row["price"], row["per_bundle"], row["sold"]
            row["checks"] = checks.pop(key, [])
            row["alike"] = row["rows"]
            if key in listed:
                others = listed.pop(key) - row["rows"]
                gone = 0 if row["sold"] else alike.get((*key[:3], True), 0)  # a row that sold while the shop was open is listed for sale too
                row["alike"] = max(others + row["rows"] - gone, alike.get(key, 0), len(row["checks"]) + others) - others
        return found

    def sold(self, name: str, since: float = 0.0, world: str | None = None) -> list[dict[str, Any]]:
        """The pieces of an item that were seen sold since then, the newest first, each once however many visits saw it (`sold.sales`): `time`, when the
        visit began that first saw it sold (`Dates.right`), that visit's shop, its price, and its `check` or None. `rows`: alike ones without a check that were seen sold
        together are one entry. A shop set up anew (`same_shop`) is another one, whose sold rows count from nothing."""
        # The sellers that showed one sold since then, in a visit written after the first one dated so: its own date can be wrong. All their visits are
        # asked, since an older one can have seen the piece sold. In the own shop a listing can still say for sale what its slot, or its check, says is sold
        shows = ["listings one join visits v on v.id = one.visit"] + ["checks one join visits v on v.id = one.visit", "visits v cross join slots one on one.visit = v.id"] * self._checked
        shops = self._ask(" union ".join(f"select v.seller, v.server from {table} where one.name = ? and one.sold = 1 and v.id >= (select min(id) from visits where started >= ?)" for table in shows),
                                 (name, since) * len(shows)).fetchall()
        # By the world that each counts for, so that a seller's visits with and without a world are gone through once
        shops = list(dict.fromkeys((seller, counts_for(server, self.worlds_of(seller))) for seller, server in shops if self._worlds().within(world, seller, server)))
        sellers = list({seller for seller, _ in shops})
        theirs = f"v.seller in ({', '.join('?' * len(sellers))})"
        rows: defaultdict[int, Counter] = defaultdict(Counter)  # each visit's sold rows, by price and bundle
        item = None
        for visit, price, bundle, times, its in self._ask(f"""select v.id, l.price, l.per_bundle, sum(l.rows), max(l.item_id) from listings l join visits v on v.id = l.visit
                where l.name = ? and l.sold = 1 and {theirs} group by 1, 2, 3""", (name, *sellers)):
            rows[visit][price, bundle], item = times, its or item
        checks: defaultdict[int, dict[Piece, tuple[bool, bool]]] = defaultdict(dict)
        places: defaultdict[int, dict[Piece, int]] = defaultdict(dict)
        kept: dict[Piece, list] = {}
        for visit, ended, slot, *fields in self._ask(f"select v.id, c.ended, c.slot, {CHECK} from checks c join visits v on v.id = c.visit where c.name = ? and {theirs}",
                                                            (name, *sellers)) if self._checked else ():
            _, _, price, bundle, stats, left, *_, read, sold = fields
            piece = (price, bundle), stats, left, read
            checks[visit][piece], kept[piece] = (bool(sold), ended is not None), fields
            if slot is not None:
                places[visit][piece] = slot
        found = []
        for shop in shops:
            servers = self._servers(*shop)
            slots: defaultdict[int, dict[int, tuple[Priced, bool]]] = defaultdict(dict)  # the item's rows of each visit whose slot is certain
            shown: Counter = Counter()  # how many slots of a visit showed it sold, by price and bundle
            for visit, slot, certain, price, bundle, sold in self._ask(f"""select v.id, s.slot, s.certain, s.price, s.per_bundle, s.sold from visits v
                    cross join slots s on s.visit = v.id where v.seller = ? and {_one_of("v.server", servers)} and s.name = ?""", (shop[0], *servers, name)) if self._checked else ():
                shown[visit, (price, bundle)] += sold
                if certain:
                    slots[visit][slot] = (price, bundle), bool(sold)
            for (visit, priced), times in shown.items():
                if times:
                    rows[visit][priced] = max(times, rows[visit][priced])  # a listing has the most that one page showed
            for visits in self._visits_of(*shop):
                seen = [Seen(rows[at["visit"]], checks[at["visit"]], *sight, slots[at["visit"]], places[at["visit"]]) for at, sight in visits]
                for number, (price, bundle), piece, times in sales(seen):
                    at, _ = visits[number]
                    if at["time"] >= since:
                        found.append({**at, "price": price, "per_bundle": bundle, "each": price / priced_as(item, bundle), "rows": times,
                                      "check": None if piece is None else replace(_check(*kept[piece]), sold=True)})
        return sorted(found, key=lambda one: -one["time"])

    def _visits_of(self, seller: str, server: str | None) -> list[list[tuple[dict[str, Any], tuple[int, int, bool]]]]:
        """All visits of a seller that count for one world, or for none that is known, the first one first, by their numbers as for `earlier`, those of each shop set up (`same_shop`) by themselves. Each has its last slot in sight, how many slots
        were read, and whether each one's number is certain."""
        sight, slots = ("coalesce(max(s.slot), 0), count(s.name), coalesce(min(s.certain), 1)", "left join slots s on s.visit = v.id") if self._checked else ("0, 0, 1", "")
        servers = self._servers(seller, server)
        found = {row[0]: row for row in self._ask(f"""select v.id, v.title, v.map, v.started, v.seen, v.channel, {"v.own" if self._marked else "null"}, {sight}
                                                         from visits v {slots} where v.seller = ? and {_one_of("v.server", servers)} group by v.id order by v.id desc""",
                                                         (seller, *servers))}
        left, shops = [row[:5] for row in found.values()], []
        dates = Dates(left, self.clock())
        while left:
            _, _, _, began, seen = left[0]
            shop = list(same_shop(left, None, None, min(began, seen), dates))  # by its dates it can end before it began: the clock was set back meanwhile
            left = left[len(shop):]
            shops.append([({"visit": visit, "time": dates.right(visit, began), "seller": seller, "server": server, "title": title, "channel": channel, "map": place,
                            "own": None if own is None else bool(own)}, (last, read, bool(certain)))
                          for visit, title, place, began, _, channel, own, last, read, certain in (found[one[0]] for one in reversed(shop))])
        return shops

    def own_listings(self, name: str, world: str | None = None) -> tuple[float, list[tuple[int, int, bool, str, int | None]]] | None:
        """The rows of an item in the newest record of the player's own shop that lists it: when that record was last seen, and each
        row's price, bundle, whether it is sold, category, and item's ID. None when no visit marked as the own shop lists it."""
        if not self._marked:  # an older database opened for reading only: no visit is marked
            return None
        rows = self._of_world(world, [{"visit": visit, "seen": seen, "seller": seller, "server": server, "row": (price, bundle, bool(sold), category or "", item)}
                                      for visit, seen, seller, server, price, bundle, sold, category, item in self._ask(
            """select v.id, v.seen, v.seller, v.server, l.price, l.per_bundle, l.sold, l.category, l.item_id from listings l join visits v on v.id = l.visit
               where l.name = ? and v.own = 1 order by v.seen desc, v.id desc""", (name,))])
        return (rows[0]["seen"], [one["row"] for one in rows if one["visit"] == rows[0]["visit"]]) if rows else None

    def sales(self, name: str, since: float = 0.0, world: str | None = None) -> list[dict[str, Any]]:
        """An item's noticed sales since then, the first one first."""
        query = "select s.each, s.items, s.time, v.seller, v.server, s.visit, s.item_id from sales s join visits v on v.id = s.visit where s.name = ? and s.time >= ? order by s.time"
        keys, found = ("each", "items", "time", "seller", "server", "visit", "item"), []
        for one in self._of_world(world, [dict(zip(keys, row)) for row in self._ask(query, (name, since))]):
            each, items = one["each"], one["items"]
            if whole_stack(one["item"]):
                each, items = self._stacks_sold(name, one["visit"], each, items)
            if items:
                found.append({"each": each, "items": items, "time": one["time"], "seller": one["seller"]})
        return found

    def _stacks_sold(self, name: str, visit: int, each: float, items: int) -> tuple[float, int]:
        """The price and the number of the stacks of throwing stars in a stored sale. One that an older LeafPeek stored can have the price of a single star, and
        can be a stack that only held fewer stars than before. A stack that was sold is a sold row of the visit, so there are no more than those: than all of them at
        its price, or, by the price of a single star, than those that held as many stars, since the others have a sale of their own."""
        rows = self._ask("select price, per_bundle, rows from listings where visit = ? and name = ? and sold = 1", (visit, name)).fetchall()
        its = [(price, times) for price, _, times in rows if price == each] or [(price, times) for price, bundle, times in rows if price / bundle == each]
        whole = float(its[0][0]) if its else each
        return whole, min(items, sum(times for price, times in its if price == whole))

    def identity(self, name: str) -> tuple[int | None, str]:
        """An item's ID and category, as its first record has them."""
        found = self._ask("select item_id, category from listings where name = ? order by rowid limit 1", (name,)).fetchone()
        return found if found else (None, "")
