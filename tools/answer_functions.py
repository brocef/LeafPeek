"""The cases of the Rust trial's book `functions.jsonl`: the functions of OpenCV, NumPy and `leafpeek.engine.colours` that are hard to write again, on
small made arrays, with cases at their limits. `tools/answers.py functions` writes the book."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from typing import Any

import cv2
import numpy as np

from leafpeek import extend
from leafpeek.builtin import gain_messages, pointer, shop, shop_rows, slots, status_bar
from leafpeek.engine import analysis, colours, find, glyphs, spacing
from leafpeek.engine.colours import brightness, near, snapped
from leafpeek.tables import items

MODULES = (analysis, colours, find, glyphs, spacing, status_bar, shop, shop_rows, slots, pointer, gain_messages, items)
# The named numbers that both have, by module. A picture shows a wrong one only when something in it lies between the wrong and the right number, so
# each is compared itself. That the readers use it, the pictures show, by a big change of it.
CONSTANTS = {
    "analysis": "STARTS ABOVE",
    "colours": "LIGHT LIGHT_MAC NO_COLOUR",
    "find": "ROUGH MOST",
    "glyphs": "SPACE",
    "spacing": "SPACES",
    "status_bar": "LABELS MATCH NEAR INK TILE WHITE DIGIT STEADY JOBS GAME_SIZES OTHER_SCALE TITLE_BAR FRAME BEHIND EDGE NEAR_EDGE NEAR_TINT KEPT",
    "shop": ("COIN TOTAL ROWS PITCH FIRST WIDTH INK WHITE ROW_PEN M_GAP PLAIN SELECTED BUTTON BUTTON_COLOURS TAB_ROW TABS NEAR INK_BELOW "
             "NEAR_BACKGROUND NEAR_COIN ALL BUY_BACK CHOSEN NOT_CHOSEN TIER_CUT COUNT_ROWS TEXT SLOT_TOP NEAR_INK COLOURS"),
    "shop_rows": "GAP NEAR_GAP LINE ABOVE BELOW EMPTY DIVIDER BESIDE",
    "slots": ("SHADOW DIGITS_TOP FILL HAND_CREAMS HAND_SHADES HAND HIDES HAND_BODY NEAR_EMPTY NEAR_FRAME NEAR_BLACK NEAR_SHADOW FRAME_SHOWN "
              "BACKGROUND_SHOWN BRIGHT DARK NEAR_HAND TOO_BLUE HAND_LEFT ART_LEFT TINTED PLACE MIN_TINTED EXACT_SHOWN SHOWN_SHARE NEAR_FILL "
              "NEAR_BAND BAND_SHOWN BRIGHT_UNDER DARK_UNDER LEAST_UNDER MOST_UNDER SIZE SOLID_COMPARED EMPTY EDGE COOLDOWN_TIMES "
              "COOLDOWN_PLUS"),
    "pointer": "SIZE OUT HAND_SEEN HAND_SHARE NEAR_HAND_PICTURE OUTLINE_SHARE DARK_LIMIT BLACK WHITE",
    "gain_messages": "ROWS MOST_READINGS",
    "items": "SCROLL_PART OFF SAME GAP OFF_UNDER SAME_UNDER FINGERPRINT",
}


def constant(name: str) -> list[float | str]:
    """The numbers and texts of a module's constant, `<module>:<name>`, one after the other."""
    module, name = name.split(":")
    return list(_parts(getattr(next(one for one in MODULES if one.__name__.endswith(f".{module}")), name)))


def _shown(found: tuple[str, items.Item | None] | None) -> list[Any] | None:
    """The name, and whether one item alone has it."""
    return found and [found[0], found[1] is not None]


def _parts(value: Any) -> Iterator[float | str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, (int, float, np.number)):
        yield float(value)
    elif isinstance(value, (slice, range)):
        yield from (float(value.start), float(value.stop))
    elif isinstance(value, dict):
        yield from _parts(tuple(value.items()))
    else:
        for one in value:
            yield from _parts(one)


def read_area(reader: str, pixels: np.ndarray, browser: bool) -> dict[str, Any]:
    """What one reader of the status bar or the shop gives for a cut-out of its area."""
    its = next(one for one in (*status_bar.EXTENSION.readers, *shop.EXTENSION.readers) if one.name == reader)
    return {name: {"value": reading.value, "reason": reading.reason} for name, reading in _read(its.read, browser, pixels).items()}


def _read(function: Callable[..., Any], browser: bool, *given: Any) -> Any:
    """What a reader's own function gives for a part of the game's own picture, or of a browser's."""
    with extend._reading_as(browser, "crossover"):
        return function(*given)


Case = tuple[str, str, dict[str, Any]]  # the function, the case's name, and its arguments

