"""How far apart letters stand, worked out from the gaps seen between pairs of them (design section 9).

Each letter keeps some empty columns on its left (`before`) and on its right (`after`), and a space moves the next letter on by its
width. A picture shows only the sums: the `after` of one letter plus the `before` of the next, plus the space's width between two words.
So all the gaps seen are solved together. `leafpeek description-font` writes the result in its letters; the full minimap's title keeps
the gaps as measured and solves them when its letters are loaded.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass

SPACES = range(1, 16)  # the widths of the space tried; one of 0 would not move the pen, and reading would go round forever

Side = tuple[str, str]  # ("after", a letter) or ("before", a letter)
Edge = tuple[str, str, int, bool]  # two neighbours, the gap between them, and whether a space is in it


@dataclass(frozen=True)
class Spacing:
    """Every letter's `before` and `after`; a side no gap showed is 0. `group` says which sides the gaps link to each other: a sum of
    two sides of one group is settled, and one across two groups means nothing."""

    before: dict[str, int]
    after: dict[str, int]
    group: dict[Side, int]

    def gap(self, a: str, b: str) -> int | None:
        """The gap between a and b inside a word, or None when the gaps seen do not settle it."""
        sides = self.group.get(("after", a)), self.group.get(("before", b))
        return self.after[a] + self.before[b] if sides[0] is not None and sides[0] == sides[1] else None


def solve(edges: Iterable[Edge], width: int) -> Spacing | None:
    """The spacing for a space this wide, or None when none gives every gap. Each group's free offset is chosen so that its smallest
    `before` is 0."""
    links: dict[Side, list[tuple[Side, int]]] = defaultdict(list)
    for a, b, gap, word_gap in edges:
        total = gap - width if word_gap else gap
        links["after", a].append((("before", b), total))
        links["before", b].append((("after", a), total))
    value: dict[Side, int] = {}
    groups: dict[Side, int] = {}
    for number, start in enumerate(sorted(links)):
        if start in value:
            continue
        group, todo = [start], [start]
        value[start] = 0
        while todo:
            node = todo.pop()
            for other, total in links[node]:
                if other not in value:
                    value[other] = total - value[node]
                    group.append(other)
                    todo.append(other)
                elif value[other] != total - value[node]:
                    return None
        shift = min(value[node] for node in group if node[0] == "before")
        for node in group:  # befores down by the shift, afters up by it: every sum stays
            value[node] += -shift if node[0] == "before" else shift
            groups[node] = number
    letters = {c for _, c in value}
    return Spacing({c: value.get(("before", c), 0) for c in letters}, {c: value.get(("after", c), 0) for c in letters}, groups)
