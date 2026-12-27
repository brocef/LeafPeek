"""The true place of each row in a player's shop: 7 to 12 on its second page, not 1 to 6 again.

A player's shop shows six slots at a time and its scroll bar turns whole pages (the owner, 2026-12-22), unlike an NPC shop's, which moves by
rows. The bar's thumb has the same size whatever the list's length, so where it stands says the page only once the number of pages is known: with
P pages, page k of 0 to P - 1 stands at SCROLL_END x k / (P - 1). A position between the ends gives P, the fewest pages that have one there. At the
bottom, with nothing between seen yet, the shop has two pages or more, and the slot is a likely one only: `7?`.

A description lies over the bar, whose place is mostly read through it. Where the item's picture or a window hides the thumb, the page is the one before, while every row read is one that page had; two pages that look alike cannot be told
apart so. A program that keeps something for a slot must allow for that when the bar is read again (`read`, `page`).

A description also covers the empty places below a short list, and one that cannot be seen to be empty looks like a row that does not read. So unread rows at a
page's end may be none: the page is the same while its rows can be as many as before (`length`). One whose text is in plain view is a row (`text_in_view`).

The Debugger's numbers and the Market Analyzer's checks both come from here, each plugin following the same states with a `ShopSlots` of its own, so
that the numbers on the game show what the checks go by. Work item 2026-12-22-market-analyzer-the-overlay-marks-shop-rows-whose-stats-need-a-hover."""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping
from typing import Any

from leafpeek.builtin.player_shop import ROWS, SCROLL_END

TOP, BOTTOM = "top", "bottom"
Spot = tuple[str, int]  # a slot as the picture shows it: its page, `top`, `bottom` or the bar's position between them, and the row there from 0


def _stands(position: int, pages: int) -> int | None:
    """The page, from 0, whose thumb stands there in a list of this many; None when none does."""
    page = round(position * (pages - 1) / SCROLL_END)
    return page if abs(page * SCROLL_END / (pages - 1) - position) <= 1 else None


def slot_of(spot: Spot | None, pages: int | None) -> tuple[int, bool] | None:
    """The slot's number in the shop, from 1, and whether it is certain; None when the page is not known."""
    if spot is None:
        return None
    page, row = spot
    if page == TOP:
        return row + 1, True
    known = pages is not None and pages > 1
    if page == BOTTOM:
        return ROWS * ((pages if known else 2) - 1) + row + 1, known
    at = _stands(int(page), pages) if known else None
    return None if at is None else (ROWS * at + row + 1, True)


def _what(row: Any) -> tuple | None:
    """What stays the same in a row while it is in the shop: its count falls, and it can become sold."""
    return (row.get("name"), row.get("price"), row.get("per_bundle")) if isinstance(row, Mapping) else None


def _alone(rows: Mapping[int, tuple]) -> set[tuple]:
    """The rows that no other row of the page is like."""
    return {row for row, count in Counter(rows.values()).items() if count == 1}


