"""Market Analyzer: records what player-run shops offer and sell, and at what price; shows on the game, beside each row of
another player's shop, how far its price is from the market price, green for good deals and red for bad ones; and on its web
page each item's usual price, history and current listings.

It reads `player_shop` (the player-shop reader's value; see the work item's spec for its form), `map`, `channel` and
`server` when they are known, and `character_name_folded`, the character's name with every capital I written as a lowercase
l. A shop whose seller is the character's name (compared the same way) is the player's own: it is kept and counted like any
other, and shown as "your shop" in another colour. Since it stays open for long stretches, it is compared while open, part by
part, whenever a row seen at the top of its list changes (`visits.Visits`).

Each label is the percent between a row's price for one item and the market price (`prices.usual`, looking back
`lookback_days`, without the shop's own listings and sales), in the white chat box beside the row. While the mouse covers
the seller's name, the shop is the open visit's (for as long as it lasts, 2 seconds after the name was last read, and only while its
rows are ones that visit saw, since another shop may have been opened: `_seller`); while it
covers a row, the row keeps its last label as long as the list has surely not moved (`leafpeek.helpers.covered.unmoved`, the
rule the Debugger shares). Work item:
2026-12-08-market-analyzer-overlay-beside-each-row-of-another-player-s-shop-how-far-its-price-is-from-the-market-s.

After the percent, or in its place where there is none, stands the last price the player listed that item for in their own shop
(`prices.own_last`), with its age, on the look's colour for the player's own. Work item:
2026-12-19-market-analyzer-remember-the-last-price-the-player-listed-an-item-for-and-show-it-on-the-web-page-and-on-the.

Equipment rows get no label, since a piece of equipment's price depends on its stats. Nor does a row whose name the tables show to
be of different items (`equipment.shared`: Leaf is an Etc item and a hat), since the market price can be the other item's. While the mouse is on a scrolled piece
of equipment in another player's shop and its description is read (`descriptions`), the description is paired with the row
under the mouse (`verdict.pair`, checking both points the mouse can be on) and a verdict is drawn below the description: what
it would cost on average to buy a clean one and scroll it to the same stats (`scrolling`, `verdict`), the clean price used,
the asking price and how far it is from that cost; the panel says the same in words. Work item:
2026-12-14-market-analyzer-prices-a-scrolled-item-against-the-cost-of-scrolling-a-clean-one-in-the-overlay-and-as-a. The
prices it works from are kept for a minute at most, and until the store's next write."""

from __future__ import annotations

import math
import sqlite3
import time
from collections.abc import Callable, Iterator, Mapping
from typing import Any

from leafpeek import look
from leafpeek.builtin import player_shop
from leafpeek.builtin.descriptions import hovered_points
from leafpeek.helpers import covered
from leafpeek.plugin import Area, Part, Plugin, Row, State, Text
from leafpeek.plugins.market_analyzer import prices, verdict
from leafpeek.plugins.market_analyzer.page import KEPT, Page
from leafpeek.plugins.market_analyzer.store import Store
from leafpeek.plugins.market_analyzer.visits import Row as ShopRow
from leafpeek.plugins.market_analyzer.visits import WRITE_EVERY, Visit, Visits, compare, own, row_of, rows_of
from leafpeek.tables import equipment

GREEN = "#40ff80"
OWN = "#60c0ff"  # the player's own shop, here and on the page
GREY = "#c0c0c0"  # a shop whose seller is not known
RED = "#ff5050"  # as the host shows a plugin's problems
SEARCH = "search "
DEFAULTS = {"show_deals": True, "show_own_prices": True, "good_deal_percent": -10, "bad_deal_percent": 10, "lookback_days": 7}  # as plugin.yaml declares them
GOOD_FULL, BAD_FULL = "#008a00", "#d00000"  # 4.5:1 and 5.7:1 against white
WHITE = "#ffffff"  # the labels' backing: the shop window's chat box is this white
OWN_TEXT, OWN_BACKING = look.colour("canopy").hex, look.colour("lantern").hex  # the last own price: the look's dark text on its colour for the player's own
CHAT = 35  # interface pixels from a row's right edge to the chat box beside the list's scroll bar
LETTER, LINE = 0.6, 1.2  # a monospaced font's letter width and line height, for its size (a little more than the Mac's needs)
BLACK, LINE_GREY = "#000000", "#606060"  # the verdict's lines on the white backing; grey for a line with no figure
BOX_WIDTH, BELOW = 224, 2  # an equipment description's width, and the gap between it and the verdict's first line (interface pixels)


