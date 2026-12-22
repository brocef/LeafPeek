"""What a program that feeds LeafPeek pictures is asked to send, when it sends only what changed (design section 5.5, "Sending less"):
the size the interface is drawn at, the places of the open panels, and what is wanted now. The time is always passed in.

The engine's thread says what it found in each picture; the threads of the program that uses it say what was taken or refused, and read what
to ask for. One lock serves them all."""

from __future__ import annotations

import threading
from collections import OrderedDict
from collections.abc import Mapping, Set
from contextlib import AbstractContextManager
from typing import Any

import numpy as np

from leafpeek.builtin.status_bar import LABELS, StatusBar
from leafpeek.engine.analysis import ABOVE, STATUS_BAR, ReadArea, corner, decided_start, interface
from leafpeek.extend import PanelPlace
from leafpeek.frames.parts import Parts, Place

MARGIN = 8  # pixels of the interface around a panel's areas, so that one which moves a little is still read
MOST_PLACES = 16
KEPT = 8  # the last things asked for that a message may still name, and the window sizes whose interface is remembered
EVERY, AT_MOST, UNDER, STRIP_EVERY = 2, 5, 0.4, 30  # when a whole picture goes, and a check strip with it; the sender goes by these
BETWEEN_WHOLES = 2.0  # seconds from one wish for a whole to the next
AGAIN = 10.0  # seconds after which a wish that is not met gets a new number
AWAY = 5.0  # seconds without a status bar before a full-size picture is wished
WAITS = (10.0, 20.0, 40.0, 60.0)  # seconds from a full-size picture without one to the wish for the next; the last one repeats
BADGE = "level_badge"  # the reader whose area tells where the status bar is

STRIP_ROWS, STRIP_COLUMNS = 128, 1584  # the full-size pixels of a check strip: the lowest rows, and the columns in the middle
AGREES, UNDECIDED = "agrees", "undecided"  # what `check_strip` says beside what is wrong
NORMAL_SIZE = "an interface at normal size"  # the same, when the pixels are right and the interface is not doubled

# The wishes, weakest first. Each is met by the taking of its own kind of picture or of a stronger one.
WISHES = ("whole", "first", "P")


