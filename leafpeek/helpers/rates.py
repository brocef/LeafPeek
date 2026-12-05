"""Rates per hour (design section 8.4)."""

from __future__ import annotations

from collections import deque


SHORTEST = 30  # seconds; a rate over less says little


class RateTracker:
    """How fast something grows, over the last minutes. Times are in seconds, as in `event.time`."""

    def __init__(self, window_minutes: float = 10) -> None:
        self._window = window_minutes * 60
        self._start: float | None = None
        self._amounts: deque[tuple[float, float]] = deque()
        self._skipped: deque[tuple[float, float]] = deque()

    def add(self, time: float, amount: float) -> None:
        """The first amount only starts the clock: how long it took to gain is not known."""
        if self._start is None:
            self._start = time
            return
        self._amounts.append((time, amount))
        while self._amounts and self._amounts[0][0] <= time - self._window:
            self._amounts.popleft()

    def skip(self, start: float, end: float) -> None:
        """Leaves out a stretch of time, for example while the game was minimised."""
        self._skipped.append((start, end))
        while self._skipped and self._skipped[0][1] <= end - self._window:
            self._skipped.popleft()

    def per_hour(self, time: float) -> float | None:
        """The rate at this time, or None when there is too little to work it out from."""
        if self._start is None:
            return None
        since = max(self._start, time - self._window)
        left_out = sum(max(0.0, min(end, time) - max(start, since)) for start, end in self._skipped)
        seconds = time - since - left_out
        return sum(amount for at, amount in self._amounts if since < at <= time) * 3600 / seconds if seconds >= SHORTEST else None