def _known(state: State, name: str) -> Any:
    found = state.values.get(name)
    return found.value if found is not None and found.visible else None


def _player(state: State) -> str | None:
    """The character's name as last read, with I and l as one letter. It is taken while the status bar is hidden too, as the
    Debugger takes it: the name changes only with the character, and the core forgets it then (a new stint begins)."""
    found = state.values.get("character_name_folded")
    return found.value if found is not None else None


def _map(value: Mapping[str, Any] | None) -> str | None:
    return value.get("name") if isinstance(value, Mapping) else None


def deal_colour(p: int, good: int, bad: int) -> str:
    """The colour of a label reading p percent: black at 0, darker green or red near 0 and full at or beyond the threshold.
    Each channel is rounded with halves up, not with Python's round, which rounds halves to even."""
    if p == 0:
        return "#000000"
    full, t = (GOOD_FULL, 1 if good == 0 else min(1, p / good)) if p < 0 else (BAD_FULL, 1 if bad == 0 else min(1, p / bad))
    return "#" + "".join(f"{math.floor(int(full[i:i + 2], 16) * t + 0.5):02x}" for i in (1, 3, 5))


def _deals(n: int, kind: str) -> str:
    return f"{n} {kind} deal{'s' * (n != 1)}"


class _Placed:
    """A description's place, as `hovered_points` reads it."""

    def __init__(self, place: Any) -> None:
        self.place = tuple(place)


def _same(a: ShopRow, b: ShopRow) -> bool:
    return (a.name, a.price, a.per_bundle, a.count, a.sold) == (b.name, b.price, b.per_bundle, b.count, b.sold)


def _shop_visits(count: int) -> str:
    return f"{count} shop visit{'' if count == 1 else 's'}"


