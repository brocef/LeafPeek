"""The description of the item under the mouse, and of the worn item beside it (measured on `auto-session-20261204-105026`).

The background is dark but see-through, so only pixels that have exactly a text's colour count. Names and values are smoothed: of those letters, only the fully covered pixels are compared.
An equipment description whose dot the pointer covers (near the screen's bottom edge the game moves the box up, under the pointer) is found by its white line, its jobs row and its first stat's mark; the whole reading is then covered, and nothing is read from it.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from functools import cache
from typing import Any

import numpy as np

from leafpeek.builtin import player_shop, shop
from leafpeek.builtin.gain_messages import font, with_capital_i
from leafpeek.engine.analysis import corner, interface
from leafpeek.engine.find import Finder, _packed
from leafpeek.engine.glyphs import Font, Glyph, columns, overlaid, per_set
from leafpeek import extend
from leafpeek.extend import AreaSpec, Extension, PanelDefinition, PanelPlace, Reader, Reading, ValueDefinition
from leafpeek.tables import equipment as equipment_table, items, straight

# Colours as blue, green, red.
DOT, WHITE, ORANGE, CREAM = (255, 204, 85), (255, 255, 255), (0, 170, 255), (206, 239, 255)
MORE, LESS = (255, 173, 175), (102, 0, 255)  # what was added to a stat, or taken from it
MET, NOT_NEEDED, NOT_MET = WHITE, (119, 119, 119), (0, 0, 255)
CAN, CANNOT = (0, 102, 255), (85, 102, 119)  # the jobs that can wear it, and the others; CAN is also the mark before each stat

# Everything is relative to the left end of the white line and the top of the name.
DOT_AT = (3, 2)
NAME, WIDTH, GAP = 9, 224, 12  # where the name begins, the width of a description of equipment, and the empty columns that end a name
NAME_HEIGHT = 13  # the rows of the bold name letters, in every font set
BESIDE, OWNER = 238, 24  # how far apart two descriptions are, and how much lower a name is below the owner's
LINE = range(112, 190)  # rows in which the white line can be, below "Untradable" and the like
REQUIREMENTS, ROW, NUMBER = ("level", "str", "dex", "int", "luk", "fame"), (-96, 12), (142, 165)  # rows above the line, and where the numbers are
JOBS = {"beginner": (8, 46), "warrior": (57, 96), "magician": (102, 145), "bowman": (149, 190), "thief": (195, 222)}
STATS, PITCH, HEIGHT = 11, 16, 11  # the first stat below the line
JOB_ROWS = (-16, -9)  # the jobs row, above the line
MARK = (4, 4, 7)  # the mark before each stat: its row below the stat's top, and its first and last columns (the last not included)
MOST_PLACES = 64  # places that look like a box's line and mark, at most, whose jobs rows are looked at; with more, the search gives up
MOST_BOXES = 8  # a picture with more boxes than this is not one the game drew (it draws two at most); the search gives up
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
    name: str  # without (F), (M) and (+N), as in lists, except where the item's own name ends in one
    improved: int = 0  # the N of (+N)
    gender: str | None = None  # "F" or "M" when only they can wear it
    id: int | None = None  # the game's ID; None when several items have the name and the gender shown does not pick one (docs/game-data.md)
    equipment: Equipment | None = None  # None for other items, and when a part of it could not be read
    place: tuple[int, int, int, int] | None = None  # x, y, width and height of what was read, in the reader's area, in pixels of the interface
    # Whether the box reaches near the picture's right or bottom edge, where the game may have pushed it away from the mouse,
    # so that the mouse is no longer where `hovered_points` puts it (`_box_touches_edge`)
    at_edge: bool = False


@dataclass(frozen=True)
class EquipmentNumbers:
    """What one description shows of a piece of equipment's stats and slots, also when its name or one of its words does not read. One for
    each description, in the order of `descriptions`: the item under the mouse first."""
    stats: tuple[Stat, ...] | None  # None when any stat, the slots, a requirement or the jobs did not read, and for other items
    enhancements: int | None  # how many scrolls can still be used on it; None with `stats`
    type: str | None  # None when its word does not read
    name: str | None  # None when it does not read, and `improved` and `gender` with it; otherwise all three as in `Description`
    improved: int | None
    gender: str | None
    place: tuple[int, int, int, int]  # as `Description.place`; as narrow as what was read
    at_edge: bool  # as `Description.at_edge`; also True when neither the name nor the stats say where the box ends


@cache
def _dot() -> Finder:
    shape = np.array([[abs(x - 2) + abs(y - 2) <= 2 for x in range(5)] for y in range(5)])
    return Finder(np.where(shape[..., None], DOT, 0).astype(np.uint8), shape)


@per_set
def _bold(size: int) -> Font:
    """The bold letters with a space: the font set's own, when it learned one (the windows set's name letters), else the Mac's."""
    letters = Font.load(f"bold{size}")
    if " " not in letters.glyphs or letters.glyphs[" "].after < 1:  # a space that does not move the pen would let reading go round forever
        height = next(iter(g for c, g in letters.glyphs.items() if c != " ")).ink.shape[0]
        letters.glyphs[" "] = Glyph(np.zeros((height, 0), bool), 0, {12: 3, 14: 4}[size])
    return Font(letters.glyphs)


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


