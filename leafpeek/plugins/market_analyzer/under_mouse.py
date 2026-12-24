"""What the player is told of the item under the mouse in a player's shop: what was read, what is missing, and what to do (`UnderMouse`). The page
shows it in its section "Under the mouse", and the overlay's panel has a line only while something is missing. `hovers` finds the reasons. Work item:
2026-12-23-leafpeek-says-what-it-is-reading-now-and-exactly-which-part-of-it-cannot-be-read-and-why-on-the-web-page-and; its spec's section 2 has the rules.

The words must be true while the box is open and for `STAYS` seconds after, and also of an item in the player's own inventory, which has no row."""

from __future__ import annotations

from dataclasses import dataclass

from leafpeek.helpers.shop_slots import Spot
from leafpeek.plugins.market_analyzer.hovers import EDGE, KEPT, MOUSE_MOVED, PAGE_UNKNOWN, ROW_COVERED, ROW_UNSURE, STATS_UNFIT, STATS_UNREAD, Numbers
from leafpeek.plugins.market_analyzer.page import stats_text

STAYS = 2.0  # seconds that what was said stays after the box has closed
LETTERS = 48  # of a line that the overlay's panel does not cut
WORDS = {  # on the page, and on the overlay, where a word before the colon is the item's name
    KEPT: ("Kept for this row.", None),
    ROW_COVERED: ("The shop's row at this place cannot be read now. Move the mouse off the list for a moment.", "Move the mouse off the list to read the row"),
    PAGE_UNKNOWN: ("The shop's scroll bar could not be read, so the row is not certain. Move the mouse off the list, then hold it on the right end of the row.",
                   "Leave the list, then hold the row's right end"),
    ROW_UNSURE: ("Not sure which of two rows this is. Move the mouse up or down within the row.", "Not sure which row: move up or down within it"),
    EDGE: ("The screen's edge may have moved the details, so the row is not certain. Move the shop's window further up or to the left.",
           "Near the screen's edge: move the shop away"),
    MOUSE_MOVED: ("Hold the mouse still for a moment.", "Hold the mouse still for a moment"),
    STATS_UNREAD: ("Its stats did not read, so they are not kept.", "Its stats did not read"),
    STATS_UNFIT: ("Its stats, as read, fit no such item, so they are not kept.", "Its stats fit no such item"),
}
OF_THE_ITEM = (STATS_UNREAD, STATS_UNFIT)  # the overlay says whose stats, where there is room
NAME_NOT_READ, STATS_NOT_READ = "Name not read", "Stats not read"
Rows = tuple[frozenset[int], str | None]  # the rows the mouse can be on, and their page (`Places.rows_of`)


@dataclass(frozen=True)
class Seen:
    """The item under the mouse in one new picture."""
    numbers: Numbers
    rows: Rows
    why: str | None  # one of `WORDS`, or None
    sure: bool  # whether two pictures say so; one alone takes nothing back
    checked: bool  # whether every known row it can be of is checked
    waits: bool  # whether LeafPeek waits for one of its rows to be read


class UnderMouse:
    """What is said now. It is told of each new picture, and asked at each drawing."""

    def __init__(self) -> None:
        self.forget()

    def forget(self) -> None:
        self._item: tuple[Numbers, Rows] | None = None  # the last one that was under the mouse
        self._why: str | None = None
        self._closed: float | None = None  # when its box was first seen closed

    def see(self, now: float, seen: Seen) -> None:
        """Takes in a picture with a description. What was said of another item, or of this one over other rows, is gone."""
        was = self._why if (seen.numbers, seen.rows) == self._item and self._stands(now) else None
        if seen.why is None:
            stays = {KEPT: seen.checked, ROW_COVERED: seen.waits, MOUSE_MOVED: False}.get(was, not seen.sure)
        else:  # to move the mouse is what these two ask for
            stays = seen.why == MOUSE_MOVED and was in (ROW_UNSURE, PAGE_UNKNOWN)
        self._item, self._why, self._closed = (seen.numbers, seen.rows), was if stays else seen.why, None

    def miss(self, now: float, kept: bool, waits: bool) -> None:
        """Takes in a picture without one. `kept`: the check of the last item was made just now, as its row could be read."""
        if self._item is None:
            return
        if kept:
            self._why, self._closed = KEPT, now
        elif self._why == MOUSE_MOVED or (self._why == ROW_COVERED and not waits):
            self._why = None
        self.pause(now)

    def pause(self, now: float) -> None:
        """No picture says any more that the box is open."""
        self._closed = now if self._closed is None else self._closed

    def is_of(self, numbers: Numbers, spot: Spot | None) -> bool:
        """Whether a hover with these numbers that belongs to this slot was the last item's."""
        return self._item is not None and spot is not None and self._item[0] == numbers and spot[0] == self._item[1][1] and spot[1] in self._item[1][0]

    @property
    def last(self) -> tuple[Numbers, Rows] | None:
        """The last item that was under the mouse."""
        return self._item

    @property
    def why(self) -> str | None:
        """The reason that was given for it last, also when it is no longer shown."""
        return self._why

    def _stands(self, now: float) -> bool:
        return self._item is not None and (self._closed is None or now - self._closed < STAYS)

    def lines(self, now: float) -> tuple[str, ...]:
        """The page's lines: the name, the stats and what is to be said; none when no item was under the mouse just now."""
        if not self._stands(now):
            return ()
        numbers = self._item[0]
        name = NAME_NOT_READ if numbers.name is None else f"{numbers.name} (+{numbers.improved})" if numbers.improved else numbers.name
        found = [name]
        if numbers.read:
            found.append(stats_text(numbers.stats, numbers.slots))
        elif numbers.needs_check and self._why != STATS_UNREAD:
            found.append(STATS_NOT_READ)
        return (*found, WORDS[self._why][0]) if self._why is not None else tuple(found)

    def line(self, now: float) -> str | None:
        """The overlay's line, or None when nothing is missing."""
        if self._why is None or not self._stands(now) or (words := WORDS[self._why][1]) is None:
            return None
        name = self._item[0].name
        of_it = f"{name}: {words[0].lower()}{words[1:]}"
        return of_it if self._why in OF_THE_ITEM and name and len(of_it) <= LETTERS else words
