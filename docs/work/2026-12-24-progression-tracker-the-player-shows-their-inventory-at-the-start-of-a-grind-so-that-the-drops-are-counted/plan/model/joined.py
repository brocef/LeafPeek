"""The last step of the plan, tried here before it is part of `bag.py`: a tab of 35 to 55 places counts as seen whole when its top and its end were both read and fit together."""

from __future__ import annotations

from collections.abc import Collection, Sequence

from leafpeek.plugins.progression_tracker.bag import EMPTY, END, SLOTS, TOP, UNNAMED, WHOLE, Bag, Placed, Thing

IN_A_ROW, MOST_ROWS = 5, 5  # an end more than five rows further down has nothing in common with the top
JOIN = 10.0  # seconds between the two readings
IN_COMMON = 3  # different names


class Joined(Bag):
    rows: int | None = None  # how many rows further down the end lies, once that is known; it is kept for the session

    def _compare(self, time: float, part: float | str, places: Sequence[Placed], alone: Collection[str] = ()) -> None:
        super()._compare(time, part, places, alone)
        sights = self._stretches[-1].sights
        if part not in (TOP, END) or TOP not in sights or END not in sights or min(sights[TOP].at, sights[END].at) < time - JOIN:
            return
        if alone or sights[TOP].beside_the_hand or sights[END].beside_the_hand:
            return  # a place under a resting hand was not read
        top, end = sights[TOP].places, sights[END].places
        fits = [rows for rows in ([self.rows] if self.rows else range(1, MOST_ROWS + 1)) if self._fits(top, end, rows)]
        if len(fits) != 1:
            return
        self.rows = fits[0]
        cut = fits[0] * IN_A_ROW
        both = [self._better(a, b) for a, b in zip(top[cut:], end, strict=False)]
        super()._compare(time, WHOLE, [*top[:cut], *both, *end[SLOTS - cut:]])

    @staticmethod
    def _better(a: Placed, b: Placed) -> Placed:
        """The newer reading of a place in both parts, but never one without the name that the other has."""
        if (a[0] == UNNAMED) != (b[0] == UNNAMED):
            return b if a[0] == UNNAMED else a
        return max(a, b, key=lambda placed: placed[1])

    @staticmethod
    def _fits(top: Sequence[Placed], end: Sequence[Placed], rows: int) -> bool:
        """Whether no place differs in its item, with enough different names in common. A thing without a name may be any thing."""
        names = set()
        for (a, _), (b, _) in zip(top[rows * IN_A_ROW:], end, strict=False):
            if isinstance(a, Thing) and isinstance(b, Thing):
                if a.name != b.name:
                    return False
                names.add(a.name)
            elif a != b and (UNNAMED not in (a, b) or EMPTY in (a, b)):
                return False
        return len(names) >= IN_COMMON
