"""Writes Python's answers for which parts of a picture may be shown to somebody else (leafpeek/host/showable.py), on pictures made as its tests make
them. Rust has to give the same (`leafpeek-dev showable rust/books/showable.jsonl --pictures <the book's folder>`).

    python tools/answers_showable.py write            rust/books/showable.jsonl, and its pictures in rust/books/showable
    python tools/answers_showable.py check            whether Python still gives the answers of the book; writes nothing
    python tools/answers_showable.py more N FOLDER    N more pictures made by chance, and their book, into a folder that is not kept
    python tools/answers_showable.py limits N FOLDER  the same with coins, arrows, tabs and boxes that are about as far from the right ones as they may be
    python tools/answers_showable.py kept PROGRAM [N] compares leafpeek-dev, which is PROGRAM, with Python on the owner's pictures of browsers' shares, with N times as many as the tests take.
                                                      It writes nothing and prints counts alone

Which pieces of a panel lie in plain view is told by another part (leafpeek/host/plain_view.py), which has its own book. Here one small place
stands for them, but in the cases of the function `page`: these go the whole way from a page's bytes to its answer."""

from __future__ import annotations

import argparse
import itertools
import json
import logging
import math
import random
import subprocess
import sys
import tempfile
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
from leafpeek.builtin import descriptions, player_shop, shop, status_bar  # noqa: E402
from leafpeek.frames import data, pictures  # noqa: E402
from leafpeek.host import in_browser, plain_view, showable  # noqa: E402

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
    players, games, inventory = WINDOWS.values()
    coin, arrow = showable.SHOP_COIN, (204, 154, 25, 13)
    tabs = (0, 92, 461, 11)
    cases = {
        "nothing": game(size=SMALL), "shop": game((players(), (20, 20)), size=SMALL), "shop-cut": game((players(), (-60, 30)), size=SMALL), "shop-top": game((players(), (30, -14)), size=SMALL),
        "games": game((games(), (20, 20)), size=SMALL), "inventory": game((inventory(), (200, 60)), size=SMALL),
        "no-coin": game((without_its_marks(players(), coin), (20, 20)), size=SMALL), "no-arrow": game((without_its_marks(players(), arrow), (20, 20)), size=SMALL),
        "no-arrows": game((without_its_marks(players(), arrow, (204, 380, 25, 13)), (20, 20)), size=SMALL), "no-tabs": game((without_its_marks(games(), tabs), (20, 20)), size=SMALL),
        "maker": described(game((games(), (20, 20)), size=SMALL), (60, 150)), "no-maker": described(game((inventory(), (200, 60)), size=SMALL), (150, 150), None),
        "no-dot": described(game((games(), (20, 20)), size=SMALL), (80, 110)), "no-bar": without_the_bar(game((players(), (20, 20)), size=SMALL)),
    }
    cases["no-dot"][110:119, 80:92] = (200, 200, 200)
    for number, (name, pixels) in enumerate(cases.items()):
        way = (list(pictures_of.SENDERS)[number % 2], "normal")
        yield f"{name}-{way[0]}", sent(pixels, way)
        if name in ("shop", "games", "maker", "no-dot"):
            other = (list(pictures_of.SENDERS)[(number + 1) % 2], "normal")
            yield f"{name}-{other[0]}", sent(pixels, other)
    for name, way in (("shop", ("windows", "double")), ("no-bar", ("mac", "double, a row off"))):  # only a picture of 1440 rows or more is looked at as a doubled one
        high = game((players(), (10, 200)), size=(800, 720))
        yield f"{name}-double-{way[0]}", sent(without_the_bar(high) if name == "no-bar" else high, way)
    for size in ((1, 1), (4, 4), (48, 64)):
        yield f"noise-{size[0]}", np.random.default_rng(1).integers(0, 255, (*size, 3), np.uint8)


PLATES, CHAT = ((430, 60, 90, 14), (470, 330, 90, 14), (150, 170, 90, 14)), (0, 400, 200, 13)  # players' names under their feet, the last over a shop's row at normal size; and a line of the chat, over a row