def places_in(areas: Mapping[str, ReadArea], panel_of: Mapping[str, str], scale: int, size: tuple[int, int]) -> dict[str, Place]:
    """The place of each panel that has areas in a picture of this full size, in pixels of the interface: all its readers' areas together, and
    for the status bar the picture it is found by."""
    ends: dict[str, list[tuple[int, int, int, int]]] = {}
    width, height = size
    for reader, area in areas.items():
        if area.scale != scale:  # a full-size picture without a status bar can be read at another size
            continue
        left, top = corner(area)
        width, height = (size[0] - area.across) // scale, (size[1] - area.down) // scale
        found = ends.setdefault(panel_of[reader], [])
        found.append((left, top, left + area.width // scale, top + area.height // scale))
        if reader == BADGE:
            top, left = _bar(area)
            found.append((left, top, left + LABELS["lv"][2], top + LABELS["lv"][3]))
    places: dict[str, Place] = {}
    for panel, found in ends.items():
        left, top = max(0, min(one[0] for one in found)), max(0, min(one[1] for one in found))
        right, bottom = min(width, max(one[2] for one in found)), min(height, max(one[3] for one in found))
        if left < right and top < bottom and len(places) < MOST_PLACES:
            left, top = max(0, left - MARGIN), max(0, top - MARGIN)
            places[panel] = (left, top, min(width, right + MARGIN) - left, min(height, bottom + MARGIN) - top)
    return places


def _bar(badge: ReadArea) -> tuple[int, int]:
    """The top and left of the status bar, from where its level was read."""
    left, top = corner(badge)
    return top - StatusBar.areas["level"].y, left - StatusBar.areas["level"].x


def strip_place(size: tuple[int, int]) -> Place:
    """Where the check strip lies in a picture of this full size."""
    width, height = size
    wide, high = min(width, STRIP_COLUMNS), min(height, STRIP_ROWS)
    return (width - wide) // 2, height - high, wide, high


def check_strip(strip: np.ndarray, held: np.ndarray, start: tuple[int, int], exact: bool, size: tuple[int, int]) -> str:
    """Whether a sender halves as LeafPeek does: `strip` is the true part of a picture of this full size, and `held` the picture that was made
    from what it sent, said to be halved from this start. `AGREES`, `UNDECIDED` where the strip shows no whole status bar and the pixels are the
    same, `NORMAL_SIZE` where they are the same and the interface is not doubled (any more), and else what differs."""
    left, top, wide, high = strip_place(size)
    down, across = start
    begin = (down - top) % 2, (across - left) % 2  # the first row and column of the strip that begin a block
    halved = interface(strip, ReadArea(0, 0, wide, high, "", 2, *begin, exact=exact))[:(high - begin[0]) // 2, :(wide - begin[1]) // 2]
    y, x = (top + begin[0] - down) // 2, (left + begin[1] - across) // 2
    if not np.array_equal(halved, held[y:y + halved.shape[0], x:x + halved.shape[1]]):
        return "other pixels"
    full = np.zeros((size[1], size[0], 3), np.uint8)
    full[top:top + high, left:left + wide] = strip
    panel = StatusBar()
    decided = decided_start(full, panel)
    bar = decided.bar or panel.locate(decided.pixels)
    if not isinstance(bar, PanelPlace):
        return UNDECIDED
    # Black pixels above the strip could lead to another decision, so all that `_spread` measures must lie in it. Beside it there are none of
    # them: the status bar is only looked for in the middle, and the strip is wider than what is measured there.
    scale, (first, _) = 1 if decided.start is None else 2, decided.start or (0, 0)
    if scale * max(0, bar.y - ABOVE) + first < top:
        return UNDECIDED
    if decided.start is None:
        return NORMAL_SIZE
    return AGREES if (decided.start, decided.exact) == (start, exact) else "another start of the interface's blocks, or another way to halve them"


class Asking:
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._size: tuple[int, int] | None = None  # the width and height of the last full-size picture taken
        # By window size: the interface's size, and where the status bar is, as the last full-size picture that showed one said.
        self._known: OrderedDict[tuple[int, int], tuple[int, tuple[int, int]]] = OrderedDict()
        # The window size whose interface a check strip showed at normal size though it was known as doubled, and when; None once that is settled.
        self._resized: tuple[tuple[int, int], float] | None = None
        self._disagreed = False  # a check strip did: only full-size pictures from then on
        self._places: dict[str, Place] = {}
        self._wish: tuple[int, str, float] | None = None  # its number, what for, and since when it has this number
        self._wishes = 0
        self._want_whole = False  # wished as soon as `BETWEEN_WHOLES` allows
        self._whole_wished: float | None = None
        self._shown: float | None = None  # when a picture last showed the status bar; None before any whole of this size
        self._away = False  # the last picture that was looked at for one showed none
        self._tries = 0  # full-size pictures wished since then because of that
        self._due: float | None = None  # when the next of them is wished
        self._number = 0
        self._said: dict[str, Any] | None = None
        self._asked: OrderedDict[int, tuple[tuple[int, int] | None, int | None, dict[str, Place]]] = OrderedDict()

    def still(self) -> AbstractContextManager[Any]:
        """While this is held, nothing changes here from another thread. For handing a picture over and saying that it was taken as one step:
        the engine could otherwise have read it before that is said."""
        return self._lock

    @property
    def scale(self) -> int | None:
        """How many pixels of a full-size picture one of the interface takes, 1 or 2; None while only full-size pictures can be taken."""
        with self._lock:
            known = None if self._disagreed or self._size is None else self._known.get(self._size)
            return None if known is None else known[0]

    def named(self, number: int) -> dict[str, Place] | None:
        """The places asked for with this number, by panel; None when it is too old, was never used, or was for pictures of another size."""
        with self._lock:
            size, scale, places = self._asked.get(number, (None, None, {}))
            return dict(places) if scale is not None and (size, scale) == (self._size, self.scale) else None

    # --- What the program that takes the pictures says

    def taken(self, kind: str, size: tuple[int, int] | None = None) -> None:
        """A picture was taken: a `P` of this size, a `first` whole, a `whole` or a `part`."""
        with self._lock:
            if kind == "P" and size != self._size:
                self._size, self._places, self._shown, self._away, self._tries, self._due = size, {}, None, False, 0, None
            if kind != "part":
                self._want_whole = False
                if self._wish is not None and WISHES.index(kind) >= WISHES.index(self._wish[1]):
                    self._wish = None

    def refused(self, kind: str, now: float) -> None:
        """A message about a picture, of this kind (`P`, `H` or `R`), was refused, so nothing is held any more."""
        with self._lock:
            self._raise("P" if kind == "P" or self.scale is None else "first", now)

    def disagreed(self, now: float) -> None:
        """A check strip showed that halving gives other pixels than the player's screen has. That does not mend itself."""
        with self._lock:
            self._disagreed, self._places, self._want_whole, self._away, self._due = True, {}, False, False, None
            self._raise("P", now)

    def agreed(self) -> None:
        """A check strip showed that halving gives the true pixels, from a doubled interface."""
        with self._lock:
            self._resized = None

    def resized(self, now: float) -> bool:
        """A check strip showed the true pixels of an interface at normal size, in a window known to have a doubled one: the player changed it.
        What is known of this window size is forgotten, and a full-size picture wished, which tells the new one. False when that happened before
        at this size, and since then neither a full-size picture showed the normal size nor a strip a doubled one: then the two do not go
        together, and asking for full-size pictures would never end."""
        with self._lock:
            if self._size is None or self._resized is not None and self._resized[0] == self._size:
                return False
            self._resized = self._size, now
            self._known.pop(self._size, None)
            self._places, self._want_whole, self._away, self._tries, self._due = {}, False, False, 0, None
            self._raise("P", now)
            return True

    # --- What the engine says

    def seen(self, now: float, size: tuple[int, int], parts: Parts | None, areas: Mapping[str, ReadArea], panel_of: Mapping[str, str],
             lost: Set[str]) -> None:
        """What was found in a picture of this full size: the areas of this picture alone, the panel of each reader, and the named panels that were
        not in their places. Pictures wait, so it can be one from before the last that was taken."""
        with self._lock:
            badge = areas.get(BADGE)
            if self._disagreed or size != self._size:
                return
            if parts is None and badge is not None:
                if self._resized is not None and self._resized[0] == size:
                    if badge.scale == 1:
                        self._resized = None
                    elif now < self._resized[1]:
                        return  # it waited since before the interface was seen to be at normal size
                self._remember(size, badge)
            scale = self.scale
            if scale is None or parts is not None and scale != (1 if parts.start is None else 2):
                return
            if parts is not None and parts.places is not None:
                # A panel that a whole has shown elsewhere since this part was asked for keeps its new place.
                gone = {panel for panel in lost if panel in self._places and parts.places.get(panel) == self._places[panel]}
                self._places = {panel: place for panel, place in self._places.items() if panel not in gone}
                self._want_whole |= bool(gone)
                self._away = badge is None and (self._away or STATUS_BAR in gone)
            else:
                if parts is not None and badge is not None:
                    self._remember(size, badge)
                self._places = places_in(areas, panel_of, scale, size)
                self._want_whole, self._away = False, badge is None
            if badge is not None:
                self._shown, self._tries, self._due = now, 0, None
            elif self._away:
                self._miss(now, whole=parts is not None and parts.places is None)

    def _remember(self, size: tuple[int, int], badge: ReadArea) -> None:
        self._known[size] = badge.scale, _bar(badge)
        self._known.move_to_end(size)
        while len(self._known) > KEPT:
            self._known.popitem(last=False)

    def _miss(self, now: float, whole: bool) -> None:
        """A picture showed no status bar. A loading screen shows none for a moment; one that stays away can mean another interface size, which
        only a full-size picture tells."""
        if self._shown is None:
            self._shown = now
        if not self._tries:
            if whole and now - self._shown >= AWAY:
                self._try(now)
        elif self._due is None and (self._wish is None or self._wish[1] != "P"):
            self._due = now + WAITS[min(self._tries, len(WAITS)) - 1]

    def _try(self, now: float) -> None:
        self._tries, self._due = self._tries + 1, None
        self._raise("P", now)

    # --- What to ask for

    def _raise(self, kind: str, now: float) -> None:
        """Wishes this, unless the same or something stronger is wished already."""
        if self._wish is None or WISHES.index(kind) > WISHES.index(self._wish[1]):
            self._wishes += 1
            self._wish = self._wishes, kind, now

    def current(self, now: float) -> dict[str, Any] | None:
        """What to ask for now, with a new number; None when it is what was asked for last."""
        with self._lock:
            self._pass(now)
            scale = self.scale
            bar = self._known[self._size][1] if scale == 2 and self._size is not None else None
            asked = {"full": None if self._size is None else list(self._size), "scale": scale, "bar": None if bar is None else list(bar),
                     "places": [list(place) for place in self._places.values()],
                     "wish": None if self._wish is None else {"number": self._wish[0], "for": self._wish[1]},
                     "every": EVERY, "at_most": AT_MOST, "under": UNDER, "strip_every": STRIP_EVERY}
            if asked == self._said:
                return None
            self._said, self._number = asked, self._number + 1
            self._asked[self._number] = self._size, scale, self._places
            while len(self._asked) > KEPT:
                self._asked.popitem(last=False)
            return {"number": self._number} | asked

    def _pass(self, now: float) -> None:
        """What only the time brings."""
        if self._due is not None and now >= self._due:
            self._try(now)
        if (self._want_whole or self._away) and (self._whole_wished is None or now - self._whole_wished >= BETWEEN_WHOLES):
            self._want_whole = False
            if self._wish is None:
                self._raise("whole", now)
                self._whole_wished = now
        if self._wish is not None and now - self._wish[2] >= AGAIN:
            self._wishes += 1
            self._wish = self._wishes, self._wish[1], now
