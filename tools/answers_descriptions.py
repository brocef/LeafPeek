"""Writes Python's answers for the reader of descriptions: rust/books/descriptions.jsonl, in the form of the other books (tools/answers.py).

    python tools/answers_descriptions.py write             the book of the repository
    python tools/answers_descriptions.py check             says whether Python still gives its answers, and writes nothing
    python tools/answers_descriptions.py many <file> <n> [first]   n pictures made by chance, for a file outside the repository
    python tools/answers_descriptions.py kept [each]       the descriptions of the data folder's pictures (every so many of them), for a file there; only counts are printed

A case's picture is the game's own. Where a browser's is wanted, both sides make it from that one in the same way (`sent`), so the book stays small."""

from __future__ import annotations

import argparse
import base64
import json
import random
import sys
import zlib
from collections.abc import Callable, Iterator
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests"), str(Path(__file__).resolve().parent)]

from answers import BOOKS, WORKERS, head, line, write, written  # noqa: E402
from chrome_like import STARTS, through_browser  # noqa: E402
from leafpeek import extend  # noqa: E402
from leafpeek.builtin import descriptions as d, gain_messages, inventory, player_shop, pointer, shop  # noqa: E402
from leafpeek.engine import colours  # noqa: E402
from leafpeek.engine.analysis import analyse  # noqa: E402
from leafpeek.engine.glyphs import TEMPLATES, Font  # noqa: E402
from leafpeek.extend import PanelPlace, Reading  # noqa: E402
from leafpeek.frames import pictures  # noqa: E402
from leafpeek.tables import items  # noqa: E402

BOOK = BOOKS / "descriptions.jsonl"
Case = tuple[str, str, dict[str, Any]]  # the function, the case's name, and its arguments; the picture is an array, or that and how it is sent


def sent(pixels: np.ndarray, how: list[Any] | None) -> np.ndarray:
    """The picture as a browser on this system sends it, where the doubled interface begins so many rows and columns into its blocks of colour."""
    if how is None:
        return pixels
    system, down, across = how
    return colours.as_sent(pixels[None], down, across)[0] if system == "mac" else through_browser(pixels, down, across, system="windows", noise=0)


def told(reading: Reading) -> list[Any]:
    return [[one.part, one.code, [list(fact) for fact in one.facts], one.place] for one in reading.unread]


def described(pixels: np.ndarray) -> dict[str, Any]:
    """The place of the panel, or why there is none, and what its reader gives."""
    pixels.flags.writeable = False
    place = d.DescriptionPanel().locate(pixels)
    if not isinstance(place, PanelPlace):
        return {"place": None, "reason": place.reason, "unread": told(place)}
    if place.x < 0 or place.y < 0:
        return {"place": [place.x, place.y], "readings": ["off_screen"]}
    area = d.DescriptionPanel.areas["window"]
    token = extend._FRAME.set(extend.Frame(pixels, start=_start))
    try:
        found = d.DescriptionReader().read(pixels[place.y:place.y + area.height, place.x:place.x + area.width])
    except Exception:  # the engine then says that the values failed
        return {"place": [place.x, place.y], "readings": ["failed"]}
    finally:
        extend._FRAME.reset(token)
    return {"place": [place.x, place.y], "readings": [{"value": found[name].value, "reason": found[name].reason, "unread": told(found[name])} for name in d.DescriptionReader.produces]}


_start: tuple[int, int] | None = None  # where a doubled interface begins, for `described`

def analysed(pixels: np.ndarray) -> tuple[dict[str, Reading], dict[str, Any], str]:
    """What is read in the game's own picture with the descriptions, both shops and the inventory, and its letters."""
    areas: dict[str, Any] = {}
    return analyse(pixels, PAIRED, areas=areas, font_set=extend.font_set()), areas, extend.font_set()


def why_no_line(pixels: np.ndarray) -> Any:
    return d.why_no_line(pixels, *analysed(pixels))


def value_boxes(pixels: np.ndarray) -> list[Any]:
    _, areas, letters = analysed(pixels)
    return [[box.at, box.name, box.read, [_labelled(one) for one in box.lines], box.skipped] for box in d.value_boxes(pixels, areas, letters)]