# What each function of the book is in Python. Its arguments are the book's.
ASKED: dict[str, Callable[..., Any]] = {
    "grey": lambda pixels: cv2.cvtColor(pixels, cv2.COLOR_BGR2GRAY),
    "halved": lambda pixels: analysis._halved(pixels, 0, 0),
    "halved_from": analysis._halved,
    "every_other": analysis._every_other,
    "spread": analysis._spread,
    "drawn_badge": status_bar.drawn_badge,
    "constant": constant,
    "read_area": read_area,
    "hands": lambda pixels, browser: [list(one) for one in _read(pointer.search, browser, pixels)],
    "count": lambda slot, browser: _read(slots.count, browser, slot),
    "shadow": lambda pixels, colour, within: slots.shadow(pixels, tuple(colour), within),
    "in_plain_view": lambda pixels, browser, x, y, left: _read(slots.in_plain_view, browser, pixels, x, y, slots.EMPTY, left),
    "default_scales": lambda width, height: [[at.scale, at.x, at.y] for at in status_bar.default_scales(width, height)],
    "exactly_doubled": lambda pixels: analysis._scale(pixels) == 2,
    "shown_anywhere": lambda shown, icon, category: _shown(items.shown_anywhere(shown, icon, None if category is None else {category})),
    "resized": lambda pixels, width, height: cv2.resize(pixels, (width, height), interpolation=cv2.INTER_LINEAR),
    "blurred": lambda pixels, sigma: cv2.GaussianBlur(pixels, (0, 0), sigma),
    "matched": lambda large, small: cv2.matchTemplate(large, small, cv2.TM_CCOEFF_NORMED),
    "correlated": lambda mask, part: cv2.matchTemplate(mask, part, cv2.TM_CCORR),
    "percentile": lambda values, percent: float(np.percentile(values, percent)),
    "median": lambda values: float(np.median(values)),
    "mean": lambda values: float(values.mean()),  # NumPy adds in pairs of blocks, not one after the other
    "brightness": lambda pixels: brightness(pixels),
    "dilated": lambda mask, kernel: cv2.dilate(mask, kernel),
    "near": lambda pixels, colours, limit: near(pixels, map(tuple, colours), limit),
    "snapped": lambda pixels, colours, limit: snapped(pixels, map(tuple, colours), limit),
}
# OpenCV calculates these with other instructions on each kind of processor. How far the Mac and the PC were apart on 2026-12-27, for the same
# input (the trial's spec, "Where OpenCV differs from itself"). All others are equal to the last bit.
APART = {"resized": 1, "drawn_badge": 3, "matched": 0.00006, "correlated": 0.00004, "blurred": 0.00002}


def same(function: str, one: Any, other: Any) -> bool:
    """Whether two answers of this function count as the same."""
    if not isinstance(one, np.ndarray):
        return type(one) is type(other) and one == other
    if (one.shape, one.dtype) != (other.shape, other.dtype):
        return False
    if function not in APART:
        return one.tobytes() == other.tobytes()
    return bool((np.abs(one.astype(np.float64) - other.astype(np.float64)) <= APART[function]).all())


def _random(seed: int, *shape: int, low: int = 0, high: int = 256) -> np.ndarray:
    return np.random.default_rng(seed).integers(low, high, shape, np.uint8)


def _steps(height: int, width: int) -> np.ndarray:
    """Values that go up by one from pixel to pixel, so that every rounding comes."""
    return (np.arange(height * width * 3).reshape(height, width, 3) % 256).astype(np.uint8)


def _grey() -> Iterator[Case]:
    for name, pixels in (("each value of each channel", np.concatenate([np.eye(3, dtype=np.uint8)[n][None, None] * np.arange(256, dtype=np.uint8)[:, None, None] for n in range(3)], 1)),
                         ("all equal", np.arange(256, dtype=np.uint8)[:, None, None].repeat(3, 2)), ("by chance", _random(1, 40, 53, 3)), ("one pixel", _random(2, 1, 1, 3))):
        yield "grey", name, {"pixels": pixels}


def _halving() -> Iterator[Case]:
    ties = np.array([[0, 0, 0, 1, 1, 1, 255, 255], [0, 1, 0, 1, 1, 0, 255, 254]], np.uint8)[..., None].repeat(3, 2)  # sums that end in 1, 2 and 3 quarters
    for name, pixels in (("quarters", ties), ("steps", _steps(12, 18)), ("by chance", _random(3, 22, 38, 3)), ("wide", _random(4, 6, 134, 3)), ("one block", _random(5, 2, 2, 3)),
                         ("odd sides", _random(6, 9, 13, 3))):
        if not (pixels.shape[0] % 2 or pixels.shape[1] % 2):
            yield "halved", name, {"pixels": pixels}
        for down, across in analysis.STARTS:
            if min(pixels.shape[0] - down, pixels.shape[1] - across) >= 2:
                yield "halved_from", f"{name} {down} {across}", {"pixels": pixels, "down": down, "across": across}
        yield "every_other", name, {"pixels": pixels}


def _doubles() -> Iterator[Case]:
    twice = _random(7, 16, 21, 3).repeat(2, 0).repeat(2, 1)
    for name, pixels in (("doubled", twice), ("by chance", _random(8, 32, 42, 3))):
        for down, across in analysis.STARTS:
            for top, left in ((0, 0), (12, 9), (40, 70)):
                yield "spread", f"{name} {top} {left} {down} {across}", {"pixels": pixels, "top": top, "left": left, "down": down, "across": across}
    tall, wide = _random(9, 70, 24, 3), _random(10, 2, 1128, 3)  # taller and wider than the place that is measured
    for name, pixels in (("tall", tall), ("wide", wide)):
        yield "spread", name, {"pixels": pixels, "top": 0, "left": 0, "down": 0, "across": 0}


def scales() -> list[float]:
    """Each scale at which UI Size Default can draw the badge in a picture of a size that the game offers."""
    return sorted({round(at.scale, 4) for width, height in status_bar.GAME_SIZES for more in (0, 28, 31) for at in status_bar.default_scales(width, height + more)})


