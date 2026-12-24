"""What the Market Analyzer tells of the hovers in a folder of a browser's pictures, counted by its reasons (work item
2026-12-23-leafpeek-says-what-it-is-reading-now-and-exactly-which-part-of-it-cannot-be-read-and-why-on-the-web-page-and).

Give it one or more folders of whole pictures (PNG) as a browser shared them, in the order of their names; each folder begins anew. A picture's time is its file's.
Each is read as the engine reads a browser's picture and goes through the plugin, with a database in memory. With `--times 2` each picture is seen twice, 0.15
seconds apart, as if the mouse had rested a little longer.

A hover is one item over the same rows, for as many pictures as show it. Only pieces that need a check are counted, in other players' shops and in the player's own
apart. It prints how many hovers ended with each reason (`under_mouse.WORDS`; "no reason" where nothing was said), and how many checks were made, also those that
came while the next item was under the mouse, which are told of no hover. **No seller, title or character's name, and no item, is ever printed**, and nothing is written.

    .venv/bin/python tools/count_hovers.py FOLDER [FOLDER ...] [--times 2] [--font-set windows|crossover]

In a Git worktree, put `PYTHONPATH=<worktree>` before the main tree's Python.
"""

from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any
from unittest import mock

import cv2

from leafpeek.builtin import descriptions, minimap, player_shop, status_bar
from leafpeek.engine.analysis import analyse
from leafpeek.engine.state import GameState
from leafpeek.host.plugins import plain, unread_for_plugins
from leafpeek.plugin import Area, State, Unread, Value
from leafpeek.plugins.market_analyzer.hovers import KEPT, Tie
from leafpeek.plugins.market_analyzer.main import Analyzer
from leafpeek.plugins.market_analyzer.store import Store

EXTENSIONS = (status_bar.EXTENSION, minimap.EXTENSION, player_shop.EXTENSION, descriptions.EXTENSION)
AGAIN = 0.15  # seconds between two looks at one picture
NO_REASON = "no reason"
Read = tuple  # a picture's time, its readings and their areas, and the parts that did not read, where they are known


class Hovers:
    """Counts what is told, state by state."""

    def __init__(self) -> None:
        self.ended: Counter[tuple[bool, str]] = Counter()  # by whether the shop is the player's own, and the reason
        self.checks = 0
        self._item: Any = None
        self._was: tuple[bool, str] | None = None

    def take(self, analyzer: Analyzer, state: State) -> None:
        list(analyzer.rows(state, {}))
        item, why = analyzer._places.shown, analyzer._under.why
        if item is None:
            if self._was is not None and analyzer._under.last == self._item and why == KEPT:
                self._was = self._was[0], KEPT  # made as the mouse left
            return
        if item != self._item:
            self.end()
            self._item = item
        if item[0].needs_check:
            self._was = analyzer._page["own"], why or NO_REASON

    def end(self) -> None:
        if self._was is not None:
            self.ended[self._was] += 1
        self._item = self._was = None


def read(folder: Path, font_set: str) -> Iterable[Read]:
    for path in sorted(folder.glob("*.png")):
        pixels = cv2.imread(str(path))
        if pixels is None:
            raise SystemExit("one of the files is not a picture")
        areas: dict[str, Any] = {}
        unread: list[Any] = []
        yield path.stat().st_mtime, analyse(pixels, EXTENSIONS, areas, browser=True, font_set=font_set, unread=unread), areas, unread


def play(pictures: Iterable[Read], times: int, counted: Hovers) -> None:
    """Shows one folder's pictures to a plugin of its own."""
    clock = [0.0]
    analyzer, game, window = Analyzer(clock=lambda: clock[0]), GameState(EXTENSIONS), mock.MagicMock(id=1)
    analyzer.open(Store(":memory:"))
    look = analyzer._places.look

    def looked(*given: Any) -> list[Tie]:
        ties = look(*given)
        counted.checks += sum(tie.fits for tie in ties)
        return ties

    analyzer._places.look = looked
    first = None
    for taken, found, areas, *more in pictures:
        unread = tuple(map(Unread.of, unread_for_plugins(more[0]))) if more else ()
        first = taken if first is None else first
        for again in range(times):
            now = 1000 + taken - first + again * AGAIN
            clock[0] = 1_000_000 + now
            game.observe(now, window, found)
            counted.take(analyzer, State(now, {name: Value(plain(v.value), v.read_at, v.visible) for name, v in game.snapshot().items()},
                                         {name: Area(a.x, a.y, a.width, a.height, a.reason, a.scale) for name, a in areas.items()}, 2, 1.0, now, now, unread))
    counted.end()
    analyzer.close()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("folders", nargs="+", type=Path)
    parser.add_argument("--times", type=int, default=1)
    parser.add_argument("--font-set", default="windows", choices=("windows", "crossover"))
    given = parser.parse_args()
    counted = Hovers()
    for folder in given.folders:
        play(read(folder, given.font_set), given.times, counted)
    for own, title in ((False, "In other players' shops"), (True, "In the player's own shop")):
        reasons = {why: n for (whose, why), n in counted.ended.items() if whose is own}
        print(f"{title}: {sum(reasons.values())} hovers of a piece that needs a check")
        for why, n in sorted(reasons.items(), key=lambda one: (-one[1], one[0])):
            print(f"  {n:4} {why}")
    print(f"Hovers that made a check: {counted.checks}")


if __name__ == "__main__":
    main()
