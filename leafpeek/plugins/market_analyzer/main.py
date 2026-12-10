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
the seller's name, the shop is the open visit's (for as long as it lasts, 2 seconds after the name was last read); while it
covers a row, the row keeps its last label as long as the list has surely not moved (`_unmoved`). Work item:
2026-12-08-market-analyzer-overlay-beside-each-row-of-another-player-s-shop-how-far-its-price-is-from-the-market-s."""

from __future__ import annotations

import math
import time
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass
from typing import Any

from leafpeek.plugin import Area, Plugin, Row, State, Text
from leafpeek.plugins.market_analyzer import prices
from leafpeek.plugins.market_analyzer.store import Store
from leafpeek.plugins.market_analyzer.visits import Row as ShopRow
from leafpeek.plugins.market_analyzer.visits import Visits, compare, own, row_of

GREEN = "#40ff80"
OWN = "#60c0ff"  # the player's own shop, here and on the page
GREY = "#c0c0c0"  # a shop whose seller is not known
RED = "#ff5050"  # as the host shows a plugin's problems
SEARCH = "search "
DEFAULTS = {"show_deals": True, "good_deal_percent": -10, "bad_deal_percent": 10, "lookback_days": 7}  # as plugin.yaml declares them
GOOD_FULL, BAD_FULL = "#008a00", "#d00000"  # 4.5:1 and 5.7:1 against white
WHITE = "#ffffff"  # the labels' backing: the shop window's chat box is this white
CHAT = 35  # interface pixels from a row's right edge to the chat box beside the list's scroll bar
LETTER, LINE = 0.6, 1.2  # a monospaced font's letter width and line height, for its size (a little more than the Mac's needs)


def _known(state: State, name: str) -> Any:
    found = state.values.get(name)
    return found.value if found is not None and found.visible else None


def _player(state: State) -> str | None:
    """The character's name as last read, with I and l as one letter. It is taken while the status bar is hidden too, as the
    Debugger takes it: the name changes only with the character, and the core forgets it then (a new session begins)."""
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


Place = tuple[ShopRow | None, Any]  # a row of the list as read (None where it is not) and where it is in the window


@dataclass
class Memory:
    """The rows of the shop on screen as last read, so that a row the mouse covers keeps its label while the list has not
    moved (work item spec, "A row under the mouse")."""
    seller: str
    first: Any  # `first_row_visible` and `last_row_visible`, None when not given
    last: Any
    scroll: Any  # `scroll_position`, None when not given
    places: list[Place]


def _same(a: ShopRow, b: ShopRow) -> bool:
    return (a.name, a.price, a.per_bundle, a.count, a.sold) == (b.name, b.price, b.per_bundle, b.count, b.sold)


def _matches(memory: list[Place], picture: list[Place], shift: int) -> bool:
    """Whether every row read now is the same as the row remembered `shift` places further on, where that one was read too.
    A shift that compares no pair matches: nothing rules it out."""
    return all(_same(row, memory[at + shift][0]) for at, (row, _) in enumerate(picture)
               if row is not None and 0 <= at + shift < len(memory) and memory[at + shift][0] is not None)


def _unmoved(memory: Memory | None, seller: str, first: Any, last: Any, scroll: Any, picture: list[Place]) -> bool:
    """Whether the list has surely not moved since the memory was taken. The scroll values and the scroll bar thumb's
    position are compared (None is a value too: None and 93 differ), so any move the thumb shows counts, in the middle of a
    long list as well. The scroll values often do not show a scroll (both False in the middle of a long list), and a scroll
    that does not move the thumb has not been ruled out (the wheel and the arrows are not recorded), so the rows read must
    also not match the memory at any other shift."""
    if memory is None or ((memory.seller, memory.first, memory.last, memory.scroll, len(memory.places))
                          != (seller, first, last, scroll, len(picture))):
        return False
    if not any(row is not None and memory.places[at][0] is not None for at, (row, _) in enumerate(picture)):
        return False
    n = len(picture)
    return _matches(memory.places, picture, 0) and not any(_matches(memory.places, picture, k) for k in range(-(n - 1), n) if k)


class Analyzer:
    def __init__(self, clock: Callable[[], float] = time.time) -> None:
        self.clock, self.store, self.visits = clock, None, Visits()
        self.asked: str | None = None
        self._data: tuple[tuple[int, str | None], dict[str, Any]] | None = None  # built once per write or search
        self._usual: tuple[int, dict[tuple[str, str | None, int], prices.Usual | None]] = (-1, {})
        self._said: tuple[int, int] | None = None  # the wrong thresholds last written to the log
        self._memory: Memory | None = None  # dropped whenever no labels are drawn, so no other shop takes it
        self.notice = ""  # what happened to the database at start, shown on the panel

    def open(self, store: Store, notice: str = "") -> None:
        """`notice` says what happened to the database, if anything did (`Store.opened`); it is shown on the panel."""
        self.store, self.notice = store, notice
        if notice:
            print(notice)  # to the plugin's log

    def close(self) -> None:
        if self.store is not None:
            if self.visits.open is not None:  # a shop still open is written as ended
                self._write(self.visits.open, True)
            self.store.close()

    def _write(self, visit, finished: bool) -> None:
        sales, was = compare(self.store.previous(visit) if visit.compared else None, visit.rows)
        self.store.write(visit, finished, sales, was)

    def step(self, state: State) -> None:
        shop = state.values.get("player_shop")
        value = shop.value if shop is not None and shop.visible and isinstance(shop.value, Mapping) else None
        context = {"server": _known(state, "server"), "channel": _known(state, "channel"), "map": _map(_known(state, "map")),
                   "character": _player(state)}
        for visit, finished in self.visits.see(value, context, self.clock()):
            self._write(visit, finished)

    def usual(self, name: str, seller: str | None, days: int = 7) -> prices.Usual | None:
        """The market price a row of this seller's shop is judged against, looking back `days`, kept until the next write."""
        if self._usual[0] != self.store.changes:
            self._usual = (self.store.changes, {})
        cache = self._usual[1]
        if (name, seller, days) not in cache:
            cache[(name, seller, days)] = prices.usual(self.store, name, self.clock(), leave_out=seller, days=days)
        return cache[(name, seller, days)]

    def _thresholds(self, good: int, bad: int) -> tuple[int, int, bool]:
        """The thresholds to use, and whether they are the defaults because the player's are in the wrong order."""
        if good < bad:
            self._said = None
            return good, bad, False
        if self._said != (good, bad):  # once per change, not at every drawing
            self._said = (good, bad)
            print(f"good_deal_percent ({good}) must be below bad_deal_percent ({bad}); using -10 and 10")  # to the plugin's log
        return DEFAULTS["good_deal_percent"], DEFAULTS["bad_deal_percent"], True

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
        if self.notice:
            yield Row(self.notice, colour=RED)
        if wrong:
            yield Row("good_deal_percent must be below bad_deal_percent; using -10 and 10", colour=RED)
        shop = state.values.get("player_shop")
        area = state.areas.get("player_shop")
        self._memory, memory = None, self._memory  # kept again below only where labels are drawn
        if shop is None or not shop.visible or not isinstance(shop.value, Mapping) or area is None:
            return
        seller = self._seller(shop.value)
        if seller is None:
            yield Row("A player's shop (seller not read)", colour=GREY)
            return
        if own(seller, _player(state)):
            yield Row("Your shop", colour=OWN)
            return
        if not given["show_deals"]:
            yield Row(f"{seller}'s shop", colour=GREEN)
            return
        picture = [(row_of(raw), raw.get("place") if raw else None) for raw in shop.value.get("rows") or ()]
        first, last = shop.value.get("first_row_visible"), shop.value.get("last_row_visible")
        scroll = shop.value.get("scroll_position")
        if _unmoved(memory, seller, first, last, scroll, picture):  # a covered place stands in for the row remembered there
            judged = [now if now[0] is not None else then for now, then in zip(picture, memory.places)]
        else:
            judged = picture
        self._memory = Memory(seller, first, last, scroll, judged)
        counts = [0, 0]
        for row, place in judged:
            if (found := self._label(row, place, seller, given["lookback_days"], good, bad, area, state)) is None:
                continue
            label, p = found
            yield label
            counts[0] += p < 0 and p <= good
            counts[1] += p > 0 and p >= bad
        yield Row(f"{seller}'s shop: {_deals(counts[0], 'good')}, {_deals(counts[1], 'bad')} on screen", colour=GREEN)

    def _seller(self, value: Mapping[str, Any]) -> str | None:
        """The shop's seller: the one read now, or while it is covered, the open visit's, as long as the visit lasts (2
        seconds after the seller was last read) and the title, when read, is the visit's. `step` has brought the visit up to
        date. None when not known."""
        if seller := value.get("seller"):
            return seller
        visit, title = self.visits.open, value.get("title")
        if visit is not None and (not title or title == visit.title):
            return visit.seller
        return None

    def _label(self, row: ShopRow | None, place: Any, seller: str, days: int, good: int, bad: int, area: Area, state: State) -> tuple[Text, int] | None:
        """The label beside a row, and its percent: in the chat box, level with the row, when it fits inside the window's area."""
        if row is None or not place or row.sold or row.category == "Equip":  # an equip's price depends on its stats, which are not read
            return None
        if (market := self.usual(row.name, seller, days)) is None:
            return None
        p = prices.percent(row.each, market.price)
        text = f"{p:+d}%" if p else "0%"
        x, y, width, height = place
        size = 10 * area.scale * state.text_size
        left, top = area.x + (x + width + CHAT) * area.scale, area.y + (y + height / 2) * area.scale - LETTER * size
        if left + len(text) * LETTER * size > area.x + area.width or top + LINE * size > area.y + area.height:
            return None
        return Text(left, top, text, deal_colour(p, good, bad), size, background=WHITE), p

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
plugin.data(analyzer.data)
plugin.on_click(analyzer.clicked)

if __name__ == "__main__":
    plugin.run()
