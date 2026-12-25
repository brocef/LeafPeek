"""How many covered rows of a player's shop the Market Analyzer's web page still shows, counted over folders of a browser's pictures (work item
2026-12-23-plugins-keep-showing-what-was-read-before-while-something-covers-it-such-as-the-rows-of-an-open-shop).

Give it one or more folders of whole pictures (PNG) as a browser shared them, in the order of their names; each folder begins anew. Each picture goes through the
reader and the plugin as in `count_hovers.py`, once, and until the next one the plugin is told of the last one again, as the host does. Then every row that is
covered in it, and was read before on the page it stands on, is one of these:

- **kept:** the page shows it as it was last read there. Of these it also says how many read otherwise when they were next read: the list changed meanwhile;
- **lost:** the page does not show it;
- **wrong:** the page shows something else than was last read there;
- **cannot tell:** the page shows it, and which page the shop's list was on, now or when the row was read, is known only from the signs that the plugin goes by.

The true page comes from the scroll bar: read in that picture, or read alike in the nearest pictures before and after that read it, where no row read in between
speaks against it. **No seller, title or item is ever printed**, and nothing is written.
A picture that cannot be opened is left out, and told by its number. A folder that is not there, or has no pictures, stops the count.

    .venv/bin/python tools/count_remembered.py FOLDER [FOLDER ...] [--apart 3] [--font-set windows|crossover]

`--apart 3` counts every third shop by itself: those are the ones to leave out while a rule is being made, and to look at once it stands. In a Git worktree, put
`PYTHONPATH=<worktree>` before the main tree's Python.
"""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))
from count_hovers import EXTENSIONS, Read, left_out, read, with_pictures  # noqa: E402

from leafpeek.engine.state import GameState  # noqa: E402
from leafpeek.host.plugins import plain  # noqa: E402
from leafpeek.plugin import Area, State, Value  # noqa: E402
from leafpeek.plugins.market_analyzer.main import Analyzer  # noqa: E402
from leafpeek.plugins.market_analyzer.store import Store  # noqa: E402

KEPT, LOST, UNNAMED, WRONG, CANNOT_TELL, CHANGED = "kept", "lost", "lost, in a shop whose seller never reads", "wrong", "cannot tell", "of the kept, read otherwise later"
WORDS = KEPT, LOST, UNNAMED, WRONG, CANNOT_TELL, CHANGED
TOLD = 1.0  # seconds after which the plugin is told of the last picture again; the host does it more often
OTHERS, APART, OWN = "Other players' shops", "Other players' shops held apart", "The player's own shop"


@dataclass
class Picture:
    seller: str | None
    title: str | None
    bar: int | None
    rows: list[tuple | None]  # what was read
    shown: list[tuple | None]  # what the page has
    own: bool


def _what(row: Any) -> tuple | None:
    return None if row is None else (row["name"], row["price"], row["per_bundle"])


def play(pictures: Iterable[Read]) -> list[Picture]:
    """One folder's pictures of a shop, through a plugin of its own."""
    clock, seen, first = [0.0], [], None
    analyzer, game, window = Analyzer(clock=lambda: clock[0]), GameState(EXTENSIONS), mock.MagicMock(id=1)
    analyzer.open(Store(":memory:"))
    state = None
    for taken, found, areas, *_ in pictures:
        first = taken if first is None else first
        now = 1000 + taken - first
        while state is not None and now - state.time > TOLD:
            state = replace(state, time=state.time + TOLD)
            clock[0] += TOLD
            list(analyzer.rows(state, {}))
        clock[0] = 1_000_000 + now
        game.observe(now, window, found)
        values = {name: Value(plain(v.value), v.read_at, v.visible) for name, v in game.snapshot().items()}
        state = State(now, values, {name: Area(a.x, a.y, a.width, a.height, a.reason, a.scale) for name, a in areas.items()}, 2, 1.0, now, now)
        list(analyzer.rows(state, {}))
        shop, page = values.get("player_shop"), analyzer._page
        if shop is None or not shop.visible:
            continue
        value = shop.value
        shown = [one and (one["row"].name, one["row"].price, one["row"].per_bundle) for one in page["rows"]] if page["open"] else []
        seen.append(Picture(value["seller"], value["title"], value["scroll_position"], [_what(row) for row in value["rows"]], shown, page["own"]))
    analyzer.close()
    return seen


