"""Rates per hour (design section 8.4)."""

from __future__ import annotations

from collections import deque

from leafpeek.helpers.stretches import Stretches

SHORTEST = 30  # seconds; a rate over less says little


class RateTracker:
    """How fast something grows, over the last minutes that count: a stretch left out with `skip` neither fills them nor empties them, so after a break the rate goes on
    from where it stood. Times are in seconds, as in `event.time`. `left_out`: the stretches that a program keeps itself, for several rates or for a length too; the rate
    follows them, stands still while one goes on, and forgets none of them."""

    def __init__(self, window_minutes: float = 10, left_out: Stretches | None = None) -> None:
        self._window = window_minutes * 60
        self._start: float | None = None
        self._amounts: deque[tuple[float, float]] = deque()
        self._own = left_out is None
        self._left_out = Stretches() if left_out is None else left_out

    def add(self, time: float, amount: float) -> None:
        """The first amount only starts the clock: how long it took to gain is not known."""
        if self._start is None:
            self._start = time
            return
        # Seen from the gain before, and twice the window, since a stretch can be told late: after the gain that ends it, or by up to a window
        oldest = self._back_from(self._amounts[-1][0] if self._amounts else self._start, 2 * self._window)
        self._amounts.append((time, amount))
        while self._amounts and self._amounts[0][0] <= oldest:
            self._amounts.popleft()
        if self._own:
            self._left_out.forget(oldest)

    def skip(self, start: float, end: float) -> None:
        """Leaves out a stretch of time, for example while the game was minimised. It can be told late, after amounts in it: they still count."""
        self._left_out.add(start, end)

    def _back_from(self, time: float, seconds: float) -> float:
        """The time from which on, up to `time`, so many seconds count."""
        since = time - seconds
        for start, end in reversed(self._left_out.all()):
            if end <= since:
                break
            since -= max(0.0, min(end, time) - start)
        return since

    def per_hour(self, time: float) -> float | None:
        """The rate at this time, or None when there is too little to work it out from."""
        if self._start is None:
            return None
        since = max(self._start, self._back_from(time, self._window))
        seconds = time - since - self._left_out.seconds(since, time)
        return sum(amount for at, amount in self._amounts if since < at <= time) * 3600 / seconds if seconds >= SHORTEST else None