def _sizes() -> Iterator[Case]:
    """Pictures of the game's sizes, of its windows with the lowest and highest title bar, and of sizes just beside those; and scales just beside 1 and 2."""
    found: dict[tuple[int, int], None] = {}
    for width, height in status_bar.GAME_SIZES:
        for dots in (1, 2):
            for wider, higher in ((0, 0), (0, 1), (0, 31), (0, 48 * dots), (0, 48 * dots + 1), (-3, 31), (-2, 31), (2, 31), (3, 31), (-1, 0), (0, -1)):
                found[dots * width + wider, dots * height + higher] = None
    for size in ((808, 700), (1608, 1300), (1592, 1300), (1034, 900), (2547, 1436), (1920, 1243), (2560, 1664), (3024, 1964), (3840, 2400), (5120, 2880), (640, 480)):
        found[size] = None
    for width, height in found:
        yield "default_scales", f"{width} {height}", {"width": width, "height": height}


def _smooth() -> Iterator[Case]:
    badge = status_bar._label("lv")
    for n, scale in enumerate(scales()):
        for filtered in (False, True):
            yield "drawn_badge", f"{scale} {filtered}", {"scale": scale, "filtered": filtered}
        if n % 6:  # the steps apart only for some: the numbers with fractions take much room
            continue
        size = max(1, round(badge.shape[1] * scale)), max(1, round(badge.shape[0] * scale))
        larger = cv2.resize(badge, size, interpolation=cv2.INTER_LINEAR)
        yield "resized", f"badge {scale}", {"pixels": badge, "width": size[0], "height": size[1]}
        smooth = larger.astype(np.float32)
        yield "blurred", f"badge {scale}", {"pixels": smooth, "sigma": 0.55 * scale}
    for name, pixels, (width, height) in (("up", _random(9, 7, 11, 3), (19, 12)), ("down", _random(10, 21, 17, 3), (9, 13)), ("same", _random(11, 5, 6, 3), (6, 5)),
                                          ("from one pixel", _random(12, 1, 1, 3), (4, 3)), ("steps", _steps(9, 9), (31, 31))):
        yield "resized", name, {"pixels": pixels, "width": width, "height": height}
    for sigma in (0.3, 0.55, 1.1, 2.75):  # the last is wider than the picture
        pixels = _random(13, 6, 9, 3).astype(np.float32)
        yield "blurred", f"small {sigma}", {"pixels": pixels, "sigma": sigma}


def _matched(name: str, pixels: np.ndarray, label: np.ndarray) -> Case:
    return "matched", name, {"large": pixels, "small": label}


def _matching() -> Iterator[Case]:
    badge = status_bar._label("lv")
    around = _random(14, badge.shape[0] + 6, badge.shape[1] + 6, 3)
    around[2:2 + badge.shape[0], 4:4 + badge.shape[1]] = badge
    yield _matched("the badge", around, badge)
    for mixed in (0.02, 0.05, 0.08, 0.3):  # scores near the limits
        near_it = around.astype(float) * (1 - mixed) + _random(15, *around.shape) * mixed
        yield _matched(f"the badge with {mixed} of chance", np.rint(near_it).astype(np.uint8), badge)
    small, flat = _random(16, 5, 6, 3), np.full((5, 6, 3), 77, np.uint8)
    yield _matched("a flat picture", np.full((9, 12, 3), 90, np.uint8), small)
    yield _matched("a black picture", np.zeros((9, 12, 3), np.uint8), small)
    yield _matched("a flat label", _random(17, 9, 12, 3), flat)
    yield _matched("both flat", np.full((9, 12, 3), 90, np.uint8), flat)
    nearly = np.full((9, 12, 3), 90, np.uint8)
    nearly[4, 5] = 91
    yield _matched("one pixel is not flat", nearly, small)
    yield _matched("the same size", small, small)
    yield _matched("the opposite", 255 - small, small)
    yield _matched("a long strip", _random(18, 60, badge.shape[1] + 6, 3), badge)
    for scale in (1.4063, 2.8125):
        if (drawn := status_bar.drawn_badge(scale, True)).size:
            wide = _random(19, drawn.shape[0] + 8, drawn.shape[1] + 8, 3)
            wide[3:3 + drawn.shape[0], 5:5 + drawn.shape[1]] = status_bar.drawn_badge(scale, False)
            yield _matched(f"a larger badge {scale}", wide, drawn)
    for n in range(3):
        mask, part = _random(20 + n, 50, 60, high=2), _random(30 + n, 32, 32, high=2)
        yield "correlated", f"masks {n}", {"mask": mask, "part": part}


def _numbers() -> Iterator[Case]:
    for size in (1, 2, 3, 20, 21, 22, 97, 200):
        # The readers ask of whole numbers too; NumPy gives the same for them as for the same numbers with fractions, which is asked here
        for name, values in (("whole", _random(size, size)), ("real", np.random.default_rng(size).random(size) * 255)):
            given = values.astype(np.float64)
            for per_cent in (0, 5, 10, 50, 99.9, 100):
                assert np.percentile(given, per_cent) == np.percentile(values, per_cent)
                yield "percentile", f"{name} {size} {per_cent}", {"values": given, "percent": float(per_cent)}
            assert np.median(given) == np.median(values) and given.mean() == values.mean()
            yield "median", f"{name} {size}", {"values": given}
            yield "mean", f"{name} {size}", {"values": given}
    for name, pixels in (("greys", np.arange(256, dtype=np.uint8)[:, None, None].repeat(3, 2)), ("by chance", _random(40, 20, 31, 3)), ("steps", _steps(16, 16))):
        yield "brightness", name, {"pixels": pixels}
    for name, kernel in (("square", np.ones((3, 3), np.uint8)), ("wide", np.ones((3, 5), np.uint8)), ("cross", status_bar.BESIDE)):
        mask = (np.random.default_rng(41).random((14, 23)) < 0.08).astype(np.uint8)
        mask[0, 0] = mask[-1, -1] = 1
        yield "dilated", name, {"mask": mask, "kernel": kernel}


