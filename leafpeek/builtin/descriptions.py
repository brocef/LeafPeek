"""The description of the item under the mouse, and of the worn item beside it (measured on `auto-session-20261204-105026`).

The background is dark but see-through, so only pixels that have exactly a text's colour count. Names and values are smoothed: of those letters, only the fully covered pixels are compared.
An equipment description whose dot the pointer covers (near the screen's bottom edge the game moves the box up, under the pointer) is found by its white line, its jobs row and its first stat's mark; the whole reading is then covered, and nothing is read from it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import cache

import numpy as np

from leafpeek.builtin.gain_messages import font, with_capital_i
from leafpeek.engine.find import Finder, _packed
from leafpeek.engine.glyphs import Font, Glyph, columns, overlaid, per_set
from leafpeek.extend import AreaSpec, Extension, PanelDefinition, PanelPlace, Reader, Reading, ValueDefinition
from leafpeek.tables import items

# Colours as blue, green, red.
DOT, WHITE, ORANGE, CREAM = (255, 204, 85), (255, 255, 255), (0, 170, 255), (206, 239, 255)
MORE, LESS = (255, 173, 175), (102, 0, 255)  # what was added to a stat, or taken from it
MET, NOT_NEEDED, NOT_MET = WHITE, (119, 119, 119), (0, 0, 255)
CAN, CANNOT = (0, 102, 255), (85, 102, 119)  # the jobs that can wear it, and the others; CAN is also the mark before each stat

# Everything is relative to the left end of the white line and the top of the name.
DOT_AT = (3, 2)
NAME, WIDTH, GAP = 9, 224, 12  # where the name begins, the width of a description of equipment, and the empty columns that end a name
BESIDE, OWNER = 238, 24  # how far apart two descriptions are, and how much lower a name is below the owner's
LINE = range(112, 190)  # rows in which the white line can be, below "Untradable" and the like
REQUIREMENTS, ROW, NUMBER = ("level", "str", "dex", "int", "luk", "fame"), (-96, 12), (142, 165)  # rows above the line, and where the numbers are
JOBS = {"beginner": (8, 46), "warrior": (57, 96), "magician": (102, 145), "bowman": (149, 190), "thief": (195, 222)}
STATS, PITCH, HEIGHT = 11, 16, 11  # the first stat below the line
JOB_ROWS = (-16, -9)  # the jobs row, above the line
MARK = (4, 4, 7)  # the mark before each stat: its row below the stat's top, and its first and last columns (the last not included)
MOST_BOXES = 8  # a picture in which more places than this look like a box without its dot is not one the game drew: none is taken
# Some bold letters look alike, so these texts are compared with a list. One that is missing here is read as None.
TYPES = {"Hat", "Top", "Bottom", "Outfit", "Shoes", "Gloves", "Cape", "Shield", "Earrings", "Claw", "Dagger", "Bow", "Crossbow", "Wand", "Staff", "Spear", "Polearm",
         *(f"{hands}-handed {weapon}" for hands in ("One", "Two") for weapon in ("Sword", "Axe", "Blunt Weapon"))}
SPEEDS = {"Very Slow", "Slow", "Average", "Fast", "Very Fast"}


@dataclass(frozen=True)
class Stat:
    name: str  # as the game writes it, such as "Weapon Attack"
    total: int
    added: int = 0  # how much of it differs from a normal item of this kind


@dataclass(frozen=True)
class Equipment:
    type: str
    attack_speed: str | None  # of weapons
    requirements: tuple[tuple[str, int], ...]  # "level", "str", "dex", "int", "luk" and "fame"
    jobs: tuple[str, ...]
    stats: tuple[Stat, ...]
    enhancements: int  # how many scrolls can still be used on it


@dataclass(frozen=True)
class Description:
    name: str  # without (F), (M) and (+N), as in lists
    improved: int = 0  # the N of (+N)
    gender: str | None = None  # "F" or "M" when only they can wear it
    id: int | None = None  # the game's ID; None when several items have the name (docs/game-data.md)
    equipment: Equipment | None = None  # None for other items, and when a part of it could not be read
    place: tuple[int, int, int, int] | None = None  # x, y, width and height of what was read, in the reader's area, in pixels of the interface


@cache
def _dot() -> Finder:
    shape = np.array([[abs(x - 2) + abs(y - 2) <= 2 for x in range(5)] for y in range(5)])
    return Finder(np.where(shape[..., None], DOT, 0).astype(np.uint8), shape)


@per_set
def _bold(size: int) -> Font:
    letters = Font.load(f"bold{size}")
    letters.glyphs[" "] = Glyph(np.zeros((next(iter(letters.glyphs.values())).ink.shape[0], 0), bool), 0, {12: 3, 14: 4}[size])
    return letters


@per_set
def _changes() -> Font:
    return Font.load("changes")


@per_set
def _digits() -> dict[bytes, str]:
    stored = overlaid("requirements")
    shapes = {digit: np.array([[p == "#" for p in row] for row in rows]) for digit, rows in stored.items()}
    return {shape[:, shape.any(axis=0)].tobytes(): digit for digit, shape in shapes.items()}


def _is(area: np.ndarray, *colours: tuple[int, int, int]) -> np.ndarray:
    return np.any([(area == colour).all(axis=-1) for colour in colours], axis=0)


@per_set(maxsize=256)
def _texts(which: int, ink: bytes, width: int) -> tuple[str, ...]:
    """Every text with this ink, in the bold letters of this size (12 or 14), the small digits (11) or the plain letters (0). Descriptions stay for many pictures, so the last texts are kept."""
    pixels = np.frombuffer(ink, bool).reshape(-1, width)
    letters = {0: font, 11: _changes}.get(which, lambda: _bold(which))()
    return tuple(letters.texts(pixels[:, int(np.argmax(pixels.any(axis=0))):], limit=40))


def _all(which: int, ink: np.ndarray) -> tuple[str, ...]:
    return _texts(which, ink.tobytes(), ink.shape[1]) if ink.any() else ()


def _plain(ink: np.ndarray) -> str:
    texts = _all(0, ink)
    return (with_capital_i(texts[0]) or "") if len(texts) == 1 else ""


def _name(area: np.ndarray) -> tuple[str, int, str | None, int] | None:
    """The name, its +N, the gender, and where the name ends."""
    height = next(iter(_bold(14).glyphs.values())).ink.shape[0]
    for colour in (ORANGE, WHITE):
        ink = _is(area[:height, NAME:], colour)
        filled = np.flatnonzero(ink.any(axis=0))
        if not len(filled) or filled[0] > GAP:
            continue
        ends = np.flatnonzero(np.diff(filled) > GAP)
        ink = ink[:, :filled[ends[0] if len(ends) else -1] + 1]
        texts = _all(14, ink)
        if len(texts) > 1:  # a point and a comma look alike
            texts = tuple(t for t in texts if items.known(t))
        found = re.fullmatch(r"(.+?)(?: \(([FM])\))?(?: \(\+(\d+)\))?", texts[0]) if len(texts) == 1 else None
        if found and (found[3] is not None) == (colour == ORANGE):
            return found[1], int(found[3] or 0), found[2], NAME + ink.shape[1]
    return None


def _requirement(row: np.ndarray) -> int | None:
    for colour in (MET, NOT_NEEDED, NOT_MET):
        ink = _is(row, colour)
        if ink.any():
            runs = columns(ink)
            digits = [_digits().get(ink[:, a:b].tobytes()) for a, b in runs]
            near = runs[0][0] <= 1 and all(b[0] - a[1] <= 2 for a, b in zip(runs, runs[1:]))
            return int("".join(digits)) if near and None not in digits else None
    return None


def _jobs(row: np.ndarray) -> tuple[str, ...] | None:
    can = {job: (_is(row[:, a:b], CAN).any(), _is(row[:, a:b], CANNOT).any()) for job, (a, b) in JOBS.items()}
    return tuple(job for job, (yes, _) in can.items() if yes) if all(yes != no for yes, no in can.values()) else None


def _line(area: np.ndarray) -> tuple[str, str | int, int] | None:
    """A stat's name, its value, and what was added to it."""
    white = _is(area, WHITE)
    filled = np.flatnonzero(white.any(axis=0))
    if not len(filled):
        return None
    cream, more, less = _is(area, CREAM), _is(area, MORE), _is(area, LESS)
    label = _plain(cream[:, :filled[0]])
    if not label.endswith(":"):
        return None
    label, values = label[:-1], _all(12, white)
    if label in ("Type", "Attack Speed"):
        values = tuple(v for v in values if v in (TYPES if label == "Type" else SPEEDS))
        return (label, values[0], 0) if len(values) == 1 else None
    if len(values) != 1 or not re.fullmatch(r"[+-]?\d+%?", values[0]):
        return None
    total, rest = int(values[0].rstrip("%")), cream[:, filled[-1] + 1:]
    if not rest.any():
        return label, total, 0
    changed = np.flatnonzero((more | less).any(axis=0))
    if not len(changed):
        return None
    base = re.fullmatch(r"\((\d+)", _plain(cream[:, filled[-1] + 1:changed[0]]))
    change = re.fullmatch(r"\+\d+|-\d+", _plain(less) or "".join(_all(11, more[:8])))  # what was added is in smaller letters
    if not base or not change or _plain(cream[:, changed[-1] + 1:]) != ")" or int(base[1]) + int(change[0]) != total:
        return None
    return label, total, int(change[0])


