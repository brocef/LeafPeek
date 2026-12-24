"""Stretches of time that do not count, such as a pause, or the time while the game was minimised."""

from __future__ import annotations

import math


class Stretches:
    """Each second is left out once, whatever it is left out for: stretches that touch or overlap are one. Times are in seconds, as in `event.time`."""

    def __init__(self) -> None:
        self._closed: list[tuple[float, float]] = []  # in order of time, and none touches another
        self._open: dict[str, float] = {}  # those that go on, by their reason, with their beginnings

    @property
    def since(self) -> float | None:
        """Since when no time counts, or None while it does."""
        return min(self._open.values(), default=None)

    def begun(self, reason: str) -> float | None:
        """Since when this one goes on, or None."""
        return self._open.get(reason)

    def goes_on(self, reason: str) -> bool:
        return reason in self._open

    def add(self, start: float, end: float) -> None:
        """Leaves out a stretch that is over. It can be told late."""
        if end <= start:
            return
        touching = [one for one in self._closed if one[0] <= end and one[1] >= start]
        start, end = min([start, *(one[0] for one in touching)]), max([end, *(one[1] for one in touching)])
        self._closed = sorted([*(one for one in self._closed if one not in touching), (start, end)])

    def begin(self, reason: str, time: float) -> None:
        """No time counts from here on, until `end` with the same reason. A second beginning says nothing new."""
        self._open.setdefault(reason, time)

    def end(self, reason: str, time: float) -> None:
        """Nothing where it did not begin. Time goes on counting only once no other reason is open."""
        start = self._open.pop(reason, None)
        if start is not None:
            self.add(start, time)

    def cancel(self, reason: str) -> None:
        """This stretch was none: its time counts after all."""
        self._open.pop(reason, None)

    def forget(self, before: float) -> None:
        """Drops the stretches that were over by then."""
        self._closed = [one for one in self._closed if one[1] > before]

    def all(self) -> list[tuple[float, float]]:
        """In order of time, none touching another. One that goes on has no end (`math.inf`)."""
        since = self.since
        if since is None:
            return list(self._closed)
        joined = [one for one in self._closed if one[1] < since]
        return [*joined, (min([since, *(start for start, end in self._closed if end >= since)]), math.inf)]

    def seconds(self, start: float, end: float) -> float:
        """How much of the time between these two is left out."""
        return sum(max(0.0, min(last, end) - max(first, start)) for first, last in self.all())
