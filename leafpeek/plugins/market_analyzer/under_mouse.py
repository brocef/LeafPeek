"""What the player is told of the item under the mouse in a player's shop: what was read, what is missing, and what to do (`UnderMouse`). The page
shows it in its section "Under the mouse", and the overlay's panel has a line only while something is missing. `hovers` finds the reasons. Work item:
2026-12-23-leafpeek-says-what-it-is-reading-now-and-exactly-which-part-of-it-cannot-be-read-and-why-on-the-web-page-and; its spec's section 2 has the rules.

The words must be true while the box is open and for `STAYS` seconds after, and also of an item in the player's own inventory, which has no row."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from leafpeek.helpers.shop_slots import Spot
from leafpeek.plugin import Unread
from leafpeek.plugins.market_analyzer.hovers import EDGE, KEPT, MOUSE_MOVED, PAGE_UNKNOWN, ROW_COVERED, ROW_UNSURE, STATS_UNFIT, STATS_UNREAD, Numbers
from leafpeek.plugins.market_analyzer.page import stats_text
from leafpeek.plugins.market_analyzer.visits import Row

# Reasons that the reader gives, beside those of `hovers`: the pointer's hand lies on the name, no name's beginning is found in a box that is open, and a
# shared picture shows the game's interface at its normal size, where no description reads
NAME_COVERED, NO_NAME, TOO_SMALL = "name_covered", "no_name", "too_small"
BOX = {"covered": NAME_COVERED, "no_dot": NO_NAME, "normal_size": TOO_SMALL}  # by the code of an unread box, of which nothing else is known
STAYS = 2.0  # seconds that what was said stays after the box has closed
LETTERS = 47  # of a line that the overlay's panel does not cut: what the Mac's font leaves room for; Windows' has room for one more
WORDS = {  # the page's two lines, what is and what to do, and the overlay's one
    ROW_COVERED: (("The shop's row at this place cannot be read now.", "Move the mouse off the list for a moment."), "Move the mouse off the list to read the row"),
    PAGE_UNKNOWN: (("The shop's scroll bar could not be read, so the row is not certain.", "Move the mouse off the list, then hold it on the right end of the row."),
                   "Leave the list, then hold the row's right end"),
    ROW_UNSURE: (("Not sure which of two rows this is.", "Move the mouse up or down within the row."), "Not sure which row: move up or down within it"),
    EDGE: (("The screen's edge may have moved the details, so the row is not certain.", "Move the shop's window further up or to the left."),
           "Near the screen's edge: move the shop away"),
    MOUSE_MOVED: (("Hold the mouse still for a moment.", ""), "Hold the mouse still for a moment"),
    STATS_UNREAD: (("Its stats did not read, so they are not kept.", ""), "Its stats did not read"),
    STATS_UNFIT: (("Its stats, as read, fit no such item, so they are not kept.", ""), "Its stats fit no such item"),
    NAME_COVERED: (("The mouse pointer lies on its name, which does not read.", "Move the mouse a little up or down."), "The pointer hides the name: move up or down"),
    NO_NAME: (("LeafPeek does not find where its name begins, so it reads nothing of it.", ""), "Its name was not found"),
    TOO_SMALL: (("Item details do not read in a shared picture of the game at this size.", "They read from a window at least 1,440 pixels tall, with UI Size Ideal."),
                "Item details do not read at this picture size"),
}
NEEDS = {"level": "level", "str": "STR", "dex": "DEX", "int": "INT", "luk": "LUK", "fame": "fame"}
SOME_LINES = "Some lines of its stats"  # nobody knows which: every line that was found reads, and the one that ends every description is not among them
OF_THE_ITEM = (STATS_UNREAD, STATS_UNFIT)  # the overlay says whose stats, where there is room
NAME_NOT_READ, STATS_NOT_READ = "Name not read", "Stats not read"
Rows = tuple[frozenset[int], str | None]  # the rows the mouse can be on, and their page (`Places.rows_of`)
At = tuple[Row, Spot | None]  # a row and its slot
Code = tuple[str, str, str]  # a part that does not read, by its reader, part and code


def numbers_unread(unread: Iterable[Unread]) -> tuple[Unread, ...]:
    """What of the hovered item's numbers does not read. The word after Type is no number, and the numbers are kept without it."""
    return tuple(one for one in unread if one.reader == "descriptions" and one.part in ("stat", "stats", "requirement", "jobs") and one.facts.get("box") == 1 and one.code != "word_unread")