def _first_line(area: np.ndarray, colour: tuple[int, int, int], height: int) -> np.ndarray | None:
    """The name's ink in this colour, from where the name begins to the first `GAP` empty columns; None when there is none
    near its beginning."""
    ink = _is(area[:height, NAME:], colour)
    filled = np.flatnonzero(ink.any(axis=0))
    if not len(filled) or filled[0] > GAP:
        return None
    ends = np.flatnonzero(np.diff(filled) > GAP)
    return ink[:, :filled[ends[0] if len(ends) else -1] + 1]


NAME_FORM = r"(.+?)(?: \(([FM])\))?(?: \(\+(\d+)\))?"  # the name, its gender and its +N, at the end only


def _own_name(text: str) -> bool:
    """Whether the text is a whole name of equipment that itself ends in "(M)" or "(F)": eight Cash Shop items, such as
    "Dark Force Horns (M)", whose name without it is another item or none. Their IDs give no gender (digits 2, 5, 6 and 7),
    so this takes it that the game adds no "(M)" or "(F)" of its own to them; no recording yet shows a Cash Shop item that
    only men or only women can wear, so that is an assumption, not something seen."""
    return bool(re.search(r" \([FM]\)$", text)) and items.named(text, among={"Equip"}) is not None


def _name(area: np.ndarray) -> tuple[str, int, str | None, int] | None:
    """The name, its +N, the gender, and where the name ends."""
    for colour in (ORANGE, WHITE):
        ink = _first_line(area, colour, NAME_HEIGHT)
        if ink is None:
            continue
        texts = _all(14, ink)
        # Only real names are kept when a point and a comma look alike (several readings), and always with the windows letters,
        # which are learned from few pictures (a misread name would be learned as a new item). The name is checked without its
        # (M), (F) and (+N), or whole for the few items whose own name ends in "(M)" or "(F)".
        if len(texts) > 1 or extend.font_set() == "windows":
            texts = tuple(t for t in texts if _own_name(t) or ((parsed := re.fullmatch(NAME_FORM, t)) and items.known(parsed[1])))
        if len(texts) == 1 and colour == WHITE and _own_name(texts[0]):
            return texts[0], 0, None, NAME + ink.shape[1]
        found = re.fullmatch(NAME_FORM, texts[0]) if len(texts) == 1 else None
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


def _parts(area: np.ndarray) -> tuple[np.ndarray, np.ndarray, str, np.ndarray, np.ndarray, np.ndarray] | None:
    """A stat line's parts: its white ink, the columns that ink fills, the label before it (with its ":"), and its cream,
    MORE and LESS ink; None when the line has no white ink."""
    white = _is(area, WHITE)
    filled = np.flatnonzero(white.any(axis=0))
    if not len(filled):
        return None
    cream, more, less = _is(area, CREAM), _is(area, MORE), _is(area, LESS)
    return white, filled, _plain(cream[:, :filled[0]]), cream, more, less


def _base_and_change(filled: np.ndarray, cream: np.ndarray, more: np.ndarray, less: np.ndarray) -> tuple[int, int] | None:
    """A changed stat's "(base", its change in MORE or LESS ink, and ")": the base and the change, or None when they do not read."""
    changed = np.flatnonzero((more | less).any(axis=0))
    if not len(changed):
        return None
    base = re.fullmatch(r"\((\d+)", _plain(cream[:, filled[-1] + 1:changed[0]]))
    change = re.fullmatch(r"\+\d+|-\d+", _plain(less) or "".join(_all(11, more[:8])))  # what was added is in smaller letters
    if not base or not change or _plain(cream[:, changed[-1] + 1:]) != ")":
        return None
    return int(base[1]), int(change[0])


def _stat_tops(area: np.ndarray) -> tuple[int, list[int]] | None:
    """The row of the line under the name, and the top of each stat line below it (each begins with its mark); None when
    there is no white line or the box is narrower than an equipment description."""
    white = _is(area[LINE.start:LINE.stop, :WIDTH], WHITE).all(axis=1)
    if area.shape[1] < WIDTH or not white.any():
        return None
    line = LINE.start + int(np.argmax(white))
    tops = []
    top = line + STATS
    while top + HEIGHT <= area.shape[0] and _is(area[top + MARK[0], MARK[1]:MARK[2]], CAN).all():  # the mark before each stat
        tops.append(top)
        top += PITCH
    return line, tops


