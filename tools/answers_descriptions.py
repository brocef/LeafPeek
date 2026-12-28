"""Writes Python's answers for the reader of descriptions: rust/books/descriptions.jsonl, in the form of the other books (tools/answers.py).

    python tools/answers_descriptions.py write             the book of the repository
    python tools/answers_descriptions.py check             says whether Python still gives its answers, and writes nothing
    python tools/answers_descriptions.py many <file> <n> [first]   n pictures made by chance, for a file outside the repository
    python tools/answers_descriptions.py names <file>      every name of the tables, for a file outside the repository
    python tools/answers_descriptions.py kept [each]       the descriptions of the data folder's pictures (every so many of them), for a file there; only counts are printed

A case's picture is the game's own. Where a browser's is wanted, both sides make it from that one in the same way (`sent`), so the book stays small."""

from __future__ import annotations

import argparse
import json
import random
import sys
from collections.abc import Callable, Iterator
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests"), str(Path(__file__).resolve().parent)]

import answers  # noqa: E402
import answers_packed  # noqa: E402
from answer_functions import _parts  # noqa: E402
from answers import BOOKS, head, line, write  # noqa: E402
from chrome_like import STARTS, through_browser  # noqa: E402
from leafpeek import extend  # noqa: E402
from leafpeek.builtin import descriptions as d, gain_messages, inventory, player_shop, pointer, shop, status_bar  # noqa: E402
from leafpeek.engine import colours  # noqa: E402
from leafpeek.engine.analysis import analyse  # noqa: E402
from leafpeek.engine.glyphs import TEMPLATES, Font  # noqa: E402
from leafpeek.extend import PanelPlace, Reading  # noqa: E402
from leafpeek.frames import data, pictures  # noqa: E402
from leafpeek.tables import equipment as equipment_table, items  # noqa: E402

WORKERS = 3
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


def base_and_change(line: np.ndarray) -> tuple[int, int] | None:
    parts = d._parts(line)
    return None if parts is None else d._base_and_change(parts[1], *parts[3:])


def _labelled(one: d.LabelledLine) -> list[Any]:
    line = one.line
    return [[line.label, line.ink, line.changed, line.base, line.change, line.at, line.total], one.texts, one.table, one.item, one.why]


PAIRED = (d.EXTENSION, player_shop.EXTENSION, shop.EXTENSION, inventory.EXTENSION)
ASKED: dict[str, Callable[..., Any]] = {
    "described": described,
    "in_exact_colours": d._in_exact_colours,
    "dots": d._dots,
    "in_inks": lambda pixels, inks, sender: colours.in_inks(pixels, [colours.Ink(tuple(c), light, channel, redder) for c, light, channel, redder in inks],
                                                            None if sender is None else colours.LIGHT_MAC if sender == "mac" else colours.LIGHT),
    "line_boxes": lambda pixels: d._near_line_boxes(pixels) if extend.from_browser() else d._white_line_boxes(pixels),
    "value_labels": lambda name, gender, lines: d.value_labels(name, gender, [d.ValueLine(label, np.zeros((1, 1), bool), changed, base, change, (0, 0), total)
                                                                              for label, changed, base, change, total in lines]),
    "goes_on": d._goes_on,
    "requirement": d._requirement,
    "base_and_change": base_and_change,
    "box_touches_edge": lambda pixels, at, after, known: d._box_touches_edge(pixels, at[0], at[1], after, known),
    "why_no_line": why_no_line,
    "value_boxes": value_boxes,
    "shown_forms": d.shown_forms,
    "candidates": d.candidates,
    "constant": lambda name: constant(name),
}


def answer(function: str, pixels: np.ndarray, how: list[Any] | None, browser: bool, letters: str, start: list[int] | None = None, **more: Any) -> Any:
    global _start
    _start = None if start is None else (start[0], start[1])
    with extend._reading_as(browser, letters):
        return answers_packed.written(ASKED[function](sent(pixels, how).copy(), **more))


def case_line(case: Case) -> str:
    function, name, given = case
    given = dict(given)
    if "pixels" not in given:
        return line({"function": function, "case": name, "arguments": given, "answer": answers_packed.written(ASKED[function](**given))})
    pixels, how = given.pop("pixels"), given.pop("sent", None)
    arguments = {"picture": {"own": answers_packed.written(pixels), "sent": how}, **given}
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


CONSTANTS = """DOT WHITE ORANGE CREAM MORE LESS MET NOT_NEEDED NOT_MET CAN CANNOT DOT_AT WIDTH GAP NAME_HEIGHT BORDER_FROM BESIDE OWNER ABOVE_NAME LINE REQUIREMENTS NUMBER
JOBS STATS PITCH HEIGHT MOST_PLACES MOST_BOXES NAME ROW JOB_ROWS MARK RIM STILL HOVERED TIPS HAND_OFF HAND_ABOVE HAND_LEFT HAND_BELOW TINTED EDGE FOOT NARROWEST WIDEST UNDER_GLOW
BELOW_LETTERS UNLABELLED ROW_DEPENDS_ON_OWNER N_WHITE N_CREAM N_ORANGE N_MORE N_WHITE_UNDER_GLOW N_ORANGE_UNDER_GLOW N_GREY N_CAN N_CANNOT N_LINE N_ANY_CAN N_ANY_CANNOT RED_CHANNEL
RED_LIGHT SENDER_LIGHT N_DOT DOT_BLUER AROUND_DOT FEWEST_AROUND DOT_MARGIN DOT_TINT NEAR_TINT AFTER_TINT TYPES SPEEDS LAST_LINE LABELS""".split()


def constant(name: str) -> list[float | str]:
    """The numbers and texts of a constant of the reader, one after the other; a set's sorted."""
    value = getattr(d, name.split(":")[1])
    return list(_parts(sorted(value) if isinstance(value, (set, frozenset)) else value))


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
    pixels = np.full((620, 900, 3), 130, np.uint8) if draw.random() < 0.5 else rng.integers(0, 120, (620, 900, 3), np.uint8)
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
    if not how["browser"] and draw.random() < 0.4 and pixels.shape[1] > d.NARROWEST:
        return "value_boxes", str(n), {"pixels": pixels, "letters": letters, "browser": False}
    return "described", str(n), {"pixels": pixels, "letters": letters, **how}


def wide(n: int) -> Case:
    """A case of any kind, for a comparison outside the repository."""
    return (by_chance, by_chance, small, named, kitted, pointed, edged, dotted, inked, far_hand, unseen, two, slotted, exacted, lined, going_on, required, changed, labelled, glowing)[n % 20](n)


def small(n: int) -> Case:
    """A description on plain ground in a small picture, so that it takes little room in the book."""
    draw, rng = random.Random(f"small {n}"), np.random.default_rng(n)
    letters = draw.choice(("crossover", "windows"))
    with extend._reading_as(False, letters):
        ink = _ink(draw, letters)
        x, y = draw.choice((0, 0, 3, 6, 20)), draw.choice((0, 2, 13, 13, 40))
        height, width = y + ink.shape[0] + draw.choice((-3, 0, 6, 11, 14, 15, 30)), x + ink.shape[1] + draw.choice((-3, 0, 5, 12, 13, 14, 30))
        pixels = np.full((max(height, 20), max(width, 20), 3), draw.choice(((90, 90, 90), (0, 0, 0), (200, 200, 200), (100, 45, 45), (230, 180, 120))), np.uint8)
        put(pixels, ink, x, y, draw.random() < 0.8)
    pixels = _spoiled(pixels, draw, rng, (x, y))
    function = "described" if draw.random() < 0.8 or pixels.shape[1] <= d.NARROWEST else "value_boxes"  # as in `kitted`
    how = way(draw.choice((None, "mac", "windows")) if function == "described" else None, draw.choice(STARTS))
    if function == "value_boxes":
        how = {"browser": False}
    return function, f"small {n}", {"pixels": pixels, "letters": letters, **how}