def _labelled(one: d.LabelledLine) -> list[Any]:
    line = one.line
    return [[line.label, line.ink, line.changed, line.base, line.change, line.at, line.total], one.texts, one.table, one.item, one.why]


PAIRED = (d.EXTENSION, player_shop.EXTENSION, shop.EXTENSION, inventory.EXTENSION)
ASKED: dict[str, Callable[..., Any]] = {
    "described": described,
    "in_exact_colours": d._in_exact_colours,
    "why_no_line": why_no_line,
    "value_boxes": value_boxes,
    "shown_forms": d.shown_forms,
    "candidates": d.candidates,
}


def answer(function: str, pixels: np.ndarray, how: list[Any] | None, browser: bool, letters: str, start: list[int] | None = None, **more: Any) -> Any:
    global _start
    _start = None if start is None else (start[0], start[1])
    with extend._reading_as(browser, letters):
        return written(ASKED[function](sent(pixels, how).copy(), **more))


def packed(pixels: np.ndarray) -> dict[str, Any]:
    return {"zlib": base64.b64encode(zlib.compress(pixels.tobytes(), 9)).decode("ascii"), "shape": list(pixels.shape), "kind": "u1"}


def case_line(case: Case) -> str:
    function, name, given = case
    given = dict(given)
    if "pixels" not in given:
        return line({"function": function, "case": name, "arguments": given, "answer": written(ASKED[function](**given))})
    pixels, how = given.pop("pixels"), given.pop("sent", None)
    arguments = {"picture": {"own": packed(pixels), "sent": how}, **given}
    return line({"function": function, "case": name, "arguments": arguments, "answer": answer(function, pixels, how, **given)})


def way(system: str | None, start: tuple[int, int] = (0, 0)) -> dict[str, Any]:
    """How a case's picture comes: the game's own, or from a browser on this system."""
    if system is None:
        return {"browser": False, "start": None}
    return {"browser": True, "start": list(start), "sent": [system, *start]}


def lines(cases: Iterator[Case]) -> Iterator[str]:
    yield head("functions")
    with ProcessPoolExecutor(WORKERS, initializer=cv2.setNumThreads, initargs=(1,)) as workers:
        yield from workers.map(case_line, cases, chunksize=4)


# --- drawing a description ----------------------------------------------------------------------------------------------------------------------

TINT = np.array((58, 14, 12))  # what the box adds to 0.3 of the ground behind it
FIXTURES = ROOT / "tests" / "fixtures"
CROPS = json.loads((FIXTURES / "windows" / "bold12" / "descriptions" / "descriptions.json").read_text(encoding="utf-8"))["crops"]
LINE_AT = 115  # how far below the name's top the white line is


@dataclass(frozen=True)
class Kit:
    """The parts of a piece of equipment's description, as they are to be drawn."""
    needs: tuple[int, ...] = (25, 40, 15, 0, 0, 0)
    need_colours: tuple[tuple[int, int, int], ...] = (d.MET, d.MET, d.NOT_MET, d.NOT_NEEDED, d.NOT_NEEDED, d.NOT_NEEDED)
    jobs: tuple[int, ...] = (0, 1, 0, 0, 1)  # 0 cannot, 1 can, 2 both colours, 3 neither
    # Each line: its label, its value, and for a changed stat the base and the change in brackets
    lines: tuple[tuple[str, str] | tuple[str, str, str, str], ...] = (("Type", "Hat"), ("STR", "+12", "10", "+2"), ("Weapon Def.", "+5", "7", "-2"), ("Remaining Enhancements", "7"))
    line_at: int = LINE_AT


def _over(ink: np.ndarray, letters: np.ndarray, x: int, y: int, colour: tuple[int, int, int]) -> int:
    """Puts letters on the ink at (x, y), cut off at its edges, and gives the column after them."""
    part = ink[y:y + letters.shape[0], x:x + letters.shape[1]]
    part[letters[:part.shape[0], :part.shape[1]]] = colour
    return x + letters.shape[1]


def _text(font: Font, text: str) -> np.ndarray:
    """The text's letters; one that the font lacks is left out."""
    text = "".join(c for c in text if c == " " or c in font.glyphs)
    return font.draw(text, 700, start=2)[:, :2 + font.advance(text)] if text.strip() else np.zeros((1, 0), bool)


