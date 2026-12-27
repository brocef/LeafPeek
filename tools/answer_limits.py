"""Small pictures that lie at the readers' limits, for the Rust trial's answer book. Each is made from a kind and a number alone, so any of them can be made
again. `tools/answers_strength.py --search` tries many and names those that notice a change which the book does not; rust/books/limits.json lists the
chosen ones, and `tools/answers.py draw` makes them.

A picture of a bar is a strip as high as the bar, and one of a shop its window alone: the readers need no more."""

from __future__ import annotations

import json
import random
from collections.abc import Callable, Iterator
from itertools import takewhile
from pathlib import Path

import cv2
import numpy as np

import answer_pictures as made
from leafpeek import extend
from leafpeek.builtin import pointer, shop, slots, status_bar
from leafpeek.builtin.gain_messages import font
from leafpeek.engine import analysis
from leafpeek.tables import items

STRIP = (800, 48)  # the smallest picture that holds all of the bar that is read


def _spot(draw: random.Random, x: int, y: int, width: int, height: int) -> tuple[slice, slice]:
    """A small part of this box: one pixel, a short line, or more of it."""
    wide, high = draw.choice(((1, 1), (1, 1), (2, 1), (1, 3), (8, 1), (width, 1), (3, height), (width, height), (width // 3, height)))
    left, top = x + draw.randrange(max(1, width - wide + 1)), y + draw.randrange(max(1, height - high + 1))
    return np.s_[top:top + high, left:left + wide]


def _disturb(pixels: np.ndarray, where: tuple[slice, slice], draw: random.Random, most: int = 40) -> None:
    """Changes the colours there: all by the same, each by chance, one channel alone, or darker by a share."""
    part = pixels[where].astype(np.int16)
    much, kind = draw.randrange(1, most), draw.randrange(5)
    if kind == 0:
        part += draw.choice((-much, much))
    elif kind == 1:
        part += np.random.default_rng(draw.randrange(1 << 30)).integers(-much, much + 1, part.shape, np.int16)
    elif kind == 2:
        part[..., draw.randrange(3)] += draw.choice((-much, much))
    elif kind == 3:
        part = np.rint(part * draw.uniform(0.35, 1.1)).astype(np.int16)
    else:
        part += np.array([draw.randrange(-much, much + 1) for _ in range(3)], np.int16)
    pixels[where] = np.clip(part, 0, 255).astype(np.uint8)


def _bar(draw: random.Random, system: str) -> np.ndarray:
    pixels = np.full((STRIP[1], STRIP[0], 3), 90, np.uint8)
    pictures = ("level-40", "level-41", "level-42", "level-43", "level-49") if system == "mac" else ("level-47", "level-48")
    made.bar(pixels, draw.choice(pictures), draw.choice((None, *made.EXPS)), draw.choice((None, *made.POINTS)), None, draw.choice(status_bar.JOBS), draw.choice(made.NAMES))
    return pixels


def bar(draw: random.Random, system: str) -> np.ndarray:
    """A bar with one of its texts or its level disturbed."""
    pixels = _bar(draw, system)
    left, top = status_bar.expected_place(pixels.shape)
    for _ in range(draw.choice((1, 1, 2))):
        spec = status_bar.StatusBar.areas[draw.choice(("level", "level", "job", "name", "hp", "exp"))]
        x, y = left + spec.x, top + spec.y
        if draw.random() < 0.3:  # only its letters, or only what is behind them
            where = np.s_[y:y + spec.height, x:x + spec.width]
            before, white = pixels[where].copy(), pixels[where].min(axis=-1) > 170
            _disturb(pixels, where, draw, 110)
            pixels[where] = np.where((white if draw.random() < 0.6 else ~white)[..., None], pixels[where], before)
        else:
            _disturb(pixels, _spot(draw, x, y, spec.width, spec.height), draw, 90)
    return pixels


def whole_bar(draw: random.Random, system: str) -> np.ndarray:
    """A bar that is darker as a whole, or a little beside its place."""
    pixels = _bar(draw, system)
    if draw.random() < 0.5:
        return np.clip(np.rint(pixels * draw.uniform(0.72, 1.14)), 0, 255).astype(np.uint8)
    return np.roll(pixels, (draw.randrange(-5, 3), draw.randrange(-6, 7)), (0, 1))


def badge(draw: random.Random, system: str) -> np.ndarray:
    """A badge or another label that is nearly like its picture: its score lies about the limit."""
    pixels = _bar(draw, system)
    left, top = status_bar.expected_place(pixels.shape)
    for name in ("lv",) if draw.random() < 0.6 else status_bar.LABELS:
        x, y, width, height = status_bar.LABELS[name]
        where = np.s_[top + y:top + y + height, left + x:left + x + width]
        noise = np.random.default_rng(draw.randrange(1 << 30)).normal(0, draw.uniform(8, 45), (height, width, 1))
        pixels[where] = np.clip(np.rint(pixels[where] + noise), 0, 255).astype(np.uint8)
    return pixels


def other_scale(draw: random.Random, system: str) -> np.ndarray:
    """The badge as UI Size Default draws it, with noise that brings its score about the limit, at any size that the game or a shared window can have."""
    width, height = draw.choice(status_bar.GAME_SIZES[1:7])
    height += draw.choice((0, 0, draw.randrange(1, 60)))
    pixels, scales = np.full((height, width + draw.randrange(-3, 4), 3), 90, np.uint8), status_bar.default_scales(width, height)
    if scales:
        at = draw.choice(scales)
        drawn = status_bar.drawn_badge(round(at.scale, 4), draw.random() < 0.5)
        noise = np.random.default_rng(draw.randrange(1 << 30)).normal(0, draw.choice((0, draw.uniform(30, 90))), (*drawn.shape[:2], 1))
        made._paste(pixels, np.clip(np.rint(drawn + noise), 0, 255).astype(np.uint8), round(at.x) + draw.randrange(-9, 10), round(at.y) + draw.randrange(-9, 10))
    return pixels


def doubles(draw: random.Random, system: str) -> np.ndarray:
    """A bar at double size of which some pixels are not doubled, about the share at which it counts as doubled."""
    small = np.full((draw.choice((720, 720, 719, 721)), 800, 3), 90, np.uint8)
    made.bar(small, "level-41" if system == "mac" else "level-48")
    pixels = made.doubled(small)
    if draw.random() < 0.2:
        pixels[:] = np.minimum(pixels, draw.randrange(20, 60))
    few = draw.uniform(0.0, 0.1)
    rows = np.random.default_rng(draw.randrange(1 << 30)).random((24, pixels.shape[1] // 2)) < few
    pixels[-48::2, ::2][rows] ^= 1
    return pixels


def _shop(draw: random.Random) -> np.ndarray:
    """A shop's window with few rows, so that its file is small."""
    return made.window(draw, most=draw.choice((1, 2, 3)))


def _row_at(draw: random.Random) -> tuple[int, int]:
    """The side and the first pixel row of one of the first rows."""
    return draw.choice((shop.STOCK, shop.OWN)), shop.FIRST + draw.randrange(3) * shop.PITCH


def shop_text(draw: random.Random, system: str) -> np.ndarray:
    """A row whose text, ground, gap or slot is disturbed."""
    pixels = _shop(draw)
    for _ in range(draw.choice((1, 1, 1, 2, 4))):
        side, top = _row_at(draw)
        box = draw.choice(((side, top - 7, shop.WIDTH + 8, 39), (side, top, shop.WIDTH, 11), (side, top, 80, 11), (side + 15, top + 18, 90, 11), (side - 42, top - 5, 36, 36), (side + shop.WIDTH - 2, top - 7, 10, 39)))
        _disturb(pixels, _spot(draw, *box), draw)
    return pixels


def shop_look(draw: random.Random, system: str) -> np.ndarray:
    """All of a row's text or ground, a tab, the total or the coin in a colour near its own."""
    pixels = _shop(draw)
    side, top = _row_at(draw)
    kind = draw.randrange(5)
    if kind == 0:
        for colour in (shop.PLAIN, *shop.SELECTED, (shop.INK,) * 3, (0, 0, 0)):
            if draw.random() < 0.5:
                part = pixels[top - 7:top + 32, side:side + shop.WIDTH + 1]
                part[(part == colour).all(-1)] = np.clip(np.array(colour) + [draw.randrange(-30, 31) for _ in range(3)], 0, 255)
    elif kind == 1:
        _disturb(pixels, np.s_[shop.TAB_ROW:shop.TAB_ROW + 1, 0:461], draw, 20)
    elif kind == 2:
        x, y, width, height = shop.TOTAL
        _disturb(pixels, _spot(draw, x, y, width, height), draw)
    elif kind == 3:
        x, y = shop.COIN
        _disturb(pixels, np.s_[y:y + 24, x:x + 25], draw, 60)
    else:
        part = pixels[top:top + 11, side:side + shop.WIDTH]  # letters moved to one side, or cut
        part[:] = np.roll(part, draw.randrange(-3, 4), 1) if draw.random() < 0.6 else np.where(np.arange(shop.WIDTH)[None, :, None] < draw.randrange(20), part[0, -4], part)
    return pixels


def _hand(draw: random.Random) -> tuple[np.ndarray, np.ndarray]:
    """A form of the hand, whole or only a part of it, in its colours or near them."""
    picture = cv2.imread(str(pointer.FOLDER / f"{draw.choice(made.FORMS)}.png"), cv2.IMREAD_UNCHANGED)
    colours, shows = picture[..., :3].copy(), picture[..., 3] > 0
    kind = draw.randrange(5)
    if kind == 1:  # a part
        top, left = draw.randrange(24), draw.randrange(24)
        keep = np.zeros_like(shows)
        keep[top:top + draw.randrange(4, 32), left:left + draw.randrange(4, 32)] = True
        shows &= keep
    elif kind == 2:  # some of its pixels are missing
        shows &= np.random.default_rng(draw.randrange(1 << 30)).random(shows.shape) > draw.uniform(0, 0.35)
    if kind >= 3:
        much = draw.randrange(1, 32)
        off = np.random.default_rng(draw.randrange(1 << 30)).integers(-much, much + 1, (1, 1, 3) if kind == 3 else colours.shape)
        colours = np.clip(colours + off, 0, 255).astype(np.uint8)
    return colours, shows


def shop_hand(draw: random.Random, system: str) -> np.ndarray:
    """The hand, or a part of it, over a row's slot and its count, a row's end, or the window's edge."""
    pixels = _shop(draw)
    side, top = _row_at(draw)
    x, y = draw.choice(((side - 42 + draw.randrange(-28, 34), top + 13 + draw.randrange(-28, 14)), (side - 42 + draw.randrange(0, 20), top + 13 + draw.randrange(-6, 8)),
                        (side + draw.randrange(-30, shop.WIDTH + 8), top + draw.randrange(-31, 32)), (draw.randrange(-31, 461), draw.choice((-draw.randrange(10, 31), 376 - draw.randrange(1, 22))))))
    made._paste(pixels, (hand := _hand(draw))[0], x, y, hand[1])
    return pixels


def shop_count(draw: random.Random, system: str) -> np.ndarray:
    """A count of which a digit is partly covered, or beside which stand pixels of the digits' and the hand's colours."""
    pixels = _shop(draw)
    side, top = _row_at(draw)
    left, first = side - 42, top - 5 + slots.DIGITS_TOP - 1
    pen = left + draw.randrange(0, 24)
    kind = draw.randrange(4)
    if kind == 0:  # a further digit, or some of its rows
        inside, outline = slots._digits()[draw.choice("0123456789")]
        digit = np.zeros((*inside.shape, 3), np.uint8)
        digit[1:-1][inside[1:-1]] = slots._colours(inside)
        shows = inside | outline
        shows[draw.randrange(1, 12):] = False
        if draw.random() < 0.5:
            shows = (inside | outline) & ~shows
        _paste_near(pixels, digit, pen, first, shows, draw)
    else:  # so many pixels of these colours by chance
        colours = np.concatenate((slots.HAND[:4], slots.HAND[4:], slots.FILL, slots.HAND_SHADES)[:draw.randrange(1, 5)])
        random_ = np.random.default_rng(draw.randrange(1 << 30))
        patch = colours[random_.integers(0, len(colours), (11, 8))]
        _paste_near(pixels, patch, pen, first, random_.random((11, 8)) < draw.uniform(0.03, 1), draw)
    return pixels


def _paste_near(pixels: np.ndarray, piece: np.ndarray, x: int, y: int, shows: np.ndarray, draw: random.Random) -> None:
    piece = piece.astype(np.int16)
    if draw.random() < 0.5:
        much = draw.randrange(1, 40)
        piece += np.array([draw.randrange(-much, much + 1) for _ in range(3)], np.int16)
    made._paste(pixels, np.clip(piece, 0, 255).astype(np.uint8), x, y, shows)


# Aimed at one limit each. The kinds above came first, and their numbers stand in limits.json: they are not to change.

def bar_levels(draw: random.Random, system: str) -> np.ndarray:
    """Pixels of the level, a text or what is behind them in one grey, or with one that is only nearly white: about each limit of brightness."""
    pixels = _bar(draw, system)
    left, top = status_bar.expected_place(pixels.shape)
    spec = status_bar.StatusBar.areas[draw.choice(("level", "level", "job", "name", "hp", "exp"))]
    limit = draw.choice((status_bar.INK, status_bar.TILE, status_bar.WHITE, status_bar.DIGIT)) + draw.randrange(-12, 13)
    colour = draw.choice(((limit,) * 3, (limit, min(255, limit + 60), 255), (limit, limit, limit + 20)))
    pixels[_spot(draw, left + spec.x, top + spec.y, spec.width, spec.height)] = colour
    return pixels


def bar_behind(draw: random.Random, system: str) -> np.ndarray:
    """The ground or the letters' edge of a name or job by a few steps beside its colour: a pixel, a row, or all of it."""
    pixels = _bar(draw, system)
    left, top = status_bar.expected_place(pixels.shape)
    spec = status_bar.StatusBar.areas[text := draw.choice(("name", "name", "job"))]
    area = pixels[top + spec.y:top + spec.y + spec.height, left + spec.x:left + spec.x + spec.width]
    edge, ink = (area == status_bar.EDGE).all(-1), area.min(-1) > 170
    chosen = np.zeros(ink.shape, bool)
    chosen[draw.choice((np.s_[:, :], (draw.randrange(11), slice(None)), (draw.randrange(11), slice(None)), (draw.randrange(11), draw.randrange(128))))] = True
    chosen &= draw.choice((edge, ~ink, ~ink & ~edge))
    off = [draw.randrange(-5, 6) if draw.random() < 0.6 else 0 for _ in range(3)]
    if draw.random() < 0.3:
        area[chosen] = np.clip(np.rint(area[chosen] * draw.uniform(0.78, 1.12)), 0, 255)
    area[chosen] = np.clip(area[chosen].astype(np.int16) + off, 0, 255)
    return pixels


def bar_labels(draw: random.Random, system: str) -> np.ndarray:
    """A covered badge, and of the other labels only one in sight, or none, perhaps beside its place; or a badge of which a row or column is spoilt."""
    pixels = _bar(draw, system)
    left, top = status_bar.expected_place(pixels.shape)
    x, y, width, height = status_bar.LABELS["lv"]
    if draw.random() < 0.3:
        part = pixels[top + y:top + y + height, left + x:left + x + width]
        part[draw.choice((np.s_[-1:], np.s_[:1], np.s_[:, -1:], np.s_[:, :1]))] = draw.randrange(256)
        return pixels
    pixels[top + y:top + y + height, left + x:left + x + width] = 40
    seen = draw.choice(("hp", "mp", "exp", None))
    for name, (x, y, width, height) in status_bar.LABELS.items():
        if name not in ("lv", seen):
            pixels[top + y:top + y + height, left + x:left + x + width] = 40
    return np.roll(pixels, (draw.randrange(-4, 5), draw.randrange(-5, 6)), (0, 1))


def low_strip(draw: random.Random, system: str) -> np.ndarray:
    """A picture hardly higher or wider than the badge, which stands anywhere in it."""
    height, width = draw.randrange(12, 34), draw.choice((800, 800, 1024, draw.randrange(740, 800)))
    pixels = np.full((height, width, 3), 90, np.uint8)
    made._paste(pixels, status_bar._label("lv"), status_bar.expected_place(pixels.shape)[0] + draw.randrange(-4, 5), draw.randrange(max(1, height - 12)))
    return pixels


SCREENS = (*status_bar.GAME_SIZES, (2560, 1664), (1920, 1243), (1600, 900), (3024, 1964), (1512, 982))


def any_scale(draw: random.Random, system: str) -> np.ndarray:
    """The badge exactly as a game size drawn on a screen, or a window with its title bar, would show it."""
    width, height = draw.choice(SCREENS)
    if draw.random() < 0.6:  # a window, on a screen with one or two dots for each pixel
        dots = draw.choice((1, 1, 2)) if width <= 1920 else 1
        width, height = dots * width + draw.choice((0, 0, -3, -2, -1, 1, 2, 3)), dots * height + dots * draw.choice((0, 28, 31, 46, 47, 48, 49, 50))
    pixels, scales = np.full((height, width, 3), 90, np.uint8), status_bar.default_scales(width, height)
    if scales:
        at = draw.choice(scales)
        made._paste(pixels, status_bar.drawn_badge(round(at.scale, 4), draw.random() < 0.5), round(at.x), round(at.y))
    return pixels


def dark_double(draw: random.Random, system: str) -> np.ndarray:
    """A double so dark that it may be a black bar."""
    pixels = np.zeros((1440, 800, 3), np.uint8)
    pixels[-40:-38, 100:102] = draw.randrange(36, 46)
    return pixels


def shop_tabs(draw: random.Random, system: str) -> np.ndarray:
    """Tabs so narrow that only their own place shows their colour."""
    pixels = _shop(draw)
    pixels[shop.TAB_ROW - 6:shop.TAB_ROW + 6] = made.GAP
    chosen, back = draw.choice(tuple(shop.TABS.values())), draw.choice((shop.ALL, shop.BUY_BACK))
    for at in (*shop.TABS.values(), shop.ALL, shop.BUY_BACK):
        wide = draw.randrange(0, 4)
        pixels[shop.TAB_ROW - 6:shop.TAB_ROW + 6, at - wide:at + wide + 1] = shop.CHOSEN if at in (chosen, back) else shop.NOT_CHOSEN
    return pixels


def shop_coin(draw: random.Random, system: str) -> np.ndarray:
    """A coin that is about as far from its picture as a coin may be."""
    pixels = _shop(draw)
    (x, y), much = shop.COIN, draw.uniform(17, 24)
    noise = np.random.default_rng(draw.randrange(1 << 30)).normal(0, much, (24, 25, 3))
    pixels[y:y + 24, x:x + 25] = np.clip(np.rint(pixels[y:y + 24, x:x + 25] + noise), 0, 255).astype(np.uint8)
    return pixels


def _one_row(draw: random.Random, name: str | None = None, count: str | None = None, look: str = "plain") -> tuple[np.ndarray, int, int]:
    """A window with one row, on either side; the row's side, and the column of its slot where a digit after its count would begin."""
    pixels = made.window(draw, most=0)
    side = draw.choice((shop.STOCK, shop.OWN))
    made._row(pixels, side, 0, name or draw.choice(("Leaf", "Iron Ore", "Red Potion")), "50", draw, look, count)
    return pixels, side, sum(slots._digits()[digit][0].shape[1] for digit in count or "")


def _break_name(pixels: np.ndarray, side: int, draw: random.Random) -> None:
    """Takes some pixels of a row's letters away, so that the row does not read though nothing lies over it."""
    line = pixels[shop.FIRST:shop.FIRST + 11, side:side + shop.WIDTH]
    ys, xs = np.nonzero((line != line[0, -4]).any(-1))
    for n in draw.sample(range(len(ys)), min(len(ys), 3)):
        line[ys[n], xs[n]] = line[0, -4]


def shop_unread(draw: random.Random, system: str) -> np.ndarray:
    """A row that does not read, with thin lines, a patch where its small coin is, or a few odd pixels: is it covered?"""
    look = draw.choice(("plain", "plain", "white"))
    pixels, side, _ = _one_row(draw, look=look)
    if draw.random() < 0.7:
        _break_name(pixels, side, draw)
    top, colour = shop.FIRST, draw.choice(((0, 0, 0), (200, 40, 90), (90, 90, 90), tuple(np.clip(np.array(made.GAP) - draw.randrange(12, 20), 0, 255).tolist())))
    for _ in range(draw.randrange(0, 4)):
        kind = draw.randrange(5)
        if kind == 0:  # along a row
            row, left = top + draw.randrange(-9, 34), side + draw.randrange(-4, 100)
            pixels[row, left:left + draw.choice((3, 40, 200))] = colour
        elif kind == 1:  # down a column at the row's end
            first = top + draw.randrange(-8, 30)
            pixels[first:first + draw.randrange(1, 40), side + shop.WIDTH + draw.randrange(-4, 8)] = colour
        elif kind == 2:  # the small coin, by a pixel larger or smaller
            y, x, (down, across) = top + 15 + draw.randrange(-2, 2), side + draw.randrange(-1, 2), (draw.randrange(11, 16), draw.randrange(11, 16))
            pixels[y:y + down, x:x + across] = (40, 190, 250)
        elif kind == 3:
            pixels[top + draw.randrange(-7, 32), side + draw.randrange(0, shop.WIDTH + 6)] = colour
        else:  # a grey that is nearly the text's
            pixels[_spot(draw, side, top - 3, shop.WIDTH, 32)] = shop.INK + draw.choice((-1, 1)) * draw.randrange(5, 20)
    return pixels


def shop_view(draw: random.Random, system: str) -> np.ndarray:
    """A row that does not read, and a slot of whose edge or ground about so much shows as says that nothing lies over it."""
    pixels, side, _ = _one_row(draw)
    _break_name(pixels, side, draw)
    x, y = side - 42 + 2, shop.PICTURE[shop.STOCK][1] + 2
    kind, random_ = draw.randrange(4), np.random.default_rng(draw.randrange(1 << 30))
    if kind == 0:  # so many pixels of an empty slot
        inside, few = pixels[y:y + 32, x:x + 32], draw.randrange(36, 46)
        inside[:] = (60, 140, 200)
        inside[np.unravel_index(random_.choice(1024, few, replace=False), (32, 32))] = np.array(slots.EMPTY) + draw.choice((0, 0, draw.randrange(6, 11)))
    else:
        for side_ in ((y - 1, slice(x, x + 32)), (y + 32, slice(x, x + 32)), (slice(y, y + 32), x + 32)):
            part = pixels[side_]
            if draw.random() < 0.6:
                some = random_.permutation(32) < draw.choice((3, 15, 16, 17))
                if kind == 1:
                    part[some] = draw.randrange(0, 46)
                elif kind == 2:
                    part[some] = np.rint(np.array(slots.EMPTY) * draw.choice((draw.uniform(0.36, 0.44), draw.uniform(0.9, 1.0)))) + [draw.randrange(-3, 4) * draw.randrange(4) for _ in range(3)]
                else:
                    part[some] = np.clip(np.array(slots.EMPTY) + [draw.randrange(-8, 9) for _ in range(3)], 0, 255)
            pixels[side_] = part
    return pixels


def shop_selected(draw: random.Random, system: str) -> np.ndarray:
    """A selected row in all three colours that it can have."""
    pixels, side, _ = _one_row(draw, look=draw.choice(("white", "dark")))
    ground = (pixels == shop.SELECTED[0]).all(-1)
    ground[:, :side + draw.randrange(20, shop.WIDTH)] = False
    pixels[ground] = np.clip(np.array(shop.SELECTED[1]) + draw.choice((0, 0, draw.randrange(-28, 29))), 0, 255)
    if draw.random() < 0.3:
        _break_name(pixels, side, draw)
    return pixels


def shop_scroll(draw: random.Random, system: str) -> np.ndarray:
    """A scroll whose name is cut before its tier, with the tier's icon and a count over it or not."""
    kinds = [item.name for item in items.table() if " Scroll: " in item.name and font_width(item.name) > shop.WIDTH - 6]
    shown = draw.choice(kinds)
    while font_width(shown) > shop.WIDTH - 6 or draw.random() < 0.05:
        shown = shown.removesuffix("...")[:-1] + "..."
    count = draw.choice((None, "8", "9", "10", "11", "48", "200"))
    pixels, side, _ = _one_row(draw, shown, count)
    slot = shop.slot(pixels, side, 0)
    icon = cv2.imread(str(items.TIER_ICONS / f"{draw.choice(('lesser', 'intermediate', 'greater', 'chaos'))}.png"))
    slot[1:20, 1:35] = slots.EMPTY
    before = slot.copy()
    slot[6:22, 12:30] = icon
    if count is not None:
        its = (before == 0).all(-1) | (before[..., 0] == 255)
        slot[20:][its[20:]] = before[20:][its[20:]]
    if draw.random() < 0.5:  # a spoilt row of the icon
        slot[6 + draw.randrange(16), 12 + draw.randrange(18)] = (1, 2, 3)
    return pixels


def font_width(name: str) -> int:
    return made.font().advance(name.replace("I", "l"))


def _place_after(draw: random.Random) -> tuple[np.ndarray, int, int]:
    """A window with one count; where the place of a digit after it begins: its first row and column."""
    pixels, side, pen = _one_row(draw, count=draw.choice(("1", "7", "11", "48", "117")))
    slot = shop.slot(pixels, side, 0)
    if draw.random() < 0.8:
        slot[slots.DIGITS_TOP - 1:slots.DIGITS_TOP + 10, pen:pen + 12] = draw.choice((slots.EMPTY, (60, 140, 200), (0, 0, 0), (255, 255, 255)))
    return pixels, shop.PICTURE[side][1] + slots.DIGITS_TOP - 1, side - 42 + pen


def shop_piece(draw: random.Random, system: str) -> np.ndarray:
    """A piece of the hand, too small to be known by its form, in the place after a count."""
    pixels, top, left = _place_after(draw)
    picture = cv2.imread(str(pointer.FOLDER / f"{draw.choice(made.FORMS)}.png"), cv2.IMREAD_UNCHANGED)
    y, x = draw.randrange(22), draw.randrange(24)
    piece = picture[y:y + draw.randrange(4, 12), x:x + draw.randrange(4, 10)]
    _paste_near(pixels, piece[..., :3], left + draw.randrange(0, 4), top + draw.randrange(0, 5), piece[..., 3] > 0, draw)
    for _ in range(draw.choice((0, 0, 3))):
        pixels[top + draw.randrange(11), left + draw.randrange(8)] = draw.choice(((255, 120, 40), (30, 200, 30), (0, 0, 0)))
    return pixels


def shop_creams(draw: random.Random, system: str) -> np.ndarray:
    """So many pixels of the hand's colours after a count as may be the hand, with so many of its own four, and shades or blue beside them."""
    pixels, top, left = _place_after(draw)
    random_, many = np.random.default_rng(draw.randrange(1 << 30)), draw.randrange(16, 25)
    colours = np.empty((88, 3), np.uint8)
    colours[:] = draw.choice((*slots.HAND_SHADES.tolist(), (0, 0, 0), (255, 255, 255), slots.EMPTY))
    colours[:many] = slots.HAND[draw.choice((4, 5))]
    colours[:draw.randrange(2, 8)] = slots.HAND[draw.randrange(4)]
    if draw.random() < 0.5:
        colours = colours[random_.permutation(88)]
    if draw.random() < 0.3:
        blue = draw.randrange(70, 92)
        colours[-draw.randrange(1, 12):] = (blue + 110, 150, 110)
    pixels[top:top + 11, left:left + 8] = colours.reshape(11, 8, 3)
    return pixels


def shop_digit(draw: random.Random, system: str) -> np.ndarray:
    """A digit after a count, beside pixels of the hand: about so much of it shows as tells that it is one; or a count in greys about the limits."""
    pixels, top, left = _place_after(draw)
    inside, outline = slots._digits()[draw.choice("0123456789")]
    digit = np.zeros((*inside.shape, 3), np.int16)
    digit[1:-1][inside[1:-1]] = slots._colours(inside)
    kind = draw.randrange(3)
    if kind == 0:  # its fill and its outline in greys
        digit[inside], digit[outline] = draw.randrange(140, 161), draw.randrange(50, 70)
        if draw.random() < 0.5:  # over the count itself
            left -= inside.shape[1]
    else:
        digit[inside] = np.clip(digit[inside] - draw.choice((0, 0, draw.randrange(26, 38))), 0, 255)
    shows = inside | outline
    random_ = np.random.default_rng(draw.randrange(1 << 30))
    if kind == 1:
        shows &= random_.random(shows.shape) > draw.uniform(0.05, 0.4)
    elif kind == 2:
        shows[draw.randrange(1, 12):] = False
    made._paste(pixels, digit.astype(np.uint8), left, top, shows)
    if kind:
        for _ in range(draw.randrange(0, 5)):
            pixels[top + draw.randrange(11), left + draw.randrange(8)] = slots.HAND[draw.randrange(6)]
    return pixels


def one_label(draw: random.Random, system: str) -> np.ndarray:
    """A covered badge and one other label, as far beside its place as it may be, or a pixel further."""
    pixels = np.full((STRIP[1], STRIP[0], 3), 40, np.uint8)
    left, top = status_bar.expected_place(pixels.shape)
    x, y = status_bar.LABELS[name := draw.choice(("hp", "mp", "exp"))][:2]
    made._paste(pixels, status_bar._label(name), left + x + draw.choice((-4, -3, 0, 3, 4)), top + y + draw.choice((-4, -3, 0, 3, 4)))
    return pixels


def bar_spread(draw: random.Random, system: str) -> np.ndarray:
    """A bar at double size as a browser sends it, under stripes that begin at an odd column: whether they are measured decides where the blocks begin."""
    small = np.full((720, 800, 3), 90, np.uint8)
    made.bar(small, "level-41" if system == "mac" else "level-48", job=draw.choice(status_bar.JOBS))
    pixels = made.doubled(small)
    pixels[-48::2, ::2] ^= 1  # no exact double
    above = 2 * (status_bar.expected_place(small.shape)[1] - 8) + draw.randrange(-4, 4)
    stripes = (np.arange(1600) + 1) // 2 % 2 * draw.randrange(20, 160) + 40
    pixels[above:above + draw.choice((1, 2, 2, 3))] = stripes[None, :, None]
    return pixels


def near_scale(draw: random.Random, system: str) -> np.ndarray:
    """The badge at a scale so near 1 or 2 that it may count as that, or at exactly 2 in a window too low for a double."""
    width, height = draw.choice(((1034, 900), (1939, 1000), (1293, 1000), (1024, 799), (1024, 797), (1600, 1200), (2038, 1700), (2547, 1560), (2058, 1700), (2572, 1600), (1939, 1300)))
    if width == 1024:
        scale, bottom = height / 768, height
    else:
        across, down = {1034: (1024, 768), 1939: (1920, 1080), 1293: (1280, 720), 1600: (800, 600), 2038: (1024, 768), 2547: (1280, 720), 2058: (1024, 768), 2572: (1280, 720)}[width]
        times = min(width / across, height / down)
        scale, bottom = times * max(1.0, down / 768), (height + down * times) / 2
    pixels = np.full((height, width, 3), 90, np.uint8)
    made._paste(pixels, status_bar.drawn_badge(round(scale, 4), draw.random() < 0.5), round(width / 2 - 387 * scale), round(bottom - 24 * scale))
    return pixels


def sized_badge(draw: random.Random, system: str) -> np.ndarray:
    """`any_scale` with noise that brings the badge's score about the limit, so that a scale or place that is a little wrong is not enough."""
    pixels = any_scale(draw, system)
    seen = (pixels != 90).any(-1)
    noise = np.random.default_rng(draw.randrange(1 << 30)).normal(0, draw.uniform(20, 80), (int(seen.sum()), 1))
    pixels[seen] = np.clip(np.rint(pixels[seen] + noise), 0, 255).astype(np.uint8)
    return pixels


def tile_gap(draw: random.Random, system: str) -> np.ndarray:
    """A grey about the tiles' limit between or on the level's two tiles."""
    pixels = _bar(draw, system)
    left, top = status_bar.expected_place(pixels.shape)
    column = left + status_bar.StatusBar.areas["level"].x + draw.choice((11, 11, 0, 23, 24))
    pixels[top + draw.randrange(13), column] = status_bar.TILE + draw.randrange(-5, 7)
    return pixels


def bar_edge(draw: random.Random, system: str) -> np.ndarray:
    """A name of which one pixel is about as far from its edge's or the bar's brightness as it may be."""
    pixels = _bar(draw, system)
    left, top = status_bar.expected_place(pixels.shape)
    spec = status_bar.StatusBar.areas["name"]
    area = pixels[top + spec.y:top + spec.y + spec.height, left + spec.x:left + spec.x + spec.width]
    ys, xs = np.nonzero(area.min(-1) <= 170)
    n = draw.randrange(len(ys))
    area[ys[n], xs[n]] = np.clip(area[ys[n], xs[n]].astype(np.int16) + draw.choice(((2, 2, 2), (0, 3, 0), (-2, -2, -2), (0, -3, 0), (5, 2, 1), (1, 2, 2), (-1, -2, -2), (0, 2, 3), (0, -2, -3), (2, 3, 0))), 0, 255)
    return pixels


def shop_beside(draw: random.Random, system: str) -> np.ndarray:
    """A grey about the text's limit directly beside a letter."""
    pixels, side, _ = _one_row(draw)
    top = shop.FIRST + draw.choice((0, 18))
    line = pixels[top:top + 11, side:side + shop.WIDTH]
    ink = (line == shop.INK).all(-1)
    ys, xs = np.nonzero(cv2.dilate(ink.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & ~ink)
    n = draw.randrange(len(ys))
    line[ys[n], xs[n]] = draw.randrange(94, 107)
    return pixels


def shop_path(draw: random.Random, system: str) -> np.ndarray:
    """A thin line from an unknown pixel in a row's text to the gap round the row: along the line between its texts, or down past its small coin."""
    pixels, side, _ = _one_row(draw)
    top, path = shop.FIRST, []
    kind = draw.randrange(4)
    if kind == 0:  # along one of the rows between the two lines of text, and to it from the text above or below
        row, x = draw.choice((11, 12, 13, 14)), draw.randrange(60, 150)
        step = 1 if draw.random() < 0.5 else -1
        path = [(y, x) for y in (range(10, row + 1) if step == 1 else range(18, row - 1, -1))] + [(row, across) for across in range(x, shop.WIDTH + 6)]
    elif kind == 1:  # to the left into the coin's upper corner, and out again above it
        row = draw.choice((14, 15, 16))
        path = [(18, 15), (17, 14)] + [(y, 13) for y in range(16, row, -1)] + [(row, 12), (row - 1, 13)] + [(row - 1, across) for across in range(14, shop.WIDTH + 6)]
    else:  # to the left out of the text below, then down along one column, past the coin
        column, row = draw.choice((-1, 0, 1, 11, 12, 13, 14)), draw.choice((26, 27, 28, 29))
        path = [(row, across) for across in range(15, column - 1, -1)] + [(y, column) for y in range(row, 33)]
    for y, x in path:
        pixels[top + y, side + x] = (200, 40, 90)
    return pixels


def shop_gap(draw: random.Random, system: str) -> np.ndarray:
    """A row that does not read, with one pixel of another colour in one column of the gap beside it."""
    pixels, side, _ = _one_row(draw)
    _break_name(pixels, side, draw)
    pixels[shop.FIRST + draw.randrange(-7, 32), side + shop.WIDTH + draw.randrange(0, 7)] = (200, 40, 90)
    return pixels


def shop_told(draw: random.Random, system: str) -> np.ndarray:
    """A selected row that does not read, of which a row of pixels near its top, by which it is known as selected, has the plain colour."""
    pixels, side, _ = _one_row(draw, look=draw.choice(("dark", "white")))
    _break_name(pixels, side, draw)
    row = pixels[shop.FIRST - draw.randrange(1, 5), side:side + shop.WIDTH]
    row[(row == shop.SELECTED[0]).all(-1)] = draw.choice((shop.PLAIN, shop.SELECTED[1]))
    return pixels


def shop_scroll_rows(draw: random.Random, system: str) -> np.ndarray:
    """`shop_scroll` with one pixel changed in one of the lowest rows of the tier's icon above the count."""
    pixels = shop_scroll(draw, system)
    for side in (shop.STOCK, shop.OWN):
        shop.slot(pixels, side, 0)[6 + draw.randrange(11, 15), 12 + draw.randrange(18)] = (1, 2, 3)
    return pixels


def shop_last_column(draw: random.Random, system: str) -> np.ndarray:
    """After a count, a digit's tinted pixels, or the hand's, in the last or the next column of a further digit's place."""
    pixels, top, left = _place_after(draw)
    pixels[top:top + 11, left:left + 12] = slots.EMPTY
    column = left + draw.choice((6, 7, 8))
    if draw.random() < 0.7:
        for row in draw.sample(range(5, 9), draw.choice((2, 3))):
            pixels[top + 1 + row, column] = slots.FILL[row]
    else:
        colours, shows = _hand(draw)
        made._paste(pixels, colours, column - int(np.nonzero(shows.any(0))[0][0]) if shows.any() else column, top - draw.randrange(20), shows)
    return pixels


def shop_few_right(draw: random.Random, system: str) -> np.ndarray:
    """After a count, the hand's colours over all of a further digit but a few of its pixels."""
    pixels, top, left = _place_after(draw)
    inside, outline = slots._digits()[draw.choice("0123456789")]
    digit = np.zeros((*inside.shape, 3), np.uint8)
    digit[1:-1][inside[1:-1]] = slots._colours(inside)
    place = pixels[top:top + 11, left:left + inside.shape[1]]
    place[:] = digit
    place[~(inside | outline)] = (60, 140, 200)
    ys, xs = np.nonzero(inside | outline)
    left_showing = draw.randrange(1, 6)
    corner = draw.choice((ys + xs, ys - xs, -ys + xs, -ys - xs, ys, -ys))
    order = np.argsort(corner, kind="stable")[left_showing:]
    apart = [n for n in order if min(max(abs(int(ys[n] - ys[m])), abs(int(xs[n] - xs[m]))) for m in np.argsort(corner, kind="stable")[:left_showing]) > 1]
    place[ys[order], xs[order]] = draw.choice(((153, 136, 102), (119, 102, 85)))
    place[ys[apart], xs[apart]] = slots.HAND[draw.randrange(4, 6)]
    if draw.random() < 0.5:  # what is beside the hand but shows no pixel of a digit is covered too
        grown = cv2.dilate((place == slots.HAND[4]).all(-1).astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
        place[grown & (place == (153, 136, 102)).all(-1)] = slots.HAND[4]
    return pixels


def shop_slot_end(draw: random.Random, system: str) -> np.ndarray:
    """A count so long that only a few columns are left of its slot, with the left side of a further digit in them, or a hand's pixels too."""
    counts = [count for count in ("1111111", "1000", "11000", "111000", "1111000", "110000", "2000", "21111", "111111", "11111", "200000", "2111111") if 28 <= sum(slots._digits()[d][0].shape[1] for d in count) <= 33]
    pixels, side, pen = _one_row(draw, count=draw.choice(counts))
    slot = shop.slot(pixels, side, 0)
    inside, outline = slots._digits()[draw.choice("0123456789")]
    digit = np.zeros((*inside.shape, 3), np.uint8)
    digit[1:-1][inside[1:-1]] = slots._colours(inside)
    area = slot[slots.DIGITS_TOP - 1:slots.DIGITS_TOP + 10, pen:pen + inside.shape[1]]
    shows = (inside | outline)[:, :area.shape[1]]
    area[shows] = digit[:, :area.shape[1]][shows]
    if draw.random() < 0.6:
        area[draw.randrange(4, 11):] = slots.HAND[draw.choice((4, 5))]
    return pixels


def shop_cape(draw: random.Random, system: str) -> np.ndarray:
    """The Moon and Sun Cape's cloud beside a count of 1, whose colours are those of a digit."""
    pixels, side, _ = _one_row(draw, count=draw.choice(("1", "1", "7", "11")))
    art = slots._art()[0]
    slot = shop.slot(pixels, side, 0)
    slot[slots.DIGITS_TOP - 1:slots.DIGITS_TOP + 10, slots.ART_LEFT:slots.ART_LEFT + art.shape[1]] = art
    if draw.random() < 0.3:
        slot[slots.DIGITS_TOP - 1 + draw.randrange(11), slots.ART_LEFT + draw.randrange(10)] = 0
    return pixels


def shop_blue(draw: random.Random, system: str) -> np.ndarray:
    """After a count, enough of the hand's colours, of which so many are away from a blue that has about so much more blue than red as no hand has."""
    pixels, top, left = _place_after(draw)
    place = pixels[top:top + 11, left:left + 8]
    place[:] = (90, 90, 90)
    many = draw.randrange(5, 11)
    place[8 + np.arange(many) // 5, np.arange(many) % 5] = slots.HAND[0]
    place[:4, :7] = slots.HAND[draw.choice((0, 0, 1))]
    place[draw.randrange(4), 7] = (100 + slots.TOO_BLUE + draw.randrange(-5, 6), 150, 100)
    return pixels


# The pointer's hand. Whether it is found shows in a count that it hides, when only its outline or white reaches into the place of a further digit, and in
# a row that does not read, which is not in plain view while the hand touches it.

OTHER = (60, 140, 200)  # near none of the hand's colours


def _form(name: str) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """A form's colours, and where it is solid, has its own colours, and has its black outline."""
    form = pointer._forms()[0][pointer._index()[name]]
    return form[2].copy(), form[1], form[3] > 0, form[1] & (form[2] == 0).all(-1)


def _beside_the_count(draw: random.Random) -> tuple[np.ndarray, int, int, tuple]:
    """A window with one count, and a hand's place and form of which one to three columns reach into the place of a further digit."""
    pixels, top, left = _place_after(draw)
    pixels[top:top + 11, left:left + 12] = OTHER
    colours, solid, own, outline = _form(draw.choice([form[0] for form in pointer._forms()[0] if not form[5].any()]))
    x = left + 8 - draw.randrange(1, 4) - int(np.nonzero(solid.any(0))[0][0])
    return pixels, x, top - draw.randrange(0, 26), (colours, solid, own, outline)


def hand_shares(draw: random.Random, system: str) -> np.ndarray:
    """A hand of whose own pixels, outline or all pixels about so many are left as it is found by."""
    pixels, x, y, (colours, solid, own, outline) = _beside_the_count(draw)
    random_, by = np.random.default_rng(draw.randrange(1 << 30)), draw.randrange(-2, 3)
    kind = draw.randrange(4)
    for part, share in ((own, pointer.HAND_SHARE),) if kind == 0 else ((solid, pointer.HAND_SHARE),) if kind == 1 else ((outline, pointer.OUTLINE_SHARE),) if kind == 2 else ():
        ys, xs = np.nonzero(part)
        lost = random_.permutation(len(ys))[round(share * len(ys) - 0.5) + by:]
        if kind == 1:  # what is lost of the own pixels stays near another of the hand's colours, or black is lost as white
            for n in lost:
                colours[ys[n], xs[n]] = OTHER if draw.random() < 0.5 else (255, 255, 221) if own[ys[n], xs[n]] and colours[ys[n], xs[n], 0] < 215 else (255, 255, 255) if not own[ys[n], xs[n]] else OTHER
        else:
            colours[ys[lost], xs[lost]] = OTHER
    if kind == 3:  # all of a kind of its pixels about as far from their colour as they may be
        part, much = draw.choice((own, own, outline)), pointer.NEAR_HAND_PICTURE + draw.randrange(-2, 3)
        off = np.zeros(3, np.int16)
        off[draw.randrange(3)] = much
        dark = colours[part].astype(np.int16)
        colours[part] = np.where(dark + off > 255, dark - off, dark + off)
    made._paste(pixels, colours, x, y, solid)
    return pixels


def hand_edge(draw: random.Random, system: str) -> np.ndarray:
    """A hand of which so few pixels are inside the window as it is just found by, touching a row that does not read."""
    pixels = made.window(draw, most=0)
    row = draw.randrange(shop.ROWS)
    for one in range(row + 1):
        made._row(pixels, shop.STOCK, one, "Leaf", "50", draw)
    first = shop.FIRST + row * shop.PITCH
    pixels[first + 3, shop.STOCK + 1:shop.STOCK + 20] = shop.PLAIN
    colours, solid, own, _ = _form(draw.choice(made.FORMS))
    fits = [(x, y) for x in range(-31, -20) for y in range(first - 30, first + 28)
            if solid[:, 4 - x:].any() and abs(int(own[max(0, -y):, -x:].sum()) - pointer.HAND_SEEN) <= 1 and not solid[:, 6 - x:].any()]
    if fits:
        made._paste(pixels, colours, *draw.choice(fits), solid)
    return pixels


def hand_two(draw: random.Random, system: str) -> np.ndarray:
    """Two hands whose squares just overlap or just do not, the one beside the count a little spoilt."""
    pixels, x, y, (colours, solid, own, outline) = _beside_the_count(draw)
    ys, xs = np.nonzero(solid)
    lost = np.random.default_rng(draw.randrange(1 << 30)).permutation(len(ys))[:draw.randrange(3, 40)]
    spoilt = colours.copy()
    spoilt[ys[lost], xs[lost]] = OTHER
    made._paste(pixels, spoilt, x, y, solid)
    across, down = draw.choice(((draw.choice((31, 32, 33)), draw.randrange(-20, 21)), (draw.randrange(0, 21), draw.choice((-33, -32, -31, 31, 32, 33)))))
    made._paste(pixels, colours, x + across, y + down, solid)
    return pixels


def shop_shift(draw: random.Random, system: str) -> np.ndarray:
    """Tabs, a button for recharging, a count or a row's texts by a pixel beside their place, or tabs one pixel wide."""
    kind = draw.randrange(4)
    if kind == 0:
        pixels = _shop(draw)
        chosen, back = draw.choice(tuple(shop.TABS.values())), draw.choice((shop.ALL, shop.BUY_BACK))
        pixels[shop.TAB_ROW - 6:shop.TAB_ROW + 6] = made.GAP
        for at in (*shop.TABS.values(), shop.ALL, shop.BUY_BACK):
            pixels[shop.TAB_ROW, at] = shop.CHOSEN if at in (chosen, back) else shop.NOT_CHOSEN
        return pixels
    pixels, side, _ = _one_row(draw, count=draw.choice((None, "1", "48")))
    x, y, width, height = draw.choice(((side, shop.FIRST, shop.WIDTH, 11), (side + 1, shop.FIRST + 18, shop.WIDTH - 1, 11), (side - 40, shop.FIRST - 3, 32, 32)))
    part = pixels[y - 1:y + height + 1, x:x + width]
    part[:] = np.roll(part, draw.choice(((0, 1), (0, -1), (1, 0), (-1, 0))), (0, 1))
    return pixels


def one_level(draw: random.Random, system: str) -> np.ndarray:
    """One or a few pixels of a bar at exactly a limit of brightness, or a level beside it."""
    pixels = _bar(draw, system)
    left, top = status_bar.expected_place(pixels.shape)
    spec = status_bar.StatusBar.areas[draw.choice(("level", "level", "exp", "hp", "mp", "name", "job"))]
    limit = draw.choice((status_bar.INK, status_bar.TILE, status_bar.WHITE, status_bar.DIGIT)) + draw.choice((0, 1, 1, 2))
    area = pixels[top + spec.y:top + spec.y + spec.height, left + spec.x:left + spec.x + spec.width]
    where = area.min(-1) > 150 if draw.random() < 0.5 else area.min(-1) <= 150
    ys, xs = np.nonzero(where)
    for n in draw.sample(range(len(ys)), min(len(ys), draw.choice((1, 1, 2, 5)))):
        area[ys[n], xs[n]] = draw.choice(((limit,) * 3, (limit, min(255, limit + 8), 255), (max(0, limit - 100), limit, limit + 34 if limit < 220 else 255)))
    return pixels


def bar_threes(draw: random.Random, system: str) -> np.ndarray:
    """A bar of whose rows, behind a name and a job, so many are just as far from their colour in one channel as they may be."""
    pixels = _bar(draw, system)
    left, top = status_bar.expected_place(pixels.shape)
    for text in ("name", "job"):
        spec = status_bar.StatusBar.areas[text]
        area = pixels[top + spec.y:top + spec.y + spec.height, left + spec.x:left + spec.x + spec.width]
        plain = ~(cv2.dilate((area.min(-1) > 170).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0)
        for n in draw.sample(range(33), draw.choice((1, 4, 14))):
            row, channel = divmod(n, 3)
            its = area[row, :, channel]
            its[plain[row]] = status_bar.BEHIND[text][row][channel] + draw.choice((-3, 3) if draw.random() < 0.97 else (-4, 4))
    return pixels


def coin_far(draw: random.Random, system: str) -> np.ndarray:
    """A coin of which some pixels are in one channel as far from their colour as the first few pixels looked at may be, or one level further."""
    pixels = _shop(draw)
    x, y = shop.COIN
    coin = shop._coin()._bgr.astype(np.int16)
    much = np.random.default_rng(draw.randrange(1 << 30)).random(coin.shape[:2]) < 0.6
    channel, off = draw.randrange(3), draw.choice((39, 40, 41))
    coin[much, channel] += np.where(coin[much, channel] + off > 255, -off, off).astype(np.int16)
    pixels[y:y + coin.shape[0], x:x + coin.shape[1]] = coin.astype(np.uint8)
    return pixels


def total_end(draw: random.Random, system: str) -> np.ndarray:
    """A line down just beside or just inside an end of the player's mesos."""
    pixels = _shop(draw)
    x, y, width, height = shop.TOTAL
    pixels[y:y + height, draw.choice((x - 1, x, x + width - 1, x + width))] = OTHER
    return pixels


def shop_fill(draw: random.Random, system: str) -> np.ndarray:
    """A count whose fill is a grey at the limit, or a level beside it."""
    pixels, side, pen = _one_row(draw, count=draw.choice(("1", "7", "48")))
    area = shop.slot(pixels, side, 0)[slots.DIGITS_TOP - 1:slots.DIGITS_TOP + 10, :pen]
    area[area[..., 0] == 255] = slots.BRIGHT + draw.choice((-1, 0, 1, 2))
    return pixels


def shop_cut(draw: random.Random, system: str) -> np.ndarray:
    """A name cut just where only one item can have it, or a letter sooner."""
    names = sorted({item.name for item in items.table() if item.name.isascii()})
    while True:
        n = draw.randrange(1, len(names) - 1)
        name = names[n]
        shared = max(sum(1 for _ in takewhile(lambda pair: pair[0] == pair[1], zip(name, other))) for other in (names[n - 1], names[n + 1]))
        shown = name[:shared + draw.choice((0, 1, 1))] + "..."
        if 3 < shared < len(name) - 4 and font_width(shown) <= shop.WIDTH - 6:
            return _one_row(draw, shown)[0]


def shop_edge(draw: random.Random, system: str) -> np.ndarray:
    """The button for recharging with an edge in a grey about the limit of the text's brightness."""
    pixels, side = made.window(draw, most=0), draw.choice((shop.STOCK, shop.OWN))
    made._row(pixels, side, 0, "Kumbi Throwing Stars", "500", draw, recharge=" 420")
    pixels[shop.FIRST + draw.randrange(1, 9), side + shop.BUTTON] = shop.INK_BELOW + draw.randrange(-1, 2)
    return pixels


# Tuned: made again and again until a measure of theirs lies just beside its limit.

def _tuned(make: Callable[[float], np.ndarray], measure: Callable[[np.ndarray], float], aim: float, most: float) -> np.ndarray:
    """The picture of `make` with the strength, up to `most`, at which `measure`, which grows with it, comes nearest to `aim`."""
    low, high = 0.0, most
    for _ in range(14):
        middle = (low + high) / 2
        low, high = (middle, high) if measure(make(middle)) < aim else (low, middle)
    return make(high)


def tuned_coin(draw: random.Random, system: str) -> np.ndarray:
    """A coin whose mean squared difference is just under or over the limit."""
    pixels = _shop(draw)
    x, y = shop.COIN
    where = np.s_[y:y + shop._coin()._bgr.shape[0], x:x + shop._coin()._bgr.shape[1]]
    coin = pixels[where].copy()
    noise = np.random.default_rng(draw.randrange(1 << 30)).uniform(-1, 1, coin.shape)
    pixels[where] = _tuned(lambda much: np.clip(np.rint(coin + much * noise), 0, 255).astype(np.uint8), lambda made_: float(((made_.astype(float) - coin) ** 2).mean()),
                                        shop.NEAR_COIN + draw.randrange(-14, 15), 80)
    return pixels


def tuned_badge(draw: random.Random, system: str) -> np.ndarray:
    """The badge at a scale of one of the largest game sizes in a window, or a little beside it, under so much noise that its score is just over the limit."""
    across, down = draw.choice(((2732, 1536), (3840, 2160), (3840, 2160), (2560, 1600), (1920, 1200)))
    height = down + draw.choice((draw.randrange(-60, 0), 28, 31, 46))
    pixels, scale = np.full((height, across, 3), 90, np.uint8), draw.choice((down, down, down - 61, down + 61, down - 86, down + 86)) / 768
    noise = np.random.default_rng(draw.randrange(1 << 30)).normal(0, 1, (*(drawn := status_bar.drawn_badge(round(scale, 4), False)).shape[:2], 1))
    x, y = round(across / 2 - 387 * scale), round(height - 24 * scale)

    def make(much: float) -> np.ndarray:
        return np.clip(np.rint(drawn + much * noise), 0, 255).astype(np.uint8)

    part = _tuned(make, lambda seen: -float(cv2.matchTemplate(seen, drawn, cv2.TM_CCOEFF_NORMED).max()), -status_bar.OTHER_SCALE - draw.uniform(-0.012, 0.012), 200)
    made._paste(pixels, part, x, y)
    return pixels


def near_two(draw: random.Random, system: str) -> np.ndarray:
    """The badge at a scale just inside or outside of what counts as 1 or 2."""
    width, height, across, down = draw.choice(((808, 700, 800, 600), (1608, 1300, 800, 600), (1592, 1300, 800, 600), (1034, 900, 1024, 768), (2547, 1436, 1280, 720)))
    times = min(width / across, height / down)
    pixels = np.full((height, width, 3), 90, np.uint8)
    made._paste(pixels, status_bar.drawn_badge(round(times, 4), draw.random() < 0.5), round(width / 2 - 387 * times), round((height + down * times) / 2 - 24 * times))
    return pixels


def tuned_spread(draw: random.Random, system: str) -> np.ndarray:
    """A doubled bar half a pixel lower than its blocks, so that it is found from two starts of them, which measure nearly alike, and a line about the first
    row that is measured, which adds to one of them."""
    small = np.full((720, 800, 3), 90, np.uint8)
    made.bar(small, "level-41" if system == "mac" else "level-48", draw.choice((None, "100")), job=draw.choice(status_bar.JOBS))
    pixels = cv2.warpAffine(made.doubled(small), np.float32([[1, 0, 0], [0, 1, draw.choice((0.45, 0.5, 0.55))]]), (1600, 1440), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    top, left = status_bar.expected_place(small.shape)[::-1]
    first = 2 * (top - analysis.ABOVE)
    pixels[first + draw.choice((-3, -2, -1, 0, 1)):][:draw.choice((1, 2, 2))] = draw.choice((255, 200, 10))
    lines, sign = (np.arange(16) + draw.randrange(2)) // 2 % 2, draw.choice((1, -1))

    def make(much: float) -> np.ndarray:
        its = pixels.copy()
        its[2 * top + 28:2 * top + 44] = np.rint(20 + lines * much)[:, None, None].astype(np.uint8)
        return its

    return _tuned(make, lambda its: sign * (analysis._spread(its, top, left, 0, 0) - analysis._spread(its, top, left, 1, 0)), draw.uniform(-0.9, 0.9), 235)


def another_size(draw: random.Random, system: str) -> np.ndarray:
    """The badge as it would stand if one of the game's sizes were a little different, or as it does stand, under so much noise that its score is just over
    the limit: only the right scale at the right place finds it, and no other may."""
    n, by = draw.randrange(len(status_bar.GAME_SIZES)), draw.choice((-1, 0, 1))
    size, side = list(status_bar.GAME_SIZES[n]), draw.randrange(2)
    size[side] += by * round(size[side] / 25)
    sizes = status_bar.GAME_SIZES
    status_bar.GAME_SIZES = (*sizes[:n], tuple(size), *sizes[n + 1:])
    try:
        width, height = draw.choice(((size[0], size[1] + draw.choice((28, 31, 46))), (size[0], size[1] + draw.choice((28, 31, 46))), draw.choice(SCREENS), (3840, 2400)))
        scales = status_bar.default_scales(width, height)
    finally:
        status_bar.GAME_SIZES = sizes
    pixels = np.full((height, width, 3), 90, np.uint8)
    if scales:
        at = draw.choice(scales[:2] if draw.random() < 0.5 else scales)
        drawn = status_bar.drawn_badge(round(at.scale, 4), False)
        noise = np.random.default_rng(draw.randrange(1 << 30)).normal(0, 1, (*drawn.shape[:2], 1))
        part = _tuned(lambda much: np.clip(np.rint(drawn + much * noise), 0, 255).astype(np.uint8), lambda seen: -float(cv2.matchTemplate(seen, drawn, cv2.TM_CCOEFF_NORMED).max()),
                      -status_bar.OTHER_SCALE - draw.uniform(0, 0.012), 200)
        made._paste(pixels, part, round(at.x), round(at.y))
    return pixels


def shop_outline(draw: random.Random, system: str) -> np.ndarray:
    """A count whose outline, or one pixel of it, is a grey about the limit."""
    pixels, side, pen = _one_row(draw, count=draw.choice(("1", "7", "48")))
    area = shop.slot(pixels, side, 0)[slots.DIGITS_TOP - 1:slots.DIGITS_TOP + 10, :pen]
    ys, xs = np.nonzero((area == 0).all(-1))
    chosen = np.arange(len(ys)) if draw.random() < 0.5 else draw.randrange(len(ys))
    area[ys[chosen], xs[chosen]] = draw.randrange(slots.DARK - 4, slots.DARK + 5)
    return pixels


def shop_blue_outline(draw: random.Random, system: str) -> np.ndarray:
    """A count whose outline is a dark blue about as bright as the limit: a grey would be taken for the text's colour."""
    pixels, side, pen = _one_row(draw, count=draw.choice(("1", "7", "48")))
    area = shop.slot(pixels, side, 0)[slots.DIGITS_TOP - 1:slots.DIGITS_TOP + 10, :pen]
    area[(area == 0).all(-1)] = (110, slots.DARK - 1 + draw.randrange(-4, 5), 45)
    return pixels


def shop_first_column(draw: random.Random, system: str) -> np.ndarray:
    """A thin line from a row's price, by the place above the coin, down the row's first column, or the one beside it, to the gap."""
    pixels, side, _ = _one_row(draw)
    column, top = draw.choice((0, 0, 1)), shop.FIRST
    path = [(18, 15), (17, 14), (16, 13), (15, 13)] + [(14, across) for across in range(12, column, -1)] + [(y, column) for y in range(15, 33)]
    for y, x in path:
        pixels[top + y, side + x] = (200, 40, 90)
    return pixels


def one_row_less(draw: random.Random, system: str) -> np.ndarray:
    """A bar at double size whose picture lost its first row, so that it is a row lower than any picture in which a doubled bar is looked for."""
    small = np.full((720, 800, 3), 90, np.uint8)
    made.bar(small, "level-41" if system == "mac" else "level-48")
    return made.doubled(small)[1:]


def shop_button(draw: random.Random, system: str) -> np.ndarray:
    """The button for recharging with one pixel of another colour in or beside its left edge."""
    pixels, side = made.window(draw, most=0), draw.choice((shop.STOCK, shop.OWN))
    made._row(pixels, side, 0, "Kumbi Throwing Stars", "500", draw, recharge=" 420")
    pixels[shop.FIRST + draw.choice((-1, 0, 1, 2, 7, 8, 9, 10)), side + shop.BUTTON + draw.randrange(4)] = (200, 40, 90)
    return pixels


def shop_name_end(draw: random.Random, system: str) -> np.ndarray:
    """A name whose last letter ends in one of the last columns that a name has, or just before them; with the button for recharging, those before it."""
    recharge = draw.choice((None, " 420"))
    width = shop.WIDTH if recharge is None else shop.BUTTON - 1
    aim, text = width - draw.randrange(1, 5), "Qwerty "
    while True:
        text = text + draw.choice("abcdefhikmnortuvwx") if font_width(text) < width - 8 else "Qwerty "
        filled = np.flatnonzero(font().draw(text, width=width + 40, start=shop.ROW_PEN).any(0))
        if len(filled) and filled[-1] == aim:
            break
    pixels, side = made.window(draw, most=0), draw.choice((shop.STOCK, shop.OWN))
    made._row(pixels, side, 0, text, "50", draw, "plain" if recharge else draw.choice(("plain", "plain", "white", "dark")), recharge=recharge)
    return pixels


def _plain_row(draw: random.Random, look: str = "plain") -> tuple[np.ndarray, int]:
    """A row that does not read, with nothing over it and a small item, so that it is certainly in plain view."""
    pixels, side, _ = _one_row(draw, look=look)
    _break_name(pixels, side, draw)
    slot = shop.slot(pixels, side, 0)
    slot[1:35, 1:35] = slots.EMPTY
    slot[12:20, 14:22] = (60, 140, 60)
    return pixels, side


def shop_halo(draw: random.Random, system: str) -> np.ndarray:
    """One pixel of another colour, not dark, beside a letter or one pixel further, in a row that reads or does not."""
    pixels, side = _plain_row(draw) if draw.random() < 0.5 else _one_row(draw)[:2]
    line = pixels[shop.FIRST + draw.choice((0, 18)):, side:side + shop.WIDTH][:11]
    ink = (line == shop.INK).all(-1)
    ys, xs = np.nonzero(cv2.dilate(ink.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool) & ~ink)
    n = draw.randrange(len(ys))
    line[ys[n], xs[n]] = (120, 220, 60)
    return pixels


def shop_odd(draw: random.Random, system: str) -> np.ndarray:
    """One pixel of another colour at an edge of a row's lines, coin or gap, in a row that does not read but is else in plain view."""
    pixels, side = _plain_row(draw)
    down = draw.choice((-8, -7, -6, -4, -3, -1, 0, 10, 11, 12, 13, 14, 15, 17, 18, 27, 28, 29, 30, 31, 32))
    across = draw.choice((-5, -4, -1, 0, 1, 12, 13, 14, 15, 16, *range(shop.WIDTH - 3, shop.WIDTH + 7)))
    pixels[shop.FIRST + down, side + across] = (200, 40, 90)
    return pixels


def shop_cut_digit(draw: random.Random, system: str) -> np.ndarray:
    """A count that leaves three to six columns of its slot free, with the left side of a further digit in them."""
    free = draw.randrange(3, 7)
    wide = {digit: inside.shape[1] for digit, (inside, _) in slots._digits().items()}
    while True:
        count = draw.choice("123456789") + "".join(draw.choice("0123456789") for _ in range(draw.randrange(3, 7)))
        pen = sum(wide[digit] for digit in count)
        if pen == 36 - free:
            break
    pixels, side, _ = _one_row(draw, count=count)
    slot = shop.slot(pixels, side, 0)
    inside, outline = slots._digits()[draw.choice("0245789")]
    drawn = np.zeros((*inside.shape, 3), np.uint8)
    drawn[1:-1][inside[1:-1]] = slots._colours(inside)
    place = slot[slots.DIGITS_TOP - 1:slots.DIGITS_TOP + 10, pen:]
    seen = (inside | outline)[:, :place.shape[1]]
    place[:, :inside.shape[1]][seen] = drawn[:, :place.shape[1]][seen]
    return pixels


def shop_white_reach(draw: random.Random, system: str) -> np.ndarray:
    """A selected row in white, with one white pixel in the row of pixels above or below one of its texts, or a row further."""
    pixels, _, _ = _one_row(draw, look="white")
    top = shop.FIRST + draw.choice((0, 18))
    for side in (shop.STOCK, shop.OWN):
        pixels[top + draw.choice((-2, -1, 11, 12)), side + draw.randrange(100, 125)] = shop.WHITE
    return pixels


def shop_button_edge(draw: random.Random, system: str) -> np.ndarray:
    """The button for recharging with one bright pixel in its black edge, in the first or last row that is looked at, or just beside those."""
    pixels, side = made.window(draw, most=0), draw.choice((shop.STOCK, shop.OWN))
    made._row(pixels, side, 0, "Kumbi Throwing Stars", "500", draw, recharge=" 420")
    pixels[shop.FIRST + draw.choice((0, 1, 8, 9)), side + shop.BUTTON] = (120, 220, 60)
    return pixels


def hand_above(draw: random.Random, system: str) -> np.ndarray:
    """The hand over a slot, so that its lowest or highest row lies at the first or last row of the place of a further digit after the count, or just beside it."""
    pixels, side, pen = _one_row(draw, count=draw.choice(("1", "7")))
    form = draw.choice(made.FORMS)
    solid = _form(form)[1]
    x, y = shop.PICTURE[side]
    rows = np.flatnonzero(solid.any(1))
    top = slots.DIGITS_TOP + draw.choice((-3, -2, -1, 0)) - rows[-1] if draw.random() < 0.5 else slots.DIGITS_TOP + draw.choice((8, 9, 10, 11)) - rows[0]
    made._hand(pixels, x + pen + draw.randrange(-12, 6), int(y + top), form)
    return pixels


def coin_many(draw: random.Random, system: str) -> np.ndarray:
    """A shop beside so many coins, each nearly like the picture, that the search gives up, or beside not quite as many."""
    window, coin = made.window(draw, most=1), shop._coin()._bgr.astype(np.int16)
    x, y = shop.COIN
    high, wide = coin.shape[:2]
    window[y:y + high, x:x + wide] = np.where(coin > 128, coin - 1, coin + 1)  # not exact, and the nearest of all
    down, across = 50, draw.choice((20, 42))
    tile = np.where(coin > 128, coin - 6, coin + 6).astype(np.uint8)
    pixels = np.full((max(376, down * high), 461 + across * wide, 3), 90, np.uint8)
    pixels[:376, :461] = window
    pixels[:down * high, 461:] = np.tile(tile, (down, across, 1))
    return pixels


KINDS: dict[str, tuple[int, Callable[[random.Random, str], np.ndarray]]] = {  # and how often each is tried
    "bar": (8, bar), "whole_bar": (2, whole_bar), "badge": (2, badge), "other_scale": (1, other_scale), "doubles": (1, doubles), "shop_text": (10, shop_text), "shop_look": (6, shop_look),
    "shop_hand": (9, shop_hand), "shop_count": (9, shop_count),
    "bar_levels": (6, bar_levels), "bar_behind": (12, bar_behind), "bar_labels": (4, bar_labels), "low_strip": (2, low_strip), "any_scale": (3, any_scale), "dark_double": (1, dark_double),
    "shop_tabs": (2, shop_tabs), "shop_coin": (2, shop_coin), "shop_unread": (14, shop_unread), "shop_view": (12, shop_view), "shop_selected": (3, shop_selected), "shop_scroll": (4, shop_scroll),
    "shop_piece": (10, shop_piece), "shop_creams": (12, shop_creams), "shop_digit": (12, shop_digit),
    "one_label": (4, one_label), "bar_spread": (3, bar_spread), "near_scale": (2, near_scale), "sized_badge": (10, sized_badge), "tile_gap": (2, tile_gap), "bar_edge": (6, bar_edge),
    "shop_beside": (3, shop_beside), "shop_path": (6, shop_path), "shop_gap": (2, shop_gap), "shop_told": (2, shop_told), "shop_scroll_rows": (3, shop_scroll_rows),
    "shop_last_column": (4, shop_last_column), "shop_few_right": (5, shop_few_right), "shop_slot_end": (5, shop_slot_end), "shop_cape": (1, shop_cape), "shop_blue": (4, shop_blue),
    "tuned_coin": (1, tuned_coin), "tuned_badge": (4, tuned_badge), "near_two": (1, near_two), "tuned_spread": (4, tuned_spread), "another_size": (10, another_size), "shop_outline": (2, shop_outline), "shop_first_column": (1, shop_first_column), "shop_blue_outline": (1, shop_blue_outline),
    "hand_shares": (12, hand_shares), "hand_edge": (3, hand_edge), "hand_two": (4, hand_two), "shop_shift": (4, shop_shift), "one_level": (8, one_level),
    "bar_threes": (6, bar_threes), "coin_far": (1, coin_far), "total_end": (1, total_end), "shop_fill": (1, shop_fill), "shop_cut": (1, shop_cut),
    "one_row_less": (1, one_row_less), "shop_edge": (1, shop_edge),
    "shop_button": (3, shop_button), "shop_name_end": (2, shop_name_end), "shop_halo": (4, shop_halo), "shop_odd": (8, shop_odd), "shop_cut_digit": (2, shop_cut_digit), "coin_many": (0, coin_many),
    "shop_white_reach": (1, shop_white_reach), "shop_button_edge": (1, shop_button_edge), "hand_above": (1, hand_above)}


def picture(kind: str, number: int) -> tuple[np.ndarray, bool, str]:
    """The picture, whether it is read as a browser's, and whose letters it shows."""
    draw = random.Random(f"{kind} {number}")
    system, browser = draw.choice(("mac", "mac", "windows")), draw.random() < 0.6 or kind in ("shop_coin", "tuned_coin", "shop_outline", "shop_blue_outline", "hand_shares", "hand_two", "coin_far", "shop_fill", "shop_edge", "shop_halo", "coin_many")
    with extend._reading_as(False, made.SYSTEMS[system]):
        pixels = np.ascontiguousarray(KINDS[kind][1](draw, system))
    if browser and draw.random() < 0.2 and kind not in ("other_scale", "doubles", "any_scale", "dark_double", "bar_spread", "near_scale", "sized_badge", "tuned_badge", "near_two", "tuned_spread", "another_size", "coin_many"):
        pixels = made.SENDERS[system](pixels, draw.randrange(2), draw.randrange(2))
    return pixels, browser, made.SYSTEMS[system]


def chosen(path: Path) -> Iterator[tuple[str, np.ndarray]]:
    """The pictures that the list names, each with the name of its file without the ending."""
    for one in json.loads(path.read_text(encoding="utf-8")) if path.is_file() else ():
        pixels, browser, letters = picture(one["kind"], one["number"])
        system = next(system for system, its in made.SYSTEMS.items() if its == letters)
        yield f"limit-{one['kind']}-{one['number']:05}-{'sent' if browser else 'own'}-{system}", pixels