GROUNDS = ((130, 130, 130), (0, 0, 0), (200, 200, 200), (255, 255, 255), (100, 45, 45), (230, 180, 120), (150, 112, 110))


def named(n: int) -> Case:
    """A name alone, with something at the limits of what may be on it or after it."""
    draw = random.Random(f"named {n}")
    letters = draw.choice(("crossover", "windows"))
    with extend._reading_as(False, letters):
        name = draw.choice(NAMES) if draw.random() < 0.75 else draw.choice(items.table()).name.replace("\u2019", "'")
        orange = "(+" in name
        ink = drawn(name, d.ORANGE if orange else d.WHITE, width=draw.choice((225, 277, 277, 330)), rows=draw.choice((12, 13, 20)))
        colour = d.ORANGE if orange else d.WHITE
        end = int(np.flatnonzero((ink == colour).all(-1)[:, d.NAME:].any(0)).max(initial=4)) + d.NAME + 1
        x, y = draw.choice((0, 3, 6)), draw.choice((0, 3, 13))
        width = max(40, draw.choice((x + ink.shape[1] + 8, x + ink.shape[1] + 8, x + end + draw.randint(-3, 20))))
        pixels = np.full((y + ink.shape[0] + draw.choice((0, 8)), width, 3), draw.choice(GROUNDS), np.uint8)
        put(pixels, ink, x, y, draw.random() < 0.8)
    at = pixels[y:, x:]
    for _ in range(draw.choice((0, 1, 1, 1, 2))):
        what, row, height = draw.randrange(7), draw.randint(0, 12), draw.randint(1, 5)
        if what == 0:  # a glow over a part of the name
            left = draw.randint(d.NAME, end + 14)
            under, part = at[row:row + height, left:left + draw.randint(2, 60)], draw.choice((0.05, 0.09, 0.1, 0.12, 0.2))
            under[:] = np.round((1 - part) * under + part * np.array((200, 90, 105)))
        elif what == 1:  # the tip of the item's picture, whose loose parts stand under the letters
            left = draw.randint(d.NAME, end + 16)
            at[draw.randint(8, 12):13, left:left + draw.randint(1, 12)][:height] = colour
        elif what == 2:  # something as white as the name after it
            left = end + draw.randint(8, 16)
            at[row:row + height, left:left + draw.randint(1, 40)] = draw.choice((colour, tuple(max(0, c - draw.choice((20, 24, 25, 26, 40))) for c in colour)))
        elif what == 3:  # a cover after the name
            left = end + draw.randint(0, 24)
            at[row:row + draw.randint(1, 13), left:left + draw.randint(1, 60)] = draw.choice(((90, 45, 45), (49, 40, 40), (50, 40, 40), (136, 92, 90), (137, 92, 90), (136, 93, 90), (136, 92, 91), (0, 0, 0), (255, 255, 255), (170, 150, 140)))
        elif what == 4:  # a window behind the box, seen through its border
            left = draw.randint(226, 232) if draw.random() < 0.6 else draw.randint(270, 284)
            at[:draw.choice((13, 13, 12)), left:left + draw.choice((1, 1, 1, 2))] = colour
        elif what == 5:  # one pixel
            at[min(row, at.shape[0] - 1), min(draw.randint(d.NAME, end + 14), at.shape[1] - 1)] = draw.choice((d.WHITE, d.ORANGE, (240, 240, 240), (0, 0, 0)))
        else:
            left = draw.randint(d.NAME, end)
            pixels = under_hand(pixels, x + left - 8, y + draw.randint(-10, 10), draw.choice(sorted(HANDS)))
            at = pixels[y:, x:]
    how = way(draw.choice((None, None, "mac", "windows")), draw.choice(STARTS))
    return "described", f"named {n}", {"pixels": pixels, "letters": letters, **how}


def kitted(n: int) -> Case:
    """A piece of equipment with one of its parts changed a little."""
    draw = random.Random(f"kitted {n}")
    letters = draw.choice(("crossover", "windows"))
    with extend._reading_as(False, letters):
        kit = _kit(draw)
        ink = drawn(draw.choice(NAMES[:3]), d.WHITE, kit, 225)
    ink, whole = ink.copy(), ink
    line, wide = kit.line_at, draw.random() < 0.8
    colours_there = (d.WHITE, d.CREAM, d.MORE, d.LESS, d.CAN, d.CANNOT, d.MET, d.NOT_MET, d.NOT_NEEDED, (1, 1, 1))
    for _ in range(draw.choice((0, 1, 1, 2, 3))):
        what, its = draw.randrange(6), draw.choice(colours_there)
        if what == 0:  # the requirements' numbers
            row, left = line + d.ROW[0] + 12 * draw.randrange(6) + draw.randint(-1, 7), draw.randint(140, 166)
            ink[row, left:left + draw.randint(1, 4)] = its
        elif what == 1:  # the jobs
            left = draw.choice([edge for pair in d.JOBS.values() for edge in pair]) + draw.randint(-2, 1)
            ink[line + draw.randint(-17, -8), left:left + draw.randint(1, 3)] = draw.choice((d.CAN, d.CANNOT, (0, 103, 255)))
        elif what == 2:  # the line's ends, and the mark of a stat
            left = draw.choice((0, 1, 223, 224, 100))
            ink[line, left:left + 1] = draw.choice((d.WHITE, (254, 255, 255), (1, 1, 1)))
        elif what == 3:
            ink[min(len(ink) - 1, line + d.STATS + d.PITCH * draw.randrange(max(1, len(kit.lines))) + 4), draw.randint(3, 7)] = draw.choice((d.CAN, (1, 1, 1)))
        elif what == 4:  # a stat's line
            row, left = line + d.STATS + d.PITCH * draw.randrange(max(1, len(kit.lines))) + draw.randint(-1, 11), draw.randint(7, 223)
            ink[min(row, len(ink) - 1), left:left + draw.randint(1, 5)] = its
        else:  # the picture ends there
            whole = ink[:line + d.STATS + d.PITCH * draw.randint(0, len(kit.lines)) + draw.randint(-6, 12)]
    ink = ink[:len(whole)]
    function = draw.choices(("described", "value_boxes", "line_boxes"), (6, 2, 1))[0]
    # Python looks at no margin, and raises, where `value_boxes` gets a picture narrower than a box; no window of the game is
    width = 236 if wide or function == "value_boxes" else draw.choice((223, 224, 225))
    pixels = np.full((ink.shape[0] + draw.choice((0, 6, 20)), width, 3), draw.choice(GROUNDS), np.uint8)
    put(pixels, ink, 0, 0, draw.random() < 0.8)
    how = way(draw.choice((None, None, "mac", "windows")) if function != "value_boxes" else None, draw.choice(STARTS))
    if function == "value_boxes":
        how = {"browser": False}
    return function, f"kitted {n}", {"pixels": pixels, "letters": letters, **how}