def drawn(name: str, colour: tuple[int, int, int] = d.WHITE, kit: Kit | None = None, width: int | None = None, rows: int = 30) -> np.ndarray:
    """The ink of a description in the current letters, from its name's top and its white line's left, black elsewhere."""
    rows = rows if kit is None else kit.line_at + d.STATS + d.PITCH * len(kit.lines) + 4
    ink = np.zeros((rows, width or (d.NARROWEST - 5 if kit else d.WIDEST - 5), 3), np.uint8)
    ink[d.DOT_AT[1]:d.DOT_AT[1] + 5, d.DOT_AT[0]:d.DOT_AT[0] + 5][d.DOT_SHAPE] = d.DOT
    _over(ink, _text(d._bold(14), name), d.NAME, 0, colour)
    if kit is None:
        return ink
    ink[kit.line_at, :d.WIDTH] = d.WHITE
    digits = {digit: np.frombuffer(key, bool).reshape(7, -1) for key, digit in d._digits().items()}
    for n, (need, its) in enumerate(zip(kit.needs, kit.need_colours)):
        x = d.NUMBER[0]
        for digit in str(need):
            x = _over(ink, digits[digit], x, kit.line_at + d.ROW[0] + d.ROW[1] * n, its) + 1
    for how, (a, b) in zip(kit.jobs, d.JOBS.values()):
        for its, shown in ((d.CAN, how in (1, 2)), (d.CANNOT, how in (0, 2))):
            if shown:
                row = kit.line_at + d.JOB_ROWS[0] + (1 if its == d.CAN else 4)
                ink[row:row + 2, a + 2:b - 2] = its
    for n, (label, value, *change) in enumerate(kit.lines):
        top = kit.line_at + d.STATS + d.PITCH * n
        ink[top + d.MARK[0], d.MARK[1]:d.MARK[2]] = d.CAN
        plain = d.font()
        x = _over(ink, _text(plain, label.replace("I", "l") + ":"), 8, top, d.CREAM)
        x = _over(ink, _text(d._bold(12), value), x + 1, top, d.WHITE)
        if change:
            base, more = change
            x = _over(ink, _text(plain, f"({base}"), x + 2, top, d.CREAM)
            up = more.startswith("+")
            x = _over(ink, _text(d._changes() if up else plain, more), x, top, d.MORE if up else d.LESS)
            _over(ink, _text(plain, ")"), x, top, d.CREAM)
    return ink


def crop(shows: str) -> np.ndarray:
    """The ink of a real description of tests/fixtures, from its name's top and its white line's left, black elsewhere. It has the letters of Windows."""
    part = pictures.read(str(FIXTURES / "windows" / "bold12" / "descriptions" / next(c for c in CROPS if c["shows"] == shows)["file"]))
    x, y = sorted(d._dot().places(np.pad(part, ((8, 8), (8, 8), (0, 0)))))[0]
    return part[y - 8 - d.DOT_AT[1]:, x - 8 - d.DOT_AT[0]:]


def put(pixels: np.ndarray, ink: np.ndarray, x: int, y: int, border: bool = True) -> None:
    """A see-through box with this ink on the picture, its name's top left at (x, y). Its border is a column and a row that show what is behind it."""
    height, width = ink.shape[:2]
    top, left = max(y - d.ABOVE_NAME, 0), max(x - 6, 0)
    part = pixels[top:y + height + 6, left:x + width + 5]
    behind = part.copy()
    part[:] = np.clip(0.3 * part + TINT, 0, 255)
    if border and x + width + 5 <= pixels.shape[1]:
        part[:, -2] = behind[:, -2]
    if border and y + height + 6 <= pixels.shape[0]:
        part[-2] = behind[-2]
    inside = pixels[y:y + height, x:x + width]
    ink = ink[:inside.shape[0], :inside.shape[1]]
    inside[ink.any(-1)] = ink[ink.any(-1)]


HANDS = {path.stem: cv2.imread(str(path), cv2.IMREAD_UNCHANGED) for path in sorted(pointer.FOLDER.glob("*.png"))}