def with_names(names: int, size: tuple[int, int], shop_at: tuple[int, int], inventory_at: tuple[int, int], box_at: tuple[int, int]) -> np.ndarray:
    """All that can hold another player's name at once: a player's shop with its title and seller, plates with names, the chat, the maker of the item under the mouse, and the character's own."""
    pixels = pictures_of.game((WINDOWS["shop"](names), shop_at), (WINDOWS["inventory"](), inventory_at), size=size, names=names)
    for x, y, width, height in PLATES:
        pixels[y:y + height, x:x + width] = 40
        pictures_of.write(pixels, (x + 4, y + 2, width - 8, height - 4), names)
    pictures_of.write(pixels, CHAT, names)
    return pictures_of.described(pixels, box_at, names)


def with_and_with_others() -> Iterator[tuple[str, np.ndarray]]:
    """Pictures that differ in the names alone: what is shown of the two has to be the same, pixel for pixel."""
    for names in (pictures_of.ONE, pictures_of.OTHER):
        yield f"names-{names}-windows", pictures_of.sent(with_names(names, SMALL, (20, 20), (560, 60), (500, 180)), ("windows", "normal"))
        yield f"names-double-{names}-mac", pictures_of.sent(with_names(names, (800, 720), (10, 200), (560, 300), (520, 420)), ("mac", "double"))


# What a page asks for, one after the other: a picture by its name, or a call of `BrowserReader`; "refused" is a picture that is none. After each comes the call "showable"
ASKED = {
    "all the names": ("Google Chrome 159 on Win32", ["names-1-windows", "names-double-1-mac", "again", "names-2-windows", "refused", "again", "names-double-2-mac", "share_over", "again"]),
    "the shop is moved": ("Google Chrome 159 on MacIntel", ["share_over", "shop-windows", "shop-top-windows", "step", "shop-windows", "noise-48"]),
}


def of_a_page(browser: str, steps: list[str], folder: Path) -> list[Any]:
    """The whole way from what a page's worker gives, a picture's bytes, to what it is told of it (leafpeek/host/in_browser.py)."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as own:
        reader = in_browser.BrowserReader(own, lambda how, line: None)
        try:
            reader.shared_from(browser, "window")
            told = []
            for step in steps:
                if step == "refused":
                    reader.picture(bytes(7), 1, 2)
                elif step in ("again", "share_over", "step"):
                    getattr(reader, step)()
                else:
                    pixels = pictures.read(str(folder / f"{step}.png"))
                    reader.picture(cv2.cvtColor(pixels, cv2.COLOR_BGR2RGBA).tobytes(), pixels.shape[1], pixels.shape[0])
                found = json.loads(reader.showable())
                told.append(found and {**found, "hidden": sorted(found["hidden"])})
            return told
        finally:
            reader.close()


def with_difference(look: np.ndarray, total: int) -> np.ndarray:
    """The picture with some values changed, so that the squares of the differences add up to `total` exactly."""
    changed = look.astype(int).reshape(-1)
    for n, value in enumerate(changed.tolist()):
        step = min(math.isqrt(total), 100)
        changed[n], total = value + (step if value < 128 else -step), total - step * step
    assert total == 0
    return changed.reshape(look.shape).astype(np.uint8)


def with_pieces(size: tuple[int, int], *pieces: tuple[np.ndarray, tuple[int, int]], ground: int = 200) -> np.ndarray:
    """A picture of one grey, too light for a description's box, with these pieces, each at its column and row."""
    pixels = np.full((size[1], size[0], 3), ground, np.uint8)
    for piece, at in pieces:
        pictures_of.paste(pixels, piece, at)
    return pixels


INK_OF_A_BOX = (93, 46, 45)  # a colour that a description's box can have


def with_a_dot(pixels: np.ndarray, left: int, first: int) -> np.ndarray:
    """As much of a description's box as it is found by: its name would begin in this row."""
    pixels[first:first + 45, left:left + 20] = INK_OF_A_BOX  # its left margin is looked at too
    pixels[first + 2:first + 7, left + 3:left + 8][descriptions.DOT_SHAPE] = descriptions.DOT
    return pixels