def codes(unread: Iterable[Unread]) -> tuple[Code, ...]:
    """Of these numbers, those that the sentence made of `not_read` tells of: where some lines of the stats were not found and no other is named, it says that alone."""
    unread = tuple(unread)
    some = not_read(unread)[:1] == (SOME_LINES,)
    return tuple(dict.fromkeys((one.reader, one.part, one.code) for one in unread if not some or one.code == "no_last_line"))


def not_read(unread: Iterable[Unread]) -> tuple[str, ...]:
    """What of the hovered item's numbers does not read, each as the words of a sentence begin with it. The names of stats are LeafPeek's own (`descriptions.LABELS`)."""
    lines, others = [], []
    for one in numbers_unread(unread):
        if one.part == "stat":
            lines.append(f"“{one.facts['stat']}”" if "stat" in one.facts else f"Line {one.facts.get('line', '?')} of its stats")
        elif one.part == "stats":
            others.append("“Type”" if one.code == "no_type" else SOME_LINES)
        elif one.part == "requirement":
            others.append(f"The {NEEDS.get(one.facts.get('need'), 'level')} it needs")
        else:
            others.append("The row of its jobs")
    return (*lines, *others)


def name_covered(unread: Iterable[Unread]) -> bool:
    """Whether the pointer's hand lies on the hovered item's name."""
    return any((one.reader, one.part, one.code, one.facts.get("box")) == ("descriptions", "name", "covered", 1) for one in unread)


def unread_box(unread: Iterable[Unread]) -> str | None:
    """Why nothing of the hovered item's box, which is open, can be read, one of `WORDS`; None where none is, as far as the reader says. The worn item's says
    nothing of the hovered one."""
    return next((BOX[one.code] for one in unread if one.reader == "descriptions" and one.part == "box" and one.code in BOX and one.facts.get("box", 1) == 1), None)


@dataclass(frozen=True)
class Seen:
    """The item under the mouse in one new picture."""
    numbers: Numbers
    rows: Rows
    why: str | None  # one of `WORDS`, or None
    sure: bool  # whether two pictures say so; one alone takes nothing back
    at: At | None  # the row that it belongs to, where that is known
    waits: bool  # whether LeafPeek waits for one of its rows to be read
    parts: tuple[str, ...] = ()  # what of its numbers does not read (`not_read`)
    codes: tuple[Code, ...] = ()  # the same as the reader says it (`codes`)


