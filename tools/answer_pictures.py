"""Makes the pictures of the Rust trial's answer book `made.jsonl`: status bars and NPC shops as the game draws them, and as a browser sends them.
`tools/answers.py draw` writes them into rust/books/pictures. They hold made-up characters, and parts of the pictures in tests/fixtures.

Each name ends in how the picture came and whose letters it shows, such as `shop-012-sent-windows.png`."""

from __future__ import annotations

import random
import sys
from collections.abc import Callable, Iterator
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]

from chrome_like import SENDERS, STARTS  # noqa: E402
from leafpeek import extend  # noqa: E402
from leafpeek.builtin import pointer, shop, slots, status_bar  # noqa: E402
from leafpeek.builtin.gain_messages import font  # noqa: E402
from leafpeek.engine.glyphs import TEMPLATES, Font  # noqa: E402
from leafpeek.tables import items  # noqa: E402

FIXTURES = ROOT / "tests" / "fixtures"
SYSTEMS = {"mac": "crossover", "windows": "windows"}  # whose letters, by the computer
GAP = (247, 246, 245)  # an NPC shop's colour between its rows
BLACK, WHITE, DIALOG = (0, 0, 0), (255, 255, 255), (186, 130, 74)
SIZES = ((1366, 768), (1024, 768), (1280, 720), (800, 600))
NAMES = ("Abcdefgh", "Moonleaf", "lIlIlI", "Ill", "xQz", "WWWWWWWWWWWW", "iiiiiiiiiiii", "Snail12", "0O0O", "Quickfoxjump")
EXPS = ("0[0.00%]", "7[0.01%]", "111[1.11%]", "1,234[12.34%]", "40,848[13.88%]", "977,470[99.99%]", "1,234,567[88.88%]", "18,888,888[8.88%]",
        "99,999,999[9.99%]", "10,000,000[10.00%]", "888,888,888[88.88%]", "1234[1.00%]", "12[100.00%]", "[5.00%]")
POINTS = ("[1/1]", "[919/1359]", "[1381/1381]", "[0/1557]", "[1700/1557]", "[30000/30000]", "[12/", "88", "[449/1123]")


def _font(name: str) -> Font:
    return Font.load(name, extend.font_set())


def _paste(pixels: np.ndarray, piece: np.ndarray, x: int, y: int, where: np.ndarray | None = None) -> None:
    """Puts a piece on the picture, cut where it reaches over an edge; with `where`, only those of its pixels."""
    left, top = max(0, -x), max(0, -y)
    part = pixels[y + top:max(0, y + piece.shape[0]), x + left:max(0, x + piece.shape[1])]
    there = np.s_[top:top + part.shape[0], left:left + part.shape[1]]
    part[:] = piece[there] if where is None else np.where(where[there][..., None], piece[there], part)


def _hand(pixels: np.ndarray, x: int, y: int, form: str) -> None:
    picture = cv2.imread(str(pointer.FOLDER / f"{form}.png"), cv2.IMREAD_UNCHANGED)
    _paste(pixels, picture[..., :3], x, y, picture[..., 3] > 0)


FORMS = sorted(path.stem for path in pointer.FOLDER.glob("*.png"))


def _ground(size: tuple[int, int], draw: random.Random, boxes: int = 30) -> np.ndarray:
    """A plain ground, or one with boxes of many colours in place of the game's world."""
    width, height = size
    pixels = np.full((height, width, 3), 90, np.uint8)
    for _ in range(draw.choice((0, 0, boxes))):
        x, y = draw.randrange(width), draw.randrange(height)
        pixels[y:y + draw.randrange(5, 120), x:x + draw.randrange(5, 200)] = [draw.randrange(256) for _ in range(3)]
    return pixels


# The status bar