class Analyzer:
    def __init__(self, clock: Callable[[], float] = time.time) -> None:
        self.clock, self.store, self.visits = clock, None, Visits()
        self.page: Page | None = None  # the web page, once the store is open
        self._waiting: list[tuple[Visit, bool]] = []  # visits still to write, oldest first, each with whether it has ended
        self._refused: tuple[float, str] | None = None  # when the database last refused a write, and why, until it takes one
        self._lost: list[Visit] = []  # visits dropped for an error of their own, and not written since
        self._taken: float | None = None  # when the shop last taken in was read, which is its picture's own time
        self.asked: str | None = None
        self._data: tuple[tuple[int, str | None], dict[str, Any]] | None = None  # built once per write or search
        # the prices worked out, and the verdicts built on them, kept until the store's next write and for `KEPT` seconds at
        # most: (the store's write count, when they began to be kept, the usual prices, the clean prices, the verdicts, the last own prices)
        self._kept: tuple[int, float, dict, dict, dict, dict] = (-1, 0.0, {}, {}, {}, {})
        # the description and the row it was paired with in the last drawing, and when the description and the shop were read in
        # the first picture that paired them so
        self._hover: tuple[tuple, tuple[float, float]] | None = None
        self._told: set[str] = set()  # names whose stats were not read, already said on the panel this run
        self._said: tuple[int, int] | None = None  # the wrong thresholds last written to the log
        self._memory: covered.Memory | None = None  # dropped whenever no labels are drawn, so no other shop takes it
        self.notice = ""  # what happened to the database at start, shown on the panel

    def open(self, store: Store, notice: str = "") -> None:
        """`notice` says what happened to the database, if anything did (`Store.opened`); it is shown on the panel."""
        self.store, self.notice, self.page = store, notice, Page(store, self.clock)
        if notice:
            print(notice)  # to the plugin's log

    def close(self) -> None:
        if self.store is not None:
            try:
                self.store.hurry()
                self._refused = None  # so that what waits is tried once more
                self._write_all([(self.visits.open, True)] if self.visits.open is not None else [])  # a shop still open is written as ended
            finally:
                if lost := len(self._lost) + len(self._waiting):
                    print(f"{_shop_visits(lost)} could not be kept")  # to the plugin's log
                self.store.close()

    def _write_all(self, visits: list[tuple[Visit, bool]]) -> None:
        """Writes the visits, after those still waiting. When the database refuses one (it is locked or full, say), that one and all
        after it wait, and none is tried for `WRITE_EVERY` seconds. Until all are written, each try waits for a lock 1 second at most, not
        5 (`Store.hurry`), since nothing is drawn meanwhile. They are written in order, because a visit's sales are worked out from the
        same shop's visit before it. Any other error is the visit's own: it is dropped, or it would hold up the rest for good, and is
        raised once the rest are written."""
        for visit, finished in visits:
            self._waiting = [w for w in self._waiting if w[0] is not visit] + [(visit, finished)]
            self._lost = [v for v in self._lost if v is not visit]  # tried again
        if self._refused is not None and abs(self.clock() - self._refused[0]) < WRITE_EVERY:
            return
        self._refused, taken, wrong = None, False, None
        while self._waiting:
            visit, finished = self._waiting.pop(0)
            try:
                self._write(visit, finished)
                taken = True
            except sqlite3.OperationalError as error:
                self._waiting.insert(0, (visit, finished))
                self._refused = (self.clock(), str(error))
                self.store.hurry()
                raise error from wrong  # shown on the panel for one drawing, and written to the log
            except Exception as error:
                self._lost.append(visit)
                wrong = wrong or error
        if taken:
            self.store.unhurry()
        if wrong is not None:
            raise wrong

    def _write(self, visit, finished: bool) -> None:
        sales, was = compare(self.store.previous(visit) if visit.compared else None, visit.rows)
        self.store.write(visit, finished, sales, was)

    def step(self, state: State) -> None:
        """Takes in the shop of a new picture, once: the host sends its state more often than pictures are taken, and the plugin
        draws again after a click or typing, and a picture seen twice would confirm its own misreading (`Visits`). A picture is
        known by the shop's own `read_at`. The state's `picture_time` can still be the last picture's beside the new one's values.
        A picture that a browser's share sends again is read again, with a new `read_at`, but is no second look (`State.looked_at`):
        it only shows that the shop is still open. What waits to be written is tried again all the same."""
        shop = state.values.get("player_shop")
        value = shop.value if shop is not None and shop.visible and isinstance(shop.value, Mapping) else None
        if value is not None and value.get("seller"):  # without one, only time passes, which ends a visit with no new picture too
            if self._taken is not None and state.looked_at("player_shop") <= self._taken <= shop.read_at:
                if shop.read_at > self._taken:
                    self.visits.still(self.clock())
                self._write_all([])
                return
            self._taken = shop.read_at
        context = {"server": _known(state, "server"), "channel": _known(state, "channel"), "map": _map(_known(state, "map")),
                   "character": _player(state)}
        self._write_all(self.visits.see(value, context, self.clock()))

    def _caches(self) -> tuple[dict, dict, dict, dict]:
        """The kept usual prices, clean prices, verdicts and last own prices: begun again after a write to the store, or once `KEPT` seconds
        have passed, so that no price is used long after its listings left the look-back. The seconds are counted either way,
        so a clock set back begins them again too rather than keeping them until it has caught up."""
        now = self.clock()
        if self._kept[0] != self.store.changes or abs(now - self._kept[1]) >= KEPT:
            self._kept = (self.store.changes, now, {}, {}, {}, {})
        return self._kept[2:]

    def usual(self, name: str, seller: str | None, days: int = 7) -> prices.Usual | None:
        """The market price a row of this seller's shop is judged against, looking back `days`, kept until the next write and
        for a minute at most."""
        cache = self._caches()[0]
        if (name, seller, days) not in cache:
            cache[(name, seller, days)] = prices.usual(self.store, name, self.clock(), leave_out=seller, days=days)
        return cache[(name, seller, days)]

    def low(self, name: str, seller: str | None, days: int = 7) -> prices.Usual | None:
        """The clean price of a piece of equipment (`prices.low`), kept as `usual` is."""
        cache = self._caches()[1]
        if (name, seller, days) not in cache:
            cache[(name, seller, days)] = prices.low(self.store, name, self.clock(), leave_out=seller, days=days)
        return cache[(name, seller, days)]

    def own_last(self, name: str) -> prices.OwnLast | None:
        """The last price the player listed an item for (`prices.own_last`), kept as `usual` is, also when there is none."""
        cache = self._caches()[3]
        if name not in cache:
            cache[name] = prices.own_last(self.store, name)
        return cache[name]

    def _thresholds(self, good: int, bad: int) -> tuple[int, int, bool]:
        """The thresholds to use, and whether they are the defaults because the player's are in the wrong order."""
        if good < bad:
            self._said = None
            return good, bad, False
        if self._said != (good, bad):  # once per change, not at every drawing
            self._said = (good, bad)
            print(f"good_deal_percent ({good}) must be below bad_deal_percent ({bad}); using -10 and 10")  # to the plugin's log
        return DEFAULTS["good_deal_percent"], DEFAULTS["bad_deal_percent"], True

    def problems(self, wrong: bool) -> list[str]:
        """What the player should know is wrong, for the panel and the page. `wrong`: the thresholds are in the wrong order."""
        found = [self.notice] if self.notice else []
        if self._refused is not None:
            found.append(f"{_shop_visits(len(self._waiting))} not saved yet ({self._refused[1]}); trying again every {WRITE_EVERY:g} seconds")
        return found + ["good_deal_percent must be below bad_deal_percent; using -10 and 10"] * wrong

    def web_panel(self, settings: Mapping[str, Any]) -> list[Part]:
        """The parts of the web page (page.py). `settings` as for `rows`, which has been asked just before and has taken in the picture."""
        if self.page is None:
            return []
        given = {**DEFAULTS, **settings}
        good, bad, wrong = self._thresholds(given["good_deal_percent"], given["bad_deal_percent"])
        return self.page.parts(self.problems(wrong), good, bad)

    def rows(self, state: State, settings: Mapping[str, Any]) -> Iterator[Row | Text]:
        """The panel's rows and the labels beside another player's shop. `settings` are the plugin's (`plugin.settings`); a
        name missing from them takes its default."""
        if self.store is None:
            return
        given = {**DEFAULTS, **settings}
        good, bad, wrong = self._thresholds(given["good_deal_percent"], given["bad_deal_percent"])
        self.step(state)
        visits, listings = self.store.counts()
        yield Row(f"Market Analyzer: {visits} shop visits, {listings} listings kept")
        for problem in self.problems(wrong):
            yield Row(problem, colour=RED)
        shop = state.values.get("player_shop")
        area = state.areas.get("player_shop")
        self._memory, memory = None, self._memory  # kept again below only where labels are drawn
        self._hover, hover = None, self._hover  # kept again below only where a description is paired
        if shop is None or not shop.visible or not isinstance(shop.value, Mapping) or area is None:
            return
        seller = self._seller(shop.value)
        if seller is None:
            yield Row("A player's shop (seller not read)", colour=GREY)
            return
        if own(seller, _player(state)):
            yield Row("Your shop", colour=OWN)
            return
        deals, own_prices = given["show_deals"], given["show_own_prices"]
        if not deals and not own_prices:
            yield Row(f"{seller}'s shop", colour=GREEN)
            return
        picture = [(row_of(raw), raw.get("place") if raw else None) for raw in shop.value.get("rows") or ()]
        first, last = shop.value.get("first_row_visible"), shop.value.get("last_row_visible")
        scroll = shop.value.get("scroll_position")
        # a covered place stands in for the row remembered there, while the list has surely not moved
        # A scroll bar unread in either picture counts as a move: its labels are drawn unmarked, so the rule must be strict on
        # what says where the list is (only shifts that compare nothing are not counted any more).
        key = (seller, first, last, scroll)
        self._memory, merged = covered.remember(memory, key, picture, state.time, _same, unknown_differs=True)
        judged = [(row, place) for row, place, _, _ in merged]
        counts = [0, 0]
        for row, place in judged:
            label = None
            if deals and (found := self._label(row, place, seller, given["lookback_days"], good, bad, area, state)) is not None:
                label, p = found
                yield label
                counts[0] += p < 0 and p <= good
                counts[1] += p > 0 and p >= bad
            if own_prices and (mine := self._own_label(row, place, label, area, state)) is not None:
                yield mine
        if not deals:
            yield Row(f"{seller}'s shop", colour=GREEN)
            return
        yield Row(f"{seller}'s shop: {_deals(counts[0], 'good')}, {_deals(counts[1], 'bad')} on screen", colour=GREEN)
        # The verdict uses a remembered row only when every field of the key was read in both pictures and is unchanged: the
        # rows alone can keep a wrong row when the scroll bar is unread (`covered`, "the weak case"), and a wrong row here names
        # a wrong asking price.
        strict = memory is not None and None not in key and tuple(memory.key) == key
        rows = [row for row, _, _, _ in merged] if strict else [row for row, _ in picture]
        yield from self._verdict(state, area, seller, rows, hover, given["lookback_days"], good, bad)

    def _verdict(self, state: State, area: Area, seller: str, rows: list[ShopRow | None], hover: tuple | None, days: int, good: int,
                 bad: int) -> Iterator[Row | Text]:
        """The verdict on the scrolled item under the mouse, below its description, and its row on the panel; nothing when no
        description is read, it is not equipment, the box is at the picture's edge, or it cannot be paired with one row. It
        is drawn only once two pictures in a row paired the same description with the same row (`hover`); one picture is usually
        drawn more than once, so a picture is known by when its description and its shop were read, and both must be new."""
        found = state.values.get("descriptions")
        box_area = state.areas.get("descriptions")
        hovered = found.value[0] if found is not None and found.visible and found.value and isinstance(found.value[0], Mapping) else None
        if hovered is None or box_area is None or not hovered.get("place"):
            return
        name, kit = hovered.get("name") or "", hovered.get("equipment")
        if kit is None:
            if name not in self._told and equipment.of(name):
                self._told.add(name)
                yield Row(f"Can't price {name}: its stats were not read", colour=GREY)
            return
        if hovered.get("at_edge", True):
            return
        place = hovered["place"]
        points = [(box_area.x / box_area.scale + x, box_area.y / box_area.scale + y) for x, y in hovered_points(_Placed(place))]
        places = []
        for k in range(len(rows)):
            x, y, w, h = player_shop.ROW_PLACE
            row = rows[k]
            here = (area.x / area.scale + x, area.y / area.scale + y + k * player_shop.PITCH, w, h)
            places.append(verdict.Place(*here) if row is None else
                          verdict.Place(*here, row.name, row.each, row.sold, row.category == "Equip"))
        paired = verdict.pair(points, places, name)
        stats = tuple((s["name"], s["total"], s["added"]) for s in kit.get("stats") or ())
        described = (name, hovered.get("improved") or 0, hovered.get("gender"), kit.get("type"), stats, kit.get("enhancements"))
        now = (described, tuple(place), None if paired is None else (paired.y, paired.name, paired.price))
        first = hover[1] if hover is not None and hover[0] == now else (found.read_at, state.values["player_shop"].read_at)
        self._hover = (now, first)
        looked = (state.looked_at("descriptions"), state.looked_at("player_shop"))
        if paired is None or looked[0] <= first[0] or looked[1] <= first[1]:  # the description follows the mouse one picture late
            return
        verdicts = self._caches()[2]
        wanted = (described, paired.price, seller, days, good, bad)
        if wanted not in verdicts:
            verdicts[wanted] = verdict.judge(name, described[2], described[3], described[1], stats, described[5] or 0, paired.price,
                                             lambda n: self.usual(n, seller, days), lambda n: self.low(n, seller, days), good, bad)
        judged = verdicts[wanted]
        if (text := verdict.sentence(name, described[1], judged)) is not None:
            yield Row(text)
        size = 10 * box_area.scale * state.text_size
        lines = verdict.lines(judged, max(1, math.floor(BOX_WIDTH / (LETTER * 10 * state.text_size))))
        left = box_area.x + place[0] * box_area.scale
        top = box_area.y + (place[1] + place[3] + BELOW) * box_area.scale
        if not lines or top + len(lines) * LINE * size > box_area.y + box_area.height:
            return  # below the area's bottom, where the picture may end: the panel alone says it
        colour = LINE_GREY if not isinstance(judged, verdict.Priced) else None
        for i, line in enumerate(lines):
            shade = colour or (deal_colour(judged.percent, good, bad) if i > 0 and judged.judgement == "more" else BLACK)
            yield Text(left, top + i * LINE * size, line, shade, size, background=WHITE)

    def _seller(self, value: Mapping[str, Any]) -> str | None:
        """The shop's seller: the one read now, or while it is covered, the open visit's, as long as the visit lasts (2
        seconds after the seller was last read) and the picture shows the same shop, not another one opened meanwhile. The title,
        when read, must be the visit's, and one of the rows read must be one the visit saw. Two shops can have the same title, but
        of 54 shops opened one after another none showed a row of the one before. With no row read, the title must be read. `step`
        has brought the visit up to date. None when not known."""
        if seller := value.get("seller"):
            return seller
        visit, title, rows = self.visits.open, value.get("title"), rows_of(value)
        if visit is None or (title and title != visit.title):
            return None
        same = any(row in visit.rows or row in visit.last for row in rows) if rows else bool(title)
        return visit.seller if same else None

    def _label(self, row: ShopRow | None, place: Any, seller: str, days: int, good: int, bad: int, area: Area, state: State) -> tuple[Text, int] | None:
        """The label beside a row, and its percent: in the chat box, level with the row, when it fits inside the window's area."""
        if row is None or not place or row.sold or row.category == "Equip":  # an equip's price depends on its stats, which are not read
            return None
        if (market := self.usual(row.name, seller, days)) is None or equipment.shared(row.name) == equipment.DIFFERENT:
            return None
        p = prices.percent(row.each, market.price)
        text = f"{p:+d}%" if p else "0%"
        left, top, size = self._beside(place, area, state)
        if not self._fits(text, left, top, size, area):
            return None
        return Text(left, top, text, deal_colour(p, good, bad), size, background=WHITE), p

    def _own_label(self, row: ShopRow | None, place: Any, label: Text | None, area: Area, state: State) -> Text | None:
        """The last price the player listed the row's item for, after the row's percent (`label`) or in its place: the fullest words
        that fit inside the window's area. None for equipment, and for a name of different items, which may not be the player's."""
        if row is None or not place or row.sold or row.category == "Equip" or equipment.shared(row.name) == equipment.DIFFERENT:
            return None
        if (last := self.own_last(row.name)) is None or last.low is None:
            return None
        left, top, size = self._beside(place, area, state)
        if label is not None:
            left += (len(label.text) + 1) * LETTER * size
        for words in prices.own_words(last, self.clock(), row.per_bundle > 1):
            if self._fits(words, left, top, size, area):
                return Text(left, top, words, OWN_TEXT, size, background=OWN_BACKING)
        return None

    @staticmethod
    def _beside(place: Any, area: Area, state: State) -> tuple[float, float, float]:
        """Where a label beside a row begins, in the chat box and level with the row: its left, its top and its letters' size."""
        x, y, width, height = place
        size = 10 * area.scale * state.text_size
        return area.x + (x + width + CHAT) * area.scale, area.y + (y + height / 2) * area.scale - LETTER * size, size

    @staticmethod
    def _fits(text: str, left: float, top: float, size: float, area: Area) -> bool:
        return left + len(text) * LETTER * size <= area.x + area.width and top + LINE * size <= area.y + area.height

    def clicked(self, id: str) -> None:
        if id.startswith(SEARCH):
            self.asked = id[len(SEARCH):].strip()

    def data(self) -> dict[str, Any] | None:
        """Small, and built again only after a write or a search: it is sent with every drawing."""
        if self.store is None:
            return None
        key = (self.store.changes, self.asked)
        if self._data is None or self._data[0] != key:
            found = prices.search(self.store, self.asked, self.clock()) if self.asked is not None else None
            self._data = (key, {"stream": prices.stream(self.store), "search": found})
        return self._data[1]


plugin, analyzer = Plugin(), Analyzer()
plugin.on_start(lambda: analyzer.open(*Store.opened(plugin.data_folder / "scans.sqlite3")))
plugin.on_end(analyzer.close)
plugin.draw(lambda state: list(analyzer.rows(state, plugin.settings)))  # read at each drawing, so a change applies at the next
plugin.web_panel(lambda state: analyzer.web_panel(plugin.settings))
plugin.data(analyzer.data)
plugin.on_click(analyzer.clicked)

if __name__ == "__main__":
    plugin.run()
