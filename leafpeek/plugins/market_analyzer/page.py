"""The Market Analyzer's web page, made of UI parts (`plugin.web_panel`; docs/plugins.md, "Parts for web pages alone"): a search, how much
is recorded, the item under the mouse, the shop open now, every recorded item, and the newest listings. Work item:
2026-12-15-the-market-analyzer-s-web-page-as-ui-parts-search-figures-history-chart-and-listings.

A row that names an item opens that item in full under itself: its figures, its history as a chart, and who lists it now. The web page can
only unfold a row that has something under it when it is clicked, so every such row holds one line (`OPENING`) until the click has reached
the plugin and the next drawing has the item in that place.

Equipment that takes scrolls has a price for each of its price groups (`groups`), from the pieces whose stats a hover read. The list, and an item just opened,
have its clean, average piece; in the item's details the player sets another one (`Page.chosen`), and everything there follows. Work item:
2026-12-19-market-analyzer-record-the-price-of-a-piece-of-equipment-only-after-its-stats-and-upgrade-slots-were-read.

The parts always stand in the same order and none is left out, since a web page keeps what the player typed, opened or sorted only while a
part's place stays the same. So "Shop open now" has its table also while no shop is open, and "Under the mouse" its place while there is nothing to say.

The host refuses a whole drawing for one wrong field, so nothing from the game or the store is passed on unchecked: texts are cut (`words`),
numbers and times that cannot be shown are "–" (`money`, `figure`, `age`), and each section, and each item in full, is built apart: one that
raises leaves a line in its place.

`Page.card` is the plugin's card on the web pages' Overview (`plugin.overview`): the rows of the open shop alone, to be read at a glance beside the game. Work item:
2026-12-24-the-web-page-s-overview-shows-each-plugin-s-key-facts-the-deals-in-the-open-shop-and-exp-and-mesos-gained."""

from __future__ import annotations

import sqlite3
import traceback
from collections import Counter
from collections.abc import Callable, Hashable, Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from itertools import product
from statistics import median
from typing import Any

from leafpeek.host.ui_parts import EARLIEST_TIME, LATEST_TIME, Count, check_panel, is_number, short_price
from leafpeek.plugin import (Button, Cell, Chart, Chips, Choice, Input, Notice, Pairs, Part, Reference, Row, Section, Series, Table, TableRow,
                             TimeRange)
from leafpeek.plugins.market_analyzer import groups, prices
from leafpeek.plugins.market_analyzer.checks import Check, needs_hover
from leafpeek.plugins.market_analyzer.groups import CLEAN_AVERAGE, Group
from leafpeek.plugins.market_analyzer.stacks import whole_stack
from leafpeek.plugins.market_analyzer.store import Store, asked
from leafpeek.plugins.market_analyzer.worlds import counts_for
from leafpeek.tables import equipment, straight

KEPT = 60.0  # seconds what was worked out is kept, even with no write to the store
RETRY = 5.0  # seconds after which a section that could not be drawn is tried again
ITEMS, NEWEST = 15, 10  # rows of a page of items, and of a page of the newest listings
# The most lines of a table in an item in full: of the item opened last, and of the others. The page is built with the first pair, and cut to the first with
# which it keeps within MOST_LETTERS and MOST_ENTRIES. The host refuses a drawing of more than 20,000 and 1,500, of which the overlay and the panel need some, and the card on
# the Overview up to 800 and 40.
# 0: not even its other parts, but a line that says how to see it
LINES = ((10, 5), (5, 5), (3, 3), (3, 0), (0, 0))
UNCHECKED = 5  # lines at most of the rows that were not checked, which count for no price
MOST_LETTERS, MOST_ENTRIES = 17_200, 1_410
OPENED = 2  # rows that hold their item in full: the ones clicked last
KINDS = ("Equip", "Use", "Etc", "Setup", "Cash")  # the items' categories, in the order of the game's inventory
NAME, SELLER, TITLE, MAP, ASKED, PROBLEM, WORLD = 60, 20, 50, 40, 40, 300, 20  # letters shown of each text; the longest name of the item table has 54
STATS = 180  # letters shown of a piece's stats: ten of them, as many as an item has, take 175 with three figures and two added to each
VERDICT = 500  # letters shown of the verdict on a hovered item, as many as a text can have
TYPED = 100  # letters kept of what was searched, so that the longest item's name stays whole in the field
OPENING, AGAIN = "Opening…", "Fold this row and open it again."  # under a row that is closed, and under one let go of, which can still be open in the browser
NO_ROOM, SEARCH_AGAIN = "No room to show this item: search for it.", "No room to show this item: search for it again."
EVERY_ITEM = "all items"  # the id of the button that ends a search
NONE, NOT_CHECKED, UNFIT = "–", "not checked", "its stats fit no such piece"
NO_WORLD = "World ?"  # where it is not known in which world a listing was
SOLD = Cell("SOLD", tone="info", chip=True)
NO_MARKET_VALUE = {"few sold": "too few seen sold", "few listed": "too few prices yet", "several": "several items have this name", "check": "hover to check", "kept": "its stats are not kept here", "unfit": UNFIT,
                   "unread": "the records cannot be read now", "alone": "no other one checked", "alone sold": "no sold one checked", "alone listed": "no listed one checked"}
NONE_CHECKED, NONE_YET, NO_AVERAGE = "none checked: hover one", "none checked", "open it for its stats"
LEFT = "Enhancements left"
NO_SHOP = {"none in sight": "No player shop in sight. Open one in the game, and its rows show here with their market value.",
           "seller not read": "The seller's name is not read, so nothing is recorded."}
UNDER = "Under the mouse"
NOTHING_UNDER = "Hold the mouse on the right end of a row to read its item."  # there the box with the details lies beside the row, which then reads at once
UNDER_LINES, BLANK = 4, "\N{NO-BREAK SPACE}"  # the section always has as many, so that no row below it moves away from the mouse; an empty line would have no height
UNDER_WITHOUT_SHOP = {"none in sight": "No player shop in sight.", "seller not read": "The seller's name is not read, so nothing is kept."}
ALL = "kind all"
CARD, CARD_TITLE, CARD_PROBLEM = "The card on the Overview", 30, 120  # letters shown there of a shop's title, so that it takes one line, and of a problem
HOVER = Cell("hover", tone="unknown", mark="none", hint="hold the mouse on it in the game")


def words(text: Any, most: int = NAME) -> str:
    """A text from the game, the store or the player as a part can hold it: cut, and with any half letter replaced."""
    text = str(text if text is not None else "").encode("utf-8", "replace").decode("utf-8")
    return text if len(text) <= most else text[:most - 1] + "…"


def _note(text: Any, most: int) -> str | None:
    return words(text, most) or None


def money(n: Any, **more: Any) -> Cell:
    """A price for one item: in mesos, with two decimals below 100 where it has them, and "–" for one that cannot be shown."""
    if not is_number(n) or n < 0:
        return Cell(NONE, **more)
    if n < 100 and n != int(n):
        return Cell(prices.money(n), **more) if n < 0.01 else Cell(number=round(n, 2), decimals=2, **more)
    return Cell(price=n, **more)


def figure(n: Any, unit: str | None = None) -> Cell:
    return Cell(number=n, unit=unit) if is_number(n) else Cell(NONE)


