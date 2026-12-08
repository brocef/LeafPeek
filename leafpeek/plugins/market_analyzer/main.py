"""Market Analyzer: records what player-run shops offer and sell, and at what price; shows on the game which items in
an open shop are cheaper than usual, and on its web page each item's usual price, history and current listings.

It reads `player_shop` (the player-shop reader's value; see the work item's spec for its form), `map`, `channel` and
`server` when they are known, and `character_name_folded`, the character's name with every capital I written as a lowercase
l. A shop whose seller is the character's name (compared the same way) is the player's own: it is kept and counted like any
other, and shown as "your shop" in another colour. Since it stays open for long stretches, it is compared while open, part by
part, whenever a row seen at the top of its list changes (`visits.Visits`)."""

from __future__ import annotations

import time
from collections.abc import Callable, Iterator, Mapping
from typing import Any

from leafpeek.plugin import Box, Plugin, Row, State, Text
from leafpeek.plugins.market_analyzer import prices
from leafpeek.plugins.market_analyzer.store import Store
from leafpeek.plugins.market_analyzer.visits import Visits, compare, own, row_of

GREEN = "#40ff80"
OWN = "#60c0ff"  # the player's own shop, here and on the page
SEARCH = "search "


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


class Analyzer:
    def __init__(self, clock: Callable[[], float] = time.time) -> None:
        self.clock, self.store, self.visits = clock, None, Visits()
        self.asked: str | None = None
        self._data: tuple[tuple[int, str | None], dict[str, Any]] | None = None  # built once per write or search
        self._usual: tuple[int, dict[tuple[str, str], prices.Usual | None]] = (-1, {})

    def open(self, store: Store) -> None:
        self.store = store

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

    def usual(self, name: str, seller: str) -> prices.Usual | None:
        """The usual price a row of this seller's shop is judged against, kept until the next write."""
        if self._usual[0] != self.store.changes:
            self._usual = (self.store.changes, {})
        cache = self._usual[1]
        if (name, seller) not in cache:
            cache[(name, seller)] = prices.usual(self.store, name, self.clock(), leave_out=seller)
        return cache[(name, seller)]

    def rows(self, state: State) -> Iterator[Row | Box | Text]:
        if self.store is None:
            return
        self.step(state)
        visits, listings = self.store.counts()
        yield Row(f"Market Analyzer: {visits} shop visits, {listings} listings kept")
        shop = state.values.get("player_shop")
        area = state.areas.get("player_shop")
        if shop is None or not shop.visible or not isinstance(shop.value, Mapping) or area is None:
            return
        cheaper = 0
        for raw in shop.value.get("rows") or ():
            if (row := row_of(raw)) is None or row.category == "Equip" or row.sold or not raw.get("place"):  # an equip's price depends on its stats, which are not read
                continue
            found = self.usual(row.name, shop.value.get("seller"))
            if found is None or (percent := round((1 - row.each / found.price) * 100)) < 1:
                continue
            cheaper += 1
            x, y, width, height = (n * area.scale for n in raw["place"])
            yield Box(area.x + x, area.y + y, width, height, GREEN)
            yield Text(area.x + x + width + 2 * area.scale, area.y + y, f"-{percent}%", GREEN, 10 * area.scale * state.text_size)
        seller = shop.value.get("seller")
        if own(seller, _player(state)):
            yield Row(f"Your shop: {cheaper} cheaper than usual", colour=OWN)
        else:
            yield Row(f"{seller}'s shop: {cheaper} cheaper than usual", colour=GREEN)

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
plugin.on_start(lambda: analyzer.open(Store(plugin.data_folder / "scans.sqlite3")))
plugin.on_end(analyzer.close)
plugin.draw(lambda state: list(analyzer.rows(state)))
plugin.data(analyzer.data)
plugin.on_click(analyzer.clicked)

if __name__ == "__main__":
    plugin.run()
