"""Writes Python's answers for which parts of a picture may be shown to somebody else (leafpeek/host/showable.py), on pictures made as its tests make
them. Rust has to give the same (`leafpeek-dev showable rust/books/showable.jsonl --pictures <the book's folder>`).

    python tools/answers_showable.py write            rust/books/showable.jsonl, and its pictures in rust/books/showable
    python tools/answers_showable.py check            whether Python still gives the answers of the book; writes nothing
    python tools/answers_showable.py more N FOLDER    N more pictures made by chance, and their book, into a folder that is not kept
    python tools/answers_showable.py kept FOLDER      the owner's pictures of browsers' shares, as a book with their paths, into a folder outside the repository.
                                                      Pictures and book may hold other players' names: nothing of them is printed

Which pieces of a panel lie in plain view is told by another part (leafpeek/host/plain_view.py), which has its own book. Here one small place stands for them."""

from __future__ import annotations

import argparse
import json
import random
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any
from unittest import mock

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tests"), str(ROOT)]  # its tests' pictures, whose `conftest` is meant and not the one at the top, and this tree's LeafPeek

import test_showable as pictures_of  # noqa: E402

import leafpeek  # noqa: E402
from leafpeek.builtin import status_bar  # noqa: E402
from leafpeek.frames import data, pictures  # noqa: E402
from leafpeek.host import plain_view, showable  # noqa: E402

FOLDER = ROOT / "rust" / "books" / "showable"
BOOK = FOLDER.with_suffix(".jsonl")
SMALLEST = (cv2.IMWRITE_PNG_COMPRESSION, 9, cv2.IMWRITE_PNG_FILTER, cv2.IMWRITE_PNG_FILTER_PAETH)
SMALL = (800, 460)  # as small as holds the status bar and a player's shop
WAYS = [(system, size) for system in pictures_of.SENDERS for size in pictures_of.SIZES]
WINDOWS = {"shop": pictures_of.a_shop, "games": pictures_of.the_games_shop, "inventory": pictures_of.an_inventory}


def answer(pixels: np.ndarray, letters: str) -> Any:
    with mock.patch.object(plain_view, "pieces", lambda whole, name, place: [(place.x, place.y, 30, 10)]):
        found = showable.showable(pixels, letters)
    return None if found is None else {"shown": [list(part) for part in found.shown], "hidden": sorted(map(list, found.hidden))}


def without_the_bar(pixels: np.ndarray) -> np.ndarray:
    x, y = status_bar.expected_place(pixels.shape)
    for left, top, width, height in status_bar.LABELS.values():
        pixels[max(0, y + top - 2):y + top + height + 2, max(0, x + left - 2):max(0, x + left + width + 2)] = 90
    return pixels


def without_its_marks(window: np.ndarray, *parts: tuple[int, int, int, int]) -> np.ndarray:
    for x, y, width, height in parts:
        window[y:y + height, x:x + width] = (247, 246, 245)
    return window


def made() -> Iterator[tuple[str, np.ndarray]]:
    """Each decision once, in small pictures, by turns in each way in which a picture comes; the doubled ones are larger, so there are fewer."""
    game, described, sent = pictures_of.game, pictures_of.described, pictures_of.sent
    shop, games, inventory = WINDOWS.values()
    coin, arrow = showable.SHOP_COIN, (204, 154, 25, 13)
    tabs = (0, 92, 461, 11)
    cases = {
        "nothing": game(size=SMALL), "shop": game((shop(), (20, 20)), size=SMALL), "shop-cut": game((shop(), (-60, 30)), size=SMALL), "shop-top": game((shop(), (30, -14)), size=SMALL),
        "games": game((games(), (20, 20)), size=SMALL), "inventory": game((inventory(), (200, 60)), size=SMALL),
        "no-coin": game((without_its_marks(shop(), coin), (20, 20)), size=SMALL), "no-arrow": game((without_its_marks(shop(), arrow), (20, 20)), size=SMALL),
        "no-arrows": game((without_its_marks(shop(), arrow, (204, 380, 25, 13)), (20, 20)), size=SMALL), "no-tabs": game((without_its_marks(games(), tabs), (20, 20)), size=SMALL),
        "maker": described(game((games(), (20, 20)), size=SMALL), (60, 150)), "no-maker": described(game((inventory(), (200, 60)), size=SMALL), (150, 150), None),
        "no-dot": described(game((games(), (20, 20)), size=SMALL), (80, 110)), "no-bar": without_the_bar(game((shop(), (20, 20)), size=SMALL)),
    }
    cases["no-dot"][110:119, 80:92] = (200, 200, 200)
    for number, (name, pixels) in enumerate(cases.items()):
        way = (list(pictures_of.SENDERS)[number % 2], "normal")
        yield f"{name}-{way[0]}", sent(pixels, way)
        if name in ("shop", "games", "maker", "no-dot"):
            other = (list(pictures_of.SENDERS)[(number + 1) % 2], "normal")
            yield f"{name}-{other[0]}", sent(pixels, other)
    for name, way in (("shop", ("windows", "double")), ("no-bar", ("mac", "double, a row off"))):  # only a picture of 1440 rows or more is looked at as a doubled one
        high = game((shop(), (10, 200)), size=(800, 720))
        yield f"{name}-double-{way[0]}", sent(without_the_bar(high) if name == "no-bar" else high, way)
    for size in ((1, 1), (4, 4), (48, 64)):
        yield f"noise-{size[0]}", np.random.default_rng(1).integers(0, 255, (*size, 3), np.uint8)