def age(time: Any) -> Cell:
    return Cell(time=time, time_form="age") if is_number(time) and EARLIEST_TIME <= time <= LATEST_TIME else Cell(NONE)


def percent(each: Any, against: Any) -> int | None:
    """`prices.percent`, or None where there is nothing to compare."""
    return prices.percent(each, against) if is_number(each) and is_number(against) and against > 0 else None


def deal(p: int | None, good: int, bad: int, plain: bool = False, only: bool = False) -> Cell | str:
    """How far a price is from the sold value, as a chip, or "–" where there is none: ▼ in the tone for good below it and ▲ in the tone for bad above it, at
    full strength from the player's threshold on, and at two thirds from half of it. `plain` marks no deal: the percent alone. `only`: a chip stands only where the
    threshold is reached, and every other percent is a text, for a place that is looked at for a second."""
    if p is None:
        return NONE
    text = f"{p:+d}%" if p else "0%"
    if only and (plain or not (p < 0 and p <= good or p > 0 and p >= bad)):  # as the overlay counts its deals
        return text
    if plain or p == 0:
        return Cell(text, chip=True)
    limit = good if p < 0 else bad
    share = p / limit if limit * p > 0 else 1  # a threshold of 0: every price below, or above, is a full deal
    return Cell(text, chip=True, tone="good" if p < 0 else "bad", mark="down" if p < 0 else "up", strength=3 if share >= 1 else 2 if share >= 0.5 else 1)


def stats_words(check: Check | None) -> str:
    """What a hover read of a piece: `DEX 9 (+3), LUK 10 (+10), 0 enhancements left`, the part that scrolls added in brackets."""
    if check is None:
        return NOT_CHECKED
    return stats_text(check.stats, check.slots)


def stats_text(stats: Iterable[tuple[str, int, int]], slots: int) -> str:
    said = ", ".join(f"{name} {total}{f' ({added:+})' if added else ''}" for name, total, added in stats)
    return f"{words(said, STATS)}{', ' * bool(said)}{slots} enhancement{'s' * (slots != 1)} left"


