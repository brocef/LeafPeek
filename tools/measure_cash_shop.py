"""What LeafPeek sees of the Cash Shop in recordings, picture by picture, and whether the world stays known (design section 7.4).

    python tools/measure_cash_shop.py [--world NAME] RECORDING...

Each RECORDING is the name of a recording in the data folder, or its folder. One line for each picture: its number, the seconds since the first one, its
average brightness, the score of each of the shop's four marks (-- at a size where they are not looked for), whether they make the Cash Shop, the screen before play that
it shows, whether it has the status bar, and the world after it. A recording of play alone names no world, so with --world that one is filled in at the first
picture with a status bar, which says so: only then can it be seen whether it stays. It is filled in once, and never after a world was known. At the end: each mark's lowest score where the shop was found and its highest elsewhere, and which screens before play
the recording has at 2560 x 1440. The recordings are only read, and nothing else read from the game is printed."""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
from threading import Event as Stop

from leafpeek import Engine, Replay
from leafpeek.builtin import before_play, cash_shop, world_channel
from leafpeek.frames import data


def measure(folder: Path, world: str | None) -> None:
    frames = Replay(folder)
    engine = Engine(frames=frames)
    frames.open()
    where, first, number, filled = engine._whereabouts, None, 0, False
    shop: list[list[float]] = []
    others: list[list[float]] = []
    screens: Counter[str] = Counter()
    print(f"{folder.name}\n{'no.':>5} {'seconds':>8} {'light':>6}  {'  '.join(cash_shop.NAMES)}  shop  screen      bar  world")
    while (seen := frames.next(Stop())) is not None:
        engine.process(seen)
        if seen.pixels is None:
            continue
        number, first = number + 1, seen.time if first is None else first
        bar = "level_badge" in engine.state.areas()
        given = world is not None and bar and not filled and where.server is None
        if given:
            where.server = world
        filled = filled or where.server is not None
        scores, found = cash_shop.scores(seen.pixels), cash_shop.in_sight(seen.pixels)
        book = before_play.book_at(seen.pixels)
        screen = "-" if book is None else world_channel.read(book).screen or "unread sign"
        if scores is not None:
            (shop if found else others).append(scores)
            screens[screen] += book is not None
        shown = "  ".join(f"{'--' if scores is None else format(scores[at], '.3f'):>{len(name)}}" for at, name in enumerate(cash_shop.NAMES))
        print(f"{number:5} {seen.time - first:8.2f} {seen.pixels.mean():6.1f}  {shown}  {'yes ' if found else 'no  '}  {screen:11} {'yes' if bar else 'no '}  {where.server or 'unknown'}{' (filled in)' if given else ''}")
    print(f"the Cash Shop in {len(shop)} of {number} pictures")
    for name, rows, which in (("lowest in them", shop, min), ("highest in the other ones at 2560 x 1440", others, max)):
        if rows:
            print(f"  {name}: " + ", ".join(f"{mark} {which(row[at] for row in rows):.3f}" for at, mark in enumerate(cash_shop.NAMES)))
    if others:
        ranked = [max(sorted(row, reverse=True)[at] for row in others) for at in range(3)]
        print("  in one other picture, the best, second and third best at the most: " + ", ".join(f"{score:.3f}" for score in ranked))
    print("  screens before play at 2560 x 1440: " + (", ".join(f"{name} {count}" for name, count in screens.items() if count) or "none") + "\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--world", help="the world to fill in at the first picture with a status bar")
    parser.add_argument("recordings", nargs="+", metavar="RECORDING")
    given = parser.parse_args(argv)
    for name in given.recordings:
        measure(Path(data.recording_path(name)), given.world)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