def at_limits() -> Iterator[tuple[str, np.ndarray]]:
    """Each rule on both sides of its limit, one step away from it, in pictures as small as show it."""
    coin, other = showable._coin_pictures()
    upper, lower = player_shop._arrows()[0]
    (left, *_), (first, second) = player_shop.TRACK, player_shop.ARROWS
    apart, (high, wide, _) = second - first, upper.shape
    near, over = showable.NEAR_ARROW * upper.size, showable.NEAR_ARROW * upper.size + 1

    # The window that is read, and one by both arrows that is so many pixels away: up to 2 it is the same one
    for x, y in ((2, 0), (3, 0), (0, 2), (0, 3), (-2, -2), (0, -3)):
        at = 20 + left - player_shop.COIN[0] + x, 20 + first - player_shop.COIN[1] + y
        yield f"same-window-{x}-{y}", with_pieces((160, 300), (coin, (20, 20)), (upper, at), (lower, (at[0], at[1] + apart)))
    # A doubled interface is looked for from 1440 rows on
    for size in ((60, 1439), (60, 1440), (61, 1441)):
        yield f"rows-{size[1]}", with_pieces(size, (coin.repeat(2, 0).repeat(2, 1), (11, 30)))
    # The second mark of a player's shop: one arrow
    for name, total in (("near", near), ("over", over)):
        yield f"one-arrow-{name}", with_pieces((140, 60), (coin, (10, 7)), (with_difference(upper, total), (10 + left - player_shop.COIN[0], 7 + first - player_shop.COIN[1])))
    # That of the game's shop: four tabs, each a single pixel, of which the last is so far from its colour
    for name, count, off in (("four", 4, 0), ("three", 3, 0), ("near", 4, showable.NEAR_TAB), ("over", 4, showable.NEAR_TAB + 1)):
        pixels = with_pieces((339, 45), (other, (shop.COIN[0] - shop.ALL, shop.COIN[1] - 60)), ground=250)  # it begins with the column of the first tab
        for n, x in enumerate((shop.ALL, shop.BUY_BACK, *shop.TABS.values())[:count]):
            pixels[shop.TAB_ROW - 60, x - shop.ALL] = np.array(shop.NOT_CHOSEN) - (off if n == 3 else 0)
        yield f"tabs-{name}", pixels
    # Both arrows, in a picture just large enough, and one row or column too small; and each as far from its look as it may be
    whole = with_pieces((wide, apart + high), (upper, (0, 0)), (lower, (0, apart)))
    yield from (("arrows", whole), ("arrows-low", whole[:-1]), ("arrows-narrow", whole[:, :-1]))
    for name, one, two in (("near", near, near), ("upper-over", over, 0), ("lower-over", 0, over)):
        yield f"arrows-{name}", with_pieces((60, 260), (with_difference(upper, one), (9, 5)), (with_difference(lower, two), (9, 5 + apart)))
    yield "arrows-upper", with_pieces((60, 260), (upper, (9, 5)))
    yield "arrows-lower", with_pieces((60, 260), (lower, (9, 5 + apart)))
    # A coin in a picture as large as it is, and too small: not a clear one, by which the shop would be read, but one a little nearer than ANY_COIN. Then that and one a little farther. OpenCV
    # rounds its sums, so none is exactly as far
    unclear = with_difference(coin, 995 * coin.size)
    yield from (("coin", unclear), ("coin-low", unclear[:9]), ("coin-narrow", unclear[:, :7]))
    for off in (995, 1005):
        yield f"coin-{off}", with_pieces((60, 60), (with_difference(coin, off * coin.size), (20, 20)))
    # A coin between that of a player's shop and that of the game's own: a little nearer to the one, and to the other. The second lies 2 columns and 2 rows into the first, so all that tells them
    # apart is the first one's upper and left edge, and the second one's right end
    for name, from_first, from_second in (("players", 180, 190), ("games", 190, 180)):
        both = with_pieces((60, 60), (other, (22, 22)))
        both[20:38, 20:34] = coin
        for part, look, whole, (x, y), wanted in ((np.s_[20:22, 20:34], coin[:2], coin, (20, 20), from_first), (np.s_[22:38, 34:39], other[:, 12:], other, (22, 22), from_second)):
            now = ((both[y:y + whole.shape[0], x:x + whole.shape[1]].astype(int) - whole) ** 2).sum()  # of this one alone, what is changed counts
            both[part] = with_difference(look, int(wanted * whole.size - now))
        yield f"coin-nearer-{name}", both
    # The place of the maker's line above a box: how many of its 3,888 pixels, or of 3,600 where the picture's edge cuts it, have the box's colours. 540 of 3,600 are NO_BOX itself
    x, y, across, down = showable.MAKER_LOOK
    for count, width in ((583, 300), (584, 300), (539, 30 + x + 200), (540, 30 + x + 200)):
        pixels = with_a_dot(with_pieces((width, 120)), 30, 60)
        look = pixels[60 + y:60 + y + down, 30 + x:30 + x + across]
        its = np.zeros(look.shape[:2], bool)
        its.reshape(-1)[:count] = True
        look[its] = INK_OF_A_BOX
        yield f"maker-{count}", pixels
    yield "maker-top", with_a_dot(with_pieces((300, 60)), 30, 10)  # all of its place is above the picture
    # A box that is known by its white line alone, so its name's row is not certain
    pixels, line = with_pieces((300, 280)), 240
    pixels[line, 30:30 + descriptions.WIDTH] = 255
    pixels[line + descriptions.STATS + descriptions.MARK[0], 30 + descriptions.MARK[1]:30 + descriptions.MARK[2]] = descriptions.CAN
    pixels[line + descriptions.JOB_ROWS[0]:line + descriptions.JOB_ROWS[1], 30:30 + descriptions.WIDTH] = descriptions.CAN
    yield "maker-line", pixels
    # A strip in the colours of a box over the game's shop, beside what the box that was found takes away: with STRIP outside it there is another box, with one column or row less there is none
    wide, high = showable.STRIP
    margin, above = showable.MAKER_MARGIN, showable.MAKER_ABOVE
    for name, less in (("strip", 0), ("less", 1)):
        for side, window, box in (("right", (-4, -5), (70, 180)), ("above", (-4, -5), (70, 180)), ("left", (3, 4), (110, 180)), ("below", (3, 70), (90, 0)), ("first", (287, 10), (0, 180))):
            pixels = with_pieces((window[0] + 461, window[1] + 376), (other, (window[0] + shop.COIN[0], window[1] + shop.COIN[1])), ground=250)
            for tab in (shop.ALL, shop.BUY_BACK, *shop.TABS.values()):
                pixels[window[1] + shop.TAB_ROW, window[0] + tab] = shop.NOT_CHOSEN
            with_a_dot(pixels, *box)
            ends = box[0] - margin, box[1] - above, box[0] + descriptions.WIDEST + margin, box[1] + showable.BOX_HEIGHT  # of what is taken away
            strip = {"right": (box[0] + 200, 200, ends[2] + wide - less, 200 + high), "above": (box[0], ends[1] - high + less, box[0] + 90, box[1] - 20),
                     "left": (ends[0] - wide + less, 200, box[0] + 9, 200 + high), "below": (box[0], 300, box[0] + 90, ends[3] + high - less),
                     "first": (window[0], 200, window[0] + wide + 1 - less, 200 + high)}[side]
            pixels[strip[1]:strip[3], strip[0]:strip[2]] = INK_OF_A_BOX
            yield f"{name}-{side}", pixels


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