def _colours() -> Iterator[Case]:
    colours = [(51, 51, 51), (227, 217, 205), (41, 153, 231), (63, 171, 245), (51, 140, 214), (28, 154, 216), (0, 162, 242), (0, 0, 0), (255, 255, 255)]
    draw = np.random.default_rng(42)
    # Around each colour, by up to 14 in each channel, so that many lie at the limit of 12 and just beyond it
    picked = np.array(colours, np.int16)[draw.integers(0, len(colours), (24, 30))]
    around = np.clip(picked + draw.integers(-14, 15, picked.shape), 0, 255).astype(np.uint8)
    pairs = [(100, 100, 100), (110, 100, 100), (100, 110, 100)]  # pixels equally near two of them are left as they are
    between = np.clip(100 + draw.integers(-3, 14, (20, 20, 3)), 0, 255).astype(np.uint8)
    for name, area, palette in (("around", around, colours), ("a small area", around[:6, :7], colours), ("between two", between, pairs), ("between two, small", between[:5, :5], pairs),
                                ("one colour", around, colours[:1]), ("one colour, small", around[:6, :7], colours[:1]), ("one colour twice", between, [pairs[0], pairs[0]])):
        for limit in (0, 5, 12, 16):
            yield "near", f"{name} {limit}", {"pixels": area, "colours": palette, "limit": limit}
            yield "snapped", f"{name} {limit}", {"pixels": area, "colours": palette, "limit": limit}


def _exactly_doubled() -> Iterator[Case]:
    """Narrow pictures about the lowest height of a doubled interface, about the brightness that tells a bar from a black edge, and with some pixels
    not doubled."""
    for height in (1438, 1439, 1440, 1441, 1442):
        yield "exactly_doubled", f"height {height}", {"pixels": np.full((height, 2, 3), 90, np.uint8)}
    for bright in (39, 40, 41, 42):
        pixels = np.zeros((1440, 4, 3), np.uint8)
        pixels[1400:1402, 2:, 1] = bright
        yield "exactly_doubled", f"brightness {bright}", {"pixels": pixels}
    for others in range(4):  # of 48 blocks: 3 make more than a twentieth
        pixels = np.full((1440, 4, 3), 90, np.uint8)
        pixels[[1393, 1401, 1439][:others], 1] = 91
        yield "exactly_doubled", f"{others} blocks not doubled", {"pixels": pixels}
    yield "exactly_doubled", "width 5", {"pixels": np.full((1440, 5, 3), 90, np.uint8)}


