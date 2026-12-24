"""Rates per hour (design section 8.4)."""

from __future__ import annotations

from collections import deque


SHORTEST = 30  # seconds; a rate over less says little


class RateTracker:
    """How fast something grows, over the last minutes that count: a stretch left out with `skip` neither fills them nor empties them, so after a break the rate goes on
    from where it stood. Times are in seconds, as in `event.time`."""

    def __init__(self, window_minutes: float = 10) -> None:
        self._window = window_minutes * 60
        self._start: float | None = None
        self._amounts: deque[tuple[float, float]] = deque()
        self._skipped: list[tuple[float, float]] = []  # in order of time, and none touches another

    def add(self, time: float, amount: float) -> None:
        """The first amount only starts the clock: how long it took to gain is not known."""
        if self._start is None:
            self._start = time
            return
        self._amounts.append((time, amount))
        oldest = self._back_from(time, 2 * self._window)  # twice, since a stretch told late, by up to a window, reaches further back
        while self._amounts and self._amounts[0][0] <= oldest:
            self._amounts.popleft()

    def skip(self, start: float, end: float) -> None:
        """Leaves out a stretch of time, for example while the game was minimised. It can be told late, after amounts in it: they still count."""
        if end <= start:
            return
        touching = [one for one in self._skipped if one[0] <= end and one[1] >= start]
        start, end = min([start, *(one[0] for one in touching)]), max([end, *(one[1] for one in touching)])
        oldest = self._back_from(end, 2 * self._window)
        self._skipped = sorted([*(one for one in self._skipped if one not in touching and one[1] > oldest), (start, end)])

    def _back_from(self, time: float, seconds: float) -> float:
        """The time from which on, up to `time`, so many seconds count."""
        since = time - seconds
        for start, end in reversed(self._skipped):
            if end <= since:
                break
            since -= max(0.0, min(end, time) - start)
        return since

    def per_hour(self, time: float) -> float | None:
        """The rate at this time, or None when there is too little to work it out from."""
        if self._start is None:
            return None
        since = max(self._start, self._back_from(time, self._window))
        left_out = sum(max(0.0, min(end, time) - max(start, since)) for start, end in self._skipped)
        seconds = time - since - left_out
        return sum(amount for at, amount in self._amounts if since < at <= time) * 3600 / seconds if seconds >= SHORTEST else None