def near_limits(count: int) -> Iterator[tuple[str, np.ndarray]]:
    """Coins, arrows, tabs and descriptions' boxes that are about as far from the right ones as they may be: each is mixed with noise of a strength around the limit."""
    chance, noise = random.Random(2), np.random.default_rng(2)
    coin, other = showable._coin_pictures()
    arrows = player_shop._arrows()

    def rough(piece: np.ndarray, squared: float) -> np.ndarray:
        return np.clip(np.rint(piece + noise.normal(0, squared ** 0.5, piece.shape)), 0, 255).astype(np.uint8)

    def put(pixels: np.ndarray, piece: np.ndarray, x: int, y: int) -> None:
        room = pixels[y:y + piece.shape[0], x:x + piece.shape[1]]
        room[:] = piece[:room.shape[0], :room.shape[1]]

    for number in range(count):
        if number % 2:  # small: a coin and arrows by themselves
            pixels = np.full((chance.randrange(12, 420), chance.randrange(12, 340), 3), 90, np.uint8)
            high, wide = pixels.shape[:2]
            x, y = chance.randrange(max(1, wide - 14)), chance.randrange(max(1, high - 18))
            for _ in range(chance.randrange(1, 4)):
                rows, columns = min(coin.shape[0], other.shape[0]), min(coin.shape[1], other.shape[1])
                share = chance.choice((0, 0.3, 0.45, 0.5, 0.55, 1))
                mixed = coin.astype(float)
                mixed[:rows, :columns] = (1 - share) * mixed[:rows, :columns] + share * other[:rows, :columns]
                put(pixels, rough(mixed, chance.choice((0, 400, 900, 1000, 1100, 1300))), min(wide - 1, x + chance.randrange(6)), min(high - 1, y + chance.randrange(6)))
            if high > 250 and wide > 30:
                x, y, pair = chance.randrange(wide - 25), chance.randrange(high - 239), chance.choice(arrows)
                for which, top in enumerate((y, y + player_shop.ARROWS[1] - player_shop.ARROWS[0])):
                    put(pixels, rough(pair[which], chance.choice((200, 380, 400, 420, 460))), x, top)
        else:  # a window whose second mark is rough, and a box of which a part is missing
            players = chance.random() < 0.5
            window = WINDOWS["shop" if players else "games"]()
            if players:
                for top in player_shop.ARROWS:
                    place = np.s_[top:top + 13, 204:229]
                    window[place] = rough(window[place], chance.choice((380, 400, 420, 460, 600)))
            else:
                for x in (*shop.TABS.values(), shop.ALL, shop.BUY_BACK):
                    if chance.random() < 0.7:
                        window[shop.TAB_ROW, x] = np.clip(window[shop.TAB_ROW, x].astype(int) + chance.choice((-41, -40, -39, 39, 40, 41)), 0, 255)
            pixels = pictures_of.game((window, (20, 20)), size=SMALL)
            if chance.random() < 0.6:
                at = chance.randrange(40, 500), chance.randrange(60, 250)
                pictures_of.described(pixels, at, chance.choice((None, pictures_of.ONE)))
                left, top, width, height = showable.MAKER_LOOK
                shown = round(width * chance.choice((0.1, 0.14, 0.15, 0.16, 0.2, 1)))
                row = at[1] + chance.choice((0, 10, 20, 30, 40)) + top
                pixels[max(0, row):max(0, row + height), at[0] + left + shown:at[0] + left + width] = 90
        yield f"limit-{number:04}", pixels