def _ago(time: float, now: float) -> str:
    days = int((now - time) // prices.DAY)
    return "today" if days < 1 else "1 day ago" if days == 1 else f"{days} days ago"


def _few(few: prices.Few, now: float) -> str:
    """ "2 shops list 320K to 410K, newest 12 days ago", the age from one day on: the list's "Last seen" is of any piece of the name."""
    low, high, shops = _short(few.prices[0]), _short(few.prices[-1]), len(few.prices)
    does = "sold" if few.what == "sold" else "list" if shops > 1 else "lists"
    old = few.seen is not None and now - few.seen >= prices.DAY
    return f"{shops} shop{'s' * (shops > 1)} {does} {low if low == high else f'{low} to {high}'}{f', newest {_ago(few.seen, now)}' if old else ''}"


def _pieces(lines: Sequence[Mapping[str, Any]]) -> str:
    """ "5 pieces, 3 shops"."""
    many, shops = sum(line["rows"] for line in lines), len({line["seller"] for line in lines})
    return f"{many:,} piece{'s' * (many != 1)}, {shops:,} shop{'s' * (shops != 1)}"


def _of_pieces(found: prices.Pieces, now: float, none: str = NONE_CHECKED) -> list[Cell]:
    """The sold and the listed value of a price group, each with the pieces it rests on; else its few prices, or why there is none, `none` where nothing was checked."""
    values, few = prices.of_group(found)
    cells = []
    for what, value, some, lines in zip(prices.Values._fields, values, few, found):
        if value is not None:
            cells.append(money(value.price, note=f"{_pieces(lines)}, newest {_ago(value.seen, now)}"))
        elif some is not None:
            cells.append(Cell(NONE, note=_few(some, now)))
        else:
            cells.append(Cell(NONE, note=f"no {what} one checked" if any(found) else none))  # "none checked" is wrong where one of the other kind was
    return cells


def _lowest(listed: Sequence[Mapping[str, Any]], now: float) -> Cell:
    """The lowest price among a price group's pieces for sale, with its own age from one day on: the newest one, of which "Listed" tells, can be another shop's."""
    line = min(listed, key=lambda one: (one["each"], -one["time"]), default=None)
    return Cell(NONE) if line is None else money(line["each"], note=f"seen {_ago(line['time'], now)}" if now - line["time"] >= prices.DAY else None)


def _leads_to(found: prices.Pieces, now: float, none: str) -> str:
    """What the pieces of a price group cost, in few words: below a button that sets it. What they sold for, or else what shops ask, always with its word: an
    item's details are no shop, and there both stand in the figures."""
    values, few = prices.of_group(found)
    value, some = values.sold or values.listed, few.sold or few.listed
    if value is not None:
        return f"{value.what} {_short(value.price)}{f', newest {_ago(value.seen, now)}' if now - value.seen >= prices.DAY else ''}"
    return none if some is None else _few(some, now)


def _type(group: Group) -> str | None:
    """The Type of a piece whose name several kinds of equipment have (Blue Moon is a top and an earring), else None."""
    return groups.TYPES[group.kind] if len({piece.kind for piece in equipment.of(group.name)}) > 1 else None


def _called(group: Group) -> Cell:
    """A price group by its full name: "clean, average" with its stats below, or the stats alone."""
    kind, stats = _type(group), groups.full(group)
    if groups.is_average(group):
        return Cell(CLEAN_AVERAGE, note=f"{kind}, {stats}" if kind else stats)
    return Cell(stats, note=kind)


def _code(group: Group) -> str:
    """A price group in few letters, for a button's id: the item's ID, each total and what is left."""
    return f"{equipment.of(group.name, kind=group.kind)[0].id} {'.'.join(str(n) for n in (*(total for _, total in group.totals), group.left))}"


def _value(value: prices.MarketValue | None, why: str, now: float) -> Cell:
    """A market value with what it rests on, and how old the newest price behind it is, where that is known; or `why` there is none (`NO_MARKET_VALUE`)."""
    if value is None:
        return Cell(NONE, note=NO_MARKET_VALUE[why])
    return money(value.price, note=words(value.how if value.seen is None else f"{value.how}, last seen {_ago(value.seen, now)}"))


def _seen(what: str, times: int) -> str:
    return f"seen {what} once" if times == 1 else f"seen {what} {times:,} times" if times else f"not seen {what}"


def _stats(line: Mapping[str, Any]) -> Cell:
    """The stats of a line of an item in full, with the slot its piece stands in, or how many alike rows were not checked."""
    note = f"slot {line['slot']}" if line.get("slot") else f"{line['rows']} rows" if line["rows"] > 1 else None
    return Cell(stats_words(line["check"]), note=note)


def _covered(age: int) -> str:
    """What a covered row says of itself below its price: "covered now", and from 10 seconds on when it was read. So short that it wraps on no page."""
    return "covered now" if age < 10 else f"{age} s ago" if age < 60 else f"{age // 60} min ago"


def _remembered(cell: Cell, **more: Any) -> Cell:
    """What was read of a row that is covered now."""
    return replace(cell, tone="remembered", **more)


def _whose(shop: Mapping[str, Any], most: int) -> str:
    """Whose the open shop is, and so many letters of its title."""
    return ("Your shop" if shop["own"] else f"{words(shop['seller'], SELLER)}'s shop") + (f" · {words(shop['title'], most)}" if shop["title"] else "")


def _covered_rows(ages: Sequence[int]) -> str:
    """ "2 rows are covered: last read up to 20 s ago". `ages`, one or more, are in whole steps of 10 seconds, or of a minute, so the oldest was read before the next step."""
    oldest = max(ages)
    ago = f"{oldest + 10} s" if oldest < 50 else f"{oldest // 60 + 1} min"
    return f"{'1 row is' if len(ages) == 1 else f'{len(ages)} rows are'} covered: last read up to {ago} ago"


def named(name: str, item_id: Any, note: str | None = None) -> Cell:
    """An item's name with its icon: by its ID, or by its name where no ID is known."""
    known = isinstance(item_id, int) and is_number(item_id) and item_id >= 1
    return Cell(words(name), item=item_id if known else words(name), note=note)


def _seller(row: dict[str, Any]) -> Cell:
    own = bool(row["own"])
    return Cell(words(row["seller"], SELLER), note=_note(row["title"], TITLE), tone="info" if own else None, unit="your shop" if own else None)


def _price_title(ids: Iterable[int | None]) -> str:
    """The title of the prices in a table of several items, by the numbers of those in it: a stack of throwing stars has no price for each star."""
    return "Price, each or stack" if any(map(whole_stack, ids)) else "Price, each"


def _where(row: dict[str, Any]) -> str:
    return f"Ch {words(row['channel'], 5) or '?'} · {words(row['map'], MAP) or 'map not read'}"


def _stock(row: dict[str, Any], sold: bool = False) -> Cell:
    if not sold and whole_stack(row["id"]):
        return figure(1, f"stack of {row['per_bundle']:,}")
    return SOLD if sold else figure(row["count"], f"× {row['per_bundle']:,}" if row["per_bundle"] > 1 else None)


def _short(n: float) -> str:
    return short_price(n) if n >= 100 else prices.money(n)


def _plain(name: str) -> str:
    """A name as a search compares it: any case, either apostrophe."""
    return straight(name).lower()


@dataclass(frozen=True)
class Lines(Table):
    """A table of an item in full, of which the page may have room for some lines only."""
    last: bool = True  # whether its item is the one opened last
    cut: str = ""  # its title once lines are left out, with a place for how many it has
    before: tuple[int, ...] = ()  # the places of its lines, the ones to keep longest first; none given: as they stand


def _keep(many: int, most: int, before: Sequence[int]) -> tuple[list[int], tuple[int, ...]]:
    """Which of so many lines stay where there is room for `most`, and their own `Lines.before`."""
    kept = sorted((before or range(many))[:most])
    return kept, tuple(kept.index(at) for at in before if at in kept)


def _in_full(title: str, lines: Sequence[Any], row: Callable[[Any], Sequence[Any]], most: int, cut: str, before: Sequence[int] = (), **more: Any) -> Lines:
    """Such a table with at most so many of its lines, of which `row` gives the cells. `cut`: its title when some are left out."""
    kept, before = _keep(len(lines), most, before)
    return Lines(rows=[row(lines[at]) for at in kept], title=cut.format(most) if len(lines) > most else title, cut=cut, before=before, **more)


def _shorter(part: Lines, most: int) -> Lines:
    if len(part.rows) <= most:
        return part
    kept, before = _keep(len(part.rows), most, part.before)
    return replace(part, rows=[part.rows[at] for at in kept], title=part.cut.format(most), before=before)


def _room(parts: Sequence[Part], most: tuple[int, int], none: Mapping[bool, str]) -> list[Part]:
    """The parts of an item in full with as many lines as there is room for, or, where that is 0, the line that says so: `none`, by whether it was opened last."""
    last = next((one.last for one in parts if isinstance(one, Lines)), None)
    if last is not None and most[0 if last else 1] == 0:
        return [Row(none[last], tone="neutral")]
    return [_cut(one, most) for one in parts]


def _cut(part: Part, most: tuple[int, int]) -> Part:
    """A part with at most so many lines (a pair of `LINES`) in each table of an item in full."""
    if isinstance(part, Lines):
        return _shorter(part, most[0 if part.last else 1])
    if isinstance(part, Section):  # the item searched for stands before the button that ends the search
        after = next((n for n, one in enumerate(part.parts) if any(action[1] == EVERY_ITEM for action in one.actions())), 0)
        return replace(part, parts=[*_room(part.parts[:after], most, {True: SEARCH_AGAIN, False: SEARCH_AGAIN}), *(_cut(one, most) for one in part.parts[after:])])
    if isinstance(part, Table) and any(isinstance(one, Lines) for row in part.rows for one in row.detail):
        none = {True: NO_ROOM, False: NO_ROOM if most[0] == 0 else AGAIN}
        return replace(part, rows=[replace(row, detail=_room(row.detail, most, none)) for row in part.rows])
    return part


class Page:
    """What the player chose on the page, and its parts."""

    def __init__(self, store: Store, clock: Callable[[], float]) -> None:
        self.store, self.clock = store, clock
        self.asked = ""  # what was searched
        self.kind = ALL  # the id of the category chosen
        self.first = self.newest = 0  # where the page of items and the page of newest listings begin
        self.opened: list[str] = []  # the ids of the rows that hold their item in full, the one clicked last first
        self.last = ""  # of these the one opened last, or "" for the item that was searched
        self.clicked: set[str] = set()  # the ids of every row that was clicked: one let go of can still be open in the browser
        # The piece of equipment the player set, by the item's name; of a row of the open shop by the seller, or the list while its seller does not read, the name and the slot (`_settle`)
        self.chosen: dict[Hashable, Group] = {}
        self._seller_of: tuple[int, str] | None = None  # the last list whose seller read, by its number, and the seller
        self.world: str | None = None  # the world whose prices are shown (`Analyzer.world`)
        self.assumed = False  # whether it is only the last one known, since nothing says on which the player is
        self._read: dict[tuple[str, str | None], tuple[int, float, prices.Checked]] = {}  # the records of equipment (`checked`) by name and world, with the store's writes and the time they are of
        self._done = 0  # counts what the player did
        # each section as last built: (what it was built from, when, for how many seconds it is kept, and for each pair of LINES asked for the part and how much it holds)
        self._built: dict[str, tuple[Any, float, float, dict[tuple[int, int], tuple[Part, Count]]]] = {}
        self._unread = False  # whether something in the section being built could not be read from the database
        self._told: dict[tuple[str, str], str] = {}  # the last error of each section and item written to the log, until it can be drawn again

    # What the player does

    def search(self, text: str) -> None:
        self.asked, self.kind, self.first = words(text, len(text) + 1).strip()[:TYPED], ALL, 0
        self.chosen.clear()
        self.last = "" if self.asked or not self.opened else self.opened[0]
        self._done += 1

    def everything(self) -> None:
        self.search("")

    def choose(self, kind: str) -> None:
        self.kind, self.first = kind, 0
        self._done += 1

    def items_page(self, first: int) -> None:
        self.first = first
        self._done += 1

    def newest_page(self, first: int) -> None:
        self.newest = first
        self._done += 1

    def unfold(self, key: str) -> None:
        """A row was clicked, to open it or to fold it: which of the two only the browser knows, so its item is made ready either way."""
        self.opened, self.last = [key, *(k for k in self.opened if k != key)][:OPENED], key
        self.clicked.add(key)
        self._done += 1

    def set_to(self, where: Hashable, group: Group | None, key: str = "") -> None:
        """Another piece of an item was chosen in its details, opened under the row `key` ("" for the item searched); None: the one that is shown when nothing is
        set. That item counts as the one opened last."""
        if group is None:
            self.chosen.pop(where, None)
        else:
            self.chosen[where] = group
        self.last = key
        if key in self.opened:
            self.opened = [key, *(k for k in self.opened if k != key)]
        self._done += 1

    # What the records say of equipment

    def checked(self, name: str) -> prices.Checked:
        """An item's records by price group, read once until a seller who ever had it is written (`Store.written_of`). So a click reads none of them again, and a
        shop's write only those of its own items. They are kept for `KEPT` seconds at most, since with time alone visits leave the days that count; a section
        drawn from them stands for as long again, so what the page shows is never older than twice that."""
        now, changes = self.clock(), self.store.changes
        self._read = {one: kept for one, kept in self._read.items() if abs(now - kept[1]) < KEPT}
        kept = self._read.get((name, self.world))
        if kept is None or self.store.written_of(name, kept[0]):
            kept = changes, now, prices.checked(self.store, name, now, self.world)
        self._read[name, self.world] = changes, *kept[1:]
        return kept[2]

    def _shown(self, name: str, where: Hashable) -> tuple[Group | None, Group | None]:
        """Which piece of an item its details show, and which when nothing is set: the clean, average one, or, where nobody can say what that is, the piece seen last
        (None when none was)."""
        found = groups.average(name)
        if found is None:
            seen = self.checked(name).groups
            found = max((group for group in seen if group is not None), key=lambda group: _last_seen(seen[group]), default=None)
        return self.chosen.get(where, found), found

    # Which world the prices are of

    def _several(self) -> bool:
        """Whether two worlds are on record. Until then the page says nothing of worlds, since there is only one market to speak of."""
        return len(self.store.worlds()) > 1

    def _in(self, figures: bool = False) -> str:
        """" in Windia", for a text about its prices, or "" while the page says nothing of worlds. `figures`: for one that stands above prices, which says too that the world is assumed."""
        return f" in {words(self.world, WORLD)}{' (assumed)' * (figures and self.assumed)}" if self.world is not None and self._several() else ""

    def _over(self, days: str) -> str:
        """How the title above an item's figures begins: "In Windia, the last 7 days". The world comes first, since a narrow window cuts such a title at its end."""
        said = f"{self._in(True)}, {days}".removeprefix(", ").lstrip()
        return said[0].upper() + said[1:]

    def _where(self, row: dict[str, Any], several: bool) -> str:
        """Where a listing was, with the world that it counts for where there are `several`."""
        return f"{words(counts_for(row['server'], self.store.worlds_of(row['seller'])), WORLD) or NO_WORLD} · {_where(row)}" if several else _where(row)

    # What is drawn

    def parts(self, problems: Iterable[str] = (), good: int = -10, bad: int = 10, shop: Mapping[str, Any] | None = None,
              verdict: str | None = None, under: Sequence[str] = ()) -> list[Part]:
        """The page. `problems` are the ones the panel says, `good` and `bad` the thresholds of a deal in percent, `shop` the shop open now
        (`Analyzer._page_shop`), `verdict` what the panel says of the item under the mouse, and `under` the lines about its reading
        (`UnderMouse.lines`). Each section is built again only after a write to the store, something the player did, a change of what it is given, or `KEPT` seconds, with as many lines as the page has room for (`LINES`)."""
        problems, now = tuple(problems), (self.store.changes, self._done, self.world, self.assumed, good, bad)
        search = Input("search", "Search", self.search, placeholder="Search an item, for example Meat", value=self.asked)
        if shop is None or shop["why"]:
            under = UNDER_WITHOUT_SHOP[shop["why"] if shop else "none in sight"],
        under = tuple(under) or (NOTHING_UNDER,)
        under = tuple(line or BLANK for line in (*under, *[""] * (UNDER_LINES - len(under))))
        sections = [self._section("Recorded so far", (self.store.changes, self.world, self.assumed, problems), lambda: self.status(problems)),
                    self._section(UNDER, under, lambda: Section(UNDER, [Row(words(line, VERDICT), wrap=True) for line in under])),
                    self._section("Shop open now", (now, shop, verdict), lambda: self.shop_section(shop, verdict, good, bad)),
                    self._section("Items recorded", now, lambda: self.items_section(good, bad)),
                    self._section("Newest listings", now, lambda: self.newest_section(good, bad))]
        for most in LINES:
            for section in sections:
                if most not in section:
                    part = _cut(section[LINES[0]][0], most)
                    section[most] = part, _count(part)
            built = [section[most] for section in sections]
            counts = [_count(search), *(count for _, count in built)]
            if sum(c.letters for c in counts) <= MOST_LETTERS and sum(c.entries for c in counts) <= MOST_ENTRIES:
                break
        return [search, *(part for part, _ in built)]

    def card(self, shop: Mapping[str, Any] | None, problems: Sequence[str], good: int, bad: int) -> list[Part]:
        """The plugin's card on the Overview, from what `parts` is given: whose shop is open, its rows as they stand in the game, and one more line. It always has the same three
        parts, so that nothing on the page moves, and is kept as a section of the page is."""
        problem = words(problems[0], CARD_PROBLEM) if problems else ""
        made = self._section(CARD, (self.store.changes, shop, problem, good, bad), lambda: Section(CARD, self._card(shop, problem, good, bad)))
        return list(made[LINES[0]][0].parts)

    def _card(self, shop: Mapping[str, Any] | None, problem: str, good: int, bad: int) -> list[Part]:
        shown = shop is not None and shop["open"]
        unnamed = shown and shop["seller"] is None
        plain, rows, ages = shown and (shop["own"] or unnamed), [], []
        for one in shop["rows"] if shown else ():
            if one is None:
                rows.append([Cell("Not read", tone="unknown"), NONE, NONE])
                continue
            row, sold = one["row"], one["sold"]
            name, price = Cell(words(row.name)), money(row.each)
            if (age := one.get("covered")) is not None:
                name, price = _remembered(name), _remembered(price)
                ages.append(age)
            of_it = SOLD if row.sold else HOVER if one["why"] == "check" else deal(percent(row.each, sold and sold.price), good, bad, plain=plain, only=True)
            rows.append([name, of_it, price])
        if problem:
            last = Row(problem, tone="bad", mark="auto", wrap=True)
        elif unnamed:
            last = Row("Its seller is not known: nothing is recorded, and no deal is marked", tone="neutral", wrap=True)
        elif ages:
            last = Row(_covered_rows(ages), tone="remembered", wrap=True)
        elif plain:
            last = Row("No deal is marked in your own shop", tone="neutral", wrap=True)
        else:
            last = Row(self._recorded(), tone="neutral", wrap=True)
        title = _price_title(one["row"].id for one in (shop["rows"] if shown else ()) if one is not None)
        first = "No player shop in sight" if not shown else "A player's shop" if unnamed else _whose(shop, CARD_TITLE)
        return [Row(first, tone="neutral", wrap=True), Table(["Item", "Deal", title], rows, empty="Open a player's shop in the game, and its rows show here."), last]

    def _recorded(self) -> str:
        counted = asked(self.store.counts, refused=None)
        if counted is None:
            self._unread = True
            return "The records cannot be read at the moment"
        visits, listings = counted
        return f"{visits:,} shop visit{'s' * (visits != 1)}, {listings:,} listing{'s' * (listings != 1)} recorded{self.store.until}"

    def _section(self, title: str, given: Any, build: Callable[[], Part]) -> dict[tuple[int, int], tuple[Part, Count]]:
        """While the database cannot be read, a section stays as it is, however old, until something else is asked of it. What is missing in it for
        that reason comes at the first drawing after."""
        now = self.clock()
        kept = self._built.get(title)
        if kept is None or kept[0] != given or (self.store.unread is None and abs(now - kept[1]) >= kept[2]):
            self._unread = False
            drawn, part = self._apart(title, build)
            part = part if drawn else Section(title, [part])
            kept = self._built[title] = (given, now, 0.0 if self._unread else KEPT if drawn else RETRY, {LINES[0]: (part, _count(part))})
        return kept[3]

    def _apart(self, what: str, build: Callable[[], Any], item: str = "") -> tuple[bool, Any]:
        """What `build` gives, or a line in its place when it raises. The log then has where it happened and the kind of error, once until it can be
        drawn again, and never the error's own words, which could hold a player's name, nor the `item`. A database that cannot be read now is no such error."""
        try:
            found = build()
        except sqlite3.OperationalError:
            self._unread = True
            return False, Notice("The records cannot be read at the moment. This part comes back by itself.", tone="warning")
        except Exception as error:
            said = f"{type(error).__name__}\n{''.join(traceback.format_tb(error.__traceback__))}"
            if self._told.get((what, item)) != said:
                self._told[what, item] = said
                print(f"the page's part \"{what}\" could not be drawn: {said}", end="")  # to the plugin's log
            return False, Notice("This part could not be drawn. The Market Analyzer's log says where it went wrong.", tone="bad")
        self._told.pop((what, item), None)
        return True, found

    def status(self, problems: tuple[str, ...]) -> Part:
        counted, market = asked(lambda: ((self.store.last_seen(), *self.store.counts()), self._in()), refused=(None, ""))
        if counted is None:
            self._unread, last, recorded = True, NONE, NONE
        else:
            seen, visits, listings = counted
            last, recorded = "none yet" if seen is None else age(seen), f"{visits:,} shop visit{'s' * (visits != 1)}, {listings:,} listing{'s' * (listings != 1)}{self.store.until}"
        market = market.removeprefix(" in ") + " (assumed): yours was not read, so the last one known" * self.assumed if market else ""
        return Pairs([("Last shop recorded", last), ("Recorded so far", recorded), *([("Prices from", market)] if market else []),
                      *(("Problem", Cell(words(problem, PROBLEM), tone="bad")) for problem in problems)])

    def _row(self, key: str, name: str, cells: list[Any], good: int, bad: int, plain: bool = False, where: Hashable = None,
             none: str = NONE_CHECKED) -> TableRow:
        """A row that opens its item under it. `plain` marks no deal in it; `where`: what the piece that is set in it is kept by, the item's name where not given;
        `none`: what stands where no piece was checked."""
        detail = [Row(AGAIN if key in self.clicked else OPENING, tone="neutral")]
        if key in self.opened:
            drawn, found = self._apart("An item in full", lambda: self.item(name, good, bad, plain=plain, key=key, where=where, none=none), name)
            detail = found if drawn else [found]
        return TableRow(cells, id=key, detail=detail, action=lambda: self.unfold(key))

    def shop_section(self, shop: Mapping[str, Any] | None, verdict: str | None, good: int, bad: int) -> Part:
        """The shop open now, its rows as they stand in the game. In the player's own shop no deal is marked, nor in an item opened there,
        since good and bad are the buyer's view; nor in one whose seller is not known, which can be the player's own. Its title has no tone: a web page would write the tone's word before "Your shop"."""
        shown, title, rows, below, now = shop is not None and shop["open"], "Shop open now", [], [], self.clock()
        unnamed = shown and shop["seller"] is None
        plain = shown and (shop["own"] or unnamed)
        both = shown and shop["own"]  # another player's shop shows nothing of what shops ask
        columns = ["Item", "Deal", "Price" if unnamed else "Recorded", *(("Market, sold", "Market, listed") if both else ("Market value",))]
        if shown:
            if not unnamed:
                title = _whose(shop, TITLE)
            for one in shop["rows"]:
                if one is None:
                    rows.append(TableRow(["Not read", *[NONE] * (len(columns) - 1)], tone="unknown"))
                    continue
                row, sold = one["row"], one["sold"]
                # Which kind is missing: always told but where no piece of either kind was checked, which only the own shop can say
                kind = one["why"] == "few" or (one["why"] == "alone" and (not both or any((sold, one["listed"], *one["few"]))))
                values = [_value(one[which], f"{one['why']} {which}" if kind else one["why"], now) if some is None or one[which] is not None else Cell(NONE, note=_few(some, now))
                          for which, some in zip(prices.Values._fields if both else ("sold",), one["few"])]
                note = stats_words(one["check"]) if "check" in one else None
                where = self._settle(shop["seller"], shop["list"], one)
                name, price = named(row.name, row.id, note), money(row.each, note=prices.bundle_words(row.price, row.per_bundle, row.id))
                if (age := one.get("covered")) is not None:
                    # What was read of the row takes the tone, and the deal's chip keeps its own. The words stand below the price, where the market value beside
                    # it has a line already, so no row gets higher under the mouse. A bundle has its own words there, and says it when it is pointed at
                    name, price = _remembered(name), _remembered(price, **{"hint" if price.note else "note": _covered(age)})
                cells = [name, SOLD if row.sold else deal(percent(row.each, sold and sold.price), good, bad, plain=plain), price, *values]
                rows.append(self._row(f"shop {where[2]} {words(row.name)}", row.name, cells, good, bad, plain=plain, where=where,
                                      none=NONE_YET if unnamed else NONE_CHECKED))  # a hover is not kept there
            days = "day" if shop["days"] == 1 else f"{shop['days']} days"
            stacks = ", and for throwing stars for a whole stack" * any(one is not None and whole_stack(one["row"].id) for one in shop["rows"])
            others = "this shop's own among them, if it has any on record" if unnamed else "without this shop's own prices"  # nobody knows which are its own
            below = [*([NO_SHOP["seller not read"]] if unnamed else []), *([verdict] if verdict else []), f"Prices are for one item{stacks}. Market value: the last {days}{self._in(True)}, {others}. "
                     f"The percent compares with the sold value; it is “{NONE}” where too few were seen sold"
                     + " or the records cannot be read now" * any(one is not None and one["why"] == "unread" for one in shop["rows"]) + "."
                     + f" Equipment that takes scrolls: the last {max(shop['days'], prices.EQUIPMENT_DAYS)} days, only pieces whose stats were read under the mouse, "
                       "with the same enhancements left and the same stats that count for the price. “Shown” in its details names those stats."
                       * any(one is not None and "check" in one for one in shop["rows"])]
        empty = "No row of this shop is read." if shown else NO_SHOP[shop["why"] if shop else "none in sight"]
        return Section(title, [Table(columns, rows, empty=empty),
                               *(Row(words(line, VERDICT), tone="neutral", wrap=True) for line in below)])

    def _settle(self, seller: str | None, number: int, one: Mapping[str, Any]) -> tuple[str | int, str, str]:
        """What the piece set in a row of the open shop is kept by: the seller, the item and the slot's number, or, while that is not certain, the row's place in
        sight. When a place gets its number, what was set there goes along, and so does the row where it is open. So alike rows are set apart. While the seller does
        not read, `number`, the list's (`ShopSlots.number`), stands for them, since the next such shop is another one; what was set goes along once they do, and stays when the name is covered again."""
        name, places = one["row"].name, [f"? {one['place']}"]
        if one["page"] is not None:
            places.append(f"{one['page']} {one['place']}")
        if one["slot"] is not None:
            places.append(str(one["slot"]))
        *before, now = places
        if seller is not None:
            self._seller_of = number, seller
        whose = self._seller_of[1] if self._seller_of is not None and self._seller_of[0] == number else number
        for who, place in product(dict.fromkeys((whose, number)), places):
            if (who, place) != (whose, now) and (who, name, place) in self.chosen:
                self.chosen[whose, name, now] = self.chosen.pop((who, name, place))
        for place in before:
            old, new = f"shop {place} {words(name)}", f"shop {now} {words(name)}"
            if old in self.clicked:
                self.clicked = self.clicked - {old} | {new}
                self.opened = list(dict.fromkeys(new if key == old else key for key in self.opened))
                self.last = new if self.last == old else self.last
        return whose, name, now

    def items_section(self, good: int, bad: int) -> Part:
        """Every recorded item, or those with the words searched; the item in full when the words are its whole name, or fit no other."""
        found = self.store.items(self.clock() - prices.WEEK)
        title, parts, exact = "Items recorded", [], None
        if self.asked:
            wanted = _plain(self.asked)
            found = [i for i in found if wanted in _plain(i["name"])]
            exact = next((i for i in found if _plain(i["name"]) == wanted), found[0] if len(found) == 1 else None)
            title = words(exact["name"]) if exact else f"Items called “{words(self.asked, ASKED)}”"
            if exact:
                found = [i for i in found if i is not exact]
                drawn, item = self._apart("An item in full", lambda: self.item(exact["name"], good, bad, exact["id"], titled=True), exact["name"])
                parts += item if drawn else [item]
            parts.append(Row(Button("Show all items", self.everything, id=EVERY_ITEM), tone="neutral"))
            if exact and not found:
                return Section(title, parts)
        if found:
            counts = {kind: sum(i["category"] == kind for i in found) for kind in KINDS}
            choices = [Choice(ALL, "All", len(found)), *(Choice(f"kind {kind}", kind, n) for kind, n in counts.items() if n or self.kind == f"kind {kind}")]
            parts.append(Chips(choices, chosen=self.kind if any(c.id == self.kind for c in choices) else ALL, action=self.choose))
        empty = f"Nothing recorded is called “{words(self.asked, ASKED)}”." if self.asked else "Nothing recorded yet. LeafPeek records every player shop you open in the game, once it has read the seller's name."
        if found and self.kind != ALL:
            found = [i for i in found if f"kind {i['category']}" == self.kind]
            empty = "Nothing recorded in this category."
        first = min(self.first, max(0, (len(found) - 1) // ITEMS * ITEMS))
        rows, key = [], _keys()
        for i in found[first:first + ITEMS]:
            drawn, figures = self._apart("An item's figures in the list", lambda: self._figures(i), i["name"])
            average = CLEAN_AVERAGE if groups.average(i["name"]) is not None else ""
            cells = [named(i["name"], i["id"], _note(" · ".join(part for part in (i["category"], average) if part), NAME)), *(figures if drawn else [NONE] * 5)]
            rows.append(self._row(key("item", i["name"]), i["name"], cells, good, bad))
        parts.append(Table(["Item", "Sold", "Listed", "Lowest now", "7 days", "Last seen"], rows, title="Other items with these words" if exact else None,
                           empty=empty, id="items", total=len(found), offset=first, page=self.items_page))
        if rows:
            parts.append(Row(f"“Sold”, “Listed” and “Lowest now” are of the last 7 days{self._in(True)}, and of the last {prices.EQUIPMENT_DAYS} days for equipment that takes scrolls.",
                             tone="neutral", wrap=True))
        return Section(title, parts)

    def _figures(self, item: dict[str, Any]) -> list[Any]:
        """An item's cells in the list, after its name: its two market values with how often it was seen sold and listed, and the rest. Of equipment that
        takes scrolls all but the last are of its clean, average piece; where nobody can say what that is, there are none."""
        name, now = item["name"], self.clock()
        if needs_hover(name):
            average = groups.average(name)
            if average is None:
                return [*[Cell(NONE, note=NO_AVERAGE)] * 2, Cell(NONE), Cell(NONE), age(item["seen"])]
            records = self.checked(name)
            found = records.groups.get(average, prices.Pieces([], []))
            values, lowest = _of_pieces(found, now), _lowest(found.listed, now)
            listings = [line for line in records.history.get(average, []) if line["time"] >= now - prices.WEEK]
        else:
            listings, sales = self.store.listings(name, now - prices.WEEK, world=self.world), self.store.sales(name, now - prices.WEEK, self.world)
            both = (prices.sold_from(listings, sales), prices.seen_sold(listings, sales)), (prices.listed_from(listings), prices.seen_listed(listings))
            values = [money(value and value.price, note=_seen(what, prices.how_many(seen))) for what, (value, seen) in zip(("sold", "listed"), both)]
            lowest = money(prices.lowest_now(listings))
        days, line = [d for d in prices.days(listings, now) if is_number(d)], Cell(NONE)
        if len(days) > 1:
            change = percent(days[-1], days[0])  # neutral: a dearer item is good for who sells it
            line = Cell("The middle price of each day", spark=days, note=None if change is None else f"{'↑' if change > 0 else '↓'} {abs(change)}%" if change else "no change")
        return [*values, lowest, line, age(item["seen"])]

    def item(self, name: str, good: int, bad: int, item_id: int | None = None, titled: bool = False, plain: bool = False, key: str = "",
             where: Hashable = None, none: str = NONE_CHECKED) -> list[Part]:
        """One item in full: its figures, what makes them less certain, its history, and who lists it now; equipment that takes scrolls as `_equipment` has it.
        `titled` names the item in the figures, where no row above does; `plain` marks no deal. The player's own listing never has one marked: good and bad
        are the buyer's view. `key`: the id of the row it is opened under, "" for the item searched; `where` and `none`: as for `_row`."""
        if needs_hover(name):
            return self._equipment(name, good, bad, item_id, titled, plain, key, name if where is None else where, none)
        now = self.clock()
        found = prices.item(self.store, name, now, self.world)
        summary, stack = found["summary"], whole_stack(found["id"])
        cells = {"Sold": _value(summary["sold"], "few sold", now), "Listed": _value(summary["listed"], "few listed", now), "Your last price": self._own_last(name, now),
                 "Lowest now": money(summary["lowest_listed"]), "Highest now": money(summary["highest_listed"]), "Average sold": money(summary["average_sold"]),
                 "Average listed": money(summary["average_listed"]), "Seen sold": figure(summary["seen_sold"]), "Seen listed": figure(summary["seen_listed"])}
        if titled:
            cells = {"Item": named(name, item_id or found["id"], _note(found["category"], NAME)), **cells}
        parts: list[Part] = [Table(list(cells), [list(cells.values())], title=f"{self._over('the last 7 days')}, every shop's prices, for {'a stack' if stack else 'one'}")]
        if found["several_items"]:
            parts.append(Row("Several of the game's items have this name, and a shop does not say which one it sells, so these prices can be of different items.",
                             tone="warning", wrap=True))
        last = key == self.last
        return [*parts, self._chart(found, now, "Price of a stack, last 7 days" if stack else "Price of one, last 7 days", f"No prices{self._in()} in this time"),
                self._listings(found, good, bad, plain, last, "Listed now", f"Not listed{self._in()} in the last 7 days.", stack=stack)]

    def _listings(self, found: dict[str, Any], good: int, bad: int, plain: bool, last: bool, title: str, empty: str, stats: bool = False,
                  stack: bool = False) -> Lines:
        """Who lists an item now, the cheapest first."""
        def row(r: Mapping[str, Any]) -> list[Any]:
            return [_seller(r), money(r["each"], note=self._was(r)), *([_stats(r)] if stats else []), deal(r["vs_sold"], good, bad, plain=plain or bool(r["own"])),
                    _stock(r), _where(r), age(r["time"])]

        return _in_full(f"{title}, cheapest first", found["listings"], row, LINES[0][0 if last else 1], f"{title}, the {{}} cheapest", sort=1, empty=empty, last=last,
                        columns=["Seller", "Price of a stack" if stack else "Price, each", *(["Stats"] if stats else []), "Against sold", "In stock", "Where", "Seen"])

    def _equipment(self, name: str, good: int, bad: int, item_id: int | None, titled: bool, plain: bool, key: str, where: Hashable, none: str) -> list[Part]:
        """A piece of equipment that takes scrolls, in full: the one that is set, by its price group, or the clean, average one. Its figures, which pieces count,
        the two tables that set another, its history, who lists it now, what was sold lately, and the item's rows that count for no price."""
        now, records, last = self.clock(), self.checked(name), key == self.last
        shown, usual = self._shown(name, where)
        here = self._in()
        found, days = prices.piece(records, shown, now), f"the last {prices.EQUIPMENT_DAYS} days"
        most, summary = LINES[0][0 if last else 1], found["summary"]
        values = dict(zip(("Sold", "Listed"), _of_pieces(found["pieces"], now, none)))
        lines = [*found["pieces"].sold, *found["pieces"].listed]
        cells = {"Shown": Cell(NONE) if shown is None else _called(shown), **values, "Your last price": self._own_last(name, now),
                 "Lowest now": _lowest(found["pieces"].listed, now), "Highest now": money(summary["highest_listed"]), "Checked": _pieces(lines) if lines else NONE}
        if titled:
            known, category = self.store.identity(name)
            cells = {"Item": named(name, item_id or known, _note(category, NAME)), **cells}
        place = key.removesuffix(f" {words(name)}") or "search"
        back = [] if shown == usual else [Button("Back to clean, average" if groups.average(name) is not None else "Back to the one seen last", lambda: self.set_to(where, None, key),
                                                 id=f"back {place} {_code(shown)}")]
        if shown is None:
            count = f"No piece of this item was checked{here} in {days}.{' Hover one in a shop, and its price counts here.' * (none == NONE_CHECKED)}"
        elif not lines:
            *stats, left = groups.full(shown).split(", ")
            count = f"No price of a piece with {', '.join(stats)}{' and ' * bool(stats)}{left} was checked{here} in {days}."
        else:
            count = "Only pieces with the stats under “Shown” count here, once those were read under the mouse. Their other stats may differ."
        with_these, sold = "with these stats", f"Sold in {days} with these stats"
        return [Table(list(cells), [list(cells.values())], title=f"{self._over(days)}, every shop's prices for one piece with these stats"),
                Row(count, *back, tone="neutral", wrap=True),
                self._by_stats(records.groups, shown, groups.average(name), now, most, last, lambda group: self.set_to(where, group, key), place, none),
                self._by_number(records.groups, shown, now, lambda group: self.set_to(where, group, key), place, none),
                self._chart(found, now, "Price of one with these stats, last 7 days", f"No checked price{here} in this time", prices.EQUIPMENT_DAYS),
                self._listings(found, good, bad, plain, last, f"Listed now {with_these}", f"No checked piece {with_these} was listed{here} in {days}.", stats=True),
                _in_full(sold, found["sold"], lambda r: [money(r["each"]), stats_words(r["check"]), _seller(r), _where(r), age(r["time"])], most, f"{sold}, the {{}} newest",
                         columns=["Price, each", "Stats", "Seller", "Where", "Sold"], last=last, empty=f"No checked piece {with_these} was seen sold{here}."),
                self._unchecked(found["unchecked"], most, last, f"{here} in {days}".lstrip())]

    def _by_stats(self, seen: Mapping[Group | None, prices.Pieces], shown: Group | None, average: Group | None, now: float, most: int, last: bool,
                  choose: Callable[[Group], None], place: str, none: str) -> Lines:
        """A line for each price group that was seen, with a button that sets it, in an order in which neighbours stand beside each other. Where there are too
        many, the clean, average one stays, the one shown, and those seen last."""
        every = sorted({group for group in (*seen, average, shown) if group is not None}, key=groups.order)

        def row(group: Group) -> list[Any]:
            pieces = seen.get(group)
            button = Cell("shown", tone="info", chip=True) if group == shown else Cell(button=Button("Show", lambda: choose(group), id=f"show {place} {_code(group)}"))
            return [_called(group), *_of_pieces(pieces or prices.Pieces([], []), now, none), age(_last_seen(pieces)) if pieces else NONE, button]

        first = sorted(range(len(every)), key=lambda at: (every[at] != average, every[at] != shown, -_last_seen(seen.get(every[at]))))
        title = f"Prices by stats, the last {prices.EQUIPMENT_DAYS} days"
        return _in_full(title, every, row, most, f"{title}: {{}} of {len(every)}", first, columns=["Stats", "Sold", "Listed", "Last seen", ""], last=last,
                        empty="None was checked yet.")

    @staticmethod
    def _by_number(seen: Mapping[Group | None, prices.Pieces], shown: Group | None, now: float, choose: Callable[[Group], None], place: str, none: str) -> Table:
        """A line for each number that makes the price: the average piece's, the one shown, and buttons for the next lower and higher one that was seen of any piece,
        each with what it leads to. A stat that neither the average piece nor any other has is left out."""
        rows = []
        if shown is not None:
            average = groups.average(shown.name, shown.kind)
            others = [group for group in (*seen, average, shown) if group is not None and group.kind == shown.kind]
            for at in range(len(shown.totals) + 1):
                def number(group: Group) -> int:
                    return group.left if at == len(shown.totals) else group.totals[at][1]

                stat, numbers = shown.totals[at][0] if at < len(shown.totals) else LEFT, {number(group) for group in others}
                if stat != LEFT and not any(numbers):
                    continue
                cells = []
                for to in (max((n for n in numbers if n < number(shown)), default=None), min((n for n in numbers if n > number(shown)), default=None)):
                    if to is None:
                        cells.append(NONE)
                        continue
                    group = replace(shown, left=to) if stat == LEFT else replace(shown, totals=(*shown.totals[:at], (stat, to), *shown.totals[at + 1:]))
                    button = Button(f"{to} left" if stat == LEFT else f"{stat} {to}", lambda group=group: choose(group), id=f"set {place} {_code(group)}")
                    cells.append(Cell(button=button, note=_leads_to(seen.get(group, prices.Pieces([], [])), now, none)))
                rows.append([stat, NONE if average is None else str(number(average)), str(number(shown)), *cells])
        return Table(["Stat", "Average piece", "Shown", "Lower", "Higher"], rows, title="Or change one number", empty="None was checked yet.")

    @staticmethod
    def _unchecked(lines: list[dict[str, Any]], most: int, last: bool, when: str) -> Lines:
        """The rows of an item that count for no price, the cheapest first: nobody read their stats. `when`: in which world and days."""
        def row(r: Mapping[str, Any]) -> list[Any]:
            note = f"{r['rows']} rows" if r["rows"] > 1 else UNFIT if r["check"] is not None else None
            return [_seller(r), money(r["each"]), replace(SOLD, note=note) if r["sold"] else Cell("for sale", note=note) if note else "for sale", _where(r), age(r["time"])]

        many, title = sum(r["rows"] for r in lines), "Not checked"
        if lines:
            low, high = _short(lines[0]["each"]), _short(lines[-1]["each"])
            title += f": {many:,} row{'s' * (many > 1)} that count{'s' * (many == 1)} for no price, {low if low == high else f'{low} to {high}'}"
        return _in_full(title, lines, row, min(most, UNCHECKED), f"{title}, the {{}} cheapest", columns=["Seller", "Price, each", "For sale or sold", "Where", "Seen"], sort=1, last=last,
                        empty=f"No unchecked row {when}.")

    @staticmethod
    def _was(row: dict[str, Any]) -> str | None:
        """What the same shop asked before, when it has changed its price."""
        was, each = row["was"], row["each"]
        return f"{'down' if was > each else 'up'} from {_short(was)}" if is_number(was) and was > 0 and is_number(each) and was != each else None

    def _own_last(self, name: str, now: float) -> Cell:
        last = prices.own_last(self.store, name, self.world)
        if last is None or last.low is None:
            return Cell(NONE, note=f"not seen in your shop{self._in()}" if last is None else "not for equipment")
        days = int((now - last.time) // prices.DAY)
        note = f"{days} d ago" if days >= 1 else "today"
        if last.low == last.high or not (is_number(last.low) and is_number(last.high) and last.low >= 0):
            return money(last.low, tone="info", note=note)
        if last.low < 100:  # a range of prices has no decimals
            return Cell(prices.own_price(last), tone="info", note=note)
        return Cell(price_range=(last.low, last.high), tone="info", note=note)

    @staticmethod
    def _chart(found: dict[str, Any], now: float, title: str, empty: str, days: int | None = None) -> Part:
        """An item's history. `days`: of how many its two values are, where that is not the chart's own week."""
        listed, sold = ([(t, p) for t, p in found["history"][which] if is_number(t) and is_number(p)] for which in ("listed", "sold"))
        every = [p for _, p in listed + sold]
        values, middle = [found["summary"][which] for which in ("sold", "listed")], median(every) if every else 0
        market = [(f"{value.what.capitalize()}{f', {days} days' if days else ''}", value.price) for value in values if value is not None and is_number(value.price)]
        lines = [("Highest", max(every)), *market, ("Lowest", min(every))] if every else []
        clip = (middle / prices.JOKE, middle * prices.JOKE)
        return Chart([Series("Listed", listed, style="dots"), Series("Sold", sold, style="dots", tone="info", mark="up")], title=title, kind="price",
                     references=[Reference(f"{name} {_short(value)}", value) for name, value in lines],
                     ranges=[TimeRange("Week", prices.WEEK), TimeRange("3 days", 3 * prices.DAY), TimeRange("24 h", prices.DAY)], end=now,
                     clip=clip if middle > 0 and is_number(clip[1]) else None, empty=empty)

    def newest_section(self, good: int, bad: int) -> Part:
        """What was recorded last, back to the first listing."""
        total = self.store.listing_count()
        first = min(self.newest, max(0, (total - 1) // NEWEST * NEWEST))
        rows, key, found, several = [], _keys(), self.store.listings(newest=NEWEST, offset=first), self._several()
        checked = self._groups_of([r for r in found if needs_hover(r["name"])])
        for r in found:
            cells = [named(r["name"], r["id"], checked.get(_record(r)) or None), money(r["each"], note=prices.bundle_words(r["price"], r["per_bundle"], r["id"])), _stock(r, r["sold"]), _seller(r),
                     self._where(r, several), age(r["time"])]
            rows.append(self._row(key(f"new {r['visit']}", r["name"]), r["name"], cells, good, bad))
        return Section("Newest listings", [Table(["Item", _price_title(r["id"] for r in found), "In stock", "Seller", "Where", "Seen"], rows, id="newest", total=total, offset=first,
                                                 page=self.newest_page, empty="The rows of every recorded shop come here, newest first.")])

    def _groups_of(self, found: list[dict[str, Any]]) -> dict[tuple, str]:
        """The price group of each of these listings, or `not checked`; of alike rows in one listing every group there is. None of a line for sale whose rows
        all sold while the shop was open (`alike` is 0): their sold line has it."""
        said = {}
        for name in {r["name"] for r in found}:
            for r in self.store.checked_listings(name, min(r["time"] for r in found if r["name"] == name)):
                every = Counter(_group_words(name, check) for check, _ in r["checks"])
                every[NOT_CHECKED] += r["alike"] - len(r["checks"])
                said[_record(r)] = words("; ".join(f"{times} × {what}" if times > 1 and what != NOT_CHECKED else what for what, times in every.items() if times > 0), STATS)
        return said


def _group_words(name: str, check: Check) -> str:
    group = groups.group_of(name, check)
    return stats_words(check) if group is None else CLEAN_AVERAGE if groups.is_average(group) else groups.full(group)


def _record(r: Mapping[str, Any]) -> tuple:
    """What tells a listing from every other one: a visit has one for all rows alike in these."""
    return tuple(r[field] for field in ("visit", "name", "id", "category", "price", "per_bundle", "count", "sold"))


def _last_seen(found: prices.Pieces | None) -> float:
    return max((line["time"] for lines in found or () for line in lines), default=0.0)


def _count(part: Part) -> Count:
    """How much of the host's limits a part takes."""
    count = Count()
    check_panel([part.message()], count)
    return count


def _keys() -> Callable[[str, str], str]:
    """Gives a table's rows their ids: the table, which of the rows of that name it is, and the name, so that a row opened stays with its item
    when the list changes."""
    seen: dict[tuple[str, str], int] = {}

    def key(kind: str, name: str) -> str:
        name = words(name)
        seen[kind, name] = n = seen.get((kind, name), 0) + 1
        return f"{kind} {n} {name}"
    return key