class UnderMouse:
    """What is said now. It is told of each new picture, and asked at each drawing."""

    def __init__(self) -> None:
        self.until = ""  # until when a check is kept, where that is not for good (`Store.until`)
        self.forget()

    def forget(self) -> None:
        self._item: tuple[Numbers, Rows] | None = None  # the last one that was under the mouse
        self._why: str | None = None
        self._closed: float | None = None  # when its box was first seen closed
        self._at: At | None = None  # the row that it was said to be kept for
        self._parts: tuple[str, ...] = ()  # what did not read, while that is why
        self._codes: tuple[Code, ...] = ()  # and the same as the reader says it
        self._box: tuple[str, int] | None = None  # the reason of a box of which nothing reads, and for how many pictures it is open
        self._before: tuple[Numbers, Rows] | None = None  # the item before one picture with such a box: it can be the same, and its row can still read

    def see(self, now: float, seen: Seen, holds: bool) -> None:
        """Takes in a picture with a description. What was said of another item, or of this one over other rows, is gone. `holds`: whether the row that `kept`
        was said of still has the check."""
        was = self._why if (seen.numbers, seen.rows) == self._item and self._stands(now) else None
        if seen.why is None:
            stays = {KEPT: holds, ROW_COVERED: seen.waits, MOUSE_MOVED: False, NAME_COVERED: False}.get(was, not seen.sure)
        else:  # to move the mouse is what these two ask for
            stays = seen.why == MOUSE_MOVED and was in (ROW_UNSURE, PAGE_UNKNOWN)
        self._item, self._why, self._closed = (seen.numbers, seen.rows), was if stays else seen.why, None
        self._at = seen.at if seen.why == KEPT else self._at if self._why == KEPT else None
        self._parts, self._codes = seen.parts, seen.codes
        self._box = None

    def see_box(self, why: str) -> None:
        """Takes in a picture with a box of which nothing reads, not even which item it is of. What was said of another item is gone. As every reason, this
        one comes with the second picture, and nothing is said with the first: where a browser sends parts, the box is not looked for in most pictures. It goes
        with the box."""
        first, count = self._box is None, self._box[1] + 1 if self._box is not None and self._box[0] == why else 1
        before = self._item if first else None
        self.forget()
        self._box, self._before = (why, count), before

    def miss(self, now: float, made: At | None, waits: bool, holds: bool) -> None:
        """Takes in a picture without a description. `made`: the row for which the last item's check was made just now, as it could be read. `holds`: as for `see`."""
        self._box = None
        if made is not None and self._item is None:
            self._item = self._before
        if self._item is None:
            return
        if made is not None:
            self._why, self._at, self._closed = KEPT, made, now
        elif self._why in (MOUSE_MOVED, NAME_COVERED) or (self._why == ROW_COVERED and not waits) or (self._why == KEPT and not holds):
            self._why = self._at = None
        self.pause(now)

    def pause(self, now: float) -> None:
        """No picture says any more that the box is open."""
        self._box = None
        self._closed = now if self._closed is None else self._closed

    def is_of(self, numbers: Numbers, spot: Spot | None) -> bool:
        """Whether a hover with these numbers that belongs to this slot was the last item's."""
        last = self._item or self._before
        return last is not None and spot is not None and last[0] == numbers and spot[0] == last[1][1] and spot[1] in last[1][0]

    @property
    def last(self) -> tuple[Numbers, Rows] | None:
        """The last item that was under the mouse."""
        return self._item

    @property
    def at(self) -> At | None:
        """The row that the last item was said to be kept for."""
        return self._at

    @property
    def why(self) -> str | None:
        """The reason that was given for it last, also when it is no longer shown."""
        return self._why

    def _stands(self, now: float) -> bool:
        return self._item is not None and (self._closed is None or now - self._closed < STAYS)

    def lines(self, now: float) -> tuple[str, ...]:
        """The page's four lines: the name, the stats, what is and what to do, each empty where there is nothing to say; none when no item was under the mouse
        just now."""
        if self._box is not None:
            return (NAME_NOT_READ, "", *WORDS[self._box[0]][0]) if self._box[1] > 1 else ()
        if not self._stands(now):
            return ()
        numbers = self._item[0]
        name = NAME_NOT_READ if numbers.name is None else f"{numbers.name} (+{numbers.improved})" if numbers.improved else numbers.name
        stats = stats_text(numbers.stats, numbers.slots) if numbers.read else STATS_NOT_READ if numbers.needs_check and self._why != STATS_UNREAD else ""
        return name, stats, *(self._words[0] if self._why is not None else ("", ""))

    @property
    def _words(self) -> tuple[tuple[str, str], str | None]:
        """The words of the reason that is given: the page's two lines, and the overlay's one."""
        if self._why == KEPT:
            return (f"Kept for this row{self.until}.", ""), None
        if self._why != STATS_UNREAD or not self._parts:
            return WORDS[self._why]
        first, *more = self._parts
        differ = {code == "sum_differs" for _, _, code in self._codes}  # whether a stat reads, and only its numbers do not add up
        if first == SOME_LINES:
            return ("Not all lines of its stats read, so they are not kept.", ""), "Not all lines of its stats read"
        if more and differ == {True}:
            return (f"{first} and {len(more)} more do not add up, so none are kept.", ""), f"{len(self._parts)} lines of its stats do not add up"
        if more and True in differ:
            some = f"{len(self._parts)} of its lines do not read or add up"
            return (f"{some}, so none are kept.", ""), some
        if True in differ:
            return (f"The numbers of {first[0].lower()}{first[1:]} do not add up, so none are kept.", ""), f"{first} does not add up"
        if more:
            return (f"{first} and {len(more)} more do not read, so none are kept.", ""), f"{first} and {len(more)} more do not read"
        return (f"{first} does not read, so {'they' if first.startswith('Line') else 'its stats'} are not kept.", ""), f"{first} does not read"

    def line(self, now: float) -> str | None:
        """The overlay's line, or None when nothing is missing."""
        if self._box is not None:
            return WORDS[self._box[0]][1] if self._box[1] > 1 else None
        if self._why is None or not self._stands(now) or (words := self._words[1]) is None:
            return None
        name = self._item[0].name
        of_it = f"{name}: {words[0].lower()}{words[1:]}"
        return of_it if self._why in OF_THE_ITEM and name and len(of_it) <= LETTERS else words

    def tells(self) -> tuple[Code, ...]:
        """The parts of which the overlay's line says that they do not read, so that LeafPeek does not say it too. None where the line is about something else, such as the row."""
        if self._box is not None:
            return tuple(("descriptions", "box", code) for code, why in BOX.items() if why == self._box[0])
        return (("descriptions", "name", "covered"),) if self._why == NAME_COVERED else self._codes