def line(what: Any) -> str:
    return json.dumps(what, separators=(",", ":")) + "\n"


def lines(named: Iterator[tuple[str, np.ndarray, str]]) -> Iterator[str]:
    yield line({"book": "showable", "format": 1, "leafpeek": leafpeek.__version__})
    for name, pixels, letters in named:
        yield line({"function": "showable", "case": name, "arguments": {"picture": name, "letters": letters}, "answer": answer(pixels, letters)})


def lines_of_the_book(named: Iterator[tuple[str, np.ndarray, str]]) -> Iterator[str]:
    """With those of a page, which gives the pictures that were written before."""
    yield from lines(named)
    for name in ("names-1-windows", "names-double-1-mac"):
        letters = "windows" if "windows" in name else "crossover"
        counted = by_count(pictures.read(str(FOLDER / f"{name}.png")), letters)
        yield line({"function": "counts", "case": name, "arguments": {"picture": f"{name}.png", "letters": letters}, "answer": counted})
    for case, (browser, steps) in ASKED.items():
        yield line({"function": "page", "case": case, "arguments": {"browser": browser, "steps": steps}, "answer": of_a_page(browser, steps, FOLDER)})


def written(cases: Iterator[tuple[str, np.ndarray]], folder: Path) -> Iterator[tuple[str, np.ndarray, str]]:
    folder.mkdir(parents=True, exist_ok=True)
    for name, pixels in cases:
        cv2.imwrite(str(folder / f"{name}.png"), pixels, SMALLEST)
        yield f"{name}.png", pixels, "windows" if "windows" in name else "crossover"