def pointed(n: int) -> Case:
    """The pointer's hand where the box puts it, or a little off, or over the box's dot, near an edge or not."""
    draw = random.Random(f"pointed {n}")
    letters = draw.choice(("crossover", "windows"))
    with extend._reading_as(False, letters):
        kit = _kit(draw) if draw.random() < 0.6 else None
        ink = drawn(draw.choice(NAMES[:3]), d.WHITE, kit, None, 75)
    x, y = draw.choice((60, 60, 20)), draw.choice((90, 90, 70))
    right, below = draw.choice((60, 60, 4, 12, 13, 14)), draw.choice((60, 60, 2, 8, 9, 10, 11))
    pixels = np.full((y + ink.shape[0] + below, x + ink.shape[1] + right, 3), draw.choice(GROUNDS[:4]), np.uint8)
    put(pixels, ink, x, y, draw.random() < 0.8)
    form = draw.choice(sorted(HANDS))
    off = draw.choice((0, 0, 1, 2, 3)) * draw.choice((-1, 1)), draw.choice((0, 0, 1, 2, 3)) * draw.choice((-1, 1))
    tip = d.TIPS.get(form, (8, 6))
    if draw.random() < 0.7:
        left, top = x + d.DOT_AT[0] + d.HOVERED[0] - tip[0] + off[0], y + d.DOT_AT[1] + d.HOVERED[1] - tip[1] - draw.choice((0, 0, d.OWNER)) + off[1]
    else:  # near the dot, or far from where it should be
        left, top = x + draw.randint(-45, 60), y + draw.choice((draw.randint(-90, 20), draw.randint(-30, 20)))
    pixels = under_hand(pixels, left, top, form)
    if draw.random() < 0.15:
        pixels = under_hand(pixels, left + draw.choice((40, -40)), top + 10, "open")
    if kit and draw.random() < 0.4:  # the dot is not seen
        pixels[y + d.DOT_AT[1] + 2, x + d.DOT_AT[0] + 2] = 0
    how = way(draw.choice((None, None, None, "mac", "windows")), draw.choice(STARTS))
    return "described", f"pointed {n}", {"pixels": pixels, "letters": letters, **how}


def edged(n: int) -> Case:
    """A box without a word, whose colour ends, or whose sides are broken, at the limits of what tells how far it reaches."""
    draw = random.Random(f"edged {n}")
    browser, inside, known = draw.random() < 0.3, draw.random() < 0.4, draw.random() < 0.4
    behind, tint = draw.choice(GROUNDS[:4]), (90, 45, 45)
    wide = draw.choice((230, 230, 282, 282, draw.randint(226, 234), draw.randint(278, 286), draw.randint(200, 320)))
    tall = draw.choice((draw.randint(36, 46), 80, 150, 150))  # below the name's top
    # How far the box's corner is from where the name begins, and the first column after the name or the white line
    left, above = (0, 0) if inside else (draw.choice((0, 1, 2, 3, 4, 6, 20)), draw.choice((0, 1, 2, 13)))
    after = draw.randint(60, 230) if inside or draw.random() < 0.2 else None
    x, y = left + (d.DOT_AT[0] if inside else 3 + draw.choice((0, 6))), above + d.DOT_AT[1]
    if x < 4:  # Python raises where no margin of a box is in the picture, which cannot be in a real window
        wide = max(wide, 230)
    beyond = draw.choice((*range(4, 14), *[60] * 10)), draw.choice((*range(4, 14), *[60] * 10))
    pixels = np.full((above + tall + beyond[1], left + wide + beyond[0], 3), behind, np.uint8)
    pixels[:above + tall, left:left + wide] = tint
    if draw.random() < 0.7:
        pixels[:, left + wide - 2] = behind
        pixels[above + tall - 2] = behind
    begins, height, width = x - d.DOT_AT[0], *pixels.shape[:2]
    for _ in range(draw.choice((0, 1, 1, 2, 3))):
        its = draw.choice((behind, behind, tint, (49, 45, 45), (44, 45, 45), (43, 45, 45), (136, 92, 90), (137, 92, 90), (142, 98, 96), (143, 98, 96)))
        if draw.random() < 0.5:  # down one of the sides
            column = draw.choice((x - 6, x - 4, begins, begins + 1, begins + 224, begins + 226, begins + 276, begins + 278)) + draw.choice((0, 0, 0, -1, 1))
            top = draw.choice((y, y + draw.randint(0, 45), above + tall - draw.randint(1, 8)))
            pixels[top:top + draw.choice((1, 2, 3, height)), max(0, min(column, width - 1))] = its
        else:  # along the row at the name, or the one near the foot
            row = draw.choice((y - 3, y - 2, above + tall - 4, above + tall - 5)) + draw.choice((0, 0, 0, -1, 1))
            column = draw.choice((x, after or x, begins + draw.randint(224, 234), begins + draw.randint(274, 284), draw.randint(0, 290)))
            pixels[max(0, min(row, height - 1)), column:column + draw.choice((1, 2, 3, width))] = its
    return "box_touches_edge", f"edged {n}", {"pixels": pixels, "browser": browser, "start": [0, 0] if browser else None, "letters": "crossover", "at": (x, y), "after": after, "known": known}


def far_hand(n: int) -> Case:
    """A name's box with the hand at the ends of where it is looked for: near the name, or anywhere near a box at the picture's edge; or on the name's line."""
    draw = random.Random(f"far {n}")
    edge = draw.random() < 0.6
    ink = drawn("Leaf", d.WHITE, None, 225 if draw.random() < 0.7 else None, 75)
    x, y = draw.choice((0, 5, 39, 41, 60)), draw.choice((0, 1, 5, 79, 81, 90))
    right, below = draw.choice(((8, 380), (130, 8), (150, 8), (140, 380), (8, 8))) if edge else (60, 60)
    pixels = np.full((y + ink.shape[0] + below, x + ink.shape[1] + right, 3), 130, np.uint8)
    put(pixels, ink, x, y, False)
    form, step = draw.choice(sorted(d.TIPS)), draw.choice((-2, -1, 0, 0, 1, 2))
    solid = np.argwhere(HANDS[form][..., 3] > 0)
    (up, before), (low, last) = solid.min(0).tolist(), solid.max(0).tolist()
    own = np.array([tuple(colour) in pointer.HAND_COLOURS for colour in HANDS[form][..., :3].reshape(-1, 3).tolist()]).reshape(HANDS[form].shape[:2])
    own &= HANDS[form][..., 3] > 0
    enough = own.sum(1).cumsum(), own.sum(1)[::-1].cumsum(), own.sum(0).cumsum(), own.sum(0)[::-1].cumsum()
    above, foot, before_, behind = (int(np.argmax(each >= pointer.HAND_SEEN)) + 1 for each in enough)  # how many rows and columns of it are enough
    place = draw.choice((0, 1, 2, 3, 4, 5, 6, 7, 7, 7, 7, 7))
    if place == 7:  # so far off that just enough of it, or one row or column less, is inside
        step, side = draw.choice((-1, 0, 0, 1)), draw.randrange(4)
        at = ((x + draw.randint(-10, 10), y - d.HAND_ABOVE - pointer.SIZE + foot + step), (x - d.HAND_LEFT - pointer.SIZE + behind + step, y - 60),
              (x + (d.WIDEST if edge else 0) + d.HAND_LEFT - before_ + step, y + (draw.randint(-60, 40) if edge else -60)),
              (x + draw.randint(-10, 10), y + (d.HAND_BELOW if edge else 0) - above + step))[side]
    elif place == 0:  # as high as it is looked for
        at = x + draw.randint(-10, 10), y - d.HAND_ABOVE - draw.choice((0, up)) + step
    elif place == 1:  # as far left
        at = x - d.HAND_LEFT - draw.choice((0, before)) + step, y - 60
    elif place == 2:  # as far right
        at = x + (d.WIDEST if edge else 0) + d.HAND_LEFT - draw.choice((pointer.SIZE, last + 1)) + step, y + (draw.randint(-60, 40) if edge else -60)
    elif place == 3:  # as low
        at = x + draw.randint(-10, 10), y + (d.HAND_BELOW if edge else 0) - draw.choice((pointer.SIZE, low + 1)) + step
    elif place == 4:  # at the beginning, the end, or below the name's line
        end = int(np.flatnonzero((ink == d.WHITE).all(-1)[:, d.NAME:].any(0)).max()) + d.NAME + 1
        at = draw.choice(((x + d.NAME - last + step, y), (x + end - before + step, y), (x + 20, y - low + step), (x + 20, y + d.NAME_HEIGHT - up + step)))
    elif place == 5:
        at = x + draw.randint(0, 200), y + draw.randint(0, 300)
    else:  # where the box puts it, a little off
        tip = d.TIPS[form]
        at = (x + d.DOT_AT[0] + d.HOVERED[0] - tip[0] + draw.randint(-3, 3), y + d.DOT_AT[1] + d.HOVERED[1] - tip[1] + draw.randint(-3, 3) - draw.choice((0, d.OWNER)))
    pixels = under_hand(pixels, *at, form)
    if draw.random() < 0.05:  # nothing above the name at all
        pixels = pixels[y:]
    return "described", f"far {n}", {"pixels": pixels, "letters": draw.choice(("crossover", "windows")), **way(None)}