def _line(area: np.ndarray) -> tuple[str, str | int | None, int] | None:
    """A stat's name, its value, and what was added to it; None when it does not read. Of Type and Attack Speed, whose value is a
    word, a label that reads is given with None for a word that does not."""
    parts = _parts(area)
    if parts is None:
        return None
    white, filled, label, cream, more, less = parts
    if not label.endswith(":"):
        return None
    label, values = label[:-1], _all(12, white)
    if label in ("Type", "Attack Speed"):
        values = tuple(v for v in values if v in (TYPES if label == "Type" else SPEEDS))
        return label, values[0] if len(values) == 1 else None, 0
    if len(values) != 1 or not re.fullmatch(r"[+-]?\d+%?", values[0]):
        return None
    total, rest = int(values[0].rstrip("%")), cream[:, filled[-1] + 1:]
    if not rest.any():
        return label, total, 0
    found = _base_and_change(filled, cream, more, less)
    if found is None or sum(found) != total:
        return None
    return label, total, found[1]


def _equipment_lines(area: np.ndarray) -> tuple[dict[str, str | int | None], Equipment, int] | None:
    """What an equipment description says, where only the words after Type and Attack Speed may be unread: each line's value by its
    label, the equipment (whose `type` is "" when unread), and where the description ends. None when anything else does not read."""
    found = _stat_tops(area)
    if found is None:
        return None
    line, tops = found
    requirements = [_requirement(area[line + ROW[0] + ROW[1] * i:line + ROW[0] + ROW[1] * i + 7, NUMBER[0]:NUMBER[1]]) for i in range(len(REQUIREMENTS))]
    jobs = _jobs(area[line + JOB_ROWS[0]:line + JOB_ROWS[1]])
    lines = [_line(area[top:top + HEIGHT, 8:WIDTH]) for top in tops]
    top = line + STATS + PITCH * len(tops)
    if None in lines or None in requirements or jobs is None:
        return None
    found = {label: value for label, value, _ in lines}
    if "Type" not in found or not lines or lines[-1][0] != "Remaining Enhancements":  # without the last line, some could be hidden
        return None
    stats = tuple(Stat(*line) for line in lines if line[0] not in ("Type", "Attack Speed", "Remaining Enhancements"))
    return found, Equipment(found["Type"] or "", found.get("Attack Speed"), tuple(zip(REQUIREMENTS, requirements)), jobs, stats, found["Remaining Enhancements"]), top


def _whole(found: tuple[dict[str, str | int | None], Equipment, int] | None) -> tuple[Equipment, int] | None:
    """The equipment and where its description ends, when every word was read too."""
    return None if found is None or None in found[0].values() else found[1:]


def _equipment(area: np.ndarray) -> tuple[Equipment, int] | None:
    """What the description says, and where it ends; None when anything of it does not read."""
    return _whole(_equipment_lines(area))


@dataclass(frozen=True)
class ValueLine:
    """One stat line of an equipment description, for learning the bold12 letters (`leafpeek description-font --letters
    bold12`): its label, its value's exact-white ink (`HEIGHT` rows, from the value's first column to its last), and what
    follows the value. A changed stat shows "(base", the change in MORE or LESS ink, and ")"; `base` and `change` are what of
    them read (None for a part that did not), and `changed` says whether anything follows the value at all."""

    label: str  # without its ":"; "" when it does not read
    ink: np.ndarray
    changed: bool
    base: int | None = None
    change: int | None = None
    at: tuple[int, int] = (0, 0)  # the ink's first column and top row, from the box's top left (as `_equipment`'s area)
    total: int | None = None  # the value, when the letters known so far read it as one number


def value_lines(area: np.ndarray) -> list[ValueLine] | None:
    """The stat lines of the equipment description whose box begins at the area's top left (as `_equipment` reads it), each
    with its value's ink; None when there is no white line or the box is narrower than an equipment description."""
    stats = _stat_tops(area)
    if stats is None:
        return None
    found = []
    for top in stats[1]:
        parts = _parts(area[top:top + HEIGHT, 8:WIDTH])
        if parts is None:
            continue
        ink, filled, label, cream, more, less = parts
        label = label[:-1] if label.endswith(":") else ""
        after = cream[:, filled[-1] + 1:].any() or more.any() or less.any()
        base, change = (_base_and_change(filled, cream, more, less) if after else None) or (None, None)
        values = [v for v in _all(12, ink) if re.fullmatch(r"[+-]?\d+%?", v)]
        total = int(values[0].rstrip("%")) if len(values) == 1 else None
        found.append(ValueLine(label, ink[:, filled[0]:filled[-1] + 1], bool(after), base, change, (8 + int(filled[0]), top), total))
    return found