def _equipment(area: np.ndarray) -> tuple[Equipment, int] | None:
    """What the description says, and where it ends."""
    white = _is(area[LINE.start:LINE.stop, :WIDTH], WHITE).all(axis=1)
    if area.shape[1] < WIDTH or not white.any():
        return None
    line = LINE.start + int(np.argmax(white))
    requirements = [_requirement(area[line + ROW[0] + ROW[1] * i:line + ROW[0] + ROW[1] * i + 7, NUMBER[0]:NUMBER[1]]) for i in range(len(REQUIREMENTS))]
    jobs = _jobs(area[line + JOB_ROWS[0]:line + JOB_ROWS[1]])
    lines = []
    top = line + STATS
    while top + HEIGHT <= area.shape[0] and _is(area[top + MARK[0], MARK[1]:MARK[2]], CAN).all():  # the mark before each stat
        lines.append(_line(area[top:top + HEIGHT, 8:WIDTH]))
        top += PITCH
    if None in lines or None in requirements or jobs is None:
        return None
    found = {label: value for label, value, _ in lines}
    if "Type" not in found or not lines or lines[-1][0] != "Remaining Enhancements":  # without the last line, some could be hidden
        return None
    stats = tuple(Stat(*line) for line in lines if line[0] not in ("Type", "Attack Speed", "Remaining Enhancements"))
    return Equipment(found["Type"], found.get("Attack Speed"), tuple(zip(REQUIREMENTS, requirements)), jobs, stats, found["Remaining Enhancements"]), top


