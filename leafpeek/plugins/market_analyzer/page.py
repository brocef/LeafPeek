"""The Market Analyzer's web page, made of UI parts (`plugin.web_panel`; docs/plugins.md, "Parts for web pages alone"): a search, how much
is recorded, the shop open now, every recorded item, and the newest listings. Work item:
2026-12-15-the-market-analyzer-s-web-page-as-ui-parts-search-figures-history-chart-and-listings.

A row that names an item opens that item in full under itself: its figures, its history as a chart, and who lists it now. The web page can
only unfold a row that has something under it when it is clicked, so every such row holds one line (`OPENING`) until the click has reached
the plugin and the next drawing has the item in that place.

The parts always stand in the same order and none is left out, since a web page keeps what the player typed, opened or sorted only while a
part's place stays the same. So "Shop open now" has its table also while no shop is open.

The host refuses a whole drawing for one wrong field, so nothing from the game or the store is passed on unchecked: texts are cut (`words`),
numbers and times that cannot be shown are "–" (`money`, `figure`, `age`), and each section, and each item in full, is built apart: one that
raises leaves a line in its place."""

from __future__ import annotations

import traceback
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, replace
from statistics import median
from typing import Any

from leafpeek.host.ui_parts import EARLIEST_TIME, LATEST_TIME, Count, check_panel, is_number, short_price
from leafpeek.plugin import (Button, Cell, Chart, Chips, Choice, Input, Notice, Pairs, Part, Reference, Row, Section, Series, Table, TableRow,
                             TimeRange)
from leafpeek.plugins.market_analyzer import prices
from leafpeek.plugins.market_analyzer.checks import Check
from leafpeek.plugins.market_analyzer.store import Store
from leafpeek.tables import straight

KEPT = 60.0  # seconds what was worked out is kept, even with no write to the store
RETRY = 5.0  # seconds after which a section that could not be drawn is tried again
ITEMS, NEWEST = 15, 10  # rows of a page of items, and of a page of the newest listings
# The most lines of a table in an item in full: of the item opened last, and of the others. The page is built with the first pair, and cut to the first with
# which it keeps within MOST_LETTERS and MOST_ENTRIES. The host refuses a drawing of more than 20,000 and 1,500, and the overlay and the panel need some of them
LINES = ((10, 5), (5, 5), (3, 3))
MOST_LETTERS, MOST_ENTRIES = 18_000, 1_450
OPENED = 2  # rows that hold their item in full: the ones clicked last
KINDS = ("Equip", "Use", "Etc", "Setup", "Cash")  # the items' categories, in the order of the game's inventory
NAME, SELLER, TITLE, MAP, ASKED, PROBLEM = 60, 20, 50, 40, 40, 300  # letters shown of each text; the longest name of the item table has 54
STATS = 180  # letters shown of a piece's stats: ten of them, as many as an item has, take 175 with three figures and two added to each
VERDICT = 500  # letters shown of the verdict on a hovered item, as many as a text can have
TYPED = 100  # letters kept of what was searched, so that the longest item's name stays whole in the field
OPENING = "Looking this item up. If this line stays, fold the row and open it again."
NONE, NOT_CHECKED = "–", "not checked"
SOLD = Cell("SOLD", tone="info", chip=True)
NO_MARKET_VALUE = {"few": "too few prices yet", "stats": "depends on its stats", "several": "several items have this name"}
NO_SHOP = {"none in sight": "No player shop in sight. Open one in the game, and its rows show here with their market value.",
           "seller not read": "The seller's name is not read, so nothing is recorded."}
ALL = "kind all"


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


def deal(p: int | None, good: int, bad: int, plain: bool = False) -> Cell | str:
    """How far a price is from the market value it is compared with, as a chip: ▼ in the tone for good below it and ▲ in the tone for bad above it, at
    full strength from the player's threshold on, and at two thirds from half of it. `plain` marks no deal: the percent alone."""
    if p is None:
        return NONE
    text = f"{p:+d}%" if p else "0%"
    if plain or p == 0:
        return Cell(text, chip=True)
    limit = good if p < 0 else bad
    share = p / limit if limit * p > 0 else 1  # a threshold of 0: every price below, or above, is a full deal
    return Cell(text, chip=True, tone="good" if p < 0 else "bad", mark="down" if p < 0 else "up", strength=3 if share >= 1 else 2 if share >= 0.5 else 1)