# Labelling a stat value from its own line and, when the description's name reads, from the tables (the bold12 item's spec,
# "Labels"), for `leafpeek description-font --letters bold12` and the samples kept in development mode. Every text has the form
# the game shows: a "+" before every stat's total.
TYPE_OF_KIND = {kind: type for type, kind in equipment_table.TYPE_KINDS.items()}
UNLABELLED = ("Remaining Enhancements", "Knockback Chance")  # neither the line nor the table says what they show


def item_ids(name: str, gender: str | None) -> tuple[int, ...]:
    """The IDs of every item of this name whose gender is the one the description shows ("F", "M" or none)."""
    return tuple(sorted(i for item in items._index().by_name.get(straight(name), ()) for i in item.ids if items.gender(i) == gender))


def value_labels(name: str | None, gender: str | None, lines: list[ValueLine]) -> list[tuple[tuple[str, ...], bool, str]]:
    """For each stat line of a description: the texts its value can be, whether they came from the tables, and why there are
    none ("" when there are). `name` is the description's name when it reads (without its gender mark), else None."""
    ids = item_ids(name, gender) if name else ()
    kinds = {i // 10000 for i in ids}
    builds = {tuple(sorted(e.stats.items())): e for e in equipment_table.of(name) if e.gender == gender and e.kind in kinds} if name else {}
    standard = dict(next(iter(builds.values())).stats) if len(builds) == 1 else None
    found: list[tuple[tuple[str, ...], bool, str]] = []
    for line in lines:
        if line.label == "Type":
            types = tuple(sorted({TYPE_OF_KIND[k] for k in kinds if k in TYPE_OF_KIND}))
            why = "no Type: the name did not read" if not name else "no Type: none of the item's kinds has one"
            found.append((types, True, "") if types else ((), False, why))
        elif line.label == "Attack Speed":
            found.append((tuple(sorted(SPEEDS)), False, ""))
        elif not line.label or line.label in UNLABELLED or line.label not in equipment_table.stat_names():
            found.append(((), False, f"no label for {line.label or 'a label that did not read'}"))
        elif line.changed:
            if line.base is None or line.change is None:
                found.append(((), False, "the base or the change did not read"))
            elif line.total is not None and line.total != line.base + line.change:  # a total the letters known so far read
                found.append(((), False, f"total {line.total} is not base + change ({line.base} {line.change:+d})"))
            elif name and standard is None:
                found.append(((), False, f"the table has {len(builds) or 'no'} builds of {name}"))
            elif name and standard.get(line.label) != line.base:
                found.append(((), False, f"base {line.base} is not the table's {standard.get(line.label)}"))
            elif line.base + line.change < 0:
                found.append(((), False, "a total below 0"))
            else:
                found.append(((f"+{line.base + line.change}",), False, ""))
        elif not name:
            found.append(((), False, "unchanged, and the name did not read"))
        elif standard is None:
            found.append(((), False, f"the table has {len(builds) or 'no'} builds of {name}"))
        elif line.label not in standard:
            found.append(((), False, f"the table's {name} has no {line.label}"))
        else:
            found.append(((f"+{standard[line.label]}",), True, ""))
    return found


@dataclass(frozen=True)
class LabelledLine:
    line: ValueLine
    texts: tuple[str, ...]  # what its value can show; none when `why` says why not
    table: bool  # whether the texts came from the tables (a Type, or an unchanged stat's standard)
    item: tuple[int, ...]  # the IDs of the item the description names, when `table`
    why: str


@dataclass(frozen=True)
class ValueBox:
    """An equipment description's stat lines with their labels, or why its lines are not used (`skipped`)."""

    at: tuple[int, int]  # its dot, in pixels of the interface
    name: str | None  # when it reads
    read: bool  # whether the reader reads its equipment in full
    lines: tuple[LabelledLine, ...]
    skipped: str = ""


def _ink_touches_edge(picture: np.ndarray, left: int, top: int, line: ValueLine) -> bool:
    """Whether a value's white ink reaches the frame's last column or row. The spec's rule asks for this beside the last line
    showing; with that line showing, a value lies well inside the frame, so it is a guard that is not expected to fire."""
    rows, cols = np.nonzero(line.ink)
    height, width = picture.shape[:2]
    return bool(len(rows)) and (left + line.at[0] + int(cols.max()) >= width - 1 or top + line.at[1] + int(rows.max()) >= height - 1)


def value_boxes(pixels: np.ndarray, areas: Mapping[str, Any], font_set: str) -> list[ValueBox]:
    """Every equipment description in a frame that `analyse` read with the descriptions extension, with its stat lines labelled.
    A box at the frame's edge (`_box_touches_edge`: the game may have pushed it) is used only when its last line, Remaining Enhancements, shows and no value's ink touches the frame's edge; otherwise it is
    skipped, since a line cut short could fit a wrong text."""
    if "descriptions" not in areas:
        return []
    area = areas["descriptions"]
    picture = interface(pixels, area)
    left, top = corner(area)
    window = picture[top:top + area.height // area.scale, left:left + area.width // area.scale]
    found = []
    token = extend._FONT_SET.set(font_set)
    try:
        for x, y in sorted(_dot().places(window)):
            x, y = left + x, top + y
            box_left, box_top = x - DOT_AT[0], y - DOT_AT[1]
            one = picture[box_top:, box_left:]
            lines = value_lines(one)
            if not lines:
                continue
            name = _name(one)
            read = _equipment(one) is not None
            if _box_touches_edge(picture, x, y):
                if lines[-1].label != "Remaining Enhancements":
                    found.append(ValueBox((x, y), name and name[0], read, (), "the box is at the frame's edge, and its last line does not show"))
                    continue
                if any(_ink_touches_edge(picture, box_left, box_top, line) for line in lines):
                    found.append(ValueBox((x, y), name and name[0], read, (), "the box is at the frame's edge, and a value touches it"))
                    continue
            labels = value_labels(name[0] if name else None, name[2] if name else None, lines)
            found.append(ValueBox((x, y), name and name[0], read, tuple(
                LabelledLine(line, texts, table, item_ids(name[0], name[2]) if table and name else (), why)
                for line, (texts, table, why) in zip(lines, labels))))
    finally:
        extend._FONT_SET.reset(token)
    return found


@cache
def _packed_colours() -> tuple[int, int, int]:
    """WHITE, CAN and CANNOT as `_packed` gives them: one number per pixel."""
    white, can, cannot = _packed(np.array([[WHITE, CAN, CANNOT]], np.uint8))[0]
    return int(white), int(can), int(cannot)


def _white_line_boxes(pixels: np.ndarray) -> list[tuple[int, int]] | None:
    """The left edge and the white line's row of every equipment description, found by its own parts, not by its dot: the
    line of exactly WIDTH white pixels, the jobs row above it and the first stat's mark below it, all opaque and of exact
    colours (the box's frame is see-through and has no colour of its own). Nothing is read from what this finds.

    The mark's first pixel is the rarest colour, so it and the line's first pixel rule out nearly every place at once (a search
    for the white line alone would be far too slow: a white area holds thousands of such rows). The line's two ends come next:
    on a picture full of long white rows, they rule out every place. Then a running count of white pixels along each row that
    is left says whether the whole line is white, without comparing it place by place. Then the jobs row of every place left, all
    at once, as `_jobs` reads it. Every step is one pass over the picture at most, and the jobs rows are looked at only when at
    most MOST_PLACES places are left, so the cost is bounded on any picture.

    None when the search gives up: more than MOST_PLACES places left before the jobs row, or more than MOST_BOXES boxes found.
    No picture the game draws comes near either, and one of those places could be the box under the pointer, so the caller must
    then read nothing. The picture is packed as `Finder` packs it; `_dot` has packed it already."""
    packed = _packed(pixels)
    white, can, cannot = _packed_colours()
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
    if len(ys) > MOST_PLACES:
        return None
    # The jobs row: each job's columns hold CAN or CANNOT, not both and not neither (as `_jobs` says), for every place at once.
    rows = packed[ys[:, None, None] + np.arange(*JOB_ROWS)[:, None], xs[:, None, None] + np.arange(WIDTH)]
    yes, no = (rows == can).any(axis=1), (rows == cannot).any(axis=1)
    jobs = np.ones(len(ys), bool)
    for a, b in JOBS.values():
        jobs &= yes[:, a:b].any(axis=1) != no[:, a:b].any(axis=1)
    ys, xs = ys[jobs], xs[jobs]
    if len(ys) > MOST_BOXES:
        return None
    return [(int(x), int(y)) for x, y in zip(xs, ys)]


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
        boxes = _white_line_boxes(pixels)
        if boxes is None or any(not _has_its_dot(x, y, found) for x, y in boxes):  # a box whose dot the pointer covers, or a search that gave up
            return Reading.none("covered")
        if not found:
            return Reading.none("not_open")
        x, y = min(x for x, _ in found) - DOT_AT[0], min(y for _, y in found) - DOT_AT[1]
        return Reading.none("covered") if _line_left(pixels, x - BESIDE, y) else PanelPlace(x, y)


def _numbers(area: np.ndarray, x: int, y: int, name: tuple[str, int, str | None, int] | None,
             lines: tuple[dict[str, str | int | None], Equipment, int] | None) -> EquipmentNumbers:
    """The numbers of the description whose dot is at (x, y), from its name (`_name`) and its lines (`_equipment_lines`)."""
    kit, bottom = (None, 14) if lines is None else lines[1:]
    shown, improved, gender, end = name or (None, None, None, 0)
    if shown is not None and (item := items.named(shown, among={"Equip"} if kit or improved or gender else None)) is not None:
        shown = item.name  # the table's spelling, as in `Description`
    width = WIDTH if kit else end
    left, top = x - DOT_AT[0], y - DOT_AT[1]
    at_edge = not width or _box_touches_edge(area, x, y, after=left + width)
    return EquipmentNumbers(kit and kit.stats, kit and kit.enhancements, (kit and kit.type) or None, shown, improved, gender,
                            (left, top, width, bottom), at_edge)


class DescriptionReader(Reader):
    """`descriptions` gives every description whole or not at all, apart from the stats of equipment. `equipment_numbers` gives beside it
    the stats and slots of equipment whose name or words do not read (the equipment hover item's spec, section 5). It has a value
    wherever a description is found, so that this reader's area counts as read exactly when `descriptions` has a value."""
    name, panel, area, produces = "descriptions", "descriptions", "window", ("descriptions", "equipment_numbers")

    def read(self, area: np.ndarray) -> dict[str, Reading]:
        boxes = []
        for x, y in sorted(_dot().places(area)):
            one = area[y - DOT_AT[1]:, x - DOT_AT[0]:]
            boxes.append((x, y, _name(one), _equipment_lines(one)))
        numbers = Reading.of(tuple(_numbers(area, *box) for box in boxes))
        if any(name is None for _, _, name, _ in boxes):
            return {"descriptions": Reading.none("unreadable"), "equipment_numbers": numbers}
        return {"descriptions": Reading.of(tuple(self._description(area, *box) for box in boxes)), "equipment_numbers": numbers}

    @staticmethod
    def _description(area: np.ndarray, x: int, y: int, name: tuple[str, int, str | None, int],
                     lines: tuple[dict[str, str | int | None], Equipment, int] | None) -> Description:
        shown, improved, gender, end = name
        equipment, bottom = _whole(lines) or (None, 14)
        # Equipment when its stats, a gender or an improvement show; otherwise any category, since the stats of equipment can be unreadable
        item = items.named(shown, among={"Equip"} if equipment or improved or gender else None)
        place = (x - DOT_AT[0], y - DOT_AT[1], WIDTH if equipment else end, bottom)
        # A gender picks one version when a male and a female one share the name (docs/game-data.md)
        item_id = (item.of_gender(gender) if gender else item.id) if item else None
        # The area is cut at the picture's edge (`AreaSpec(cut=True)`), so near it the area's edge is the picture's
        at_edge = _box_touches_edge(area, x, y, after=place[0] + place[2])
        if item is not None:
            shown = item.name  # the table's spelling, which can have a curly apostrophe
        return Description(shown, improved, gender, item_id, equipment, place, at_edge)


# The name line and the item under the mouse, for learning letters (`leafpeek description-font`, and the samples kept in
# development mode). Measured on the owner's Windows pictures of 2026-12-12 and -13: the mouse's point is this far from the
# dot's corner, and the box is see-through, each colour of it about 0.3 of what is behind plus a dark blue.
HOVERED = (-9, -38)
TINTED = ((50, 136), (0, 92), (0, 90))  # the box's colours: blue, green and red at least and at most this
# A box this near the frame's right or bottom edge may have been pushed there, away from the mouse. A box the game pushed
# ended 1 column from the right edge (a Mac recording) and 5 rows above the bottom (the owner's task picture
# win-fonts-descriptions-10, with the mouse's hand on the box's corner), so the margin is wider than either.
EDGE = 8
# Why a name line is not paired: the two points the mouse can be on (`hovered_points`) give different texts, or one gives none,
# so the row depends on whether the box has the line naming the item's owner, which is not read (work item
# 2026-12-14-descriptions-pairing-a-description-with-its-shop-row-for-letter-learning-name-line-is-24-rows-off-when-the).
ROW_DEPENDS_ON_OWNER = "the pointer's row depends on the owner's line"


def hovered_points(description: Description) -> tuple[tuple[int, int], tuple[int, int]]:
    """The two points the mouse can be on while this description shows, in the reader's area's pixels of the interface: the
    lower one from the name alone, `HOVERED` from the dot, and the higher one `OWNER` rows above it, for a box with a line
    above the name naming the player who made or first owned the item, which begins the box that much higher. `HOVERED` is
    measured from the box's top (the owner's Mac captures of 2026-12-14); the line is not read, so a caller that pairs the
    description with a row checks both (the scrolled-item price item's spec, decision 1)."""
    x, y = description.place[0] + DOT_AT[0] + HOVERED[0], description.place[1] + DOT_AT[1] + HOVERED[1]
    return (x, y), (x, y - OWNER)


def _tinted(pixels: np.ndarray) -> np.ndarray:
    return np.all([(pixels[..., i] >= low) & (pixels[..., i] <= high) for i, (low, high) in enumerate(TINTED)], axis=0)


def _box_end(tinted: np.ndarray) -> int:
    """One past the last pixel of the box that begins at the first of these pixels. The box ends with its tint, one pixel of
    what is behind it, and one more pixel of tint, so a single pixel without the tint does not end it."""
    two = np.flatnonzero(~tinted[:-1] & ~tinted[1:])
    inside = np.flatnonzero(tinted[:two[0] if len(two) else len(tinted)])
    return int(inside[-1]) + 1 if len(inside) else 0


def _box_touches_edge(picture: np.ndarray, x: int, y: int, after: int | None = None) -> bool:
    """Whether the box of the description whose dot is at (x, y) reaches near the frame's right or bottom edge: its right edge
    is where its colour ends along the row above the name, its bottom the lowest end of its colour down its left and right
    margins, where there is no text. The pointer can lie over one margin (in a box pushed up, over the left one; Mac
    recording, frame 624), never over both. Scenery that happens to have the box's colours makes the box look larger, so a box
    is taken to touch the edge rather than wrongly not to.

    The descriptions reader's own area begins at the name's top, so it has no row above the name: there `after`, the first
    column right of what was read (the white line's end, or the name's), is given, and the right edge is where the colour
    ends along the name's top row from that column on, where only the box's margin is. The area also begins at the box's
    left, `DOT_AT[0]` columns left of the dot, so the left margin's columns 6 and 4 left of the dot are outside it; there the
    left margin is measured 3 and 2 left of the dot instead, the area's first two columns, which on the edge-guard frames hold
    the box's tint from its top to its bottom as the outer columns do."""
    height, width = picture.shape[:2]
    if after is None:
        right = x + _box_end(_tinted(picture[max(0, y - 3), x:]))
        left = (x - 6, x - 4)
    else:
        right = after + _box_end(_tinted(picture[y - DOT_AT[1], after:]))
        left = (x - 6, x - 4) if x - 6 >= 0 else (x - DOT_AT[0], x - DOT_AT[0] + 1)
    margins = [c for c in (*left, right - 6, right - 4) if 0 <= c < width]
    bottom = max(y + _box_end(_tinted(picture[y:, c])) for c in margins)
    return right >= width - EDGE or bottom >= height - EDGE


def _window(picture: np.ndarray, area: Any) -> np.ndarray:
    """The part of the interface's picture an area covers."""
    left, top = corner(area)
    return picture[top:top + area.height // area.scale, left:left + area.width // area.scale]


def _row_text(picture: np.ndarray, readings: Mapping[str, Reading], areas: Mapping[str, Any], x: int, y: int) -> list[str]:
    """The texts of the shop rows and inventory slots that hold the point (x, y): a row's reading when it was read, otherwise its
    name line when the line shows itself whole (`player_shop._row_line`, `shop._name_line`)."""
    found = []
    if "player_shop" in areas:
        left, top = corner(areas["player_shop"])
        value = readings["player_shop"].value if "player_shop" in readings else None
        window = _window(picture, areas["player_shop"])
        for row in range(player_shop.ROWS):
            a, b, w, h = player_shop.ROW_PLACE
            if not (a <= x - left < a + w and b + row * player_shop.PITCH <= y - top < b + row * player_shop.PITCH + h):
                continue
            read = value.rows[row] if value is not None and row < len(value.rows) else None
            if read is not None:
                found.append(read.name)
                continue
            line_top = player_shop.NAME_TOP + row * player_shop.PITCH
            line = window[line_top:line_top + player_shop.LINE, player_shop.TEXT_X:player_shop.TEXT_X + player_shop.TEXT_WIDTH]
            sold = bool((line == player_shop.SOLD[1]).all(axis=-1).any())
            found.append(player_shop._row_line(line, *(player_shop.SOLD if sold else player_shop.FOR_SALE), price=False) or "")
    if "shop" in areas:
        left, top = corner(areas["shop"])
        value = readings["shop"].value if "shop" in readings else None
        window = _window(picture, areas["shop"])
        own_tab = items.in_tab(value.own_tab) if value else None
        for side, rows, among in ((shop.STOCK, value.stock if value else (), None), (shop.OWN, value.own if value else (), own_tab)):
            a, b = shop.PICTURE[side]
            for row in range(shop.ROWS):
                if not (a <= x - left < side + shop.WIDTH and b + row * shop.PITCH <= y - top < b + row * shop.PITCH + 36):
                    continue
                read = rows[row] if row < len(rows) else None
                line_top = shop.FIRST + row * shop.PITCH
                found.append(read.name if read is not None else shop._name_line(window[line_top:line_top + 11, side:side + shop.WIDTH], among) or "")
    if "inventory" in areas:
        left, top = corner(areas["inventory"])
        value = readings["inventory"].value if "inventory" in readings else None
        for slot in value.slots if value is not None else ():
            a, b, w, h = slot.place
            if a <= x - left < a + w and b <= y - top < b + h:
                found.append(slot.name or "")
    return found


def name_line(pixels: np.ndarray, readings: Mapping[str, Reading], areas: Mapping[str, Any],
              font_set: str = "crossover") -> tuple[np.ndarray, str] | None:
    """The white ink of the name of the description under the mouse, `NAME_HEIGHT` rows from where the name begins, and the text
    of the shop row or inventory slot under the mouse, from what `analyse` read in one frame (with the descriptions, player shop,
    shop and inventory extensions) with the letters of `font_set`, which rows are read with here too; None when `why_no_line`
    gives a reason."""
    found = why_no_line(pixels, readings, areas, font_set)
    return None if isinstance(found, str) else found


def why_no_line(pixels: np.ndarray, readings: Mapping[str, Reading], areas: Mapping[str, Any],
                font_set: str = "crossover") -> tuple[np.ndarray, str] | str:
    """`name_line`'s line and text, or why there are none: no description (its dot may be under the mouse), a name that is not
    white (an improved item's is orange), another description's covered dot beside it, a box at the frame's edge (the game may
    have pushed it away from the mouse), not exactly one row or slot under the mouse that shows a text, or a row that depends
    on whether the box has the line naming the item's owner (`ROW_DEPENDS_ON_OWNER`: the point `OWNER` rows higher, where the
    mouse is then, does not give the same one text)."""
    token = extend._FONT_SET.set(font_set)
    try:
        return _name_line(pixels, readings, areas)
    finally:
        extend._FONT_SET.reset(token)


def shown_forms(name: str) -> list[str]:
    """How a description's name line shows an item of this name: with "(M)" or "(F)" after it for equipment only one gender
    can wear (its ID says which, `items.gender`; docs/game-data.md), plainly for every other item, and both ways when items of
    the name differ. A Cash Shop item whose own name ends in "(M)" or "(F)" shows only its name. The forms have straight
    apostrophes, as the letters do: `description-font` learns from them, and from a curly one it would learn a second letter with
    the straight one's ink, after which no name with an apostrophe would have only one reading."""
    name = straight(name)
    if _own_name(name):
        return [name]
    genders = {items.gender(i) for item in items._index().by_name.get(name, ()) for i in item.ids}
    return [name] * (not genders or None in genders) + [f"{name} ({g})" for g in ("M", "F") if g in genders]


def candidates(text: str) -> list[str]:
    """The table's names a row's text can be, as the table writes them: a whole name gives itself, a name shortened with "..."
    every name that begins with its text before the "...", in the table's order (sorted). A curly apostrophe and a straight one
    count as the same. A text the table does not know gives none."""
    text = straight(text)
    if not text.endswith("..."):
        return sorted({item.name for item in items._index().by_name.get(text, ())})
    prefix = text[:-3]
    return sorted({item.name for item in items.table() if straight(item.name).startswith(prefix)})


def _name_line(pixels: np.ndarray, readings: Mapping[str, Reading], areas: Mapping[str, Any]) -> tuple[np.ndarray, str] | str:
    if "descriptions" not in areas:
        return "no description"
    area = areas["descriptions"]
    picture = interface(pixels, area)
    left, top = corner(area)
    dots = sorted(_dot().places(picture[top:top + area.height // area.scale, left:left + area.width // area.scale]))
    if not dots:
        return "no description"
    x, y = left + dots[0][0], top + dots[0][1]
    one = picture[y - DOT_AT[1]:, x - DOT_AT[0]:]
    ink = _first_line(one, WHITE, NAME_HEIGHT)
    if ink is None or ink.shape[0] != NAME_HEIGHT or _first_line(one, ORANGE, NAME_HEIGHT) is not None:
        return "the name is not white"
    if _line_left(picture, x - DOT_AT[0] - BESIDE, y - DOT_AT[1]):
        return "another description beside it"
    if _box_touches_edge(picture, x, y):
        return "the box is at the frame's edge"
    texts = [text for text in _row_text(picture, readings, areas, x + HOVERED[0], y + HOVERED[1]) if text]
    if not texts:
        return "no row or slot under the mouse shows its text"
    if len(texts) > 1:
        return "several rows or slots under the mouse"
    # The point above, where the mouse is when the box has the owner's line: the same text there, whichever row it is on,
    # names the same item; anything else could pair the ink with another item's name.
    higher = [text for text in _row_text(picture, readings, areas, x + HOVERED[0], y + HOVERED[1] - OWNER) if text]
    return (ink, texts[0]) if higher == texts else ROW_DEPENDS_ON_OWNER


EXTENSION = Extension("descriptions", panels=[DescriptionPanel()], readers=[DescriptionReader()],
                      values=[ValueDefinition("descriptions", announced=False), ValueDefinition("equipment_numbers", announced=False)])