@cache
def _packed_colours() -> tuple[int, int]:
    """WHITE and CAN as `_packed` gives them: one number per pixel."""
    white, can = _packed(np.array([[WHITE, CAN]], np.uint8))[0]
    return int(white), int(can)


def _white_line_boxes(pixels: np.ndarray) -> list[tuple[int, int]]:
    """The left edge and the white line's row of every equipment description, found by its own parts, not by its dot: the
    line of exactly WIDTH white pixels, the jobs row above it and the first stat's mark below it, all opaque and of exact
    colours (the box's frame is see-through and has no colour of its own). Nothing is read from what this finds.

    The mark's first pixel is the rarest colour, so it and the line's first pixel rule out nearly every place at once (a search
    for the white line alone would be far too slow: a white area holds thousands of such rows). The line's two ends come next:
    on a picture full of long white rows, they rule out every place. Then a running count of white pixels along each row that
    is left says whether the whole line is white, without comparing it place by place. Every step is one pass over the picture
    at most, and only MOST_BOXES places reach the jobs row, so the cost is bounded on any picture. The picture is packed as
    `Finder` packs it; `_dot` has packed it already."""
    packed = _packed(pixels)
    white, can = _packed_colours()
    height, width = packed.shape
    mark, top = STATS + MARK[0], -JOB_ROWS[0]  # the mark's row below the line, and the first row the line can be in
    rows, columns = height - mark - top, width - WIDTH + 1
    if rows <= 0 or columns <= 0:
        return []
    possible = packed[top + mark:top + mark + rows, MARK[1]:MARK[1] + columns] == can
    possible &= packed[top:top + rows, :columns] == white
    ys, xs = np.divmod(np.flatnonzero(possible), columns)  # far quicker than np.nonzero on a whole picture
    ys += top
    left = (xs == 0) | (packed[ys, np.maximum(xs - 1, 0)] != white)
    right = (xs + WIDTH == width) | (packed[ys, np.minimum(xs + WIDTH, width - 1)] != white)
    ys, xs = ys[left & right], xs[left & right]
    lines = np.unique(ys)
    whites = np.zeros((len(lines), width + 1), np.int32)  # how many white pixels each row has before each column
    np.cumsum(packed[lines] == white, axis=1, out=whites[:, 1:])
    row = np.searchsorted(lines, ys)
    line = whites[row, xs + WIDTH] - whites[row, xs] == WIDTH
    marks = (packed[ys[:, None] + mark, xs[:, None] + np.arange(MARK[1], MARK[2])] == can).all(axis=1)
    ys, xs = ys[line & marks], xs[line & marks]
    if len(ys) > MOST_BOXES:
        return []
    return [(int(x), int(y)) for x, y in zip(xs, ys) if _jobs(pixels[y + JOB_ROWS[0]:y + JOB_ROWS[1], x:x + WIDTH]) is not None]