def under_hand(pixels: np.ndarray, x: int, y: int, form: str = "open") -> np.ndarray:
    """A copy with this form of the pointer's hand over it, its picture's top left at (x, y), cut off at the edges."""
    room, side = np.pad(pixels, ((40, 40), (40, 40), (0, 0))), pointer.SIZE
    if -40 < x < pixels.shape[1] and -40 < y < pixels.shape[0]:
        part, solid = room[y + 40:y + 40 + side, x + 40:x + 40 + side], HANDS[form][..., 3] > 0
        part[solid] = HANDS[form][..., :3][solid]
    return room[40:-40, 40:-40].copy()


# --- pictures by chance -----------------------------------------------------------------------------------------------------------------------

NAMES = ("Iron Ore", "Dark Avenger (F) (+12)", "Orange", "Orange Striped Trainer", "Dr. Lim Hat (+3)", "Dr. Lim Hat", "Return Scroll - Nearest Town", "Dark Force Horns (M)", "Blue Moon (M)",
         "Blue Moon", "SF Ninja Mask", "Iron Oro", "Iron Ore (+1)", "One-Handed Axe Attack Scroll: Intermediate", "Overall Armor INT Scroll: Intermediate", "Overall Armor LUK Scroll: Intermediate",
         "Pink Celebration Hanbok Dress", "Dark Master Sergeant Kilt (M)", "Zelya's Golden Statue", "Leaf", "Blue Snail Shell", "Gloves Crit. Rate Scroll: Greater", "Shoes Speed Scroll: Intermediate")
LABELS = ("STR", "DEX", "INT", "LUK", "MaxHP", "MaxMP", "Weapon Attack", "Weapon Def.", "Magic Attack", "Magic Def.", "Accuracy", "Evasion", "Speed", "Jump", "Critical Rate")


def _kit(draw: random.Random) -> Kit:
    lines: list[tuple[str, ...]] = [("Type", draw.choice(sorted(d.TYPES)))]
    if draw.random() < 0.4:
        lines.append(("Attack Speed", draw.choice(sorted(d.SPEEDS))))
    for label in draw.sample(LABELS, draw.randint(0, 4)):
        base, change = draw.randint(1, 120), draw.choice((0, 0, draw.randint(-9, 12)))
        total = base + change + (draw.random() < 0.04)
        percent = "%" if label == "Critical Rate" else ""
        lines.append((label, f"+{total}{percent}", str(base), f"{change:+d}") if change else (label, f"+{total}{percent}"))
    if draw.random() < 0.93:
        lines.append(("Remaining Enhancements", str(draw.randint(0, 12))))
    if draw.random() < 0.06:
        lines.pop(0)
    jobs = tuple(draw.choices((0, 1, 2, 3), (45, 50, 2, 3), k=5))
    needs = tuple(draw.choice((0, 0, draw.randint(1, 999))) for _ in range(6))
    return Kit(needs, tuple(draw.choice((d.MET, d.NOT_NEEDED, d.NOT_MET)) for _ in range(6)), jobs, tuple(lines), draw.choice((LINE_AT, LINE_AT, 112, 131, 189, 190, 111)))


