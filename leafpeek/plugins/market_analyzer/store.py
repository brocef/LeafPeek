"""Where the Market Analyzer keeps its visits, listings and sales: an SQLite database on a file in the plugin's data
folder, or in memory for a run only (`Store(":memory:")`). Seller names and shop titles are other players' words, so
they stay here, never in the repository or the plugin's log."""

from __future__ import annotations

import sqlite3
from collections import Counter
from pathlib import Path
from typing import Any

from leafpeek.plugin import set_aside
from leafpeek.plugins.market_analyzer.visits import Row, Sale, Visit

SCHEMA = """
create table if not exists visits (id integer primary key, seller text not null, server text, channel integer, map text,
    title text, started real not null, seen real not null, finished integer not null, own integer);
create table if not exists listings (visit integer not null references visits(id), name text not null, item_id integer,
    category text, price integer not null, per_bundle integer not null, count integer not null, sold integer not null,
    rows integer not null, was real);
create table if not exists sales (visit integer not null references visits(id), name text not null, item_id integer,
    category text, each real not null, items integer not null, time real not null);
create table if not exists more_rows (visit integer not null references visits(id), name text not null, item_id integer,
    category text, price integer not null, per_bundle integer not null, count integer not null, sold integer not null,
    more integer not null);
create index if not exists listings_by_name on listings(name);
create index if not exists sales_by_name on sales(name);
create index if not exists visits_by_shop on visits(seller, server, finished);
create index if not exists more_rows_by_visit on more_rows(visit);
"""
# `listings.rows` is how many equal rows a visit gathered (`Visit.rows`), which sales are worked out from; `more_rows.more` is how many more
# of them the shop lists, where the visit's pages prove it (`pages.Pages.more`; below zero for an older reading of a row). It is a table of its own
# because every LeafPeek before it writes its listings without naming the columns: with one column more, it could not write any.
# Columns added after the first databases were made, with their type: added to an older database when it is opened
ADDED = {"visits": {"own": "integer"}}  # 1 the player's own shop, 0 another's, null not known
LATER = {"more_rows"}  # tables added after the first databases were made: an older database lacks them whole
LISTING = """select l.name, l.item_id, l.category, l.price, l.per_bundle, l.count, l.sold, l.rows, l.was, v.id, v.seller, v.title,
    v.server, v.channel, v.map, v.seen, v.own, {more} from listings l join visits v on v.id = l.visit{pages}"""
MORE = {"more": "coalesce(m.more, 0)", "pages": """ left join more_rows m on m.visit = l.visit and m.name = l.name and m.item_id is l.item_id
    and m.category is l.category and m.price = l.price and m.per_bundle = l.per_bundle and m.count = l.count and m.sold = l.sold"""}
NO_MORE = {"more": "0", "pages": ""}  # for a database without the table, opened for reading only


COMPANIONS = ("-journal", "-wal", "-shm")  # files SQLite keeps beside a database, which belong with it
DAMAGED = {"SQLITE_NOTADB", "SQLITE_CORRUPT"}  # what SQLite says of a file that is not a database, or a broken one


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
        return {table: _present(db, table) - set(ADDED.get(table, {})) for table in ("visits", "listings", "sales", "more_rows")}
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


HEADER = 100  # bytes: the database file's header, where bytes 18 and 19 say its journal mode (1 rollback, 2 WAL)