def _names() -> Iterator[Case]:
    """Names of scrolls shortened at every length at which the row's picture settles which it is, or just no longer does, for some kinds; and names of
    all categories, whole and shortened."""
    icons = {tier: icon for icon, tier in sorted(items.tier_icons().items(), reverse=True)}
    scrolls = [name for name in items.names("Use") if " Scroll: " in name]
    for name in scrolls[::len(scrolls) // 12]:
        kind = name.index(" Scroll: ")
        for length in range(max(1, kind - 4), len(name) + 1):
            for tier in ("Lesser", "Chaos") if length % 2 else ("Intermediate", "Greater"):
                shown = name[:length] + "..."
                yield "shown_anywhere", f"{shown} {tier}", {"shown": shown, "icon": icons[tier], "category": "Use"}
    for category in ("Equip", "Use", "Setup", "Etc", "Cash"):
        names = items.names(category)
        for n, name in enumerate(names[::max(1, len(names) // 12)]):
            shown = (name, name[:len(name) * 2 // 3] + "...", name[:4] + "...")[n % 3]
            for among in (category, None, "Etc"):
                yield "shown_anywhere", f"{shown} {among}", {"shown": shown, "icon": None, "category": among}


def _hands() -> Iterator[Case]:
    """The pointer's hand in small areas: cut off so far that just enough of its own pixels are left, and in a browser's pictures with just enough of its own
    pixels, of its outline, of all its pixels, or of its pixels near their colour; and two hands whose squares just touch."""
    other, forms = np.array((60, 140, 200), np.uint8), pointer._forms()[0]
    own_colours = np.array(sorted(pointer.HAND_COLOURS), np.int16)

    def area(colours: np.ndarray, solid: np.ndarray, top: int, left: int, height: int, width: int, area_: np.ndarray | None = None) -> np.ndarray:
        found = np.full((height, width, 3), other, np.uint8) if area_ is None else area_
        for y, x in zip(*np.nonzero(solid)):
            if 0 <= y + top < height and 0 <= x + left < width:
                found[y + top, x + left] = colours[y, x]
        return found

    for name, solid, colours, own, _, drawn_over in (form for form in forms if form[0] in ("closed-thumb-out", "leaning-mouse-red", "open", "pointing")):
        for side in ("left", "right", "top", "bottom"):
            line = own.sum(0 if side in ("left", "right") else 1)
            inside = np.cumsum(line if side in ("right", "bottom") else line[::-1])
            for off in sorted({int(np.argmax(inside >= pointer.HAND_SEEN)), max(0, int(np.argmax(inside >= pointer.HAND_SEEN)) - 1)}):
                top, left = {"left": (1, off - 31), "right": (1, 11 - off), "top": (off - 31, 1), "bottom": (11 - off, 1)}[side]
                shape = (34, 12) if side in ("left", "right") else (12, 34)
                yield "hands", f"{name} cut off {side} {off}", {"pixels": area(colours, solid, top, left, *shape), "browser": False}
        if drawn_over.any():
            continue
        black, every, mine = solid & (colours == 0).all(-1), solid, own > 0
        for what, part, share in (("own", mine, pointer.HAND_SHARE), ("outline", black, pointer.OUTLINE_SHARE), ("every", every, pointer.HAND_SHARE), ("colour", every, pointer.HAND_SHARE)):
            for cut in range(14):  # columns outside the area, until a whole number of pixels lies exactly at the limit
                total = int(part[:, cut:].sum())
                if share * total % 1 == 0.5:
                    break
            for by in (0, -1, 1):
                its, keep = colours.copy(), int(share * total - 0.5) + by
                ys, xs = np.nonzero(part[:, cut:])
                xs = xs + cut
                order = np.random.default_rng(50).permutation(total)
                if what == "every":  # its own pixels stay, and of the others the outline first, or the hand would be lost by those
                    order = np.array(sorted(order.tolist(), key=lambda n: (not mine[ys[n], xs[n]], not black[ys[n], xs[n]])))
                if what == "colour":
                    order = np.array(sorted(order.tolist(), key=lambda n: bool(mine[ys[n], xs[n]])))
                for n in order[keep:]:
                    its[ys[n], xs[n]] = other
                    if what == "colour":  # another of the hand's own colours, that is not near this one
                        away = np.abs(own_colours - colours[ys[n], xs[n]].astype(np.int16)).max(-1)
                        its[ys[n], xs[n]] = own_colours[int(np.argmax(away))]
                yield "hands", f"{name} {what} {by} beside the limit", {"pixels": area(its, solid, 1, -cut, 34, 33 - cut), "browser": True}
        for off in (pointer.NEAR_HAND_PICTURE, pointer.NEAR_HAND_PICTURE + 1):
            its = colours.astype(np.int16)
            yield "hands", f"{name} {off} from its colours", {"pixels": area(np.where(its + off > 255, its - off, its + off).astype(np.uint8), solid, 1, 1, 34, 34), "browser": True}
    first, second = (next(form for form in forms if form[0] == name) for name in ("open", "pointing"))
    for one, two in ((first, first), (first, second), (second, first)):
        for down, across in ((0, 31), (0, 32), (31, 0), (32, 0)):
            pixels = area(one[2], one[1], 0, 0, 32 + down, 32 + across)
            yield "hands", f"{one[0]} and {two[0]} {down} {across}", {"pixels": area(two[2], two[1], down, across, 32 + down, 32 + across, pixels), "browser": True}
    yield "hands", "none", {"pixels": np.full((3, 3, 3), other, np.uint8), "browser": True}


def _slots() -> Iterator[Case]:
    """Counts whose greys are exactly at the limits, or beside a digit that is partly covered; shadows; and slots at the edge of their window."""
    def digit(shown: str) -> np.ndarray:
        inside, _ = slots._digits()[shown]
        found = np.zeros((*inside.shape, 3), np.uint8)
        found[1:-1][inside[1:-1]] = slots._colours(inside)
        return found

    def written(count: str) -> np.ndarray:
        slot, pen = np.full((36, 36, 3), slots.EMPTY, np.uint8), 0
        for one in count:
            inside, outline = slots._digits()[one]
            slot[slots.DIGITS_TOP - 1:slots.DIGITS_TOP + 10, pen:pen + inside.shape[1]][inside | outline] = digit(one)[inside | outline]
            pen += inside.shape[1]
        return slot

    with extend._reading_as(False, "crossover"):
        made = {count: written(count) for count in ("1", "7", "48", "200", "11111")}
        for count, slot in made.items():
            for browser in (False, True):
                yield "count", f"{count} {browser}", {"slot": slot, "browser": browser}
        for dark in range(slots.DARK - 1, slots.DARK + 2):
            slot = made["48"].copy()
            slot[(slot == 0).all(-1)] = dark
            yield "count", f"outline {dark}", {"slot": slot, "browser": True}
        for bright in range(slots.BRIGHT - 1, slots.BRIGHT + 3):
            slot = made["48"].copy()
            slot[slot[..., 0] == 255] = bright
            yield "count", f"fill {bright}", {"slot": slot, "browser": True}
        # A further digit of which the hand leaves only some rows or columns
        for grey, fill in ((0, None), (slots.DARK - 1, None), (slots.DARK, None), (0, slots.BRIGHT), (0, slots.BRIGHT + 1)):
            for shown in "047":
                inside, outline = slots._digits()[shown]
                for rows in (2, 4, 5) if shown == "4" else (5,):
                    slot = made["1"].copy()
                    place = slot[slots.DIGITS_TOP - 1:slots.DIGITS_TOP + 10, 5:5 + inside.shape[1]]
                    place[outline] = grey
                    place[inside] = digit(shown)[inside] if fill is None else fill
                    place[rows:] = slots.HAND[4] if rows != 4 else (90, 90, 90)
                    yield "count", f"1 and {rows} rows of {shown}, {grey} {fill}", {"slot": slot, "browser": True}
        for blue in (slots.DARK - 1, slots.DARK):  # a blue beside the hand's colours that is just dark, or just not
            slot = made["1"].copy()
            place = slot[slots.DIGITS_TOP - 1:slots.DIGITS_TOP + 10, 5:13]
            place[:] = (90, 90, 90)
            place[:4, :7] = slots.HAND[0]
            green = next(green for green in range(256) if brightness(np.array([[[200, green, 0]]], np.uint8))[0, 0] >= blue)
            place[2, 7] = (200, green, 0)
            yield "count", f"beside a blue of {blue}", {"slot": slot, "browser": True}
        for browser in (False, True):  # a further digit of which only some rows show, at its top or at its bottom, and no hand
            for shown in "047":
                inside, outline = slots._digits()[shown]
                for rows in (3, 4, 5):
                    for where, hidden in (("top", np.s_[rows:]), ("bottom", np.s_[:-rows])):
                        slot = made["1"].copy()
                        place = slot[slots.DIGITS_TOP - 1:slots.DIGITS_TOP + 10, 5:5 + inside.shape[1]]
                        place[inside | outline] = digit(shown)[inside | outline]
                        place[hidden] = (90, 90, 90)
                        yield "count", f"1 and the {where} {rows} rows of {shown} {browser}", {"slot": slot, "browser": browser}
        # A blue beside the hand's colours that is exactly as bright as the limit, or one or two pixels away from them
        for name, blue, y, x in (*((f"{one}", one, 2, 7) for one in ((132, 67, 12), (207, 30, 111), (230, 47, 46))),
                                 *((f"{y} {x} away", (220, 90, 0), y, x) for y, x in ((5, 4), (6, 4), (8, 4), (9, 4), (7, 0), (7, 1), (7, 6), (7, 7), (10, 4)))):
            slot = made["1"].copy()
            place = slot[slots.DIGITS_TOP - 1:slots.DIGITS_TOP + 10, 5:13]
            place[:] = (90, 90, 90)
            if y == 2:
                place[:4, :7] = slots.HAND[0]
            else:  # hand from row 7 on, or up to it; the blue stands above, below, or to one side
                place[(np.s_[7:11] if y < 7 else np.s_[3:10] if y == 10 else np.s_[:7] if y > 7 else np.s_[5:10]), (np.s_[:] if y != 7 else np.s_[2:] if x < 2 else np.s_[:6])] = slots.HAND[0]
            place[y, x] = blue
            yield "count", f"beside a blue {name}", {"slot": slot, "browser": True}
    colour = (200, 100, 50)
    shades = np.array([[(80, 40, 20), (79, 40, 20), (200, 100, 50), (199, 100, 50), (100, 50, 25), (102, 50, 25), (103, 50, 25), (100, 52, 25), (78, 39, 20), (198, 99, 50)]], np.uint8)
    for within in (0.0, 0.5, 1.0, 1.5, 8.0):
        yield "shadow", f"{within}", {"pixels": shades, "colour": list(colour), "within": within}
    window = np.full((34, 35, 3), slots.EMPTY, np.uint8)
    window[0, :], window[33, :], window[:, 0], window[:, 34] = (30, 90, 200), (30, 90, 200), (30, 90, 200), (30, 90, 200)
    whole = window[1:33, 1:33].copy()  # an item that reaches the window's last row and column, which are not its edge on the other sides
    whole[31], whole[:, 31] = (30, 90, 200), (30, 90, 200)
    for browser in (False, True):
        yield "in_plain_view", f"an item to the end {browser}", {"pixels": whole, "browser": browser, "x": 0, "y": 0, "left": True}
        for x, y, part in ((1, 1, window), (0, 0, window[1:33, 1:34]), (0, 0, window[1:33, 1:33]), (1, 0, window[1:, :33]), (0, 1, window[:33, 1:33]), (1, 1, window[:33, :33]), (0, 0, window[1:, 1:]), (2, 1, window[:, 0:])):
            for left in ((True, False) if x and not y else (True,)):
                yield "in_plain_view", f"{part.shape[0]} {part.shape[1]} {x} {y} {browser} {left}", {"pixels": part, "browser": browser, "x": x, "y": y, "left": left}


def _bar_texts() -> Iterator[Case]:
    """Single areas of the status bar: their text a column or two beside its place, begun late as when something with the bar's colour covers its first
    letters, and with ink, tiles or a background exactly at the limits."""
    import answer_pictures as made  # it needs the tests' folder

    def area(name: str, text: str) -> np.ndarray:
        with extend._reading_as(False, "crossover"):
            strip = np.full((40, 1024, 3), 90, np.uint8)
            made.bar(strip, "level-41", **({} if name == "level" else {name: text}))
        spec, (left, top) = status_bar.StatusBar.areas[name], status_bar.expected_place(strip.shape)
        return strip[top + spec.y:top + spec.y + spec.height, left + spec.x:left + spec.x + spec.width].copy()

    for name, reader, text in (("exp", "exp_text", "1,234[12.34%]"), ("hp", "hp_text", "[1234/5678]"), ("mp", "mp_text", "[56/789]"), ("name", "name_text", "Snow12"), ("job", "job_text", "Bandit")):
        own, plain = area(name, text), area(name, "[1]" if name in ("hp", "mp") else "1" if name == "exp" else "a")
        ground = np.repeat(plain[:, 60:61], own.shape[1], 1)  # the bar with nothing on it
        for beside in range(-3, 4):
            moved = ground.copy()
            its = slice(max(0, beside), own.shape[1] + min(0, beside))
            moved[:, its] = own[:, slice(its.start - beside, its.stop - beside)]
            for browser in (False, True):
                yield "read_area", f"{name} {beside} columns beside its place {browser}", {"reader": reader, "pixels": moved, "browser": browser}
        for covered in range(2, 34, 1 if name == "exp" else 3):
            pixels = own.copy()
            pixels[:, :covered] = ground[:, :covered]
            yield "read_area", f"{name} covered to column {covered}", {"reader": reader, "pixels": pixels, "browser": False}
        for grey in (139, 140, 141, 170, 171, 172):
            pixels = own.copy()
            pixels[(own == 255).all(-1)] = grey
            yield "read_area", f"{name} with ink of {grey}", {"reader": reader, "pixels": pixels, "browser": False}
    for name, text in (("name", "Snow12"), ("job", "Bandit")):
        own = area(name, text)
        for by in (3, 4, 5):
            for where in ((5, 0), (5, 100), (0, 127)):
                pixels = own.copy()
                pixels[where] = pixels[where].astype(np.int16) + by
                for browser in (False, True):
                    yield "read_area", f"{name} {by} brighter at {where[0]} {where[1]} {browser}", {"reader": f"{name}_text", "pixels": pixels, "browser": browser}
        ink = (own == 255).all(-1)
        last = int(np.flatnonzero(ink.any(0))[-1])
        for column in (0, 1, 2, *range(last + 1, last + 6)):  # a tint of a brightness that is the bar's, nearer to and farther from the letters
            for tint in (2, 3, 4):
                pixels = own.copy()
                pixels[5, column] = pixels[5, column].astype(np.int16) + (-tint, 0, 0)
                yield "read_area", f"{name} {tint} less blue at {column}", {"reader": f"{name}_text", "pixels": pixels, "browser": True}
        for share in (0.78, 0.8, 0.82, 1.08, 1.1, 1.12):
            pixels = np.where(ink[..., None], own, np.rint(own * share)).astype(np.uint8)
            yield "read_area", f"{name} {share} as bright", {"reader": f"{name}_text", "pixels": pixels, "browser": False}
    own = area("level", "")
    white = own.min(-1) > status_bar.WHITE
    for grey in (170, 171, 214, 215, 216):
        for red in (0, grey):  # white by its lowest colour, or by its brightness alone
            pixels = own.copy()
            pixels[white] = (red, grey, grey)
            yield "read_area", f"level with digits of {red} {grey}", {"reader": "level_badge", "pixels": pixels, "browser": False}
    for grey in (89, 90, 91):
        pixels = own.copy()
        pixels[~white & (brightness(own) > status_bar.TILE)] = grey
        yield "read_area", f"level with tiles of {grey}", {"reader": "level_badge", "pixels": pixels, "browser": False}


def _hands_cut_off() -> Iterator[Case]:
    """The hand cut off by the edge of a browser's picture, with so many of its own pixels, of its outline or of all its pixels in sight that the limit lies
    between two whole numbers: with the lower one it is not found, with the higher one it is."""
    other, forms = np.array((60, 140, 200), np.uint8), pointer._forms()[0]
    for name, solid, colours, own, _, _ in (form for form in forms if form[0] in ("open", "pointing")):
        black, mine = solid & (colours == 0).all(-1), own > 0
        for what, part, share in (("own", mine, pointer.HAND_SHARE), ("outline", black, pointer.OUTLINE_SHARE), ("every", solid, pointer.HAND_SHARE)):
            for side in ("left", "right", "top", "bottom"):
                its, seen = colours.copy(), np.ones(solid.shape, bool)
                for cut in range(6, 14):
                    seen[:] = True
                    seen[{"left": np.s_[:, :cut], "right": np.s_[:, -cut:], "top": np.s_[:cut], "bottom": np.s_[-cut:]}[side]] = False
                    limit = share * int((part & seen).sum()) - 0.5
                    if limit % 1:
                        break
                ys, xs = np.nonzero(part & seen)
                order = np.random.default_rng(60).permutation(len(ys)).tolist()
                if what == "every":  # its own pixels stay, and of the others the outline first
                    order.sort(key=lambda n: (not mine[ys[n], xs[n]], not black[ys[n], xs[n]]))
                for keep in (int(limit), int(limit) + 1):
                    its = colours.copy()
                    for n in order[keep:]:
                        its[ys[n], xs[n]] = other
                    area = np.full((34, 34, 3), other, np.uint8)
                    area[1:33, 1:33][solid] = its[solid]
                    area = area[{"left": np.s_[:, 1 + cut:], "right": np.s_[:, :33 - cut], "top": np.s_[1 + cut:], "bottom": np.s_[:33 - cut]}[side]]
                    yield "hands", f"{name} cut off {side}, {keep} of its {what}", {"pixels": area.copy(), "browser": True}


def _slot_edges() -> Iterator[Case]:
    """Counts with one pixel of an outline in another colour, on each side of a digit; so many pixels of the hand's colours after a count as may be the hand,
    with one of them just outside the place looked at; and slots whose frame or ground is one level off, or has another colour on its left alone."""
    odd = (30, 90, 200)

    def one_and(many: int, colour: np.ndarray) -> np.ndarray:
        """A count of 1, and so many pixels of this colour after it."""
        slot, (inside, outline) = np.full((36, 36, 3), slots.EMPTY, np.uint8), slots._digits()["1"]
        slot[slots.DIGITS_TOP - 1:slots.DIGITS_TOP + 10, :5][outline] = 0
        slot[slots.DIGITS_TOP:slots.DIGITS_TOP + 9, :5][inside[1:-1]] = slots._colours(inside)
        place = slot[slots.DIGITS_TOP + 3:slots.DIGITS_TOP + 7, 6:12].reshape(-1, 3).copy()
        place[:many] = colour
        slot[slots.DIGITS_TOP + 3:slots.DIGITS_TOP + 7, 6:12] = place.reshape(4, 6, 3)
        return slot

    with extend._reading_as(False, "crossover"):
        for count in ("4", "14", "70"):
            slot, pen = np.full((36, 36, 3), slots.EMPTY, np.uint8), 0
            for one in count:
                inside, outline = slots._digits()[one]
                slot[slots.DIGITS_TOP - 1:slots.DIGITS_TOP + 10, pen:pen + inside.shape[1]][outline] = 0
                slot[slots.DIGITS_TOP:slots.DIGITS_TOP + 9, pen:pen + inside.shape[1]][inside[1:-1]] = slots._colours(inside)
                pen += inside.shape[1]
            inside, outline = slots._digits()[count[-1]]
            sides = {"above": (-1, 0), "below": (1, 0), "left": (0, -1), "right": (0, 1)}
            by = {side: np.roll(inside, step, (0, 1)) & outline for side, step in sides.items()}
            for side, its in by.items():  # a pixel that is outline for this side's sake alone
                alone = its & ~np.any([other for name, other in by.items() if name != side], axis=0)
                for browser in (False, True):
                    for y, x in list(zip(*np.nonzero(alone)))[:2]:
                        spoilt = slot.copy()
                        spoilt[slots.DIGITS_TOP - 1 + y, pen - inside.shape[1] + x] = odd
                        yield "count", f"{count} without a pixel {side} {y} {x} {browser}", {"slot": spoilt, "browser": browser}
            framed = slot.copy()
            framed[slots.DIGITS_TOP - 1:slots.DIGITS_TOP + 10, 0] = odd
            yield "count", f"{count} in a frame", {"slot": framed, "browser": False}
        for many in (slots.HIDES - 1, slots.HIDES):
            for y, x in ((9, 1), (10, 1), (11, 1), (2, 7), (2, 8), (0, 1), (-1, 1)):
                slot, pen = one_and(many - 1, slots.HAND[0]), 5
                slot[slots.DIGITS_TOP - 1 + y, pen + x] = slots.HAND[0]
                yield "count", f"1 and {many} of the hand, one at {y} {x}", {"slot": slot, "browser": True}
        slot = one_and(slots.HIDES, slots.HAND[4])  # as many of its first four colours as are needed, all in one column
        slot[slots.DIGITS_TOP + 3:slots.DIGITS_TOP + 3 + slots.HAND_BODY, 6] = slots.HAND[0]
        yield "count", "1 and the hand's first colours in one column", {"slot": slot, "browser": True}
    plain = np.full((35, 36, 3), slots.EMPTY, np.uint8)
    plain[10:20, 10:20] = (60, 140, 60)

    def view(name: str, x: int, y: int, *changes: tuple[Any, Any]) -> Case:
        window = plain.copy()
        for where, colour in changes:
            window[where] = colour
        return "in_plain_view", name, {"pixels": window, "browser": False, "x": x, "y": y, "left": True}

    up = tuple(value + 1 for value in slots.EMPTY) if max(slots.EMPTY) < 255 else tuple(value - 1 for value in slots.EMPTY)
    yield view("a frame of its own colour", 1, 1)
    yield view("a frame's pixel a level off", 1, 1, (np.s_[0, 16], up))
    yield view("a black pixel of the frame", 1, 1, (np.s_[0, 16], 0))
    yield view("a nearly black pixel of the frame", 1, 1, (np.s_[0, 16], 1))
    yield view("the ground a level off", 1, 1, (np.s_[1:33, 1:33], up))
    yield view("the first column of another colour", 1, 1, (np.s_[:, 0], odd))
    yield view("the first column of another colour, two before", 2, 1, (np.s_[:, 0], odd))
    yield view("the second column of another colour", 2, 1, (np.s_[:, 1], odd))


def _frame_shadows() -> Iterator[Case]:
    """A slot in plain view, but for one pixel of its frame's upper side: the frame's colour darkened, and in one channel just within 1.5 of that, or just not."""
    frame = np.array(slots.EMPTY, float)
    found: dict[int, np.ndarray] = {}
    for times in range(45, 95):
        for channel in range(3):
            for off in (-3, -2, 2, 3):
                pixel = np.rint(frame * times / 100)
                pixel[channel] += off
                share = (pixel / frame).mean()
                away = float(np.abs(pixel - share * frame).max())
                if 1.4 < away < 1.6:
                    found.setdefault(int(away * 50), pixel.astype(np.uint8))
    for step, pixel in sorted(found.items()):
        window = np.full((34, 34, 3), slots.EMPTY, np.uint8)
        window[10:20, 10:20] = (60, 140, 60)
        window[0, 16] = pixel
        yield "in_plain_view", f"a shadow {step / 50} away", {"pixels": window, "browser": False, "x": 1, "y": 1, "left": True}


def _constants() -> Iterator[Case]:
    for module, names in CONSTANTS.items():
        for name in names.split():
            yield "constant", f"{module}:{name}", {"name": f"{module}:{name}"}


def cases() -> Iterator[Case]:
    for some in (_hands, _hands_cut_off, _slots, _slot_edges, _frame_shadows, _bar_texts, _constants, _names, _exactly_doubled, _grey, _halving, _doubles, _sizes, _smooth, _matching, _numbers, _colours):
        yield from some()