def shops(pictures: Iterable[Picture]) -> list[list[Picture]]:
    """The pictures of each shop, one after another: a seller or title that does not read joins the shop it stands in."""
    found: list[tuple[list[Picture], list[str | None]]] = []
    for one in pictures:
        said = one.seller, one.title
        if found and any(a and a == b for a, b in zip(found[-1][1], said)) and not any(a and b and a != b for a, b in zip(found[-1][1], said)):
            found[-1][0].append(one)
            found[-1][1][:] = [a or b for a, b in zip(found[-1][1], said)]
        else:
            found.append(([one], [*said]))
    return [shop for shop, _ in found]


def _against(rows: Sequence[tuple | None], page: dict[int, tuple]) -> bool:
    return any(row is not None and page.get(k, row) != row for k, row in enumerate(rows))


def pages(shop: Sequence[Picture]) -> list[int | None]:
    """Where the bar truly stood in each picture; None where only the rows could say it."""
    bars, found = [one.bar for one in shop], []
    read: dict[int, dict[int, tuple]] = {}  # what each page last showed
    for at, one in enumerate(shop):
        page = one.bar
        if page is None:
            before, after = (next((bar for bar in some if bar is not None), None) for some in (reversed(bars[:at]), bars[at:]))
            page = before if before == after and before is not None and not _against(one.rows, read[before]) else None
        if page is not None:
            read.setdefault(page, {}).update({k: row for k, row in enumerate(one.rows) if row is not None})
        found.append(page)
    return found


def count(shop: Sequence[Picture]) -> Counter[str]:
    found: Counter[str] = Counter()
    known, unnamed = pages(shop), all(one.seller is None for one in shop)
    read: dict[int, dict[int, tuple]] = {}
    for at, (one, page) in enumerate(zip(shop, known)):
        now = {k: row for k, row in enumerate(one.rows) if row is not None}
        if page is not None and (_against(one.rows, read.get(page, {})) or any(k >= len(one.rows) for k in read.get(page, {}))):
            read = {}  # the list changed
        fits = [some for some in read.values() if now and not _against(one.rows, some) and now.items() & some.items()]
        there = read.get(page, {}) if page is not None else fits[0] if len(fits) == 1 else {}
        for k, row in enumerate(one.rows):
            if row is not None:
                continue
            shown = one.shown[k] if k < len(one.shown) else None
            if shown is None:
                found[UNNAMED if unnamed else LOST] += k in there
            elif page is None:
                found[CANNOT_TELL] += 1
            else:
                later = next((next_.rows[k] for next_, its in zip(shop[at + 1:], known[at + 1:]) if its == page and k < len(next_.rows) and next_.rows[k] is not None), None)
                was = there.get(k, later)  # read there only while the page was not known: what it reads next says it
                found[CANNOT_TELL if was is None else KEPT if shown == was else WRONG] += 1
                found[CHANGED] += shown == was and later not in (None, shown)
        if page is not None:
            read.setdefault(page, {}).update(now)
    return found


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("folders", nargs="+", type=Path)
    parser.add_argument("--apart", type=int, default=0, help="count every shop of this number by itself")
    parser.add_argument("--font-set", default="windows", choices=("windows", "crossover"))
    given = parser.parse_args()
    counted, many = {title: Counter() for title in (OTHERS, APART, OWN)}, Counter()
    damaged: list[list[int]] = [[] for _ in given.folders]
    every = [shop for folder, its in zip(with_pictures(given.folders), damaged) for shop in shops(play(read(folder, given.font_set, its)))]
    for number, shop in enumerate(every, 1):
        title = OWN if any(one.own for one in shop) else APART if given.apart and number % given.apart == given.apart - 1 else OTHERS
        many[title] += 1
        counted[title] += count(shop)
    for title, found in counted.items():
        if many[title]:
            print(f"{title}: {many[title]}")
            for word in WORDS:
                print(f"  {found[word]:4} {word}")
    for line in left_out(damaged):
        print(line)


if __name__ == "__main__":
    main()