class Store:
    def __init__(self, path: Path | str) -> None:
        """Raises Damaged when the file is not a database it can use, and any other sqlite3.Error when it cannot be opened.
        The file is closed before any error leaves."""
        self._db = sqlite3.connect(str(path), check_same_thread=False)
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
            with self._db:  # a visit left open by a crash has its sales already, so the next visit is compared with it
                self._db.execute("update visits set finished = 1 where finished = 0")
        except BaseException:
            self._db.close()  # Store.opened then uses memory, and nothing else would close it
            raise
        self.changes = 0  # counts writes, so that what is built from the store can tell when to build it again
        self._listing, self._read_only, self._marked, self._paged = LISTING.format(**MORE), False, True, True

    @classmethod
    def read_only(cls, path: Path | str) -> Store:
        """The database at `path`, opened so that nothing in its folder changes: no file is made, written or removed, and an
        open visit stays open (the scrolled-item price item's spec, decision 7). It is opened only in SQLite's rollback mode,
        read from its header with a plain file read first: a read-only connection to a database in WAL mode makes its -wal
        and -shm files. Raises FileNotFoundError when there is no database (no file, or an empty one), Damaged when it is
        not one the Market Analyzer can read (too short, or a table or column its queries read is missing), NotRollbackMode,
        and NeedsRecovery when a journal left by a crash would have to be rolled back. A column added after the first
        databases were made (`ADDED`) is read as null where it is missing, and `more_rows` as empty; nothing is added."""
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
        store.changes, store._read_only = 0, True
        try:
            tables = {name for (name,) in store._db.execute("select name from sqlite_master where type = 'table'")}
            for table, columns in REQUIRED.items():
                if table in LATER and table not in tables:
                    continue
                if table not in tables or (missing := columns - _present(store._db, table)):
                    raise Damaged(f"its table {table} is missing" if table not in tables else f"its table {table} has no {', '.join(sorted(missing))}")
            store._paged = "more_rows" in tables
            listing = LISTING.format(**(MORE if store._paged else NO_MORE))
            for table, added in ADDED.items():
                for name in set(added) - _present(store._db, table):
                    listing = listing.replace(f"{table[0]}.{name}", f"null as {name}")
            store._listing = listing
            store._marked = "own" in _present(store._db, "visits")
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
    def opened(cls, path: Path) -> tuple[Store, str]:
        """The store to use, and what to tell the player ("" when all is well). A file that is not a database it can use is
        moved aside with the files SQLite keeps beside it, and a new one is begun; if it cannot be moved, it is left as it is
        and nothing is recorded this run. One that cannot be opened for another reason (another program holds it, it may not
        be read, a folder is in its place) is left as it is, and nothing is recorded this run. A new database is begun only once every file of the old one has moved: begun beside the old one's
        journal, it would have that journal played back into it."""
        path = Path(path)
        try:
            return cls(path), ""
        except Damaged:
            pass
        except (sqlite3.Error, OSError) as error:
            return cls(":memory:"), f"{path.name} could not be opened ({error}); nothing is recorded until the Market Analyzer starts again"
        try:
            kept = set_aside(path, COMPANIONS)
        except OSError as error:
            return cls(":memory:"), (f"{path.name} is damaged and could not be moved aside ({error.strerror or error}); it is left as it "
                                     "is, and nothing is recorded until the Market Analyzer starts again")
        try:
            return cls(path), f"{path.name} could not be read, so a new one was begun; the old one is kept as {kept.name}"
        except (sqlite3.Error, OSError, Damaged) as error:
            return cls(":memory:"), (f"{path.name} could not be read and is kept as {kept.name}; a new one could not be begun ({error}), "
                                     "so nothing is recorded until the Market Analyzer starts again")

    def close(self) -> None:
        self._db.close()

    def write(self, visit: Visit, finished: bool, sales: list[Sale], was: dict[tuple[str, float], float]) -> None:
        """Writes a visit with its listings and sales, replacing what was written of it before. A sale's time is when the
        visit began, the first sight of the shop since the visit it is compared with."""
        if self._read_only:
            raise sqlite3.OperationalError("this store was opened read-only")
        with self._db:
            mine = None if visit.own is None else int(visit.own)
            fields = (visit.seller, visit.server, visit.channel, visit.map, visit.title, visit.started, visit.seen, int(finished), mine)
            if visit.number is None:
                visit.number = self._db.execute("insert into visits (seller, server, channel, map, title, started, seen, finished, own) values (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                                                fields).lastrowid
            else:
                self._db.execute("update visits set seller = ?, server = ?, channel = ?, map = ?, title = ?, started = ?, seen = ?, finished = ?, own = ? where id = ?",
                                 (*fields, visit.number))
                self._db.execute("delete from listings where visit = ?", (visit.number,))
                self._db.execute("delete from sales where visit = ?", (visit.number,))
                self._db.execute("delete from more_rows where visit = ?", (visit.number,))
            self._db.executemany("insert into listings values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                                 [(visit.number, r.name, r.id, r.category, r.price, r.per_bundle, r.count, int(r.sold), n, was.get((r.name, r.each)))
                                  for r, n in visit.rows.items()])
            self._db.executemany("insert into sales values (?, ?, ?, ?, ?, ?, ?)",
                                 [(visit.number, s.name, s.id, s.category, s.each, s.items, visit.started) for s in sales])
            self._db.executemany("insert into more_rows (visit, name, item_id, category, price, per_bundle, count, sold, more) values (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                                 [(visit.number, r.name, r.id, r.category, r.price, r.per_bundle, r.count, int(r.sold), n) for r, n in visit.more.items()])
        self.changes += 1

    def previous(self, visit: Visit) -> Counter | None:
        """The rows of the same shop's newest finished visit before this one, as they were gathered and not as its
        pages count them, or None when there is none."""
        found = self._db.execute("select id from visits where seller = ? and server is ? and finished = 1 and id is not ? order by seen desc limit 1",
                                 (visit.seller, visit.server, visit.number)).fetchone()
        if found is None:
            return None
        rows = self._db.execute("select name, item_id, category, price, per_bundle, count, sold, rows from listings where visit = ?", found)
        return Counter({Row(n, i, c, p, b, k, bool(s)): times for n, i, c, p, b, k, s, times in rows})

    def counts(self) -> tuple[int, int]:
        """How many visits there are, and how many rows they list."""
        visits, rows = (self._db.execute(f"select {what}").fetchone()[0] for what in ("count(*) from visits", "coalesce(sum(rows), 0) from listings"))
        return visits, rows + (self._db.execute("select coalesce(sum(more), 0) from more_rows").fetchone()[0] if self._paged else 0)

    def listings(self, name: str | None = None, since: float = 0.0, newest: int | None = None) -> list[dict[str, Any]]:
        """Listings with their visit, newest first: of one item, or of all. `listed` is how many such rows the shop lists; `rows` is how many
        were gathered, which only sales are worked out from."""
        query = self._listing + " where v.seen >= ?" + (" and l.name = ?" if name is not None else "") + " order by v.seen desc, l.rowid"
        query += f" limit {int(newest)}" if newest is not None else ""
        given = (since, name) if name is not None else (since,)
        keys = ("name", "id", "category", "price", "per_bundle", "count", "sold", "rows", "was", "visit", "seller", "title", "server", "channel", "map", "time", "own")
        return [{**dict(zip(keys, row)), "listed": row[7] + row[17], "sold": bool(row[6]), "each": row[3] / row[4], "own": None if row[16] is None else bool(row[16])}
                for row in self._db.execute(query, given)]

    def own_listings(self, name: str) -> tuple[float, list[tuple[int, int, bool, str]]] | None:
        """The rows of an item in the newest record of the player's own shop that lists it: when that record was last seen, and each
        row's price, bundle, whether it is sold, and category. None when no visit marked as the own shop lists it."""
        if not self._marked:  # an older database opened for reading only: no visit is marked
            return None
        rows = self._db.execute("""select v.id, v.seen, l.price, l.per_bundle, l.sold, l.category from listings l join visits v on v.id = l.visit
                                where l.name = ? and v.own = 1 order by v.seen desc, v.id desc""", (name,)).fetchall()
        return (rows[0][1], [(price, bundle, bool(sold), category or "") for visit, _, price, bundle, sold, category in rows if visit == rows[0][0]]) if rows else None

    def sales(self, name: str, since: float = 0.0) -> list[dict[str, Any]]:
        query = "select s.each, s.items, s.time, v.seller from sales s join visits v on v.id = s.visit where s.name = ? and s.time >= ? order by s.time"
        return [dict(zip(("each", "items", "time", "seller"), row)) for row in self._db.execute(query, (name, since))]

    def names(self) -> list[str]:
        return [n for (n,) in self._db.execute("select distinct name from listings order by name")]

    def identity(self, name: str) -> tuple[int | None, str]:
        found = self._db.execute("select item_id, category from listings where name = ? limit 1", (name,)).fetchone()
        return found if found else (None, "")
