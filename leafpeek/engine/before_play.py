"""Whether the game is before play: from the login until a character stands in the game (design section 6.3a)."""

from __future__ import annotations

import numpy as np

from leafpeek.builtin import before_play
from leafpeek.engine.inputs import Observation
from leafpeek.platform.base import CaptureReason

ELSE = 2.0  # seconds of pictures that show neither the book nor a status bar, until before play is over


class BeforePlay:
    """Kept by the engine, which tells it each observation. It has no clock of its own.

    One picture of the book begins it, and one of the status bar ends it. Pictures of something else, such as the black ones before the
    game, end it only after `ELSE` seconds: a status bar that cannot be read must not keep the overlay minimized for the whole session. They
    never begin it, since a map change is black too. A whole picture sent again can show the book for the first time, after one that came in
    parts; but it is no second picture of something else."""

    def __init__(self) -> None:
        self._window: int | None = None  # the number of the game's window
        self._anew()

    def _anew(self) -> None:
        self.on = False
        self.played = False  # whether this window has shown a status bar yet
        self._no_longer_else()

    def _no_longer_else(self) -> None:
        self._else, self._last = 0.0, None  # for how long something else was seen without the book between, and when it was last seen

    def see(self, seen: Observation, game: bool) -> np.ndarray | None:
        """The picture as `book_at` gives it, when it shows the book. `game`: the status bar was found in this picture, or something covers its badge."""
        book = None
        if seen.reason is CaptureReason.WINDOW_GONE or seen.window is not None and seen.window.id != self._window:
            self._anew()
            self._window = None if seen.window is None else seen.window.id
        if seen.pixels is None:
            self._last = None  # the time until the next picture is not time of something else
        elif game:
            self.on, self.played = False, True
            self._no_longer_else()
        elif seen.parts is not None and seen.parts.places is not None:
            pass  # only some places were sent, and the book's are not among them
        elif (book := before_play.book_at(seen.pixels)) is not None:
            self.on = True
            self._no_longer_else()
        elif self.on and not seen.again:
            self._else += 0.0 if self._last is None else seen.time - self._last
            self._last = seen.time
            if self._else >= ELSE:
                self.on = False
                self._no_longer_else()
        return book