def _ground(rng: np.random.Generator, draw: random.Random, height: int, width: int) -> np.ndarray:
    kind = draw.random()
    if kind < 0.4:
        plain = draw.choice(((90, 90, 90), (255, 255, 255), (0, 0, 0), d.DOT, (150, 112, 110), (100, 45, 45), (230, 180, 120)))
        return np.full((height, width, 3), plain, np.uint8)
    if kind < 0.5:
        return rng.integers(0, 256, (height, width, 3), np.uint8)
    side = draw.choice((3, 6, 20))
    rough = rng.integers(0, 256, (height // side + 1, width // side + 1, 3)).astype(np.uint8)
    return rough.repeat(side, 0).repeat(side, 1)[:height, :width].copy()


def _ink(draw: random.Random, letters: str) -> np.ndarray:
    if letters == "windows" and draw.random() < 0.6:
        return crop(draw.choice(CROPS)["shows"])
    name = draw.choice(NAMES) if draw.random() < 0.5 else draw.choice(items.table()).name.replace("\u2019", "'")
    orange = "(+" in name or draw.random() < 0.05
    if not orange and draw.random() < 0.2:
        name, orange = f"{name} (+{draw.randint(1, 15)})", True
    return drawn(name, d.ORANGE if orange else d.WHITE, _kit(draw) if draw.random() < 0.7 else None, draw.choice((None, None, None, 225, 320)), draw.choice((30, 60, 75)))


def _spoiled(pixels: np.ndarray, draw: random.Random, rng: np.random.Generator, at: tuple[int, int]) -> np.ndarray:
    """With something that lies over the description, or a little of it changed."""
    x, y = at
    height, width = pixels.shape[:2]
    if draw.random() < 0.45:
        near = draw.random() < 0.6
        top, left = (y + draw.randint(-30, 14), x + draw.randint(-30, 240)) if near else (draw.randint(-20, height), draw.randint(-20, width))
        pixels = under_hand(pixels, left, top, draw.choice(sorted(HANDS)))
    if draw.random() < 0.15:  # the glow of the item's picture
        a, b = y + draw.randint(0, 12), x + d.NAME + draw.randint(0, 120)
        under = pixels[a:a + draw.randint(1, 5), b:b + draw.randint(5, 90)]
        part = draw.choice((0.04, 0.09, 0.2))
        under[:] = np.round((1 - part) * under + part * np.array((200, 90, 105)))
    if draw.random() < 0.15:  # its tip
        a, b = y + draw.randint(9, 12), x + d.NAME + draw.randint(0, 120)
        pixels[a:a + draw.randint(1, 3), b:b + draw.randint(1, 9)] = d.WHITE
    if draw.random() < 0.15:
        a, b = y + draw.randint(-10, 200), x + draw.randint(-10, 260)
        pixels[max(a, 0):max(a, 0) + draw.randint(1, 60), max(b, 0):max(b, 0) + draw.randint(1, 260)] = draw.choice((d.WHITE, (90, 45, 45), (40, 40, 40), (170, 150, 140)))
    if draw.random() < 0.15:  # single pixels
        for _ in range(draw.randint(1, 12)):
            a, b = min(height - 1, max(0, y + draw.randint(-3, 200))), min(width - 1, max(0, x + draw.randint(-3, 240)))
            pixels[a, b] = draw.choice((d.WHITE, d.ORANGE, d.CREAM, d.CAN, d.CANNOT, d.MORE, d.LESS, (0, 0, 0)))
    return pixels


def window_rows(pixels: np.ndarray, at: tuple[int, int], rows: list[str], side: int | None = None) -> None:
    """A shop's window with its corner there, as far as its rows' names: a player's shop, or, with `side`, the names of that side of an NPC's."""
    wx, wy = at
    own = player_shop if side is None else shop
    coin = pictures.read(str(TEMPLATES / ("player-shop.png" if side is None else "shop.png")))
    x, y = wx + own.COIN[0], wy + own.COIN[1]
    pixels[y:y + coin.shape[0], x:x + coin.shape[1]] = coin
    first, left, width, pitch = (player_shop.NAME_TOP, player_shop.TEXT_X, player_shop.TEXT_WIDTH, player_shop.PITCH) if side is None else (shop.FIRST, side, shop.WIDTH, shop.PITCH)
    ink, ground = player_shop.FOR_SALE if side is None else (shop.INK, shop.PLAIN)
    for n, text in enumerate(rows):
        part = pixels[wy + first + n * pitch:wy + first + n * pitch + 11, wx + left:wx + left + width]
        part[:] = ground
        if part.shape[1] < width or not text:  # off the picture's right edge, or an empty row
            continue
        part[gain_messages.font().draw("".join(c for c in text.replace("I", "l") if c == " " or c in gain_messages.font().glyphs), 500, start=own.ROW_PEN)[:, :width]] = ink


def paired(n: int) -> Case:
    """A description beside the mouse, over a shop whose rows show names."""
    draw, rng = random.Random(n), np.random.default_rng(n)
    letters = draw.choice(("crossover", "windows"))
    pixels = np.full((620, 900, 3), 90, np.uint8) if draw.random() < 0.5 else rng.integers(0, 120, (620, 900, 3), np.uint8)
    names = [draw.choice(NAMES[4:]) if draw.random() < 0.4 else draw.choice(items.table()).name.replace("\u2019", "'") for _ in range(6)]
    rows = [name if len(name) < 26 else name[:draw.randint(14, 24)] + "..." for name in names[:draw.randint(1, 6)]]
    row, (wx, wy) = draw.randrange(len(rows)), (draw.randint(20, 200), draw.randint(20, 60))
    side = draw.choice((None, None, shop.STOCK, shop.OWN))
    with extend._reading_as(False, letters):
        window_rows(pixels, (wx, wy), rows, side)
        if draw.random() < 0.3:
            rows[row] = draw.choice((*rows, ""))
            window_rows(pixels, (wx, wy), rows, side)
        first = player_shop.NAME_TOP if side is None else shop.FIRST
        # Where the mouse points, and the name's top left as the game puts it there
        x, y = wx + (side or 5) + draw.choice((-1, 0, 100, 150, 156, 157, 198, 199)), wy + first + 40 * row + draw.randint(-8, 34)
        name = names[row] if draw.random() < 0.9 else draw.choice(NAMES)
        ink = drawn(name, d.WHITE if draw.random() < 0.9 else d.ORANGE, _kit(draw) if draw.random() < 0.3 else None, rows=draw.choice((30, 75, 75, 75)))
        put(pixels, ink, x - d.HOVERED[0] - d.DOT_AT[0], y - d.HOVERED[1] - d.DOT_AT[1], draw.random() < 0.8)
        if draw.random() < 0.15:
            put(pixels, drawn("Leaf", d.WHITE, _kit(draw)), x - d.HOVERED[0] - d.DOT_AT[0] + draw.choice((-1, 1)) * d.BESIDE, y - d.HOVERED[1] + draw.randint(-20, 20))
    if draw.random() < 0.3:
        pixels = under_hand(pixels, x - 8, y - 6, draw.choice(sorted(HANDS)))
    return "why_no_line", str(n), {"pixels": pixels, "letters": letters, "browser": False}


def by_chance(n: int) -> Case:
    if n % 5 == 0:
        return paired(n)
    draw, rng = random.Random(n), np.random.default_rng(n)
    letters = draw.choice(("crossover", "windows"))
    with extend._reading_as(False, letters):
        inks = [_ink(draw, letters) for _ in range(draw.choice((0, 1, 1, 1, 1, 2, 2)))]
        height, width = draw.randint(230, 460), draw.randint(280, 700)
        x, y = draw.randint(0, 60), draw.randint(0, 80)
        if inks and draw.random() < 0.3:  # so that the box ends near the picture's edges
            width, height = max(60, x + inks[0].shape[1] + 5 + draw.randint(-4, 14)), max(60, y + inks[0].shape[0] + 6 + draw.randint(-4, 14))
        pixels = _ground(rng, draw, height, width)
        for k, ink in enumerate(inks):
            put(pixels, ink, x + d.BESIDE * k, max(0, y + k * draw.choice((0, 0, 24, -24, 40, -40))), draw.random() < 0.8)
    pixels = _spoiled(pixels, draw, rng, (x, y))
    how: dict[str, Any] = way(None)
    if draw.random() < 0.55:
        how = way(draw.choice(("mac", "windows")), draw.choice(STARTS))
        if draw.random() < 0.4:  # with noise, so that the picture itself is written down
            system, start = how.pop("sent")[0], tuple(how["start"])
            pixels = through_browser(pixels, *start, seed=n, noise=draw.choice((0.5, 1.0, 2.0)), system=system)
        elif draw.random() < 0.05:
            how["start"] = None
    if draw.random() < 0.1:
        letters = "windows" if letters == "crossover" else "crossover"
    if not how["browser"] and draw.random() < 0.4:
        return "value_boxes", str(n), {"pixels": pixels, "letters": letters, "browser": False}
    return "described", str(n), {"pixels": pixels, "letters": letters, **how}


def _of(n: int) -> str:
    return case_line(by_chance(n))


def many(first: int, count: int) -> Iterator[str]:
    yield head("functions")
    with ProcessPoolExecutor(initializer=cv2.setNumThreads, initargs=(1,)) as workers:
        yield from workers.map(_of, range(first, first + count), chunksize=8)


def main() -> int:
    asked = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    asked.add_argument("what", choices=("write", "check", "many", "kept"))
    asked.add_argument("more", nargs="*")
    given = asked.parse_args()
    if given.what == "many":
        print(f"many: {write(Path(given.more[0]), many(int(given.more[2]) if len(given.more) > 2 else 0, int(given.more[1])))} answers")
        return 0
    raise SystemExit("not yet")


if __name__ == "__main__":
    raise SystemExit(main())