def _has_its_dot(x: int, y: int, dots: list[tuple[int, int]]) -> bool:
    """Whether one of the dots found is the one of the box whose white line begins at (x, y)."""
    return any(dx - DOT_AT[0] == x and y - (dy - DOT_AT[1]) in LINE for dx, dy in dots)


def _line_left(pixels: np.ndarray, x: int, y: int) -> bool:
    """Whether there is another description there, whose dot is covered. The one that was found is then the worn item, not the one under the mouse.
    `_white_line_boxes` finds most covered equipment boxes by their jobs row and stat mark; this check, which needs the white
    line alone, is kept for the dotless boxes it cannot find: those whose jobs row or first stat's mark is hidden too, by the
    pointer or below the picture's edge, while the worn item's box beside them still shows its dot."""
    if x < 1:
        return False
    rows = _is(pixels[max(0, y + LINE.start - OWNER):y + LINE.stop, x - 1:x + WIDTH + 1], WHITE)
    return bool((rows[:, 1:-1].all(axis=1) & ~rows[:, 0] & ~rows[:, -1]).any())


class DescriptionPanel(PanelDefinition):
    name = "descriptions"
    areas = {"window": AreaSpec(0, 0, 480, 380, cut=True)}

    def locate(self, pixels: np.ndarray) -> PanelPlace | Reading:
        found = _dot().places(pixels)
        if any(not _has_its_dot(x, y, found) for x, y in _white_line_boxes(pixels)):  # a box whose dot the pointer covers
            return Reading.none("covered")
        if not found:
            return Reading.none("not_open")
        x, y = min(x for x, _ in found) - DOT_AT[0], min(y for _, y in found) - DOT_AT[1]
        return Reading.none("covered") if _line_left(pixels, x - BESIDE, y) else PanelPlace(x, y)


class DescriptionReader(Reader):
    name, panel, area, produces = "descriptions", "descriptions", "window", ("descriptions",)

    def read(self, area: np.ndarray) -> dict[str, Reading]:
        found = []
        for x, y in sorted(_dot().places(area)):
            one = area[y - DOT_AT[1]:, x - DOT_AT[0]:]
            name = _name(one)
            if name is None:
                return {"descriptions": Reading.none("unreadable")}
            equipment, bottom = _equipment(one) or (None, 14)
            # Equipment when its stats, a gender or an improvement show; otherwise any category, since the stats of equipment can be unreadable
            item = items.named(name[0], among={"Equip"} if equipment or name[1] or name[2] else None)
            *name, end = name
            place = (x - DOT_AT[0], y - DOT_AT[1], WIDTH if equipment else end, bottom)
            found.append(Description(*name, item.id if item else None, equipment, place))
        return {"descriptions": Reading.of(tuple(found))}


EXTENSION = Extension("descriptions", panels=[DescriptionPanel()], readers=[DescriptionReader()], values=[ValueDefinition("descriptions", announced=False)])
