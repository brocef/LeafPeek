"""How reading goes: whether pictures arrive, why not, and how many a second (the engine's `state.reading`).

The class is not called `Reading`: that name is `leafpeek.extend.Reading`, one reader's result."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass

from leafpeek.platform.base import CaptureReason

COUNTED = 5.0  # seconds over which pictures are counted, on the frame input's clock


@dataclass(frozen=True)
class ReadingStatus:
    """`state` is `waiting` (nothing yet), `reading` (pictures arrive) or `no_picture`; `reason` says why there is none;
    `per_second` is how many pictures a second were read over the last `COUNTED` seconds, or None until a run of pictures has
    gone on that long. The engine replaces the whole record at once, so another thread always sees a consistent one."""

    state: str
    reason: CaptureReason | None
    per_second: int | None


WAITING = ReadingStatus("waiting", None, None)


class PictureRate:
    """Counts the pictures of one run. The engine says when a run ends; this only counts. Times must rise."""

    def __init__(self) -> None:
        self._first: float | None = None  # the run's first picture's time; None when no run is going
        self._times: deque[float] = deque()  # the run's picture times above the newest one's less `COUNTED`

    def picture(self, time: float) -> int | None:
        """Adds a picture taken at `time`, starting a run if none is going, and answers `per_second`."""
        if self._first is None:
            self._first = time
        self._times.append(time)
        while self._times[0] <= time - COUNTED:
            self._times.popleft()
        if time - self._first < COUNTED:
            return None
        return (len(self._times) + 2) // 5  # the count over 5 seconds, rounded to the nearest whole number

    def end(self) -> None:
        self._first = None
        self._times.clear()