class ShopSlots:
    """Follows the open player's shop, state by state."""

    def __init__(self) -> None:
        self.number = 0  # how often all was forgotten: what a program keeps by page is of another list when this has changed
        self._seen: float | None = None  # when the shop last taken in was read
        self._clear()

    def _clear(self) -> None:
        self._shop: tuple[str | None, str | None] = None, None  # seller and title
        self._rows: dict[str, dict[int, tuple]] = {}  # what each page showed
        self._counts: dict[str, tuple[int, int]] = {}  # and how many rows it had: the fewest and the most
        self._between: set[int] = set()  # where the thumb stood between its ends
        self.pages: int | None = None  # None while not known
        self.page: str | None = None  # the page in the last picture; None when not known
        self.read = False  # whether the bar was read in that picture
        self.length = 0  # how many of that picture's rows can be rows of the list: the others are empty places, by what the page showed before

    def forget(self) -> None:
        self.number += 1
        self._clear()

    def follow(self, state: Any) -> None:
        """Takes in a state (`leafpeek.plugin.State`), each picture of the shop once. Without the shop in sight all is forgotten."""
        shop = state.values.get("player_shop")
        if shop is None or not shop.visible or not isinstance(shop.value, Mapping):
            if self._seen is not None:
                self.forget()
            self._seen = None
        elif (looked := state.looked_at("player_shop")) != self._seen:
            self._seen = looked
            self.take(shop.value)

    def take(self, value: Mapping[str, Any]) -> None:
        """Takes in one `player_shop` value."""
        now = value.get("seller") or None, value.get("title") or None
        if any(a and b and a != b for a, b in zip(self._shop, now)):
            self.forget()
        rows = [_what(row) for row in value.get("rows") or ()]
        first, last, position = (value.get(name) for name in ("first_row_visible", "last_row_visible", "scroll_position"))
        read = {k: row for k, row in enumerate(rows) if row is not None}
        text = [k for k, plain in enumerate(value.get("text_in_view") or ()) if plain]  # missing from an older LeafPeek
        fewest, most = max([*read, *text], default=-1) + 1, len(rows)

        def alike(page: str | None) -> bool:
            before = self._rows.get(page, {})
            few, many = self._counts.get(page, (fewest, most))
            return few <= most and fewest <= many and all(before.get(k, row) == row for k, row in read.items())

        bar = None not in (first, last) and bool(first or last or position is not None)
        if bar:
            page = TOP if first else BOTTOM if last else str(position)
            if not alike(page) or self._another(page, position, read, most - len(read)):
                shop = self._shop
                self.forget()
                self._shop = shop
            few, many = self._counts.get(page, (fewest, most))
            self._counts[page] = max(few, fewest), min(many, most)
            self._rows.setdefault(page, {}).update(read)
            if first and last:
                self._between.clear()
            elif page == str(position):
                self._between.add(position)
            self.pages = 1 if first and last else self._count()
        else:
            page = self.page if read and read.keys() <= self._rows.get(self.page, {}).keys() and alike(self.page) else None
        self.page, self.read = page, bar
        self.length = min(most, self._counts.get(page, (0, most))[1])
        self._shop = now[0] or self._shop[0], now[1] or self._shop[1]

    def _another(self, page: str, position: int | None, read: Mapping[int, tuple], unread: int) -> bool:
        """Whether the list has another length now: the bar stands where no page of the list known stands, or a page not seen before has mostly the
        rows of another one, since the bar moved and not the page. Only rows that are the only one of their kind on their page say that: a shop can be
        full of alike ones. And most rows of that other page must be there too, or be among the `unread` ones: a last page with one row, like one of a full
        page, is a page of its own."""
        if page not in (TOP, BOTTOM) and self.pages is not None and (self.pages < 3 or _stands(position, self.pages) is None):
            return True
        own = _alone(read)
        return page not in self._rows and any(2 * len(own & _alone(rows)) > len(own) and 2 * ((Counter(read.values()) & Counter(rows.values())).total() + unread) > len(rows)
                                              for rows in self._rows.values())

    def _count(self) -> int | None:
        """The fewest pages that have one at every place seen between the ends."""
        return next((pages for pages in range(3, SCROLL_END) if all(_stands(at, pages) for at in self._between)), None) if self._between else None

    def spot(self, row: int) -> Spot | None:
        """The slot of a row of the last picture, from 0; None while the page is not known."""
        return None if self.page is None else (self.page, row)

    def page_text(self) -> str:
        """The page to show: `page 2 of 3`, `page 2? of 2?` for a last page while a longer list is possible, `page 1 of ?`, `page unknown`."""
        found, pages = slot_of(self.spot(0), self.pages), self.pages
        if found is None:
            return "page unknown"
        page, sure = (found[0] - 1) // ROWS + 1, "" if found[1] else "?"
        return f"page {page}{sure} of {pages or (f'{page}?' if self.page == BOTTOM else '?')}"

    def text(self, row: int) -> str:
        """The number to show for a row of the last picture: `7`, `7?` when it is only likely, `?+1` when the page is not known."""
        found = slot_of(self.spot(row), self.pages)
        return f"?+{row + 1}" if found is None else f"{found[0]}{'' if found[1] else '?'}"