def of_the_book() -> Iterator[tuple[str, np.ndarray, str]]:
    for one in BOOK.read_text(encoding="ascii").splitlines()[1:]:
        if (case := json.loads(one))["function"] != "showable":
            continue
        given = case["arguments"]
        yield given["picture"], pictures.read(str(FOLDER / given["picture"])), given["letters"]


def by_count(pixels: np.ndarray, letters: str) -> dict[str, Any] | None:
    """What LeafPeek reads in the picture and in the two that a page makes of it for somebody else: numbers alone. `names`: how many it reads in each of the three. `read`: the other values of
    the whole picture; `lost`: those of them that the covered one does not have; `other`: those that it has otherwise, of which there must be none."""
    if (found := showable.showable(pixels, letters)) is None:
        return None
    alone, whole = pictures_of.covered(pixels, found)
    before, after = (pictures_of.by_piece(pictures_of.values(one, letters)) for one in (pixels, alone))
    return {"shown": len(found.shown), "hidden": len(found.hidden), "names": [pictures_of._names(one, letters) for one in (pixels, alone, whole)], "read": sum(value is not None for value in before.values()),
            "lost": sum(value is not None and after.get(one) is None for one, value in before.items()), "other": sum(value is not None and value != before.get(one) for one, value in after.items())}


def kept(program: str, every: int) -> int:
    """Compares Rust with Python on the owner's pictures. The book goes to the program through a pipe, and nothing is written. It holds the pictures' paths, places and counts, and what is
    printed is counts alone."""
    root, told, names, other = data.leafpeek_folder() / "browser-check", [line({"book": "showable", "format": 1})], [0, 0, 0], 0
    for folder, letters, step in pictures_of.SETS:
        paths = [str(path) for path in sorted((root / folder).glob("*.png"))[::max(1, step // every)] if pictures.read(str(path)) is not None]
        for path in paths:
            pixels, given = pictures.read(path), {"picture": path, "letters": letters}
            told.append(line({"function": "showable", "arguments": given, "answer": answer(pixels, letters)}))
            told.append(line({"function": "counts", "arguments": given, "answer": (counted := by_count(pixels, letters))}))
            if counted is not None:
                names, other = [one + more for one, more in zip(names, counted["names"])], other + counted["other"]
        browser = f"Google Chrome 159 on {'Win32' if letters == 'windows' else 'MacIntel'}"
        steps = [path.removesuffix(".png") for path in paths]
        told.append(line({"function": "page", "arguments": {"browser": browser, "steps": steps}, "answer": of_a_page(browser, steps, root)}))
    print(f"{sum('"counts"' in one for one in told)} pictures. Names that Python reads: {names[0]} in them, {names[1]} in the covered ones, {names[2]} in the nearly whole ones; values that read otherwise when covered: {other}", flush=True)
    done = subprocess.run([program, "showable", "/dev/stdin", "--pictures", "/"], input="".join(told).encode("ascii"), check=False)
    return done.returncode or int(names[1:] != [0, 0] or other > 0)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("what", choices=("write", "check", "more", "limits", "kept"))
    parser.add_argument("rest", nargs="*")
    given = parser.parse_args()
    if given.what == "write":
        BOOK.write_text("".join(lines_of_the_book(written(itertools.chain(made(), with_and_with_others(), at_limits()), FOLDER))), encoding="ascii", newline="\n")
    elif given.what == "check":
        same = "".join(lines_of_the_book(of_the_book())) == BOOK.read_text(encoding="ascii")
        print("Python gives the book's answers" if same else "Python gives other answers than the book")
        return 0 if same else 1
    elif given.what == "kept":
        logging.disable()
        return kept(given.rest[0], int(given.rest[1]) if len(given.rest) > 1 else 1)
    else:
        folder = Path(given.rest[-1]).resolve()
        if ROOT in folder.parents:
            parser.error("the folder must be outside the repository")
        folder.mkdir(parents=True, exist_ok=True)
        makers = {"more": by_chance, "limits": near_limits}
        cases = written(makers[given.what](int(given.rest[0])), folder)
        (folder / "showable.jsonl").write_text("".join(lines(cases)), encoding="ascii", newline="\n")
        print(f"{sum(1 for _ in (folder / 'showable.jsonl').open()) - 1} pictures")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