def unseen(n: int) -> Case:
    """A piece of equipment whose dot is not seen, with the hand on it or beside it, and the box as high as boxes are, or not."""
    draw = random.Random(f"unseen {n}")
    kit = replace(_kit(draw), line_at=draw.choice((112, 115, 140, 188, 189, 190)))
    ink = drawn("Leaf", d.WHITE, kit, 225)
    x, y = draw.choice((6, 20, 40)), draw.choice((20, 40, 60))
    owner = draw.choice((0, 0, d.OWNER))
    pixels = np.full((y + ink.shape[0] + 10, x + ink.shape[1] + 8, 3), draw.choice(GROUNDS[:3]), np.uint8)
    put(pixels, np.vstack([np.zeros((owner, *ink.shape[1:]), np.uint8), ink])[:pixels.shape[0]], x, y - owner, draw.random() < 0.5)
    if draw.random() < 0.3:  # the box's right margin is broken
        pixels[draw.randint(0, pixels.shape[0] - 1), x + draw.choice((223, 224, 225, 226, 227)):x + 230][:draw.choice((1, 3))] = 200
    if draw.random() < 0.2:  # or goes on above it
        pixels[max(0, y - owner - 40):y - owner, x + 224:x + 227] = (90, 45, 45)
    form = draw.choice(sorted(HANDS))
    solid = np.argwhere(HANDS[form][..., 3] > 0)
    row, column = solid[draw.randrange(len(solid))].tolist()
    at = x + d.DOT_AT[0] + draw.choice((-2, -1, 0, 2, 4, 5, 6)) - column, y + draw.choice((0, 0, -d.OWNER)) + d.DOT_AT[1] + draw.choice((-2, -1, 0, 2, 4, 5, 6)) - row
    pixels[y + d.DOT_AT[1] + 2, x + d.DOT_AT[0] + 2] = 0
    if draw.random() < 0.85:
        pixels = under_hand(pixels, *at, form)
    how = way(draw.choice((None, None, None, "mac", "windows")), draw.choice(STARTS))
    return "described", f"unseen {n}", {"pixels": pixels, "letters": "crossover", **how}


def two(n: int) -> Case:
    """The description under the mouse and the worn item's beside it, of which one may lack its dot, or show nothing but its white line, or reach an edge."""
    draw = random.Random(f"two {n}")
    letters = draw.choice(("crossover", "windows"))
    with extend._reading_as(False, letters):
        inks = [drawn(draw.choice(("Leaf", "Iron Ore", "Blue Moon")), d.WHITE, replace(_kit(draw), line_at=draw.choice((112, 115))) if draw.random() < 0.8 else None, 225, 40) for _ in range(2)]
    x, down = draw.choice((0, 3, 6)), draw.choice((0, 0, d.OWNER, 30, 77))
    tops = [13 + down, 13] if draw.random() < 0.5 else [13, 13 + down]
    below, right = draw.choice((4, 7, 8, 9, 30)), draw.choice((-3, 0, 7, 8, 9, 30))
    height = max(top + ink.shape[0] for top, ink in zip(tops, inks)) + below
    pixels = np.full((height, x + d.BESIDE + 230 + right, 3), draw.choice(GROUNDS[:3]), np.uint8)
    for k, (ink, top) in enumerate(zip(inks, tops)):
        left = x + d.BESIDE * k + (draw.choice((-1, 1)) if k and draw.random() < 0.06 else 0)
        what = draw.random()
        if what < 0.7:
            put(pixels, ink, left, top, False)
            if draw.random() < 0.35:  # the dot is not seen
                pixels[top + 4, left + 5] = 0
        elif what < 0.9:  # only its line, or nearly
            line = top + draw.choice((d.LINE.start - d.OWNER - 1, d.LINE.start - d.OWNER, 112, 150, 189, 190, 213, 214))
            if line < height:
                pixels[line, left:left + d.WIDTH + draw.choice((0, 0, 0, -1, 1))] = d.WHITE
                if left and draw.random() < 0.1:
                    pixels[line, left - 1] = d.WHITE
    if draw.random() < 0.25:
        pixels = under_hand(pixels, x + draw.choice((0, d.BESIDE)) + draw.randint(-20, 5), tops[0] + draw.randint(-20, 5), "open")
    how = way(draw.choice((None, None, "mac", "windows")), draw.choice(STARTS))
    if how["browser"] and draw.random() < 0.06:
        how["start"] = None  # the interface at its normal size
    return "described", f"two {n}", {"pixels": pixels, "letters": letters, **how}


def slotted(n: int) -> Case:
    """A description over the inventory of a recording (tests/fixtures/bold_edge), of which its title and one slot are there: the mouse at the slot's borders."""
    draw = random.Random(f"slotted {n}")
    parts = {name: pictures.read(str(FIXTURES / "bold_edge" / f"721-{name}.png")) for name in ("inventory-title", "slot")}
    places = {crop["file"]: (crop["x"], crop["y"]) for crop in json.loads((FIXTURES / "bold_edge" / "crops.json").read_text(encoding="utf-8"))["crops"]}
    moved = places["721-inventory-title.png"][0] - 40, places["721-inventory-title.png"][1] - 10
    pixels = np.full((520, 640, 3), 130, np.uint8)
    for name, part in parts.items():
        x, y = (at - by for at, by in zip(places[f"721-{name}.png"], moved))
        pixels[y:y + part.shape[0], x:x + part.shape[1]] = part
    # The slot's place, or one row or column beside its first and last
    x, y = x + draw.choice((-3, -2, -1, 0, 1, 2, 16, 30, 31, 32, 33, 34, 35, 36)), y + draw.choice((-2, 0, 16, 24, 25, 26, 27, 30, 31, 32, 33, 34, 35, 36))
    with extend._reading_as(False, "crossover"):
        put(pixels, drawn("Blue Axe", d.WHITE, None, 225, 75), x - d.HOVERED[0] - d.DOT_AT[0], y - d.HOVERED[1] - d.DOT_AT[1])
    return "why_no_line", f"slotted {n}", {"pixels": pixels, "letters": "crossover", "browser": False}


def dotted(n: int) -> Case:
    """A dot as a browser sends it, or nearly one: its colour, the pixels round it, or the box's left margin below it at a limit."""
    draw = random.Random(f"dotted {n}")

    def at_times(*others: Any, own: Any) -> Any:
        return draw.choice(others) if draw.random() < 0.22 else own

    def near(by: int) -> tuple[int, ...]:
        return tuple(max(0, min(255, c + draw.randint(-by, by))) for c in d.DOT)

    pixels = np.full((at_times(58, 62, 110, own=96), 24, 3), 20, np.uint8)
    y, x = at_times(0, 1, own=4), at_times(0, 1, 2, 18, 19, own=3)
    part = pixels[y:y + 5, x:x + 5]
    colour = at_times(near(4), near(6), near(12), (255, 170, 215), (195, 204, 165), (194, 204, 165), (255, 204, 100), (145, 219, 85), (144, 219, 85), own=d.DOT)
    shape = d.DOT_SHAPE[:, :part.shape[1]]
    part[shape] = colour
    off = at_times(*range(160, 201), own=60)
    for k, (a, b) in enumerate(np.argwhere(~shape).tolist()):
        part[a, b] = off if k < at_times(8, 9, 10, own=12) else colour
    rows = at_times(24, 25, 26, 27, own=84)
    begins = y + 5 + at_times(0, 2, own=1)
    margin = at_times((44, 0, 0), (43, 0, 0), (142, 98, 96), (143, 98, 96), (142, 99, 96), (142, 98, 97), own=(100, 45, 45))
    pixels[begins:begins + rows, max(0, x - 3):max(0, x - 1)] = margin
    if draw.random() < 0.1:
        pixels[begins:begins + rows, draw.choice((max(0, x - 3), max(0, x - 2)))] = 20
    return "dots", f"dotted {n}", {"pixels": pixels, "letters": "crossover", "browser": draw.random() < 0.95, "start": [0, 0]}