def by_chance(count: int) -> Iterator[tuple[str, np.ndarray]]:
    chance = random.Random(1)
    for number in range(count):
        size = chance.choice(((1280, 720), (1024, 768), (900, 600)))
        windows = [(chance.choice(list(WINDOWS.values()))(), (chance.randrange(-150, size[0] - 150), chance.randrange(-60, size[1] - 150))) for _ in range(chance.randrange(4))]
        pixels = pictures_of.game(*windows, size=size)
        for _ in range(chance.randrange(3)):
            at = chance.randrange(40, size[0] - 300), chance.randrange(40, size[1] - 200)
            pictures_of.described(pixels, at, chance.choice((None, pictures_of.ONE)))
            if chance.random() < 0.3:
                pixels[at[1]:at[1] + 9, at[0]:at[0] + 12] = (200, 200, 200)
        if chance.random() < 0.2:
            without_the_bar(pixels)
        yield f"{number:04}", pictures_of.sent(pixels, chance.choice(WAYS))


def line(what: Any) -> str:
    return json.dumps(what, separators=(",", ":")) + "\n"


def lines(named: Iterator[tuple[str, np.ndarray, str]]) -> Iterator[str]:
    yield line({"book": "showable", "format": 1, "leafpeek": leafpeek.__version__})
    for name, pixels, letters in named:
        yield line({"function": "showable", "case": name, "arguments": {"picture": name, "letters": letters}, "answer": answer(pixels, letters)})


def written(cases: Iterator[tuple[str, np.ndarray]], folder: Path) -> Iterator[tuple[str, np.ndarray, str]]:
    folder.mkdir(parents=True, exist_ok=True)
    for name, pixels in cases:
        cv2.imwrite(str(folder / f"{name}.png"), pixels, SMALLEST)
        yield f"{name}.png", pixels, "windows" if "windows" in name else "crossover"


def of_the_book() -> Iterator[tuple[str, np.ndarray, str]]:
    for one in BOOK.read_text(encoding="ascii").splitlines()[1:]:
        given = json.loads(one)["arguments"]
        yield given["picture"], pictures.read(str(FOLDER / given["picture"])), given["letters"]


def kept() -> Iterator[tuple[str, np.ndarray, str]]:
    root = data.leafpeek_folder() / "browser-check"
    for folder, letters, step in pictures_of.SETS:
        for path in sorted((root / folder).rglob("*.png"))[::step]:
            if (pixels := pictures.read(str(path))) is not None:
                yield str(path), pixels, letters


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("what", choices=("write", "check", "more", "kept"))
    parser.add_argument("rest", nargs="*")
    given = parser.parse_args()
    if given.what == "write":
        BOOK.write_text("".join(lines(written(made(), FOLDER))), encoding="ascii", newline="\n")
    elif given.what == "check":
        same = "".join(lines(of_the_book())) == BOOK.read_text(encoding="ascii")
        print("Python gives the book's answers" if same else "Python gives other answers than the book")
        return 0 if same else 1
    else:
        folder = Path(given.rest[-1]).resolve()
        if ROOT in folder.parents:
            parser.error("the folder must be outside the repository")
        folder.mkdir(parents=True, exist_ok=True)
        cases = written(by_chance(int(given.rest[0])), folder) if given.what == "more" else kept()
        (folder / "showable.jsonl").write_text("".join(lines(cases)), encoding="ascii", newline="\n")
        print(f"{sum(1 for _ in (folder / 'showable.jsonl').open()) - 1} pictures")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
