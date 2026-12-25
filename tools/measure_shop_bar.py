"""How well the place of a player shop's scroll bar is read, by the quick rule alone (a whole thumb in plain sight) and with the rule that reads it through
an item's description (`leafpeek/builtin/shop_bar.py`). Work item 2026-12-25-player-shops-read-the-scroll-bar-through-an-item-description-that-lies-over-it.

**Real pictures.** Give it folders of whole pictures (PNG), which it looks through at any depth. For each folder, and for all together, it counts the
pictures with a player's shop, the places read by the quick rule and by both, and the pictures where the two differ. A damaged picture is counted and passed
over. It prints numbers, the given folders, file names and places, and nothing else of a picture; what it writes shows the bar's 25 columns alone. The folders
inside the given ones are numbered, since their names can be a shop's or a player's.

    --browser            the pictures came through a browser's screen sharing; without it they are LeafPeek's own captures
    --names "*-own.png"  only files with such names; can be given more than once
    --leave-out FOLDER   passes this folder over; can be given more than once
    --once               pictures with the same pixels of the bar count once, over all folders
    --list               names each picture that the two rules read differently, with its folder's number and both places
    --show-folders       writes the folders' names in place of their numbers: for your own eyes, not for a report
    --crops FOLDER       writes the bar of each of these pictures, with the new place marked beside it, for a look by eye. Not inside a repository
    --truth FILE         compares with known places: JSON, a file's name and its place for each. Where several pictures have the name, write as much of the
                         path before it as tells them apart ("first/000001.png"). The exit code is 1 when one is read otherwise

The exit code is 1 also when a place that the quick rule reads is another one with both.

**Made-up bars.** `--made N` draws N bars for each kind of cover: real descriptions' boxes, the same with the mouse's hand, solid covers, and another window's
bar under a box. The thumb is at any place. A third are the game's own pixels, and the others as Chrome on a Mac or on Windows sends them.

    python tools/measure_shop_bar.py FOLDER [FOLDER ...] [--font-set windows|crossover] [the options above]
    python tools/measure_shop_bar.py --made 60000
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from collections import Counter
from collections.abc import Iterable
from multiprocessing import Pool
from pathlib import Path
from typing import NamedTuple

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]  # this tree's leafpeek, whichever Python runs it, and the tests' real boxes

from leafpeek import extend  # noqa: E402
from leafpeek.builtin import player_shop, shop_bar, status_bar  # noqa: E402
from leafpeek.engine.analysis import analyse, corner, interface  # noqa: E402
from leafpeek.frames import pictures  # noqa: E402

DAMAGED, NO_SHOP, CUT_OFF = "damaged", "without a shop", "with a shop cut off at an edge"
SHORT = "short"  # said as the place of a list too short to scroll


class Read(NamedTuple):
    path: Path
    what: str | None  # why there is no bar, or None
    quick: int | str | None = None
    both: int | str | None = None
    seconds: float = 0.0  # what the slower rule took, where it was asked
    bar: np.ndarray | None = None


def read(job: tuple[Path, bool, str]) -> Read:
    """The bar in one picture, by each rule."""
    path, browser, font_set = job
    cv2.setNumThreads(1)
    pixels = pictures.read(path)
    if pixels is None:
        return Read(path, DAMAGED)
    areas = {}
    if analyse(pixels, (status_bar.EXTENSION, player_shop.EXTENSION), areas, browser=browser, font_set=font_set)["player_shop"].value is None:
        return Read(path, NO_SHOP)
    x, y = corner(areas["player_shop"])
    window = interface(pixels, areas["player_shop"])[max(0, y):y + 400, max(0, x):x + 512]
    left, top = player_shop.TRACK[0], player_shop.ARROWS[0]
    bar = window[top:top + shop_bar.HEIGHT, left:left + shop_bar.WIDTH].copy()
    if x < 0 or y < 0 or bar.shape != (shop_bar.HEIGHT, shop_bar.WIDTH, 3):
        return Read(path, CUT_OFF)
    with extend._reading_as(browser, font_set):
        quick, both, seconds = player_shop._in_plain_sight(window), player_shop._scrolled(window), 0.0
        if quick[0] is None:
            began = time.perf_counter()
            shop_bar.place(bar)
            seconds = time.perf_counter() - began
    return Read(path, None, *(SHORT if short else at for at, short in (quick, both)), seconds, bar)


def found(folder: Path, names: list[str], left_out: list[Path]) -> list[Path]:
    paths = {path for name in names for path in folder.rglob(name) if path.is_file()}
    return sorted(path for path in paths if not any(path.resolve().is_relative_to(other) for other in left_out))


def report(name: str, reads: Iterable[Read]) -> str:
    reads = list(reads)
    bars, why = [one for one in reads if one.what is None], Counter(one.what for one in reads)
    new = [one for one in bars if one.quick != one.both]
    changed = sum(one.quick is not None for one in new)
    return (f"{name}: {len(reads)} pictures, {', '.join(f'{why[what]} {what}' for what in (DAMAGED, NO_SHOP, CUT_OFF))}. Bars {len(bars)}: "
            f"read by the quick rule {sum(one.quick is not None for one in bars)}, by both {sum(one.both is not None for one in bars)}, "
            f"stay unread {sum(one.both is None for one in bars)}, read by the quick rule and changed {changed}")


def marked(one: Read) -> np.ndarray:
    """The bar as it is, and again with a red line on both sides of where the thumb is said to be, three times as large."""
    again = np.pad(one.bar, ((0, 0), (6, 6), (0, 0)), constant_values=255)
    if isinstance(one.both, int):
        top = shop_bar.BEGINS + one.both
        again[top:top + shop_bar.THUMB, [1, 2, -3, -2]] = (0, 0, 255)
    return np.concatenate([np.pad(one.bar, ((0, 0), (6, 6), (0, 0)), constant_values=255), again], axis=1).repeat(3, 0).repeat(3, 1)


def outside(folder: Path) -> Path:
    """The folder for the crops, which must not be in a repository."""
    folder = folder.expanduser().resolve()
    if any((parent / ".git").exists() for parent in (folder, *folder.parents)):
        raise SystemExit(f"{folder} is inside a repository: name a folder outside it")
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def once(reads: Iterable[Read]) -> list[Read]:
    """Those whose bar has pixels of its own; pictures without a bar stay."""
    seen, kept = set(), []
    for one in reads:
        key = None if one.bar is None else hashlib.sha256(one.bar.tobytes()).digest()
        if key is None or key not in seen:
            kept.append(one)
        seen.add(key)
    return kept


def known_places(file: Path, paths: list[Path]) -> dict[Path, int]:
    """The true places by picture. A name in the file stands for the one picture whose path ends with it."""
    named, places = {}, {}
    for path in paths:
        named.setdefault(path.name, []).append(path)
    for number, (name, place) in enumerate(json.loads(file.read_text(encoding="utf-8")).items(), 1):
        parts = Path(name).parts
        fit = [path for path in named.get(parts[-1] if parts else "", ()) if path.resolve().parts[-len(parts):] == parts]
        if len(fit) > 1:
            raise SystemExit(f"known place {number}, {parts[-1]}, fits {len(fit)} pictures: write more of its path in {file.name}")
        places |= {path: place for path in fit}
    return places


def measure_pictures(options: argparse.Namespace, crops: Path | None) -> int:
    left_out = [folder.expanduser().resolve() for folder in options.leave_out]
    given, taken = {}, set()
    for folder in options.folders:
        if not folder.is_dir():
            raise SystemExit(f"{folder} is not a folder")
        given[folder] = [path for path in found(folder, options.names or ["*.png"], left_out) if path.resolve() not in taken]
        taken |= {path.resolve() for path in given[folder]}
    jobs = [(path, options.browser, options.font_set) for paths in given.values() for path in paths]
    if not jobs:
        raise SystemExit("no pictures there")
    truth = known_places(options.truth, [path for path, *_ in jobs]) if options.truth else {}
    numbers = {folder: number for number, folder in enumerate(sorted({path.parent for path, *_ in jobs}), 1)}
    with Pool(options.at_once) as pool:
        reads = pool.map(read, jobs, chunksize=8)
    if options.once:
        reads = once(reads)
    folders = {path: folder for folder, paths in given.items() for path in paths}

    def name(path: Path) -> str:
        return path.relative_to(folders[path]).as_posix() if options.show_folders else f"folder {numbers[path.parent]}/{path.name}"

    for folder in given:
        print(report(str(folder), (one for one in reads if folders[one.path] == folder)))
    if len(given) > 1:
        print(report("together", reads))
    if slow := [one.seconds for one in reads if one.seconds]:
        print(f"the slower rule was asked {len(slow)} times and took {1000 * np.median(slow):.1f} ms in the middle, {1000 * max(slow):.1f} at most")
    new = [one for one in reads if one.quick != one.both]
    for number, one in enumerate(new, 1):
        if options.list:
            print(f"{number:4} {name(one.path)}: {one.quick} -> {one.both}")
        if crops:
            pictures.write(crops / f"{number:04}-{one.path.stem}-{one.quick}-to-{one.both}.png", marked(one))
    if crops:
        print(f"{len(new)} crops are in {crops}")
    wrong = [one for one in reads if one.both is not None and one.path in truth and (0 if one.both == SHORT else one.both) != truth[one.path]]
    if options.truth:
        print(f"of {sum(one.path in truth for one in reads)} known places {len(wrong)} are read otherwise"
              + "".join(f"\n     {name(one.path)}: {one.both}, truly {truth[one.path]}" for one in wrong))
    return 1 if wrong or any(one.quick is not None for one in new) else 0


# Made-up bars

BOX, HAND, SOLID, OTHER = "real boxes", "real boxes and the hand", "solid covers", "another window's bar under a box"


def made(job: tuple[str, int, int]) -> Counter:
    """So many bars with this kind of cover: right, not known and wrong, by the quick rule and by both."""
    import shop_bar as drawing  # tests/shop_bar.py

    kind, seed, many = job
    random, counts = np.random.default_rng([seed, len(kind)]), Counter()
    hands = [pictures.read(path, cv2.IMREAD_UNCHANGED) for path in sorted((Path(player_shop.pointer.FOLDER)).glob("*.png"))]
    for number in range(many):
        at = None if random.random() < 0.06 else int(random.integers(0, shop_bar.PLACES))
        bar = drawing.bar(at)
        if kind == OTHER:  # its side is as in the two windows of the recordings with the same thumb
            for column, colour in ([(24, (158, 123, 91))], [(23, (154, 120, 89)), (24, (255, 255, 255))])[number % 2]:
                bar[shop_bar.BEGINS:shop_bar.BEGINS + shop_bar.TRACK, column] = colour
        if kind != SOLID:
            box = list(drawing.BOXES)[int(random.integers(len(drawing.BOXES)))]
            size = drawing._box(box).shape
            bar = drawing.under(bar, box, int(random.integers(20 - size[1], 6)), int(random.integers(40 - size[0], 200)))
        if kind == HAND:
            form, near = hands[int(random.integers(len(hands)))], shop_bar.BEGINS + (at if at is not None else 90)
            top, left = int(np.clip(near + random.integers(-25, 20), 0, 200)), int(random.integers(-8, 16))
            part = bar[top:top + form.shape[0], max(0, left):left + form.shape[1]]
            over = form[:part.shape[0], max(0, -left):][:, :part.shape[1]]
            part[over[..., 3] > 0] = over[over[..., 3] > 0][:, :3]
        if kind == SOLID:
            height, width = int(random.integers(10, 240)), int(random.integers(6, 26))
            top, left = int(random.integers(0, 240 - height)), int(random.integers(0, 26 - width))
            coarse = random.integers(0, 256, (height // 6 + 1, width // 6 + 1, 3), np.uint8)
            bar[top:top + height, left:left + width] = coarse.repeat(6, 0).repeat(6, 1)[:height, :width]
        way = None if number % 3 == 0 else drawing.WAYS[1 + int(random.integers(len(drawing.WAYS) - 1))]
        seen = drawing.sent(bar, way, number)
        window = np.zeros((400, 512, 3), np.uint8)
        window[player_shop.ARROWS[0]:player_shop.ARROWS[0] + shop_bar.HEIGHT, player_shop.TRACK[0]:player_shop.TRACK[0] + shop_bar.WIDTH] = seen
        with extend._reading_as(way is not None, "windows"):
            answers = {"quick": player_shop._in_plain_sight(window), "both": player_shop._scrolled(window)}
        for rule, (place, short) in answers.items():
            true = None if kind == OTHER else at
            counts[rule, "right" if place == true and not short else "not known" if place is None else "WRONG"] += 1
    return counts


def measure_made(many: int, at_once: int) -> int:
    parts, wrong = 24, 0
    with Pool(at_once) as pool:
        for kind in (BOX, HAND, SOLID, OTHER):
            counts = sum(pool.map(made, [(kind, seed, many // parts) for seed in range(parts)], chunksize=1), Counter())
            wrong += counts["both", "WRONG"]
            print(f"{kind}: " + "; ".join(f"{said} right {counts[rule, 'right']}, not known {counts[rule, 'not known']}, wrong {counts[rule, 'WRONG']}"
                                          for rule, said in (("quick", "the quick rule"), ("both", "both"))), flush=True)
    return 1 if wrong else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folders", type=Path, nargs="*")
    parser.add_argument("--browser", action="store_true", help="the pictures came through a browser's screen sharing")
    parser.add_argument("--font-set", choices=("windows", "crossover"), default="windows", help="the letters of the computer the game runs on")
    parser.add_argument("--names", action="append", help="only files with such names, such as *-own.png")
    parser.add_argument("--leave-out", type=Path, action="append", default=[], metavar="FOLDER", help="pass this folder over")
    parser.add_argument("--once", action="store_true", help="count pictures with the same pixels of the bar once")
    parser.add_argument("--list", action="store_true", help="name each picture that the two rules read differently")
    parser.add_argument("--show-folders", action="store_true", help="write the folders' names in place of their numbers. They can hold a shop's or a player's name, so do not pass such a list on")
    parser.add_argument("--crops", type=Path, metavar="FOLDER", help="write the bar of each of these pictures there, outside any repository")
    parser.add_argument("--truth", type=Path, metavar="FILE", help="JSON with the true place for each file name, with as much of its path as tells it from others")
    parser.add_argument("--made", type=int, metavar="N", help="measure so many made-up bars of each kind instead")
    parser.add_argument("--at-once", type=int, default=max(1, min(6, (os.cpu_count() or 2) - 1)), metavar="N", help="how many pictures are read at the same time")
    options = parser.parse_args()
    sys.stdout.reconfigure(errors="backslashreplace")  # a file's name may have letters that the output cannot show, as in a Windows terminal
    if options.made:
        return measure_made(options.made, options.at_once)
    if not options.folders:
        parser.error("give a folder, or --made N")
    return measure_pictures(options, outside(options.crops) if options.crops else None)


if __name__ == "__main__":
    raise SystemExit(main())