INKS = ((d.N_ORANGE, d.N_WHITE), (d.N_WHITE,), (d.N_WHITE, d.N_CREAM), (d.N_CAN, d.N_CANNOT), (d.N_WHITE, d.N_GREY), (d.N_MORE, d.N_CREAM), (d.N_LINE,),
        (d.N_ANY_CAN, d.N_ANY_CANNOT), (d.N_DOT,), (d.N_WHITE_UNDER_GLOW,), (d.N_ORANGE_UNDER_GLOW,), (colours.Ink(d.NOT_MET, 3, 105, True), d.N_GREY), (colours.Ink(d.LESS, 3, 170, True),))


def inked(n: int) -> Case:
    """Colours round those of inks: at the limit in brightness, at the limit in a channel, as red as blue, and any."""
    rng, inks = np.random.default_rng(n), INKS[n % len(INKS)]
    rows = []
    for ink in inks:
        own = np.array(ink.colour)
        rows.append(own + rng.integers(-ink.channel - 1, ink.channel + 2, (60, 3)))
        even = rng.integers(-int(ink.light) - 2, int(ink.light) + 3, (60, 1))
        rows.append(own + even + rng.integers(-1, 2, (60, 3)))
        # Blue against red so that the brightness stays nearly the same
        blue = rng.integers(-ink.channel - 2, ink.channel + 3, (60, 1))
        rows.append(own + np.hstack([blue, rng.integers(-3, 4, (60, 1)), -blue // draw_share(n)]))
    rows.append(rng.integers(0, 256, (60, 3)))
    pixels = np.clip(np.stack(rows), 0, 255).astype(np.uint8)
    return "in_inks", f"inked {n}", {"pixels": pixels, "letters": "crossover", "browser": True, "sender": (None, "mac", "windows")[n // len(INKS) % 3],
                                     "inks": [[list(ink.colour), ink.light, ink.channel, ink.redder] for ink in inks]}


MARKS, TEXT = range(*d.MARK[1:]), 8  # the columns of the mark before each stat, and where a stat's text begins


def exacted(n: int) -> Case:
    """Specks of the inks' colours along the borders of every part that takes exact colours, on a browser's picture of a description from its name's top."""
    draw, rng = random.Random(f"exacted {n}"), np.random.default_rng(n)
    line = draw.choice((d.LINE.start, 120, 150, d.LINE.stop - 1, d.LINE.start - 1, d.LINE.stop))
    height, width = draw.choice((line + 60, line + 60, line + 60, d.LINE.start, d.LINE.start + 1)), draw.choice((d.WIDTH, d.WIDTH + 3, d.WIDTH + 3, d.WIDTH - 1))
    line = min(line, height - 1)
    pixels = np.full((height, width, 3), 20, np.uint8)
    inks = np.array([c for c in (d.WHITE, d.ORANGE, d.CREAM, d.MORE, d.LESS, d.NOT_NEEDED, d.NOT_MET, d.CAN, d.CANNOT, d.MET)])
    requirements, jobs, stats = line - 96, line - 16, line + d.STATS
    rows = [0, d.NAME_HEIGHT - 1, d.NAME_HEIGHT, requirements - 1, requirements, requirements + 12 * len(d.REQUIREMENTS) - 1,
            requirements + 12 * len(d.REQUIREMENTS), jobs - 1, jobs, jobs + 7 - 1, jobs + 7, stats - 1, stats, stats + 20, height - 1]
    columns = [0, 1, TEXT - 1, TEXT, d.NUMBER[0] - 1, d.NUMBER[0], d.NUMBER[1] - 1, d.NUMBER[1], d.WIDTH - 1, d.WIDTH, width - 1]
    for row in rows:
        for column in columns:
            if 0 <= row < height and column < width and draw.random() < 0.6:
                off = draw.choice(([draw.randint(-4, 4)] * 3, [draw.randint(-4, 4)] * 3, [draw.randint(-45, 45), 0, 0], [draw.randint(-45, 45), draw.randint(-4, 4), 0]))
                pixels[row, column] = np.clip(inks[draw.randrange(len(inks))] + off, 0, 255)
    if draw.random() < 0.6:  # orange as one system sends it, for telling which it was
        for column in range(20, 20 + draw.choice((1, 2, 9))):
            pixels[jobs + draw.choice((0, 3, 7 - 1)), column] = [np.clip(c, 0, 255) for c in draw.choice(((0, 170, 255), (0, 153, 255), (40, 150, 240), (60, 150, 255), (0, 160, 240), (120, 140, 255), (170, 170, 170), (255, 150, 170), (180, 160, 180)))]
    # The marks of the lines of stats, each with some inks along its borders
    for k in range(3):
        top = stats + k * d.PITCH
        for row in (top + 4, top - 1, top, top + d.HEIGHT - 1, top + d.HEIGHT):
            if row < height:
                if row == top + 4:
                    pixels[row, MARKS.start:MARKS.stop] = d.CAN
                for column in (TEXT - 1, TEXT, 60, 90, 91, 92, 120, d.WIDTH - 1):
                    if column < width and draw.random() < 0.6:
                        pixels[row, column] = draw.choice((d.WHITE, d.CREAM, d.MORE, d.MORE, d.LESS, d.LESS))
    pixels[line, :d.WIDTH] = draw.choice((d.WHITE, d.WHITE, d.WHITE, (252, 252, 252), (240, 240, 240)))
    if draw.random() < 0.1:
        pixels[line, draw.choice((0, min(width, d.WIDTH) - 1))] = 100
    return "in_exact_colours", f"exacted {n}", {"pixels": pixels, "letters": "crossover", "browser": True, "start": [0, 0], "off": n % 3}


def lined(n: int) -> Case:
    """The white line of a box whose dot is not seen, with its first mark and its jobs, each at a limit: its width, its place, its brightness, what is above."""
    draw = random.Random(f"lined {n}")

    def at_times(*others: Any, own: Any) -> Any:
        return draw.choice(others) if draw.random() < 0.08 else own

    line, left = at_times(16 - 1, 16, own=20), at_times(0, 1, d.WIDTH // 2, own=7)
    mark = line + d.STATS + 4
    pixels = np.full((mark + at_times(0, 1, 2, own=6), left + d.WIDTH + at_times(0, 1, own=5), 3), 20, np.uint8)
    height = pixels.shape[0]
    white = at_times((254, 254, 254), (252, 252, 252), (250, 250, 250), (240, 240, 240), (239, 239, 239), (241, 241, 241), own=d.WHITE)
    pixels[line, left:left + d.WIDTH + at_times(-1, 1, own=0)] = white
    if left and draw.random() < 0.08:
        pixels[line, left - 1] = d.WHITE
    if draw.random() < 0.12:  # white above the line too: all of it, or a half
        pixels[line - 1, left:left + draw.choice((d.WIDTH, d.WIDTH // 2, d.WIDTH + 1))] = d.WHITE
    for column in (MARKS.start, MARKS.stop - 1):
        if mark < height:
            pixels[mark, left + column] = at_times((0, 0, 0), (0, 170, 255), own=d.CAN)
    for column in range(MARKS.start + 1, MARKS.stop - 1):
        if mark < height:
            pixels[mark, left + column] = d.CAN
    if draw.random() < 0.1:
        pixels[mark - 1:mark, left + MARKS.start:left + MARKS.stop] = d.CAN
        pixels[mark:mark + 1] = 20
    missing = at_times(*range(len(d.JOBS)), own=None)
    for k, columns in enumerate(range(*job) for job in d.JOBS.values()):
        row = line - 16 + at_times(-1, 0, 7 - 1, 7, own=3)
        if k != missing and row >= 0:
            pixels[row, left + at_times(columns.start - 1, columns.start, columns.stop - 1, columns.stop, own=columns.start + 2)] = draw.choice((d.CAN, d.CANNOT))
    browser = draw.random() < 0.7
    return "line_boxes", f"lined {n}", {"pixels": pixels, "letters": "crossover", "browser": browser, "start": [0, 0] if browser else None}


def going_on(n: int) -> Case:
    """The columns after a name, round the places of a box's border: the box's own colour, others in some rows or in all, and the picture's end."""
    draw = random.Random(f"going on {n}")
    browser, box_end = draw.random() < 0.4, draw.choice((None, d.NARROWEST, d.NARROWEST, d.WIDEST))
    border = draw.choice((d.BORDER_FROM - 1, d.BORDER_FROM, d.NARROWEST - 2, d.NARROWEST - 2, d.NARROWEST - 1, 240, d.WIDEST - 3, d.WIDEST - 2, d.WIDEST - 2, d.WIDEST - 1))
    end = max(12, border - draw.choice((0, 1, 2, 3, d.GAP - 1, d.GAP, d.GAP + 1, 12)))
    pixels = np.full((d.NAME_HEIGHT + 2, end + d.GAP + draw.choice((-3, 0, 1, 2, 3, 9)), 3), (90, 45, 45), np.uint8)
    others = ((49, 45, 45), (44, 45, 45), (43, 45, 45), (200, 200, 200), (152, 110, 108), (153, 110, 108), (34, 0, 0), (33, 0, 0))
    if border < pixels.shape[1] and draw.random() < 0.8:
        rows = draw.choice(((0, 15), (0, 15), (0, d.NAME_HEIGHT), (0, 12), (3, 7), (11, 13), (13, 15)))
        pixels[rows[0]:rows[1], border] = (200, 200, 200)
    for _ in range(draw.choice((0, 1, 1, 2))):
        column = min(end + draw.choice((0, 1, 2, d.GAP - 1, d.GAP, d.GAP + 1)), pixels.shape[1] - 1)
        pixels[draw.choice((0, 5, 9, 10, 12, 13)), column] = draw.choice(others)
    return "goes_on", f"going on {n}", {"pixels": pixels, "letters": "crossover", "browser": browser, "start": [0, 0] if browser else None, "end": end, "box_end": box_end}


def required(n: int) -> Case:
    """A requirement's digits, with more or less room before and between them, or a pixel too many."""
    draw = random.Random(f"required {n}")
    letters = draw.choice(("crossover", "windows"))
    with extend._reading_as(False, letters):
        shapes = {digit: np.frombuffer(shape, bool) for shape, digit in d._digits().items()}
    pixels = np.full((shapes["1"].size and 7, 23, 3), 60, np.uint8)
    x, colour = draw.choice((0, 0, 1, 1, 2)), draw.choice((d.MET, d.NOT_NEEDED, d.NOT_MET))
    for digit in str(draw.choice((0, 7, 10, 35, 48, 90, 100, 115, 999))):
        shape = shapes[digit].reshape(7, -1)
        if x + shape.shape[1] <= pixels.shape[1]:
            pixels[:, x:x + shape.shape[1]][shape] = colour
        x += shape.shape[1] + draw.choice((1, 1, 1, 2, 2, 3))
    if draw.random() < 0.1:
        pixels[draw.randrange(7), draw.randrange(23)] = draw.choice((colour, d.MET))
    return "requirement", f"required {n}", {"pixels": pixels, "letters": letters, "browser": False, "start": None}


def changed(n: int) -> Case:
    """A changed stat's line cut out of a description, with the colours of single columns beside its value and its change changed."""
    draw = random.Random(f"changed {n}")
    letters = draw.choice(("crossover", "windows"))
    with extend._reading_as(False, letters):
        ink = drawn("Leaf", d.WHITE, _kit(draw), 225)
    white = np.flatnonzero((ink[:, :d.WIDTH] == d.WHITE).all((1, 2)))
    pixels = np.full((d.HEIGHT, d.WIDTH - TEXT, 3), 60, np.uint8)
    if len(white):
        tops = [int(white[0]) + d.STATS + d.PITCH * k for k in range(12)]
        parts = [ink[top:top + d.HEIGHT, TEXT:d.WIDTH] for top in tops]
        some = [part for part in parts if ((part == d.MORE).all(-1) | (part == d.LESS).all(-1)).any()]  # the changed ones, if there are any
        part = draw.choice(some or parts)
        pixels[:part.shape[0]][part.any(-1)] = part[part.any(-1)]
    for colour in (d.WHITE, d.MORE, d.LESS):
        columns = np.flatnonzero((pixels == colour).all(-1).any(0))
        if len(columns) and draw.random() < 0.3:  # a pixel in a colour of the line, right beside this part of it
            column = int(columns[-1]) + draw.choice((0, 1, 2)) if draw.random() < 0.7 else int(columns[0]) - draw.choice((1, 2))
            pixels[draw.randrange(d.HEIGHT), min(max(column, 0), pixels.shape[1] - 1)] = draw.choice((d.CREAM, d.CREAM, d.MORE, d.LESS))
    return "base_and_change", f"changed {n}", {"pixels": pixels, "letters": letters, "browser": False, "start": None}


PIECES = sorted((piece for name in sorted({item.name for item in items.table()}) for piece in equipment_table.of(name)), key=lambda piece: (piece.name, piece.gender or "", piece.kind))
_NAMES = {item.name for item in items.table()}
BEGUN = sorted((name[:at], name) for name in _NAMES for at in range(2, len(name)) if name[at] == " " and name[:at] in _NAMES)  # a name, and a longer one it begins

TWICE = [piece for piece in PIECES if len({other.gender for other in equipment_table.of(piece.name)}) > 1 and len({other.kind for other in equipment_table.of(piece.name)}) > 1]
OWN = sorted(name for name in _NAMES if name.endswith((" (M)", " (F)")))


def owned(n: int) -> Case:
    """The names that themselves end in a gender's mark, white and orange, in both kinds of letters."""
    name, letters, improved = OWN[n % len(OWN)], ("crossover", "windows")[n // len(OWN) % 2], n >= 2 * len(OWN)
    with extend._reading_as(False, letters):
        ink = drawn(name + (" (+3)" if improved and n % 2 else ""), d.ORANGE if improved else d.WHITE, rows=20)
    pixels = np.full((40, ink.shape[1] + 40, 3), 130, np.uint8)
    put(pixels, ink, 6, 5)
    return "described", f"owned {n}", {"pixels": pixels, "letters": letters, **way(None)}


def over_name(n: int) -> Case:
    """The hand over the name of a piece of equipment whose box is far from every edge, or at one."""
    draw = random.Random(f"over name {n}")
    ink = drawn(draw.choice(("Blue Moon", "Dark Avenger")), d.WHITE, replace(_kit(draw), line_at=112), 225)
    far = draw.random() < 0.6
    pixels = np.full((40 + ink.shape[0] + (60 if far else 4), 20 + ink.shape[1] + (60 if far else 3), 3), 130, np.uint8)
    put(pixels, ink, 20, 40)
    pixels = under_hand(pixels, 20 + draw.randint(12, 60), 40 + draw.randint(-14, 4), draw.choice(sorted(HANDS)))
    return "described", f"over name {n}", {"pixels": pixels, "letters": "crossover", **way(None)}


def labelled(n: int) -> Case:
    """What the value of each stat line can show, by the item's name and gender: the table's stats, and some that are not."""
    draw = random.Random(f"labelled {n}")
    piece = draw.choice(TWICE if n < 8 else PIECES)
    lines: list[list[Any]] = [["Type", False, None, None, None], ["Attack Speed", False, None, None, None]]
    for label, value in [*piece.stats.items(), (draw.choice(("Knockback Chance", "", "No Such Stat", "Remaining Enhancements", "STR", "Weapon ATT")), draw.randint(0, 9))]:
        change = draw.choice((None, 0, 2, -1, -value, -value - 1, 1 - value))
        base = draw.choice((value, value, value, value + 1, None))
        total = draw.choice((None, value, (base or 0) + (change or 0), (base or 0) + (change or 0)))
        lines.append([label, change is not None or draw.random() < 0.1, base if change is not None else None, change, total])
    return "value_labels", f"labelled {n}", {"name": draw.choice((piece.name, piece.name, piece.name, "Leaf", "No Such Item", None)),
                                             "gender": draw.choice((piece.gender, piece.gender, piece.gender, None, "F", "M")), "lines": lines}


def glowing(n: int) -> Case:
    """A name whose first words are another item's whole name, and whose further letters, or one of its letters, are a little off their colour."""
    draw = random.Random(f"glowing {n}")
    letters = draw.choice(("crossover", "windows"))
    short, long = draw.choice(BEGUN)
    colour = d.WHITE if draw.random() < 0.7 else d.ORANGE
    improved = "" if colour == d.WHITE else " (+3)"
    with extend._reading_as(False, letters):
        first, ink = drawn(short, colour, None, None), drawn(long + improved, colour, None, None if draw.random() < 0.5 else draw.choice((225, 277)))
    shown = np.flatnonzero((first == colour).all(-1)[:, d.NAME:].any(0))
    from_ = d.NAME + int(shown.max() if len(shown) else 0) + draw.choice((1, 1, 1, 2, -4, 9))
    until = ink.shape[1] if draw.random() < 0.7 else from_ + draw.choice((1, 3, 8))
    by = draw.choice((1, 6, d.UNDER_GLOW, d.UNDER_GLOW, d.UNDER_GLOW + 1, 40))
    part = ink[:, from_:until]
    part[(part == colour).all(-1)] = [abs(c - by) for c in colour]
    if draw.random() < 0.15:  # the letters begin farther from the box's edge
        by = draw.choice((d.GAP - 1, d.GAP, d.GAP + 1, d.GAP + 2))
        ink[:, d.NAME + by:] = ink[:, d.NAME:-by].copy()
        ink[:, d.NAME:d.NAME + by] = 0
    if draw.random() < 0.3:  # the tip of the item's picture under them
        ink[draw.choice((9, 10, 11, 12)), draw.randint(d.NAME, ink.shape[1] - 1)] = colour
    pixels = np.full((90, ink.shape[1] + 40, 3), 130, np.uint8)
    put(pixels, ink[:80], 6, 5, False)
    return "described", f"glowing {n}", {"pixels": pixels, "letters": letters, **way(draw.choice((None, None, "mac", "windows")), draw.choice(STARTS))}


def draw_share(n: int) -> int:
    return (3, 1, -1)[n % 3]


def many_boxes() -> Iterator[Case]:
    """So many places that look like a box's line and mark, with and without its jobs."""
    for count, jobs in ((8, True), (9, True), (64, False), (65, False), (64, True)):
        pixels = np.zeros((280 + 16 * count, 228, 3), np.uint8)
        for n in range(count):
            line = 40 + 16 * n
            pixels[line, 2:226] = d.WHITE
            pixels[line + 15, 6:9] = d.CAN
            if jobs:
                for a, b in d.JOBS.values():
                    pixels[line - 10, 2 + a:2 + b] = d.CAN
        for browser in (False, True):
            yield "line_boxes", f"{count} lines, jobs {jobs}, browser {browser}", {"pixels": pixels, "letters": "crossover", "browser": browser, "start": [0, 0] if browser else None}


# Colours exactly as far off in brightness as a limit allows, as the reader counts it: of all colours that are, found once by trying every one, a few.
AT_DOT = ((150, 220, 107), (204, 236, 55), (226, 165, 186), (252, 217, 74))  # 4 off the dot's
AT_AROUND = ((49, 240, 133), (142, 151, 192), (253, 234, 67))  # 12 off it
AT_ORANGE = ((0, 139, 174), (20, 156, 133), (109, 127, 156), (9, 108, 220), (81, 115, 172), (135, 110, 194))  # 2.5 off CAN by the weights of Windows, then of a Mac
NEAR_ORANGE = ((100, 95, 245), (140, 116, 160), (150, 115, 160))  # by a Mac's weights: no greener than blue, though redder; at the limit in a channel; and beyond that
AT_LINE = ((241, 241, 241), (195, 255, 255), (194, 255, 255), (255, 255, 195), (255, 255, 194))  # at the line's limit in brightness, and at and beyond that in a channel
JUST_BEYOND = ((0, 48, 171), (14, 30, 201), (21, 21, 216), (34, 47, 160), (48, 3, 243), (55, 20, 205), (71, 20, 178), (82, 28, 179))  # 3 to 3.12 off NOT_MET
LONG = (("crossover", "Pink Celebration Hanbok Dress"), ("crossover", "Viking Sword for Transformation"))  # whose names end 221 and 229 columns after the box begins


def at_limits() -> Iterator[Case]:
    """Colours and shares exactly at a limit, which chance does not meet."""
    given: dict[str, Any] = {"letters": "crossover", "browser": True, "start": [0, 0]}

    def dot(rows: int = 84) -> np.ndarray:
        pixels = np.full((10 + rows, 12, 3), 20, np.uint8)
        pixels[4:9, 6:11][d.DOT_SHAPE] = d.DOT
        pixels[10:, 3:5] = (100, 45, 45)
        return pixels

    for colour in AT_DOT:
        pixels = dot()
        pixels[4:9, 6:11][d.DOT_SHAPE] = colour
        yield "dots", f"a dot of {colour}", {"pixels": pixels, **given}
        pixels = dot()
        pixels[6, 8] = colour
        yield "dots", f"a dot with {colour} in it", {"pixels": pixels, **given}
    for colour in AT_AROUND:
        pixels = dot()
        for n, (row, column) in enumerate(np.argwhere(~d.DOT_SHAPE).tolist()):
            pixels[4 + row, 6 + column] = colour if n < d.FEWEST_AROUND else d.DOT
        yield "dots", f"a dot in {colour}", {"pixels": pixels, **given}
    for rows in (5, 10, 15, 20):
        for less in (0, 1):  # exactly the least share of the margin, and one pixel less
            pixels = dot(rows)
            margin = np.full((2 * rows, 3), 20, np.uint8)
            margin[:3 * rows // 5 - less] = (100, 45, 45)
            pixels[10:, 3:5] = margin.reshape(rows, 2, 3)
            yield "dots", f"a margin of {rows} rows, {less} less", {"pixels": pixels, **given}

    line = d.LINE.start
    box = np.full((line + 1, d.WIDTH, 3), (90, 45, 45), np.uint8)
    box[line] = d.WHITE
    box[line - 90, 143:145] = (255, 255, 215), (255, 240, 255)  # each white enough by one system's weights only, so they show which system was chosen
    for colour in (*AT_ORANGE, *NEAR_ORANGE):
        pixels = box.copy()
        pixels[line - 14, 60] = colour
        yield "in_exact_colours", f"a job of {colour}", {"pixels": pixels, **given, "off": 0}
    for grey in (127, 136):  # as bright as the orange by one system's weights, but not redder than blue, so it says nothing of the system
        pixels = box.copy()
        pixels[line - 14, 60:64] = grey
        yield "in_exact_colours", f"jobs with the grey {grey}", {"pixels": pixels, **given, "off": 0}
    for colour in AT_LINE:
        pixels = box.copy()
        pixels[line, 50] = colour
        yield "in_exact_colours", f"a line with {colour}", {"pixels": pixels, **given, "off": 0}
    pixels = box.copy()
    pixels[line - 90, 143:143 + len(JUST_BEYOND)] = JUST_BEYOND
    yield "in_exact_colours", "reds just too bright or too dark", {"pixels": pixels, **given, "off": 0}

    # Equipment whose long name ends near its box's border, behind which the box's own colour goes on and then ends in something bright
    for letters, name in LONG:
        with extend._reading_as(False, letters):
            ink = drawn(name, d.WHITE, Kit(lines=(("Type", "Hat"), ("Remaining Enhancements", "7")), line_at=line), 236)
        for beyond in (229, 230, 236):
            pixels = np.full((ink.shape[0] + 8, 6 + beyond + 14, 3), (90, 45, 45), np.uint8)
            pixels[:, 6 + beyond:] = (230, 180, 120)
            inside = pixels[4:4 + ink.shape[0], 6:6 + beyond]
            lit = ink[:, :beyond].any(-1)
            inside[:, :ink.shape[1]][lit] = ink[:, :beyond][lit]
            yield "described", f"{name}, bright from {beyond} on", {"pixels": pixels, "letters": letters, **way(None if beyond % 2 else "mac")}

    # As many dots as are read at most (MOST_BOXES); with one more Rust gives up
    pixels = np.full((100, 100, 3), 130, np.uint8)
    for n in range(d.MOST_BOXES):
        pixels[13 + 10 * n:18 + 10 * n, 10 + 9 * n:15 + 9 * n][d.DOT_SHAPE] = d.DOT
    yield "described", "as many dots as are read", {"pixels": pixels, "letters": "crossover", **way(None)}


def cases() -> Iterator[Case]:
    for name in CONSTANTS:
        yield "constant", name, {"name": f"descriptions:{name}"}
    for name in SHOWN:
        yield "shown_forms", name, {"name": name}
    for text in TEXTS:
        yield "candidates", text, {"text": text}
    yield from many_boxes()
    yield from at_limits()
    for made, count in MADE:
        yield from (made(n) for n in sorted({*range(count), *SHARP.get(made, ())}))


MADE = ((named, 410), (kitted, 130), (pointed, 60), (small, 40), (edged, 120), (dotted, 120), (inked, 39), (going_on, 40), (required, 40), (lined, 40),
        (labelled, 60), (exacted, 20), (changed, 30), (two, 30), (glowing, 80), (unseen, 30), (far_hand, 30), (slotted, 5), (paired, 0), (owned, 32), (over_name, 10))
# Further cases of these kinds, each the first of its kind to notice a fault planted in the reader (tools/rust_faults.py).
SHARP: dict[Callable[[int], Case], tuple[int, ...]] = {
    paired: (1501, 1506),
    kitted: (113, 146, 165, 273, 277, 417, 475, 480, 481,),
    pointed: (100, 128, 183, 233, 269,),
    small: (43, 54, 66, 94,),
    edged: (64, 66, 96, 105, 109, 111, 115, 151, 153, 184, 185, 223, 319, 539, 594, 609, 802, 873, 1063, 1290, 1500, 3259, 3607,),
    dotted: (63, 85, 102, 128, 137, 233, 344, 393, 684,),
    going_on: (63, 79, 80, 107, 165, 180, 182, 188, 227, 298, 767,),
    lined: (42, 61, 100, 105, 118, 135, 150, 160, 189, 221, 231, 292,),
    exacted: (23, 33, 34, 39, 43, 44, 88, 125, 166, 213, 215, 216, 351, 592,),
    changed: (86, 94, 189,),
    two: (30, 33, 38, 43, 55, 59, 72, 83, 133, 135, 207, 225, 253,),
    glowing: (84, 102, 135, 164, 167, 184, 333, 410, 488,),
    unseen: (35, 93,),
    far_hand: (64, 73, 83, 156, 183, 490,),
}
SHOWN = ("Blue Calaf", "Blue Moon", "Red Cloth Vest", "Piece of Ice", "Dark Force Horns (M)", "Zelya\u2019s Golden Statue", "Zelya's Golden Statue", "Leaf", "No Such Item", "", "Pink Bow")
TEXTS = ("Blue Axe", "Earring Crit. Damage Scr...", "Leaf", "Zelya\u2019s Golden Statue", "Zelya's Go...", "No Such Item", "No Such I...", "Overall Armor...", "")


def every_name() -> Iterator[Case]:
    """Each name of the tables as its line shows it, in both kinds of letters, in the game's own picture and as both systems send it."""
    ways = [(letters, system, start) for letters in ("crossover", "windows") for system, start in ((None, (0, 0)), ("mac", (0, 1)), ("windows", (1, 1)))]
    for name in sorted({form for item in items.table() for form in d.shown_forms(item.name)}):
        for letters, system, start in ways:
            with extend._reading_as(False, letters):
                ink = drawn(name, rows=20)
            pixels = np.full((40, ink.shape[1] + 12, 3), 130, np.uint8)
            put(pixels, ink, 6, 13)
            yield "described", name, {"pixels": pixels, "letters": letters, **way(system, start)}


def _of(n: int) -> str:
    return case_line(wide(n))


def many(first: int, count: int) -> Iterator[str]:
    yield head("functions")
    with ProcessPoolExecutor(WORKERS, initializer=cv2.setNumThreads, initargs=(1,)) as workers:
        yield from workers.map(_of, range(first, first + count), chunksize=8)


KEPT = (status_bar.EXTENSION, d.EXTENSION)  # the status bar decides the interface's size


def kept_answer(job: answers.Job) -> str | None:
    answers.EXTENSIONS = KEPT
    return answers.answer(job)


def kept(each: int) -> None:
    """The book of every so many of the data folder's pictures. It stays there, and only its counts are printed."""
    from compare_reader import kept_pictures

    folder = data.leafpeek_folder()
    jobs = dict.fromkeys((str(folder), path.relative_to(folder).as_posix(), one.browser, answers.LETTERS[computer]) for one in kept_pictures(folder) for path, computer in one.pictures)
    first = {**json.loads(head("analyse")), "panels": [extension.name for extension in KEPT]}
    with ProcessPoolExecutor(WORKERS, initializer=cv2.setNumThreads, initargs=(1,)) as workers:
        found = workers.map(kept_answer, list(jobs)[::each], chunksize=8)
        count = write(folder / "rust-books" / "descriptions.jsonl", (one for one in (line(first), *found) if one is not None))
    print(f"kept: {count} answers")


def now(one: dict[str, Any]) -> bool:
    """Whether Python still gives the answer of a book's case, from the case's own arguments."""
    given = answers_packed.read_back(one["arguments"])
    picture = given.pop("picture", None)
    if picture is None:
        return answers_packed.same(answers_packed.written(ASKED[one["function"]](**given)), one["answer"])
    return answers_packed.same(answer(one["function"], picture["own"], picture["sent"], **given), one["answer"])


def check() -> bool:
    cases = [json.loads(one) for one in BOOK.read_text(encoding="utf-8").splitlines()[1:]]
    with ProcessPoolExecutor(WORKERS, initializer=cv2.setNumThreads, initargs=(1,)) as workers:
        apart = [one["case"] for one, same in zip(cases, workers.map(now, cases, chunksize=8)) if not same]
    print(*apart, f"{BOOK.name}: {len(cases)} answers, {len(apart)} differ", sep="\n")
    return not apart


def main() -> int:
    asked = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    asked.add_argument("what", choices=("write", "check", "many", "names", "kept"))
    asked.add_argument("more", nargs="*")
    given = asked.parse_args()
    if given.what == "many":
        print(f"many: {write(Path(given.more[0]), many(int(given.more[2]) if len(given.more) > 2 else 0, int(given.more[1])))} answers")
        return 0
    if given.what == "names":
        print(f"names: {write(Path(given.more[0]), lines(every_name()))} answers")
        return 0
    if given.what == "kept":
        kept(int(given.more[0]) if given.more else 1)
        return 0
    if given.what == "check":
        return 0 if check() else 1
    print(f"{BOOK.name}: {write(BOOK, lines(cases()))} answers")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