def stats_words(check: Check | None) -> str:
    """What a hover read of a piece: `DEX 9 (+3), LUK 10 (+10), 0 slots left`, the part that scrolls added in brackets."""
    if check is None:
        return NOT_CHECKED
    stats = ", ".join(f"{name} {total}{f' ({added:+})' if added else ''}" for name, total, added in check.stats)
    return f"{words(stats, STATS)}{', ' * bool(stats)}{check.slots} slot{'s' * (check.slots != 1)} left"


def _value(value: prices.MarketValue | None, why: str, now: float) -> Cell:
    """A market value with what it rests on, and how old the newest sale behind a sold one is; or `why` there is none (`NO_MARKET_VALUE`)."""
    if value is None:
        return Cell(NONE, note=NO_MARKET_VALUE[why])
    if value.seen is None:
        return money(value.price, note=words(value.how))
    days = int((now - value.seen) // prices.DAY)
    return money(value.price, note=words(f"{value.how}, last seen {'today' if days < 1 else '1 day ago' if days == 1 else f'{days} days ago'}"))


def _seen(what: str, times: int) -> str:
    return f"seen {what} once" if times == 1 else f"seen {what} {times:,} times" if times else f"not seen {what}"


def _stats(line: Mapping[str, Any]) -> Cell:
    """The stats of a line of an item in full, with the slot its piece stands in, or how many alike rows were not checked."""
    note = f"slot {line['slot']}" if line.get("slot") else f"{line['rows']} rows" if line["rows"] > 1 else None
    return Cell(stats_words(line["check"]), note=note)


def named(name: str, item_id: Any, note: str | None = None) -> Cell:
    """An item's name with its icon: by its ID, or by its name where no ID is known."""
    known = isinstance(item_id, int) and is_number(item_id) and item_id >= 1
    return Cell(words(name), item=item_id if known else words(name), note=note)


def _seller(row: dict[str, Any]) -> Cell:
    own = bool(row["own"])
    return Cell(words(row["seller"], SELLER), note=_note(row["title"], TITLE), tone="info" if own else None, unit="your shop" if own else None)


def _where(row: dict[str, Any]) -> str:
    return f"Ch {words(row['channel'], 5) or '?'} · {words(row['map'], MAP) or 'map not read'}"


def _stock(row: dict[str, Any], sold: bool = False) -> Cell:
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


def _cut(part: Part, most: tuple[int, int]) -> Part:
    """A part with at most so many lines (a pair of `LINES`) in each table of an item in full."""
    if isinstance(part, Lines):
        lines = most[0 if part.last else 1]
        return part if len(part.rows) <= lines else replace(part, rows=part.rows[:lines], title=part.cut.format(lines))
    if isinstance(part, Section):
        return replace(part, parts=[_cut(one, most) for one in part.parts])
    if isinstance(part, Table) and any(isinstance(one, Lines) for row in part.rows for one in row.detail):
        return replace(part, rows=[replace(row, detail=[_cut(one, most) for one in row.detail]) for row in part.rows])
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
        self._done = 0  # counts what the player did
        # each section as last built: (what it was built from, when, whether it could be drawn, and for each pair of LINES asked for the part and how much it holds)
        self._built: dict[str, tuple[Any, float, bool, dict[tuple[int, int], tuple[Part, Count]]]] = {}
        self._told: dict[tuple[str, str], str] = {}  # the last error of each section and item written to the log, until it can be drawn again

    # What the player does

    def search(self, text: str) -> None:
        self.asked, self.kind, self.first = words(text, len(text) + 1).strip()[:TYPED], ALL, 0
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
        self._done += 1

    # What is drawn

    def parts(self, problems: Iterable[str] = (), good: int = -10, bad: int = 10, shop: Mapping[str, Any] | None = None,
              verdict: str | None = None) -> list[Part]:
        """The page. `problems` are the ones the panel says, `good` and `bad` the thresholds of a deal in percent, `shop` the shop open now
        (`Analyzer._page_shop`), and `verdict` what the panel says of the item under the mouse. Each section is built again only after a write
        to the store, something the player did, a change of what it is given, or `KEPT` seconds, with as many lines as the page has room for (`LINES`)."""
        problems, now = tuple(problems), (self.store.changes, self._done, good, bad)
        search = Input("search", "Search", self.search, placeholder="Search an item, for example Meat", value=self.asked)
        sections = [self._section("Recorded so far", (self.store.changes, problems), lambda: self.status(problems)),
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

    def _section(self, title: str, given: Any, build: Callable[[], Part]) -> dict[tuple[int, int], tuple[Part, Count]]:
        now = self.clock()
        kept = self._built.get(title)
        if kept is None or kept[0] != given or abs(now - kept[1]) >= (KEPT if kept[2] else RETRY):
            drawn, part = self._apart(title, build)
            part = part if drawn else Section(title, [part])
            kept = self._built[title] = (given, now, drawn, {LINES[0]: (part, _count(part))})
        return kept[3]

    def _apart(self, what: str, build: Callable[[], Any], item: str = "") -> tuple[bool, Any]:
        """What `build` gives, or a line in its place when it raises. The log then has where it happened and the kind of error, once until it can be
        drawn again, and never the error's own words, which could hold a player's name, nor the `item`."""
        try:
            found = build()
        except Exception as error:
            said = f"{type(error).__name__}\n{''.join(traceback.format_tb(error.__traceback__))}"
            if self._told.get((what, item)) != said:
                self._told[what, item] = said
                print(f"the page's part \"{what}\" could not be drawn: {said}", end="")  # to the plugin's log
            return False, Notice("This part could not be drawn. The Market Analyzer's log says where it went wrong.", tone="bad")
        self._told.pop((what, item), None)
        return True, found

    def status(self, problems: tuple[str, ...]) -> Part:
        visits, listings = self.store.counts()
        last = self.store.last_seen()
        return Pairs([("Last shop recorded", "none yet" if last is None else age(last)), ("Recorded so far", f"{visits:,} shop visits, {listings:,} listings"),
                      *(("Problem", Cell(words(problem, PROBLEM), tone="bad")) for problem in problems)])

    def _row(self, key: str, name: str, cells: list[Any], good: int, bad: int, plain: bool = False) -> TableRow:
        """A row that opens its item under it. `plain` marks no deal in it."""
        detail = [Row(OPENING, tone="neutral")]
        if key in self.opened:
            drawn, found = self._apart("An item in full", lambda: self.item(name, good, bad, plain=plain, key=key), name)
            detail = found if drawn else [found]
        return TableRow(cells, id=key, detail=detail, action=lambda: self.unfold(key))

    def shop_section(self, shop: Mapping[str, Any] | None, verdict: str | None, good: int, bad: int) -> Part:
        """The shop open now, its rows as they stand in the game. In the player's own shop no deal is marked, nor in an item opened there,
        since good and bad are the buyer's view. Its title has no tone: a web page would write the tone's word before "Your shop"."""
        shown, title, rows, below, key, now = shop is not None and shop["open"], "Shop open now", [], [], _keys(), self.clock()
        columns = ["Item", "Deal", "Recorded", *(("Market, sold", "Market, listed") if shown and shop["own"] else ("Market value",))]
        if shown:
            title = "Your shop" if shop["own"] else f"{words(shop['seller'], SELLER)}'s shop"
            title += f" · {words(shop['title'], TITLE)}" if shop["title"] else ""
            for one in shop["rows"]:
                if one is None:
                    rows.append(TableRow(["Not read", *[NONE] * (len(columns) - 1)], tone="unknown"))
                    continue
                row, against = one["row"], one["against"]
                values = [_value(one[which], one["why"], now) for which in (("sold", "listed") if shop["own"] else ("market",))]
                note = stats_words(one["check"]) if "check" in one else None
                cells = [named(row.name, row.id, note), SOLD if row.sold else deal(percent(row.each, against and against.price), good, bad, plain=shop["own"]),
                         money(row.each, note=prices.bundle_words(row.price, row.per_bundle)), *values]
                rows.append(self._row(key("shop", row.name), row.name, cells, good, bad, plain=shop["own"]))
            days = "day" if shop["days"] == 1 else f"{shop['days']} days"
            below = [*([verdict] if verdict else []), f"Prices are for one item. Market value: the last {days}, without this shop's own prices. "
                     "The percent compares with the sold value, or with the listed one where too few were seen sold."]
        empty = "No row of this shop is read." if shown else NO_SHOP[shop["why"] if shop else "none in sight"]
        return Section(title, [Table(columns, rows, empty=empty),
                               *(Row(words(line, VERDICT), tone="neutral", wrap=True) for line in below)])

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
            parts.append(Row(Button("Show all items", self.everything, id="all items"), tone="neutral"))
            if exact and not found:
                return Section(title, parts)
        if found:
            counts = {kind: sum(i["category"] == kind for i in found) for kind in KINDS}
            choices = [Choice(ALL, "All", len(found)), *(Choice(f"kind {kind}", kind, n) for kind, n in counts.items() if n or self.kind == f"kind {kind}")]
            parts.append(Chips(choices, chosen=self.kind if any(c.id == self.kind for c in choices) else ALL, action=self.choose))
        empty = f"Nothing recorded is called “{words(self.asked, ASKED)}”." if self.asked else "Nothing recorded yet. LeafPeek records every player shop you open in the game."
        if found and self.kind != ALL:
            found = [i for i in found if f"kind {i['category']}" == self.kind]
            empty = "Nothing recorded in this category."
        first = min(self.first, max(0, (len(found) - 1) // ITEMS * ITEMS))
        rows, key = [], _keys()
        for i in found[first:first + ITEMS]:
            drawn, figures = self._apart("An item's figures in the list", lambda: self._figures(i), i["name"])
            cells = [named(i["name"], i["id"], _note(i["category"], NAME)), *(figures if drawn else [NONE] * 5)]
            rows.append(self._row(key("item", i["name"]), i["name"], cells, good, bad))
        parts.append(Table(["Item", "Sold", "Listed", "Lowest now", "7 days", "Last seen"], rows, title="Other items with these words" if exact else None,
                           empty=empty, id="items", total=len(found), offset=first, page=self.items_page))
        return Section(title, parts)

    def _figures(self, item: dict[str, Any]) -> list[Any]:
        """An item's cells in the list, after its name: its two market values with how often it was seen sold and listed, and the rest."""
        name, now = item["name"], self.clock()
        listings, sales = self.store.listings(name, now - prices.WEEK), self.store.sales(name, now - prices.WEEK)
        values = [Cell(NONE, note=NO_MARKET_VALUE["stats"])] * 2
        if not prices.by_stats(name, item["category"]):
            found = (prices.sold_from(listings, sales), prices.seen_sold(listings, sales)), (prices.listed_from(listings), prices.seen_listed(listings))
            values = [money(value and value.price, note=_seen(what, prices.how_many(seen))) for what, (value, seen) in zip(("sold", "listed"), found)]
        days, line = [d for d in prices.days(listings, now) if is_number(d)], Cell(NONE)
        if len(days) > 1:
            change = percent(days[-1], days[0])  # neutral: a dearer item is good for who sells it
            line = Cell("The middle price of each day", spark=days, note=None if change is None else f"{'↑' if change > 0 else '↓'} {abs(change)}%" if change else "no change")
        return [*values, money(prices.lowest_now(listings)), line, age(item["seen"])]

    def item(self, name: str, good: int, bad: int, item_id: int | None = None, titled: bool = False, plain: bool = False, key: str = "") -> list[Part]:
        """One item in full: its figures, what makes them less certain, its history, who lists it now, and, where its price depends on stats that a hover
        reads, the pieces sold lately. `titled` names the item in the figures, where no row above does; `plain` marks no deal. The player's own listing
        never has one marked: good and bad are the buyer's view. `key`: the id of the row it is opened under, "" for the item searched."""
        now = self.clock()
        found = prices.item(self.store, name, now)
        summary, equipment = found["summary"], prices.by_stats(name, found["category"])
        why = "stats" if equipment else "few"
        cells = {"Sold": _value(summary["sold"], why, now), "Listed": _value(summary["listed"], why, now), "Your last price": self._own_last(name, now, equipment),
                 "Lowest now": money(summary["lowest_listed"]), "Highest now": money(summary["highest_listed"]), "Average sold": money(summary["average_sold"]),
                 "Average listed": money(summary["average_listed"]), "Seen sold": figure(summary["seen_sold"]), "Seen listed": figure(summary["seen_listed"])}
        if titled:
            cells = {"Item": named(name, item_id or found["id"], _note(found["category"], NAME)), **cells}
        parts: list[Part] = [Table(list(cells), [list(cells.values())], title="The last 7 days, every shop's prices, for one")]
        if found["several_items"]:
            parts.append(Row("Several of the game's items have this name, and a shop does not say which one it sells, so these prices can be of different items.",
                             tone="warning", wrap=True))
        if equipment:
            parts.append(Row("These prices mix clean and scrolled pieces, also pieces that were not checked, and no deal is marked.", tone="neutral", wrap=True))
        parts.append(self._chart(found, now))
        last, stats = key == self.last, found["needs_hover"]
        most = LINES[0][0 if last else 1]
        rows = [[_seller(r), money(r["each"], note=self._was(r)), *([_stats(r)] if stats else []), deal(r["vs_market"], good, bad, plain=plain or equipment or bool(r["own"])),
                 _stock(r), _where(r), age(r["time"])] for r in found["listings"][:most]]
        cut = "Listed now, the {} cheapest"
        parts.append(Lines(["Seller", "Price, each", *(["Stats"] if stats else []), f"Against {found['against'] or 'market'}", "In stock", "Where", "Seen"], rows, sort=1,
                           empty="Not listed in the last 7 days.", last=last, cut=cut,
                           title=cut.format(most) if len(found["listings"]) > most else "Listed now, cheapest first"))
        if stats:
            rows = [[money(r["each"]), _stats(r), _seller(r), _where(r), age(r["time"])] for r in found["sold"][:most]]
            title = "Sold in the last 7 days"
            cut = title + ", the {} newest"
            parts.append(Lines(["Price, each", "Stats", "Seller", "Where", "Sold"], rows, empty="None seen sold.", last=last, cut=cut,
                               title=cut.format(most) if len(found["sold"]) > most else title))
        return parts

    @staticmethod
    def _was(row: dict[str, Any]) -> str | None:
        """What the same shop asked before, when it has changed its price."""
        was, each = row["was"], row["each"]
        return f"{'down' if was > each else 'up'} from {_short(was)}" if is_number(was) and was > 0 and is_number(each) and was != each else None

    def _own_last(self, name: str, now: float, equipment: bool) -> Cell:
        last = prices.own_last(self.store, name)
        if last is None or last.low is None or equipment:
            return Cell(NONE, note="not seen in your shop" if last is None else "not for equipment")
        days = int((now - last.time) // prices.DAY)
        note = f"{days} d ago" if days >= 1 else "today"
        if last.low == last.high or not (is_number(last.low) and is_number(last.high) and last.low >= 0):
            return money(last.low, tone="info", note=note)
        if last.low < 100:  # a range of prices has no decimals
            return Cell(prices.own_price(last), tone="info", note=note)
        return Cell(price_range=(last.low, last.high), tone="info", note=note)

    @staticmethod
    def _chart(found: dict[str, Any], now: float) -> Part:
        listed, sold = ([(t, p) for t, p in found["history"][which] if is_number(t) and is_number(p)] for which in ("listed", "sold"))
        every = [p for _, p in listed + sold]
        values, middle = [found["summary"][which] for which in ("sold", "listed")], median(every) if every else 0
        market = [(value.what.capitalize(), value.price) for value in values if value is not None and is_number(value.price)]
        lines = [("Highest", max(every)), *market, ("Lowest", min(every))] if every else []
        clip = (middle / prices.JOKE, middle * prices.JOKE)
        return Chart([Series("Listed", listed, style="dots"), Series("Sold", sold, style="dots", tone="info", mark="up")], title="Price of one, last 7 days", kind="price",
                     references=[Reference(f"{name} {_short(value)}", value) for name, value in lines],
                     ranges=[TimeRange("Week", prices.WEEK), TimeRange("3 days", 3 * prices.DAY), TimeRange("24 h", prices.DAY)], end=now,
                     clip=clip if middle > 0 and is_number(clip[1]) else None, empty="No prices in this time")

    def newest_section(self, good: int, bad: int) -> Part:
        """What was recorded last, back to the first listing."""
        total = self.store.listing_count()
        first = min(self.newest, max(0, (total - 1) // NEWEST * NEWEST))
        rows, key = [], _keys()
        for r in self.store.listings(newest=NEWEST, offset=first):
            rows.append(self._row(key(f"new {r['visit']}", r["name"]), r["name"], [named(r["name"], r["id"]), money(r["each"], note=prices.bundle_words(r["price"], r["per_bundle"])), _stock(r, r["sold"]), _seller(r),
                                                                                   _where(r), age(r["time"])], good, bad))
        return Section("Newest listings", [Table(["Item", "Price, each", "In stock", "Seller", "Where", "Seen"], rows, id="newest", total=total, offset=first,
                                                 page=self.newest_page, empty="The rows of every shop you open come here, newest first.")])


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