def bar(pixels: np.ndarray, picture: str = "level-41", exp: str | None = None, hp: str | None = None, mp: str | None = None, job: str | None = None,
        name: str | None = None) -> None:
    """The bar at its place, with these texts in place of the picture's own."""
    height, width = pixels.shape[:2]
    _paste(pixels, cv2.imread(str(FIXTURES / "status_bar" / f"{picture}.png")), (width - 1024) // 2 + 119, height - 34)
    left, top = status_bar.expected_place(pixels.shape)
    for area, text in (("exp", exp), ("hp", hp), ("mp", mp), ("job", job), ("name", name)):
        if text is None:
            continue
        spec = status_bar.StatusBar.areas[area]
        x, y = left + spec.x, top + spec.y
        if x < 0:
            continue
        part = pixels[y:y + spec.height, x:x + spec.width]
        if area in ("job", "name"):
            part[:] = np.array(status_bar.BEHIND[area], np.uint8)[:, None]
            letters = _font("names")
            ink = letters.draw("".join(letter for letter in text if letters.can_draw(letter)), 400, start=4)[:, :spec.width]
            part[cv2.dilate(ink.astype(np.uint8), status_bar.BESIDE) > 0] = status_bar.EDGE
        else:
            end = 102 if area == "exp" else spec.width  # the EXP area ends in the bar's frame
            part[1:-1, :end] = 60
            ink = _font("numbers").draw(text, 300, start=3 if area == "exp" else 1)
            ink = ink[:, :spec.width] if area == "exp" else ink[:, 2:spec.width + 2]  # HP and MP begin one column before their area
        part[ink] = 255


# The NPC shop

def _write(window: np.ndarray, text: str, x: int, y: int, end: int, colour: tuple[int, int, int]) -> None:
    ink = font().draw(text.replace("I", "l"), width=400, start=shop.ROW_PEN)[:, :end - x]
    window[y:y + 11, x:end][ink] = colour


def _item(draw: random.Random, category: str | None) -> str:
    """A name that the letters can draw, shortened as the game does when it is too long for its row."""
    while True:
        name = draw.choice(items.names(category or draw.choice(("Equip", "Use", "Setup", "Etc"))))
        if not font().can_draw(name.replace("I", "l")):
            continue
        shown = name
        while font().advance(shown.replace("I", "l")) > shop.WIDTH - 6:
            shown = shown.removesuffix("...")[:-1] + "..."
        return shown


ICONS = sorted((ROOT / "leafpeek" / "tables" / "item-pictures").glob("*.png"))


def _row(window: np.ndarray, side: int, row: int, name: str, price: str, draw: random.Random, look: str = "plain", count: str | None = None, recharge: str | None = None) -> None:
    left, first = shop.PICTURE[side]
    top, line, end = first + row * shop.PITCH, shop.FIRST + row * shop.PITCH, side + shop.WIDTH
    behind = shop.PLAIN if look == "plain" else shop.SELECTED[0]
    ink = WHITE if look == "white" else (shop.INK,) * 3
    window[top:top + 35, side - 2:end] = behind
    if look != "plain":
        window[top:top + 35, end - 2:end] = shop.SELECTED[2]
    slot = shop.slot(window, side, row)
    slot[1:35, 1:35] = slots.EMPTY
    slot[2:34, 2:34] = cv2.imread(str(draw.choice(ICONS)))
    pen = 0
    for digit in count or "":
        inside, outline = slots._digits()[digit]
        area = slot[slots.DIGITS_TOP - 1:slots.DIGITS_TOP + 10, pen:pen + inside.shape[1]]
        area[outline] = 0
        area[1:-1][inside[1:-1]] = slots._colours(inside)
        pen += inside.shape[1]
    _write(window, name, side, line, end, ink)
    _write(window, f"{price} Mesos", side + 15, line + 18, end, ink)
    if recharge is not None:
        window[line - 1:line + 13, side + 126:end] = (187, 179, 169)
        window[line - 1:line + 13, side + 127:side + 155] = 0
        window[line:line + 12, side + 128:side + 154] = draw.choice(shop.BUTTON_COLOURS)
        cost = font().draw(f"Recharge:{recharge}")
        window[line + 18:line + 29, side + 155 - cost.shape[1]:side + 155][cost] = shop.INK


def window(draw: random.Random, most: int = shop.ROWS) -> np.ndarray:
    """A shop's window with rows drawn by chance on both sides."""
    pixels = np.full((376, 461, 3), GAP, np.uint8)
    coin = cv2.imread(str(TEMPLATES / "shop.png"))
    x, y = shop.COIN
    pixels[y:y + coin.shape[0], x:x + coin.shape[1]] = coin
    x, y, width, height = shop.TOTAL
    pixels[y - 2:y + height + 2, x - 1:x + width + 1] = 255
    ink = shop.digits().draw(f"{draw.choice((0, 7, 1111, 1203456, 88888888, 999999999)):,}")
    pixels[y:y + height, x + width - 1 - ink.shape[1]:x + width - 1][ink] = shop.INK
    chosen = draw.choice((*shop.TABS, None))
    for tab, at in shop.TABS.items():
        pixels[90:104, at - 12:at + 12] = shop.CHOSEN if tab == chosen else shop.NOT_CHOSEN
    back = draw.choice((True, False, False, None))
    for at, on in ((shop.ALL, back is False), (shop.BUY_BACK, back is True)):
        pixels[90:104, at - 12:at + 12] = shop.CHOSEN if on else shop.NOT_CHOSEN
    for side in (shop.STOCK, shop.OWN):
        rows, selected = draw.randrange(most + 1), draw.randrange(12)
        category = next(iter(items.in_tab(chosen))) if side == shop.OWN and chosen else None
        for row in range(shop.ROWS):
            first = shop.PICTURE[side][1] + row * shop.PITCH
            pixels[first:first + 35, side - 2:side + shop.WIDTH] = shop.PLAIN
            if row >= rows:
                continue
            look = "plain" if row != selected else "white" if side == shop.STOCK else "dark"
            name = "Qwerty Blade" if draw.random() < 0.08 else _item(draw, category)
            price = f"{draw.choice((0, 1, 11, 50, 999, 1000, 11111, 24500, 7000000, 111111111)):,}"
            count = draw.choice((None, "1", "7", "11", "48", "100", "1000", "2000"))
            if side == shop.OWN and look == "plain" and draw.random() < 0.15:
                _row(pixels, side, row, "Kumbi Throwing Stars", f"{draw.choice((5, 11, 1111, 1500)):,}", draw, count=count, recharge=" 420")
            else:
                _row(pixels, side, row, name, price, draw, look, count)
    return pixels


def _cover(pixels: np.ndarray, at: tuple[int, int], draw: random.Random) -> None:
    """Something over the shop's window at `at`: the pointer, a dialog's box, or a strip that has a row's own colour."""
    x, y = at[0] + draw.randrange(461), at[1] + 100 + draw.randrange(270)
    kind = draw.choice(("hand", "hand", "hand", "dialog", "strip", "near strip"))
    if kind == "hand":
        _hand(pixels, x, y, draw.choice(FORMS))
    elif kind == "dialog":
        pixels[y:y + draw.randrange(3, 90), max(0, x - 80):x + draw.randrange(1, 90)] = draw.choice((DIALOG, WHITE, BLACK, (110, 62, 60)))
    else:
        side, row = draw.choice((shop.STOCK, shop.OWN)), draw.randrange(4)
        line, shade = at[1] + shop.FIRST + row * shop.PITCH + draw.choice((0, 18)), 0 if kind == "strip" else 6
        start = at[0] + side + draw.choice((0, 15, 40))
        pixels[line - 2:line + 13, start:start + draw.randrange(4, 60)] = np.array(shop.PLAIN) + shade


# The pictures

def doubled(pixels: np.ndarray) -> np.ndarray:
    return pixels.repeat(2, 0).repeat(2, 1)


def _with_world(pixels: np.ndarray) -> np.ndarray:
    """A doubled picture whose world above the bar is not doubled: single lines, as the game draws it."""
    pixels = pixels.copy()
    pixels[100:140:3, 100:900] = (200, 40, 90)
    pixels[100:900, 60:100:3] = (20, 140, 90)
    return pixels


def bars(system: str) -> Iterator[tuple[str, np.ndarray]]:
    draw = random.Random(f"bars {system}")
    own = ("level-40", "level-41", "level-42", "level-43", "level-49") if system == "mac" else ("level-47", "level-48")
    for n, picture in enumerate(own):
        pixels = _ground(SIZES[n % 4], draw)
        bar(pixels, picture)
        yield "bar-level", pixels
    for n in range(18):
        pixels = _ground(SIZES[n % 4], draw)
        bar(pixels, draw.choice(own), EXPS[n % len(EXPS)], POINTS[n % len(POINTS)], POINTS[(n + 4) % len(POINTS)], status_bar.JOBS[(n if system == "mac" else n + 5) % len(status_bar.JOBS)], NAMES[n % len(NAMES)])
        yield "bar-texts", pixels
    for n in range(14):  # covered
        pixels = _ground(SIZES[n % 3], draw)
        bar(pixels, draw.choice(own), name=NAMES[n % 3], job="Bandit")
        x, y = status_bar.expected_place(pixels.shape)
        x += draw.randrange(-10, 560)
        if n % 3:
            _hand(pixels, x, y - draw.randrange(0, 24), FORMS[n % len(FORMS)])
        else:
            pixels[y - draw.randrange(0, 10):, x:x + draw.randrange(4, 160)] = draw.choice((BLACK, (76, 71, 63), DIALOG))
        yield "bar-covered", pixels


def odd_sizes() -> Iterator[tuple[str, np.ndarray]]:
    """Pictures without a bar that can be read: another scale, no bar, black, and the smallest and the oddest sizes."""
    draw = random.Random("odd sizes")
    for width, height in ((1920, 1080), (1366, 768 + 31), (1920, 1200), (2560, 1440), (1440, 900)):
        for filtered in (False, True):
            scales = status_bar.default_scales(width, height)
            if not scales:
                continue
            at = scales[len(scales) // 2]
            pixels = np.full((height, width, 3), 90, np.uint8)
            _paste(pixels, status_bar.drawn_badge(round(at.scale, 4), filtered), round(at.x), round(at.y))
            yield "scale", pixels
    for mixed in (0.35, 0.5, 0.6, 0.7):  # badges that are only partly there, near the limit of the score
        at = status_bar.default_scales(1920, 1080)[0]
        pixels = np.full((1080, 1920, 3), 90, np.uint8)
        badge = status_bar.drawn_badge(round(at.scale, 4), False)
        noise = np.random.default_rng(int(100 * mixed)).integers(0, 256, badge.shape)
        _paste(pixels, np.rint(badge * (1 - mixed) + noise * mixed).astype(np.uint8), round(at.x), round(at.y))
        yield "scale-near", pixels
    for width, height in ((1, 1), (2, 2), (3, 3), (5, 4), (27, 13), (40, 30), (461, 376), (1023, 767), (1366, 768), (2, 1440), (1025, 1441), (2560, 1440)):
        yield "none", np.full((height, width, 3), draw.choice((0, 90, 255)), np.uint8)
        if width * height < 4000:
            yield "none", np.random.default_rng(width).integers(0, 256, (height, width, 3), np.uint8)
    whole = _ground((1280, 720), draw)
    bar(whole, "level-41")
    for down in (10, 40, 70):  # full screen with black bars above and below; the status bar stands higher up
        yield "black-bars", np.pad(whole, ((down, down), (0, 0), (0, 0)))
    noisy = _ground((1024, 768), draw)
    noisy[:, :] = np.random.default_rng(5).integers(0, 256, (1, 1024, 3), np.uint8)
    yield "none", noisy


def shops(system: str) -> Iterator[tuple[str, np.ndarray]]:
    draw = random.Random(f"shops {system}")
    for n in range(36):
        size = SIZES[n % 4]
        pixels = _ground(size, draw)
        if n % 3 == 0:
            bar(pixels, "level-41" if system == "mac" else "level-47")
        at = (draw.randrange(0, size[0] - 461), draw.randrange(0, size[1] - 410))
        if n % 15 == 14:  # partly outside the picture
            at = draw.choice(((-20, 50), (size[0] - 455, 50), (100, -30), (100, size[1] - 360)))
        _paste(pixels, window(draw), *at)
        if n == 29:  # a second coin, as of a second window
            _paste(pixels, cv2.imread(str(TEMPLATES / "shop.png")), 5, 5)
        for _ in range(n % 3):
            _cover(pixels, at, draw)
        yield "shop-covered" if n % 3 else "shop", pixels
    # The rows that were cut from real pictures
    cut = sorted((FIXTURES / "windows").glob("npc-row-*.png")) if system == "windows" else [FIXTURES / "tier-icons" / "npc-own-dagger-greater.png"]
    for first in (0, 1):
        pixels, inside = _ground((800, 600), draw), window(draw)
        for row in range(shop.ROWS):
            for side in (shop.STOCK, shop.OWN):
                x, y = shop.PICTURE[side]
                _paste(inside, cv2.imread(str(cut[(row + first) % len(cut)])), x, y + row * shop.PITCH)
        _paste(pixels, inside, 100, 60)
        yield "shop-real-rows", pixels
    if system == "mac":
        for path in sorted((FIXTURES / "remembered" / "sweatbottom-shop").glob("*.png"))[::2]:
            pixels = _ground((800, 600), draw)
            bar(pixels, "level-41")
            _paste(pixels, cv2.imread(str(path)), 120, 40)
            yield "shop-real", pixels


def own(system: str) -> Iterator[tuple[str, np.ndarray]]:
    yield from bars(system)
    if system == "mac":
        yield from odd_sizes()
    yield from shops(system)


def _some(system: str, name: str, count: int) -> Iterator[np.ndarray]:
    """Scenes with a bar, and in two of three a shop, for pictures of other sizes."""
    draw = random.Random(f"{name} {system}")
    real = sorted((FIXTURES / "remembered" / "sweatbottom-shop").glob("*.png"))
    for n in range(count):
        pixels = _ground((1280, 720), draw, 0)  # a browser makes a box's edges soft, which takes much room in the file
        bar(pixels, "level-41" if system == "mac" else "level-48", EXPS[(3 * n + 2) % len(EXPS)], POINTS[n % len(POINTS)], None, status_bar.JOBS[(5 * n) % len(status_bar.JOBS)], NAMES[n % len(NAMES)])
        if n % 3:
            at = draw.randrange(0, 800), draw.randrange(0, 300)
            _paste(pixels, cv2.imread(str(real[n % len(real)])) if system == "mac" and n % 3 == 2 else window(draw), *at)
            if n % 2:
                _cover(pixels, at, draw)
        yield pixels


def exact_doubles(system: str) -> Iterator[tuple[str, np.ndarray]]:
    for n, pixels in enumerate(_some(system, "exact doubles", 6)):
        twice = doubled(pixels)
        yield "double", _with_world(twice) if n % 2 else twice


def sent(system: str) -> Iterator[tuple[str, np.ndarray]]:
    """As a browser sends them: at normal size, and doubled from each of the four starts."""
    send: Callable[..., np.ndarray] = SENDERS[system]
    for n, pixels in enumerate(_some(system, "sent at normal size", 10)):
        yield "sent", send(pixels, n % 2, n // 2 % 2)
    for n, pixels in enumerate(_some(system, "sent at double size", 8)):
        down, across = STARTS[n % 4]
        twice = np.pad(doubled(pixels), ((down, 2 - down), (across, 2 - across), (0, 0)), mode="edge") if down or across else doubled(pixels)
        yield "sent-double", send(_with_world(twice) if n % 5 == 4 else twice)


def made() -> Iterator[tuple[str, np.ndarray]]:
    """Every picture with the name of its file, without the ending."""
    for system, letters in SYSTEMS.items():
        for how, kinds in (("own", (own, exact_doubles)), ("sent", (sent,))):
            with extend._reading_as(False, letters):  # the letters to draw with
                for n, (name, pixels) in enumerate(one for kind in kinds for one in kind(system)):
                    yield f"{name}-{n:03}-{how}-{system}", pixels
