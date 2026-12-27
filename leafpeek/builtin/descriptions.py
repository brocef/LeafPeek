"""The description of the item under the mouse, and of the worn item beside it (measured on `auto-session-20261204-105026`).

The background is dark but see-through, so only pixels that have exactly a text's colour count. Names and values are smoothed: of those letters, only the fully covered pixels are compared.
An equipment description whose dot the pointer covers (near the screen's bottom edge the game moves the box up, under the pointer) is found by its white line, its jobs row and its first stat's mark; the whole reading is then covered, and nothing is read from it.
A browser's pictures have no exact colours. At double size the same rules read a copy of the box in exact colours (`_in_exact_colours`), and the dot and the line are looked for in near ones.
"""

from __future__ import annotations

import re
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass, replace
from functools import cache
from typing import Any

import cv2
import numpy as np

from leafpeek.builtin import player_shop, pointer, shop
from leafpeek.builtin.gain_messages import font, with_capital_i, with_curly
from leafpeek.engine import colours
from leafpeek.engine.analysis import corner, interface
from leafpeek.engine.colours import Ink, within
from leafpeek.engine.find import Finder, _listed, _packed, fitting
from leafpeek.engine.glyphs import Font, Glyph, columns, overlaid, per_set
from leafpeek.engine.kept import while_alike
from leafpeek import extend
from leafpeek.extend import AreaSpec, Extension, PanelDefinition, PanelPlace, Reader, Reading, Reasons, Unread, ValueDefinition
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
# The first column in which a box's border can stand: that of a box of equipment, the narrowest. Another item's box is wider (its border
# at 280), and the game widens one further to fit a long name. The border is a column that shows what is behind the box, between two of
# the box's colour, and a name can end right against it ("Overall Armor LUK Scroll: Intermediate", "One-Handed Axe Attack Scroll:
# Intermediate").
BORDER_FROM = 228
# The search for the hand on a name is done again when a pixel up to RIM from there changes by more than STILL in a channel. In seven pictures that Chrome sent of one
# still hover the pixels were at most 5 apart (2026-12-24); a hand that comes over the box's dark colour changes some by 90 and more.
RIM, STILL = 2, 24
# How far each channel may be off a name's colour where the glow of the item's picture lies over it. The one glow recorded took the letters at
# most 10 off, and the nearest soft edge of a letter was 50 off in every name recorded (921 different pictures of name lines, 2026-12-25).
UNDER_GLOW = 25
# The tip of the item's own picture can stand solid under the letters, as with Crescent Polearm. The letters stand on row 9; below it only
# tails reach. White from this row down that touches no ink above is then no letter, except the last pixel of a "y" and of the Mac's ")".
BELOW_LETTERS = 10
BESIDE, OWNER = 238, 24  # how far apart two descriptions are, and how much lower a name is below the owner's
ABOVE_NAME = 13  # the rows of a box above its name, without the owner's line (291 descriptions from Chrome and 69 of the Mac's recordings, 2026-12-24)
LINE = range(112, 190)  # rows in which the white line can be, below "Untradable" and the like
REQUIREMENTS, ROW, NUMBER = ("level", "str", "dex", "int", "luk", "fame"), (-96, 12), (142, 165)  # rows above the line, and where the numbers are
JOBS = {"beginner": (8, 46), "warrior": (57, 96), "magician": (102, 145), "bowman": (149, 190), "thief": (195, 222)}
STATS, PITCH, HEIGHT = 11, 16, 11  # the first stat below the line
JOB_ROWS = (-16, -9)  # the jobs row, above the line
MARK = (4, 4, 7)  # the mark before each stat: its row below the stat's top, and its first and last columns (the last not included)
UNSEEN = ("covered", "no_dot", "gave_up")  # the reasons for no description where there is one, or may be one
MOST_PLACES = 64  # places that look like a box's line and mark, at most, whose jobs rows are looked at; with more, the search gives up
MOST_BOXES = 8  # a picture with more boxes than this is not one the game drew (it draws two at most); the search gives up
# Some bold letters look alike, so these texts are compared with a list. One that is missing here is read as None.
TYPES = {"Hat", "Top", "Bottom", "Outfit", "Shoes", "Gloves", "Cape", "Shield", "Earrings", "Claw", "Dagger", "Bow", "Crossbow", "Wand", "Staff", "Spear", "Polearm",
         *(f"{hands}-handed {weapon}" for hands in ("One", "Two") for weapon in ("Sword", "Axe", "Blunt Weapon"))}
SPEEDS = {"Very Slow", "Slow", "Average", "Fast", "Very Fast"}

# What is said of a part that does not read (`leafpeek.extend.Unread`). Each code says what was seen, and a cause only where that is certain.
# The labels of the stat lines, the only ones that are passed on: those of the tables (`equipment_table.stat_names`), and the lines beside them.
LAST_LINE = "Remaining Enhancements"
LABELS = frozenset({"Accuracy", "Critical Damage", "Critical Rate", "DEX", "Evasion", "INT", "Jump", "LUK", "Magic Attack", "Magic Def.", "MaxHP", "MaxMP",
                    "STR", "Speed", "Weapon Attack", "Weapon Def.", "Type", "Attack Speed", "Knockback Chance", LAST_LINE})
REASONS = Reasons(parts={
    "box": ("covered",  # it is there without its dot, over which the pointer's hand lies
            "no_dot",  # it is there without its dot, and nothing says that something covers it, as where a name stands on two lines
            "gave_up",  # more places look like a box than the game draws
            "normal_size"),  # a browser's picture with the interface at its normal size, where nothing was measured
    "name": ("covered",  # the pointer's hand lies on its line
             "no_ink",  # its line has none of a name's two colours where a name begins
             "letters_unread",  # it has, and no text of the letters known fits
             "several_texts",  # more than one does
             "no_such_item",  # what it reads as is no item of the tables
             "wrong_colour",  # orange without a "(+N)", or white with one
             "end_hidden"),  # it reads, and something may hide a next word after it, so it can be another item's name cut short
    "stat": ("label_unread", "no_value",  # its label does not read; it has no white ink, which its value has
             "value_unread", "change_unread",  # its label reads and its value does not, or not what stands in brackets after it
             "sum_differs",  # the value is not the sum of what stands in the brackets
             "word_unread"),  # the word of Type or Attack Speed, which the numbers do without
    "stats": ("no_type", "no_last_line"),  # every line reads, and none of them is Type, or the last one is not `LAST_LINE`
    "requirement": ("unread",),
    "jobs": ("unread",),
}, facts={
    "box": None,  # which description, from the left: 1 is the item under the mouse
    "line": None, "lines": None, "read": None,  # which line of the stats, from the top; how many there are, and how many of them read
    "stat": LABELS,
    "need": frozenset(REQUIREMENTS),
})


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
    # Whether the game may have moved the box away from the mouse, so that the mouse is not where `hovered_points` puts it: the box, or
    # the worn item's box beside the hovered one, reaches near the picture's right or bottom edge (`_box_touches_edge`,
    # `_worn_box_at_edge`). The worn item's own description says it of its own box alone.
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
    # Where the mouse points, x and y in the reader's area in pixels of the interface, from the pointer's hand (`_mouse`), for the item under the
    # mouse alone. None when the hand is not found where this description puts it, and in a browser's pictures
    mouse: tuple[int, int] | None = None


DOT_SHAPE = np.array([[abs(x - 2) + abs(y - 2) <= 2 for x in range(5)] for y in range(5)])


@cache
def _dot() -> Finder:
    return Finder(np.where(DOT_SHAPE[..., None], DOT, 0).astype(np.uint8), DOT_SHAPE)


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


def _is(area: np.ndarray, *its: tuple[int, int, int]) -> np.ndarray:
    found = np.zeros(area.shape[:-1], bool)
    for colour in its:
        found |= within(area, colour)
    return found


@per_set(maxsize=256)
def _texts(which: int, ink: bytes, width: int) -> tuple[str, ...]:
    """Every text with this ink, in the bold letters of this size (12 or 14), the small digits (11) or the plain letters (0). Descriptions stay for many pictures, so the last texts are kept."""
    pixels = np.frombuffer(ink, bool).reshape(-1, width)
    letters = {0: font, 11: _changes}.get(which, lambda: _bold(which))()
    pixels = pixels[:, int(np.argmax(pixels.any(axis=0))):]
    found = letters.texts(pixels, limit=40)
    return tuple(found if found or which != 14 else with_curly(letters).texts(pixels, limit=40))  # a name's apostrophe can be a curly one


def _all(which: int, ink: np.ndarray) -> tuple[str, ...]:
    return _texts(which, ink.tobytes(), ink.shape[1]) if ink.any() else ()


def _plain(ink: np.ndarray) -> str:
    texts = _all(0, ink)
    return (with_capital_i(texts[0]) or "") if len(texts) == 1 else ""


def _first_line(area: np.ndarray, colour: tuple[int, int, int], height: int) -> np.ndarray | None:
    """The name's ink in this colour, from where the name begins to the first `GAP` empty columns, or to the box's border where that
    shows something of this colour behind the box; None when there is none near its beginning.

    The border is known by a single column of the colour from top to bottom, the first such column from `BORDER_FROM` on. No letter fills
    a column (the tallest letters' ink is 12 of the 13 rows), so the border is never taken inside a name; such a column beyond the box only
    cuts away what is not the name. The pointer's hand over the border, whose white has a dark outline, leaves white of its own that no
    letter matches: such a name stays unread."""
    ink = _is(area[:height, NAME:], colour)
    start = BORDER_FROM - NAME
    for column in start + np.flatnonzero(ink[:, start:].all(axis=0)):
        if not ink[:, column + 1:column + 2].any():
            ink = ink[:, :column]
            break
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


def _gave_up(told: list | None, *why: Any) -> None:
    """Notes why a step gives no answer, for a caller that asks."""
    if told is not None:
        told.append(why)


def _name(area: np.ndarray, told: list[tuple[int, str]] | None = None, sent: np.ndarray | None = None,
          box_end: int | None = None) -> tuple[str, int, str | None, int] | None:
    """The name, its +N, the gender, and where the name ends. `told` gets, for each colour with ink, how wide that is and why it is no name.
    `sent`: a browser's own picture of the box, where `area` is its copy in exact colours. `box_end`: as for `_goes_on`.

    A white name is taken only where nothing can hide a next word (`_may_be_cut`), since the first words of one item's name can be another item's
    whole name. An orange one always has its end, the "(+N)".

    The item's own picture can reach over the name's lower rows. Its glow takes the letters a little off their colour, and its tip can stand
    under them. So a name that does not read in exact colours, or reads as no name of the tables, is looked at again: in near colours
    (`UNDER_GLOW`), and then without what stands loose under the letters (`_without_tip`). So is one with near-coloured pixels in it or just
    after it, since a glow can leave a shorter name of the tables ("Orange" of "Orange Striped Trainer") or make a "j" an "i".

    A further look takes only a name of the tables. It has all the ink above row 10 that the first look has, so its name is never a shorter
    one. Where none is taken, the first look's answer stands, and so does what it `told`."""
    name = _name_in(area, told)
    known = name is not None and (items.known(name[0]) or _own_name(name[0]))
    seen = area if sent is None else sent
    if not known or _more_ink(area, seen, name[3] + GAP + 1):
        for picture in _looks(_without_glow(seen)):
            again = _name_in(picture, known_only=True)
            if again is not None and not _may_be_cut(seen, again, box_end):
                return again
    if name is not None and _may_be_cut(seen, name, box_end):
        _gave_up(told, name[3] - NAME, "end_hidden")
        return None
    return name


def _more_ink(area: np.ndarray, seen: np.ndarray, end: int) -> bool:
    """Whether the name's rows hold more ink in near colours than in exact ones, up to this column, before which a next word would begin."""
    exact, line = _is(area[:NAME_HEIGHT, NAME:end], ORANGE, WHITE), seen[:NAME_HEIGHT, NAME:end]
    if extend.from_browser():
        near = _is(_without_glow(line), ORANGE, WHITE)
    else:  # what `_without_glow` takes, without its copy
        near = within(line, ORANGE, UNDER_GLOW) | within(line, WHITE, UNDER_GLOW)
    return bool((near & ~exact).any())


def _looks(near: np.ndarray) -> Iterator[np.ndarray]:
    """The name's rows in near colours, and then without what is loose under the letters: first without the pieces of two pixels or more, which
    leaves the loose pixel of a "y", and then without every piece."""
    yield near
    before = near
    for fewest in (2, 1):
        without = _without_tip(near, fewest)
        if (without != before).any():
            yield without
        before = without


def _without_tip(near: np.ndarray, fewest: int) -> np.ndarray:
    """The name's rows without the pieces of ink that lie wholly below the letters and have at least this many pixels."""
    out = near.copy()
    for colour in (ORANGE, WHITE):
        ink = _is(near, colour)
        if ink[BELOW_LETTERS:].any():
            _, piece, stats, _ = cv2.connectedComponentsWithStats(ink.astype(np.uint8), connectivity=8)
            loose = (stats[:, cv2.CC_STAT_TOP] >= BELOW_LETTERS) & (stats[:, cv2.CC_STAT_AREA] >= fewest)
            out[loose[piece] & ink] = colours.NO_COLOUR
    return out


def _may_be_cut(seen: np.ndarray, name: tuple[str, int, str | None, int], box_end: int | None) -> bool:
    """Whether a name that `_name_in` gives may be the beginning of a longer one, whose rest something hides (`_goes_on`).

    In a browser's picture this is asked only of a name that a longer one can begin with: a bright item that shows through the box takes the colours
    beside it out of the box's own there, and of 997 recorded names up to 11 were lost so, by where the picture starts. In the game's own pictures no name was, so every name is
    asked, since a new item can be missing in the tables."""
    shown, improved, gender, end = name
    if improved or extend.from_browser() and (gender or straight(shown) in _never_longer()):
        return False
    return _goes_on(seen, end, box_end)


@cache
def _never_longer() -> frozenset[str]:
    """The names of the tables that no longer name begins with, and after which the game writes no gender."""
    names = sorted({straight(item.name) for item in items.table()})
    longer = {name for name, after in zip(names, names[1:]) if after.startswith(name)}
    return frozenset(names) - longer - {straight(item.name) for item in items.table() if any(map(items.gender, item.ids))}


def _goes_on(area: np.ndarray, end: int, box_end: int | None = None) -> bool:
    """Whether a next word may stand after a name that ends before this column: something other than the box's own colour is there, such as ink
    under a stronger glow, the pointer's hand or another window, or the picture ends. The first column can hold the last letter's soft edge.
    Below the letters the tip of the item's picture may stand.

    After the box's border, one column wide, nothing of the name can come. The border shows what is behind the box: where that is dark, all of it
    or some rows have the box's own colours. So where a border usually stands, any other colour in that one column makes it the border, and at the
    latest the box ends with the border of a box `box_end` wide: `WIDEST` unless the caller knows better. The game widens a box only for a name
    that ends about there or later, and the next word of every item's name that begins with another's would begin before that border."""
    after = area[:NAME_HEIGHT, end:end + GAP + 1]
    other = ~_tinted(after, AFTER_TINT if extend.from_browser() else 0)
    border = other[:, :-1].all(axis=0)
    for usual in (NARROWEST - 2 - end, WIDEST - 2 - end):
        if 0 <= usual < len(border):
            border[usual] = other[:, usual].any()
    border &= ~other[:, 1:].any(axis=0)
    border[:max(BORDER_FROM - end, 0)] = False
    until = int(np.argmax(border)) if border.any() else min(GAP + 1, max(0, (box_end or WIDEST) - 2 - end))
    return after.shape[1] < until or bool(other[:BELOW_LETTERS, 1:until].any())


def _without_glow(area: np.ndarray) -> np.ndarray:
    """The name's rows with everything near a name's two colours in exactly that colour. The rest has neither of them."""
    if extend.from_browser():
        return colours.in_inks(area[:NAME_HEIGHT], (N_ORANGE_UNDER_GLOW, N_WHITE_UNDER_GLOW))
    return colours.snapped(area[:NAME_HEIGHT], (ORANGE, WHITE), UNDER_GLOW)


def _name_in(area: np.ndarray, told: list[tuple[int, str]] | None = None, known_only: bool = False) -> tuple[str, int, str | None, int] | None:
    """`_name` in exact colours. `known_only`: whether only a name of the tables is taken, also where one text alone fits."""
    for colour in (ORANGE, WHITE):
        ink = _first_line(area, colour, NAME_HEIGHT)
        if ink is None:
            continue
        texts = every = _all(14, ink) if len(ink) == NAME_HEIGHT else ()  # fewer rows where the picture ends inside the name
        # Only real names are kept when the caller asks, when a point and a comma look alike (several readings), and always with the windows letters,
        # which are learned from few pictures (a misread name would be learned as a new item). The name is checked without its
        # (M), (F) and (+N), or whole for the few items whose own name ends in "(M)" or "(F)".
        if known_only or len(texts) > 1 or extend.font_set() == "windows":
            texts = tuple(t for t in texts if _own_name(t) or ((parsed := re.fullmatch(NAME_FORM, t)) and items.known(parsed[1])))
        if len(texts) == 1 and colour == WHITE and _own_name(texts[0]):
            return texts[0], 0, None, NAME + ink.shape[1]
        found = re.fullmatch(NAME_FORM, texts[0]) if len(texts) == 1 else None
        if found and (found[3] is not None) == (colour == ORANGE):
            return found[1], int(found[3] or 0), found[2], NAME + ink.shape[1]
        _gave_up(told, ink.shape[1], "letters_unread" if not every else "no_such_item" if not texts else "several_texts" if len(texts) > 1 else "wrong_colour")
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


def _line(area: np.ndarray, told: list[tuple[str, str]] | None = None) -> tuple[str, str | int | None, int] | None:
    """A stat's name, its value, and what was added to it; None when it does not read. Of Type and Attack Speed, whose value is a
    word, a label that reads is given with None for a word that does not. `told` gets why something does not read, and the label as far as it reads."""
    parts = _parts(area)
    if parts is None:
        return _gave_up(told, "no_value", "")
    white, filled, label, cream, more, less = parts
    if not label.endswith(":"):
        return _gave_up(told, "label_unread", "")
    label, values = label[:-1], _all(12, white)
    if label in ("Type", "Attack Speed"):
        values = tuple(v for v in values if v in (TYPES if label == "Type" else SPEEDS))
        if len(values) != 1:
            _gave_up(told, "word_unread", label)
        return label, values[0] if len(values) == 1 else None, 0
    if len(values) != 1 or not re.fullmatch(r"[+-]?\d+%?", values[0]):
        return _gave_up(told, "value_unread", label)
    total, rest = int(values[0].rstrip("%")), cream[:, filled[-1] + 1:]
    if not rest.any():
        return label, total, 0
    found = _base_and_change(filled, cream, more, less)
    if found is None or sum(found) != total:
        return _gave_up(told, "change_unread" if found is None else "sum_differs", label)
    return label, total, found[1]


def _equipment_lines(area: np.ndarray, told: list[Unread] | None = None) -> tuple[dict[str, str | int | None], Equipment, int] | None:
    """What an equipment description says, where only the words after Type and Attack Speed may be unread: each line's value by its
    label, the equipment (whose `type` is "" when unread), and where the description ends. None when anything else does not read.
    `told` gets the parts that do not, with their places in the area."""
    found = _stat_tops(area)
    if found is None:
        return None
    line, tops = found
    requirements = [_requirement(area[line + ROW[0] + ROW[1] * i:line + ROW[0] + ROW[1] * i + 7, NUMBER[0]:NUMBER[1]]) for i in range(len(REQUIREMENTS))]
    jobs = _jobs(area[line + JOB_ROWS[0]:line + JOB_ROWS[1]])
    why: list[list[tuple[str, str]]] = [[] for _ in tops]
    lines = [_line(area[top:top + HEIGHT, 8:WIDTH], its) for top, its in zip(tops, why)]
    if told is not None and (any(why) or None in requirements or jobs is None or not lines or lines[-1][0] != LAST_LINE or all(one[0] != "Type" for one in lines)):
        told += _unread_lines(line, tops, lines, why, requirements, jobs)
    top = line + STATS + PITCH * len(tops)
    if None in lines or None in requirements or jobs is None:
        return None
    found = {label: value for label, value, _ in lines}
    if "Type" not in found or not lines or lines[-1][0] != "Remaining Enhancements":  # without the last line, some could be hidden
        return None
    stats = tuple(Stat(*line) for line in lines if line[0] not in ("Type", "Attack Speed", "Remaining Enhancements"))
    return found, Equipment(found["Type"] or "", found.get("Attack Speed"), tuple(zip(REQUIREMENTS, requirements)), jobs, stats, found["Remaining Enhancements"]), top


def _unread_lines(line: int, tops: list[int], lines: list[tuple | None], why: list[list[tuple[str, str]]], requirements: list[int | None],
                  jobs: tuple[str, ...] | None) -> list[Unread]:
    """What `_equipment_lines` could not read, from what it found already. Nothing where no line of stats has its mark: some items of the Cash Shop show none,
    and scenery below another item's box can look like the white line."""
    if not tops:
        return []
    counted = ("lines", len(tops)), ("read", len(tops) - sum(map(bool, why)))
    found = [Unread("requirement", "unread", (("need", need),), (NUMBER[0], line + ROW[0] + ROW[1] * i, NUMBER[1] - NUMBER[0], 7))
             for i, (need, number) in enumerate(zip(REQUIREMENTS, requirements)) if number is None]
    if jobs is None:
        found.append(Unread("jobs", "unread", place=(0, line + JOB_ROWS[0], WIDTH, JOB_ROWS[1] - JOB_ROWS[0])))
    for i, (top, its) in enumerate(zip(tops, why), 1):
        for code, label in its:
            known = (("stat", label),) if label in LABELS else ()  # what else a label reads as is not passed on
            found.append(Unread("stat", code, (("line", i), *known, *counted), (8, top, WIDTH - 8, HEIGHT)))
    labels = [one and one[0] for one in lines]
    # An item of the Cash Shop can show its Type alone, and lacks nothing: only a piece that shows a stat has the last line.
    if None not in labels and not {"Type", "Attack Speed", LAST_LINE}.issuperset(labels):
        code = "no_last_line" if labels[-1] != LAST_LINE else "no_type" if "Type" not in labels else None
        if code is not None:
            found.append(Unread("stats", code, counted, (0, tops[0], WIDTH, tops[-1] + HEIGHT - tops[0])))
    return found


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
    item: tuple[int, ...]  # the IDs of the item the description names, when `table` or for an Attack Speed: two items vouch for either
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
            read = _equipment(one) is not None
            name = _name(one, box_end=NARROWEST if read else None)
            if _box_touches_edge(picture, x, y):
                if lines[-1].label != "Remaining Enhancements":
                    found.append(ValueBox((x, y), name and name[0], read, (), "the box is at the frame's edge, and its last line does not show"))
                    continue
                if any(_ink_touches_edge(picture, box_left, box_top, line) for line in lines):
                    found.append(ValueBox((x, y), name and name[0], read, (), "the box is at the frame's edge, and a value touches it"))
                    continue
            labels = value_labels(name[0] if name else None, name[2] if name else None, lines)
            found.append(ValueBox((x, y), name and name[0], read, tuple(
                LabelledLine(line, texts, table, item_ids(name[0], name[2]) if name and (table or line.label == "Attack Speed") else (), why)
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


# --- A browser's pictures at double size (work item
# 2026-12-19-item-descriptions-read-them-from-a-browser-s-screen-sharing-at-double-size). The ink is not see-through and brightness is
# sent for every pixel, so a tight limit there tells ink from ground; the colour is shared with the neighbours and can be far off. The
# limits were measured on 338 descriptions shared by Chrome on Windows, and on recorded ones sent as both systems send them.
N_WHITE, N_CREAM, N_ORANGE, N_MORE = Ink(WHITE, 9, 60), Ink(CREAM, 4, 55), Ink(ORANGE, 3, 170), Ink(MORE, 3, 55)
# Under a glow (`_without_glow`): in brightness the letters' soft edges were 49 or more off white in all but one of 253 names from Chrome, and 25 or more off orange in all 81
N_WHITE_UNDER_GLOW, N_ORANGE_UNDER_GLOW = Ink(WHITE, UNDER_GLOW, 60), Ink(ORANGE, 10, 170)
N_GREY, N_CAN, N_CANNOT = Ink(NOT_NEEDED, 3, 38), Ink(CAN, 3, 140, redder=True), Ink(CANNOT, 3, 38)
# For finding a box whose dot is covered, where missing one is the danger (the worn item beside it would be read for it) and one too many
# only reads nothing: as far off as these inks were at any start, over the most colourful ground. The box lets no ground be as bright.
N_LINE, N_ANY_CAN, N_ANY_CANNOT = Ink(WHITE, 14, 60), Ink(CAN, 3, 170), Ink(CANNOT, 3, 85)
RED_CHANNEL = (105, 142, 170)  # how far red may be off: in a picture lined up with the browser's blocks, a row or a column off, and both
RED_LIGHT = 3
SENDER_LIGHT = 2.5  # how near a job's orange is to its brightness by the sender's own weights; by the other system's it is farther
N_DOT = Ink(DOT, 4, 110)
DOT_BLUER = 30  # how much more blue than red each pixel of the dot has at least
MOST_COLOURED = 6000  # of every ninth pixel, how many may be the dot's before the whole picture is tested instead (`_may_have_dots`)
AROUND_DOT, FEWEST_AROUND = 12, 9  # of the 12 pixels beside the dot in its 5 x 5, how many are at least that far from it in brightness
DOT_MARGIN, DOT_TINT = (6, 90), 0.3  # the rows below the dot in which the box's left margin must have its tint, and the least part of them
NEAR_TINT = 6  # how much wider `TINTED` is for a browser's picture, where the box's margin and its edge are looked for
# The same for the place after a name (`_goes_on`), where one pixel off counts. In the game's own pictures the box's colours are never off. In 997
# recorded names, made as Chrome sends them from both systems, they were at most 14 off where the picture is lined up with the browser's blocks, 22 a
# row off, 26 a column off and 29 both, beside a bright item behind the box. A limit of 30 would let through two to four times as many covers (2026-12-27).
AFTER_TINT = 16


def _in_exact_colours(box: np.ndarray, off: int) -> np.ndarray:
    """A browser's picture of a description (from its name's top and its left edge) in the game's exact colours, for the rules that read
    LeafPeek's own capture. Each part takes only the colours that the game draws there, and everything else becomes `NO_COLOUR`,
    which those rules take for a cover. `off`: in how many directions the picture begins off the browser's blocks (0 to 2)."""
    out = np.empty_like(box)
    out[:] = colours.NO_COLOUR
    out[:NAME_HEIGHT] = colours.in_inks(box[:NAME_HEIGHT], (N_ORANGE, N_WHITE))
    if box.shape[0] <= LINE.start or box.shape[1] < WIDTH:
        return out
    lines = np.flatnonzero(_is(colours.in_inks(box[LINE.start:LINE.stop, :WIDTH], (N_LINE,)), WHITE).all(axis=1))
    if not len(lines):
        return out
    line = LINE.start + int(lines[0])
    sender = _sender(box[line + JOB_ROWS[0]:line + JOB_ROWS[1], :WIDTH])
    not_met, less = (Ink(colour, RED_LIGHT, RED_CHANNEL[off], redder=True) for colour in (NOT_MET, LESS))

    def part(rows: slice, across: slice, *inks: Ink) -> np.ndarray:
        out[rows, across] = colours.in_inks(box[rows, across], inks, sender)
        return out[rows, across]

    out[line, :WIDTH] = WHITE
    part(slice(line + ROW[0], line + ROW[0] + ROW[1] * len(REQUIREMENTS)), slice(*NUMBER), N_WHITE, N_GREY, not_met)
    part(slice(line + JOB_ROWS[0], line + JOB_ROWS[1]), slice(WIDTH), N_CAN, N_CANNOT)
    part(slice(line + STATS, None), slice(8), N_CAN)
    for top in _stat_tops(out)[1]:
        stat = part(slice(top, top + HEIGHT), slice(8, WIDTH), N_WHITE, N_CREAM, N_MORE, less)
        # The edges of the bold white value are half see-through and look like MORE. A change stands only after its "(" in cream.
        white, cream = (np.flatnonzero(_is(stat, colour).any(axis=0)) for colour in (WHITE, CREAM))
        after = cream[cream > white[-1]] if len(white) else cream[:0]
        before = stat[:, :after[0] if len(after) else None]
        before[_is(before, MORE, LESS)] = colours.NO_COLOUR
    return out


def _sender(jobs: np.ndarray) -> np.ndarray | None:
    """Which system's weights of brightness fit the orange in a description's jobs row; None when neither fits more of it."""
    near = (np.abs(jobs.astype(np.int16) - np.array(CAN, np.int16)).max(axis=-1) <= N_CAN.channel) & (jobs[..., 2] > jobs[..., 0])
    here = jobs[near][None]
    fits = [int((colours.light_off(here, CAN, weights) <= SENDER_LIGHT).sum()) for weights in colours.SENDERS]
    return None if fits[0] == fits[1] else colours.SENDERS[int(fits[1] > fits[0])]


def _light(pixels: np.ndarray) -> np.ndarray:
    """Each pixel's brightness by both systems' weights, to the nearest whole number. It is the same for a pixel whatever stands beside it."""
    return cv2.transform(pixels, np.array(colours.SENDERS))


DOT_COLOURS = tuple(tuple(np.clip(np.array(DOT) + sign * N_DOT.channel, 0, 255).tolist()) for sign in (-1, 1))


def _may_be_dot(pixels: np.ndarray) -> np.ndarray:
    """Which pixels may be the dot's, as a mask of 0 and 255: near its colour, and nearly as bright by either system's weights (with a
    margin of 1 for the whole numbers)."""
    either = None
    for light, weights in zip(cv2.split(_light(pixels)), colours.SENDERS):
        middle = float(np.array(DOT) @ weights)
        fits = cv2.inRange(light, middle - N_DOT.light - 1, middle + N_DOT.light + 1)
        either = fits if either is None else cv2.bitwise_or(either, fits)
    return cv2.bitwise_and(cv2.inRange(pixels, *DOT_COLOURS), either)


def _shapes_may_be_dots(pixels: np.ndarray, ys: np.ndarray, xs: np.ndarray, alone: bool = False) -> np.ndarray:
    """Whether every pixel of DOT_SHAPE may be the dot's (`_may_be_dot`), with its middle at each of these rows and columns; with `alone`,
    also whether one of the four corners of its 5 x 5 may not. The picture's pixels must lie side by side in memory."""
    left = np.flatnonzero((ys >= 2) & (ys < pixels.shape[0] - 2) & (xs >= 2) & (xs < pixels.shape[1] - 2))
    down, right = (at - 2 for at in np.nonzero(DOT_SHAPE))
    ends = np.abs(down) + np.abs(right) == 2

    def may_be(down: np.ndarray, right: np.ndarray) -> np.ndarray:
        at = (ys[left] * pixels.shape[1] + xs[left])[:, None] + down * pixels.shape[1] + right
        return _may_be_dot(pixels.reshape(-1, 3).take(at, axis=0)) > 0

    if alone and len(left):  # in an even area this leaves nothing
        left = left[~may_be(np.array([-2, -2, 2, 2]), np.array([-2, 2, -2, 2])).all(axis=1)]
    for some in (ends, ~ends):  # its 8 outermost pixels rule out most places
        if len(left):
            left = left[may_be(down[some], right[some]).all(axis=1)]
    fits = np.zeros(len(ys), bool)
    fits[left] = True
    return fits


def _may_have_dots(pixels: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The rows and columns of the middle of every place that may be a dot by whole numbers, row by row: its whole shape may be the dot's
    (`_may_be_dot`), and no such shape stands right beside it. Two places side by side are no dots: the shape of one covers 4 of the 12
    pixels beside the other. So an even area, such as a sky of the dot's colour, is gone at once.

    Only every third pixel of every third row is tested at first, also for having more blue than red as each pixel of a dot has: the 3 x 3
    pixels in the middle of any place hold exactly one of them. Then the places round those left are tested, and those whose four corners
    may be the dot's too are left out: `_near_dots` lets at most 3 of the 12 pixels beside a dot be nearly as bright. In a picture full of
    the dot's colours (`MOST_COLOURED`) every pixel is tested instead, as that takes less time there."""
    pixels = np.ascontiguousarray(pixels)
    flat, across = pixels.reshape(-1, 3), pixels.shape[1]

    def left(ys: np.ndarray, xs: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        if not len(ys):
            return ys, xs
        there = flat.take(ys * across + xs, axis=0)[:, None]
        fits = cv2.bitwise_and(_may_be_dot(there), _bluer(there))[:, 0] > 0
        return ys[fits], xs[fits]

    ys, xs = left(*(3 * at for at in _listed(fitting(pixels, DOT_COLOURS, np.s_[::3, ::3]))))
    if len(ys) > MOST_COLOURED:
        may_be = cv2.erode(_may_be_dot(pixels), DOT_SHAPE.astype(np.uint8), borderType=cv2.BORDER_CONSTANT, borderValue=0) > 0
        alone = may_be.copy()
        alone[:, 1:] &= ~may_be[:, :-1]
        alone[:, :-1] &= ~may_be[:, 1:]
        return _listed(alone.view(np.uint8))
    around = np.repeat(np.arange(-1, 2), 3), np.tile(np.arange(-1, 2), 3)
    ys, xs = ((at[:, None] + off).ravel() for at, off in zip((ys, xs), around))
    inside = (ys < pixels.shape[0]) & (xs < pixels.shape[1]) & (ys >= 0) & (xs >= 0)
    ys, xs = left(ys[inside], xs[inside])  # the middle alone rules most of them out
    fits = _shapes_may_be_dots(pixels, ys, xs, alone=True)
    ys, xs = ys[fits], xs[fits]
    alone = ~(_shapes_may_be_dots(pixels, ys, xs - 1) | _shapes_may_be_dots(pixels, ys, xs + 1))
    order = np.argsort(ys[alone] * pixels.shape[1] + xs[alone])
    return ys[alone][order], xs[alone][order]


def _bluer(pixels: np.ndarray) -> np.ndarray:
    """Which pixels have as much more blue than red as every pixel of a dot, as a mask of 0 and 255."""
    return cv2.inRange(cv2.subtract(cv2.extractChannel(pixels, 0), cv2.extractChannel(pixels, 2)), DOT_BLUER, 255)


def _near_dots(pixels: np.ndarray) -> list[tuple[int, int]]:
    """Where a description's dot is, by near colours. Whole numbers rule out nearly every place (`_may_have_dots`); the few that are left
    are looked at exactly, with what is around them: no pixel beside the dot has its brightness, and the box's own colour runs down its
    left margin."""
    ys, xs = (at - 2 for at in _may_have_dots(pixels))
    # A box has a margin left of its dot, and a name that the picture cuts is not read.
    inside = (xs >= DOT_AT[0]) & (ys >= DOT_AT[1]) & (ys - DOT_AT[1] + NAME_HEIGHT <= pixels.shape[0])
    ys, xs = ys[inside], xs[inside]
    around = pixels[ys[:, None, None] + np.arange(5)[:, None], xs[:, None, None] + np.arange(5)]
    off, bluer = colours.light_off(around, DOT), around[..., 0].astype(np.int16) - around[..., 2]
    fits = (off[:, DOT_SHAPE] <= N_DOT.light).all(axis=1) & (bluer[:, DOT_SHAPE] >= DOT_BLUER).all(axis=1)
    fits &= (off[:, ~DOT_SHAPE] >= AROUND_DOT).sum(axis=1) >= FEWEST_AROUND
    return [(x, y) for x, y in zip(xs[fits].tolist(), ys[fits].tolist())
            if _tinted(pixels[y + DOT_MARGIN[0]:y + DOT_MARGIN[1], x - DOT_AT[0]:x - DOT_AT[0] + 2], NEAR_TINT).mean() >= DOT_TINT]


def _as_white_as_the_line(area: np.ndarray) -> np.ndarray:
    """Where `colours.in_inks` gives N_LINE's white, for wide rows. Whole numbers say it for nearly every pixel (they are at most a half
    off); only those near the limit are compared exactly. Of the channels, blue alone is asked for here: a pixel whose green or red is too far
    off is never bright enough."""
    white = np.zeros(area.shape[:2], bool)
    if area.size:
        light, limit = cv2.max(*cv2.split(_light(area))), 255 - N_LINE.light
        white = light > limit + 1
        near = (light >= limit - 1) & ~white
        white &= cv2.extractChannel(area, 0) >= 255 - N_LINE.channel
        white[near] = _is(colours.in_inks(area[near][None], (N_LINE,)), WHITE)[0]
    return white


def _near_line_boxes(pixels: np.ndarray) -> list[tuple[int, int]] | None:
    """`_white_line_boxes` by near colours. A line of `WIDTH` pixels crosses two neighbours of the columns that stand half as far apart, so
    only rows that are white in two such neighbours are looked at, and not those that are white just above both, as inside a white window."""
    height, width = pixels.shape[:2]
    half = WIDTH // 2
    light = _light(np.ascontiguousarray(pixels[:, ::half]))
    columns = np.concatenate([np.zeros((1, light.shape[1]), bool), (light >= 255 - N_LINE.light - 1).any(axis=-1)])
    here, above = columns[1:, :-1] & columns[1:, 1:], columns[:-1, :-1] & columns[:-1, 1:]
    rows = np.flatnonzero((here & ~above).any(axis=1))
    rows = rows[(rows >= -JOB_ROWS[0]) & (rows + STATS + MARK[0] < height)]
    # The line covers two neighbours of those columns and all between them, so rows without as many white pixels there are left out before
    # the exact comparison: 17 pixels tell, at both columns and between.
    between = np.arange(0, width - half, half)[:, None] + np.arange(0, half + 1, half // 16)
    if len(rows) and between.size:
        some = cv2.max(*cv2.split(_light(pixels[rows[:, None], between.ravel()]))) >= 255 - N_LINE.light - 1
        rows = rows[some.reshape(len(rows), *between.shape).all(axis=-1).any(axis=-1)]
    white = np.zeros((len(rows), width + 2), np.int32)  # with a column that is not white at either end
    white[:, 1:-1] = _as_white_as_the_line(pixels[rows])
    before = np.cumsum(white, axis=1)  # how many white pixels each row has up to each column
    run = (before[:, WIDTH:-1] - before[:, :-WIDTH - 1] == WIDTH) & (white[:, :-WIDTH - 1] == 0) & (white[:, WIDTH + 1:] == 0)
    places = [(int(x), int(rows[n])) for n, x in np.argwhere(run)]
    places = [(x, y) for x, y in places if _is(colours.in_inks(pixels[y + STATS + MARK[0]:y + STATS + MARK[0] + 1, x + MARK[1]:x + MARK[2]], (N_ANY_CAN,)), CAN).all()]
    if len(places) > MOST_PLACES:
        return None
    boxes = []
    for x, y in places:  # each job must show ink, but which of its two colours need not be certain, as it is not read
        jobs = _is(colours.in_inks(pixels[y + JOB_ROWS[0]:y + JOB_ROWS[1], x:x + WIDTH], (N_ANY_CAN, N_ANY_CANNOT)), CAN, CANNOT)
        if all(jobs[:, a:b].any() for a, b in JOBS.values()):
            boxes.append((x, y))
    return None if len(boxes) > MOST_BOXES else boxes


def _dots(area: np.ndarray) -> list[tuple[int, int]]:
    """Where the dots of the descriptions are, from left to right."""
    return sorted(_near_dots(area) if extend.from_browser() else _dot().places(area))


def _has_its_dot(x: int, y: int, dots: list[tuple[int, int]]) -> bool:
    """Whether one of the dots found is the one of the box whose white line begins at (x, y)."""
    return any(dx - DOT_AT[0] == x and y - (dy - DOT_AT[1]) in LINE for dx, dy in dots)


def _white_line(pixels: np.ndarray, x: int, rows: range) -> int | None:
    """The first of these rows in which a description's white line begins at column x, or None. One that the picture's right edge cuts counts too."""
    if not 1 <= x < pixels.shape[1]:
        return None
    part = pixels[max(0, rows.start):rows.stop, x - 1:x + WIDTH + 1]
    white = _is(colours.in_inks(part, (N_LINE,)) if extend.from_browser() else part, WHITE)
    found = np.flatnonzero(white[:, 1:WIDTH + 1].all(axis=1) & ~white[:, 0] & ~white[:, WIDTH + 1:].any(axis=1))
    return max(0, rows.start) + int(found[0]) if len(found) else None


def _line_left(pixels: np.ndarray, x: int, y: int) -> int | None:
    """The white line's row of another description there, whose dot is not seen, or None. The one that was found is then the worn item, not the one under the mouse.
    `_white_line_boxes` finds most covered equipment boxes by their jobs row and stat mark; this check, which needs the white
    line alone, is kept for the dotless boxes it cannot find: those whose jobs row or first stat's mark is hidden too, by the
    pointer or below the picture's edge, while the worn item's box beside them still shows its dot."""
    return _white_line(pixels, x, range(y + LINE.start - OWNER, y + LINE.stop))


def _worn_box_at_edge(pixels: np.ndarray, x: int, y: int, others: Mapping[tuple[int, int], bool]) -> bool:
    """Whether the worn item's box stands beside the description whose dot is at (x, y) and touches the picture's edge, or may. The game then
    moved both boxes (seen to the left, in 47 pictures shared from Windows and 132 Mac captures, 2026-12-19). `others` says of each other dot whether its box touches.

    The worn item's dot is `BESIDE` columns to the right, at any height. Without it there, a white line tells that a box is there all the
    same; how far that box reaches is not known, so it counts as touching."""
    beside = [touches for (other, _), touches in others.items() if other == x + BESIDE]
    if beside:
        return any(beside)
    top = y - DOT_AT[1]
    return _white_line(pixels, x - DOT_AT[0] + BESIDE, range(top + LINE.start - OWNER, top + LINE.stop + OWNER)) is not None


def _box_top(pixels: np.ndarray, x: int, line: int) -> int | None:
    """The first row of the box of equipment whose white line begins at (x, line), up its right margin, where no hand lies that covers the dot; None where
    the box's colour does not go up as far as boxes do, or farther."""
    margins = [column for column in (x + NARROWEST - 6, x + NARROWEST - 4) if column < pixels.shape[1]]
    up = pixels[max(0, line - LINE.stop - 2 * OWNER):line, margins][::-1]
    heights = [_box_end(_tinted(up[:, n], NEAR_TINT if extend.from_browser() else 0)) for n in range(len(margins))]
    height = min(heights, default=0)
    return line - height if LINE.start < height < LINE.stop + OWNER + NAME_HEIGHT else None


def _hand_hides_the_dot(pixels: np.ndarray, x: int, line: int) -> bool:
    """Whether the pointer's hand lies where the dot of the box should be whose white line begins at (x, line) and whose dot is not seen. Near the screen's
    bottom edge the game moves a box up, under the hand. Elsewhere the hand stays above the name; the box then has no dot, as where its name stands
    on two lines."""
    top = _box_top(pixels, x, line)
    if top is None:
        return False
    side = len(DOT_SHAPE)
    first, second = dots = [(x + DOT_AT[0], top + ABOVE_NAME + lower + DOT_AT[1], side, side) for lower in (0, OWNER)]
    return _hand_lies_on(pixels, dots, (*first[:2], side, second[1] + side - first[1]))


def _hand_lies_on(pixels: np.ndarray, places: list[tuple[int, int, int, int]], around: tuple[int, int, int, int]) -> bool:
    """Whether a pixel of the pointer's hand lies in one of these places of the picture, all of them in `around` (x, y, width, height). The search takes some
    milliseconds, so it is done again only when something changed there (`RIM`), as when a hand comes or goes."""
    x, y, width, height = around

    def search() -> bool:
        above, before = max(0, y - pointer.SIZE), max(0, x - pointer.SIZE)
        hands = pointer.finds(pixels[above:y + height + pointer.SIZE, before:x + width + pointer.SIZE])
        return any(_lies_on(form, above + down, before + across, place) for form, down, across in hands for place in places)

    seen = pixels[max(0, y - RIM):y + height + RIM, max(0, x - RIM):x + width + RIM]
    return while_alike(_hand_lies_on, search, around, seen, most=4, off=STILL)


def _lies_on(form: str, top: int, left: int, place: tuple[int, int, int, int]) -> bool:
    """Whether a pixel of the pointer's hand in this form, with its top left there, lies in this place (x, y, width, height)."""
    rows, across = np.nonzero(pointer.solid(form))
    x, y, width, height = place
    return bool(((rows + top >= y) & (rows + top < y + height) & (across + left >= x) & (across + left < x + width)).any())


def _without_dot(pixels: np.ndarray, x: int, line: int, number: int = 1) -> Reading:
    """The reading of a picture with a box at (x, line), the beginning of its white line, whose dot is not seen: nothing is read. `number`: 1 for the
    hovered item's, 2 for the worn one's beside it. An error in finding out why must not change that."""
    try:
        code = "covered" if _hand_hides_the_dot(pixels, x, line) else "no_dot"
    except Exception:
        code = "no_dot"
    return Reading.none(code, (Unread("box", code, (("box", number),), (x, line - LINE.start, WIDTH, LINE.start + 1)),))


class DescriptionPanel(PanelDefinition):
    name = "descriptions"
    areas = {"window": AreaSpec(0, 0, 480, 380, cut=True)}

    def locate(self, pixels: np.ndarray) -> PanelPlace | Reading:
        if extend.from_browser():
            found, boxes = _near_dots(pixels), _near_line_boxes(pixels)
        else:
            found, boxes = _dot().places(pixels), _white_line_boxes(pixels)
        if boxes is None:
            return Reading.none("gave_up", (Unread("box", "gave_up"),))
        hidden = [(x, y) for x, y in boxes if not _has_its_dot(x, y, found)]
        if hidden:  # the hovered item's first, which is what a player asks about
            left = {x for x, _ in boxes} | {x - DOT_AT[0] for x, _ in found}
            number, x, y = min((2 if x - BESIDE in left else 1, x, y) for x, y in hidden)
            return _without_dot(pixels, x, y, number)
        if not found:
            return Reading.none("not_open")
        x, y = min(x for x, _ in found) - DOT_AT[0], min(y for _, y in found) - DOT_AT[1]
        line = _line_left(pixels, x - BESIDE, y)
        return PanelPlace(x, y) if line is None else _without_dot(pixels, x - BESIDE, line)


def _to_the_picture_s_end(area: np.ndarray) -> np.ndarray:
    """The picture from this area's corner to its own right and lower end, so that the area's end is not taken for the picture's. The area
    itself where the picture is not known (`leafpeek.extend._frame`): its end then counts as the picture's."""
    frame = extend._frame()
    at = None if frame is None else frame.place(area)
    return area if at is None else frame.pixels[at[0]:, at[1]:]


def _numbers(picture: np.ndarray, x: int, y: int, name: tuple[str, int, str | None, int] | None,
             lines: tuple[dict[str, str | int | None], Equipment, int] | None) -> EquipmentNumbers:
    """The numbers of the description whose dot is at (x, y), from its name (`_name`) and its lines (`_equipment_lines`). The picture
    begins at the reader's area's corner (`_to_the_picture_s_end`)."""
    kit, bottom = (None, 14) if lines is None else lines[1:]
    shown, improved, gender, end = name or (None, None, None, 0)
    if shown is not None and (item := items.named(shown, among={"Equip"} if kit or improved or gender else None)) is not None:
        shown = item.name  # the table's spelling, as in `Description`
    width = WIDTH if kit else end
    left, top = x - DOT_AT[0], y - DOT_AT[1]
    at_edge = not width or _box_touches_edge(picture, x, y, after=left + width, known=bool(kit))
    return EquipmentNumbers(kit and kit.stats, kit and kit.enhancements, (kit and kit.type) or None, shown, improved, gender,
                            (left, top, width, bottom), at_edge)


def _mouse(area: np.ndarray, one: EquipmentNumbers) -> tuple[int, int] | None:
    """Where the mouse points, by the pointer's hand. The box follows the mouse at a fixed distance, or `OWNER` lower with a line naming the item's
    maker, so away from the picture's edges the hand must be at one of the two, else the box is of another moment than the hand; the answer is then
    exactly that point, which stays the same while both move. At an edge the box stays behind, and any hand near it is taken: a caller must see
    the same twice."""
    frame = extend._frame()
    at = None if frame is None else frame.place(area)
    if at is None or extend.from_browser():
        return None
    x, y, width, _ = one.place
    above, left = max(0, at[0] + y - HAND_ABOVE), max(0, at[1] + x - HAND_LEFT)
    down, right = (at[0] + y + HAND_BELOW, at[1] + x + WIDEST + HAND_LEFT) if one.at_edge else (at[0] + y, at[1] + x + HAND_LEFT)
    found = pointer.finds(frame.pixels[above:down, left:right])
    if len(found) != 1 or found[0][0] not in TIPS:
        return None
    form, top, start = found[0]
    here = left + start + TIPS[form][0] - at[1], above + top + TIPS[form][1] - at[0]
    for point in _points(one.place):
        if abs(here[0] - point[0]) <= HAND_OFF and abs(here[1] - point[1]) <= HAND_OFF:
            return point
    return here if one.at_edge else None


def _hand_on_name(area: np.ndarray, x: int, y: int, width: int) -> bool:
    """Whether the pointer's hand lies on the name's line, `width` columns wide, of the box whose dot is at (x, y)."""
    frame = extend._frame()
    at = None if frame is None else frame.place(area)
    if at is None:
        return False
    line = at[1] + x - DOT_AT[0] + NAME, at[0] + y - DOT_AT[1], width, NAME_HEIGHT
    return _hand_lies_on(frame.pixels, [line], line)


def _unread_name(area: np.ndarray, x: int, y: int, told: list[tuple[int, str]], at_edge: bool) -> Unread:
    """Why the name of the box whose dot is at (x, y) does not read. Of its two colours the one with more ink counts: the hand has a little white too. Only
    an edge moves a box under the hand (`HOVERED`), so elsewhere it is not looked for. An error there must not lose what was read."""
    width, code = max(told, default=(WIDTH - NAME, "no_ink"))
    try:
        if at_edge and _hand_on_name(area, x, y, width):
            code = "covered"
    except Exception:
        pass
    return Unread("name", code, place=(NAME, 0, width, NAME_HEIGHT))


class DescriptionReader(Reader):
    """`descriptions` gives every description whole or not at all, apart from the stats of equipment. `equipment_numbers` gives beside it
    the stats and slots of equipment whose name or words do not read (the equipment hover item's spec, section 5). It has a value
    wherever a description is found, so that this reader's area counts as read exactly when `descriptions` has a value."""
    name, panel, area, produces = "descriptions", "descriptions", "window", ("descriptions", "equipment_numbers")

    def read(self, area: np.ndarray) -> dict[str, Reading]:
        boxes, browser = [], extend.from_browser()
        frame = extend._frame()
        if browser and (frame is None or frame.start is None):  # the interface at its normal size, where nothing was measured
            return dict.fromkeys(self.produces, Reading.none("unreadable", (Unread("box", "normal_size"),)))
        unread: list[tuple[int, Unread]] = []  # each with the number of its box
        why: list[list[tuple[int, str]]] = []  # for each box, what `_name` says
        for x, y in _dots(area):
            one = sent = area[y - DOT_AT[1]:, x - DOT_AT[0]:]
            if browser:
                one = _in_exact_colours(one, sum(frame.start))
            why.append([])
            told: list[Unread] = []
            lines = _equipment_lines(one, told)
            boxes.append((x, y, _name(one, why[-1], sent, None if lines is None else NARROWEST), lines))
            unread += [(len(boxes), part) for part in told]
        picture = _to_the_picture_s_end(area)
        numbers = [_numbers(picture, *box) for box in boxes]
        # Told of the hovered item's description alone, the first
        moved = bool(boxes) and _worn_box_at_edge(area, *boxes[0][:2], {box[:2]: one.at_edge for box, one in zip(boxes[1:], numbers[1:])})
        if moved:
            numbers[0] = replace(numbers[0], at_edge=True)
        if numbers:
            numbers[0] = replace(numbers[0], mouse=_mouse(area, numbers[0]))
        nameless = [n for n, (_, _, name, _) in enumerate(boxes) if name is None]
        unread += [(n + 1, _unread_name(area, *boxes[n][:2], why[n], numbers[n].at_edge)) for n in nameless]
        its_numbers = Reading.of(tuple(numbers), tuple(self._of_the_box(part, n, boxes[n - 1]) for n, part in unread))
        if nameless:
            return {"descriptions": Reading.none("unreadable"), "equipment_numbers": its_numbers}
        found = [self._description(*box, one.at_edge) for box, one in zip(boxes, numbers)]
        return {"descriptions": Reading.of(tuple(found)), "equipment_numbers": its_numbers}

    @staticmethod
    def _of_the_box(part: Unread, number: int, box: tuple) -> Unread:
        """An unread part of the box with this number, its place counted from the reader's area and not from the box."""
        x, y, width, height = part.place
        return replace(part, facts=(("box", number), *part.facts), place=(box[0] - DOT_AT[0] + x, box[1] - DOT_AT[1] + y, width, height))

    @staticmethod
    def _description(x: int, y: int, name: tuple[str, int, str | None, int],
                     lines: tuple[dict[str, str | int | None], Equipment, int] | None, at_edge: bool) -> Description:
        shown, improved, gender, end = name
        equipment, bottom = _whole(lines) or (None, 14)
        # Equipment when its stats, a gender or an improvement show; otherwise any category, since the stats of equipment can be unreadable
        item = items.named(shown, among={"Equip"} if equipment or improved or gender else None)
        place = (x - DOT_AT[0], y - DOT_AT[1], WIDTH if equipment else end, bottom)
        # A gender picks one version when a male and a female one share the name (docs/game-data.md)
        item_id = (item.of_gender(gender) if gender else item.id) if item else None
        if item is not None:
            shown = item.name  # the table's spelling, which can have a curly apostrophe
        return Description(shown, improved, gender, item_id, equipment, place, at_edge)


# The name line and the item under the mouse, for learning letters (`leafpeek description-font`, and the samples kept in
# development mode). Measured on the owner's Windows pictures of 2026-12-12 and -13: the mouse's point is this far from the
# dot's corner, and the box is see-through, each colour of it about 0.3 of what is behind plus a dark blue.
HOVERED = (-9, -38)
# Where the mouse points in each form of the hand, from the form's left and top: measured against `HOVERED` on 247 of the owner's Windows pictures
# with a description away from the edges (2026-12-22), where it was the same within a pixel for each form.
TIPS = {"pointing": (5, 3), "open": (8, 6), "closed": (12, 9), "closed-thumb-out": (10, 8)}
HAND_OFF = 2  # how far from that the hand may be
HAND_ABOVE, HAND_LEFT = 80, 40  # the hand is at most this far above the name and left of it, and as wide right of it
HAND_BELOW = 400  # below the name's top where the bottom edge has pushed the box up: no box is as high
TINTED = ((50, 136), (0, 92), (0, 90))  # the box's colours: blue, green and red at least and at most this
# A box this near the frame's right or bottom edge may have been pushed there, away from the mouse. A box the game pushed
# ended 1 column from the right edge (a Mac recording) and 5 rows above the bottom (the owner's task picture
# win-fonts-descriptions-10, with the mouse's hand on the box's corner), so the margin is wider than either.
EDGE = 8
# How far above a box's end the row near its foot is taken. The box ends with 2 rows of its border, and the rows 3 to 5 above its end were
# free of text in all 281 descriptions of the owner's recordings (2026-12-19). The lowest box there goes 102 rows below the name's top.
FOOT = 4
# The width of a description's box: 230 for equipment, 282 for another item (the recordings, and 338 descriptions shared from Windows).
NARROWEST, WIDEST = 230, 282
# Why a name line is not paired: the two points the mouse can be on (`hovered_points`) give different texts, or one gives none,
# so the row depends on whether the box has the line naming the item's owner, which is not read (work item
# 2026-12-14-descriptions-pairing-a-description-with-its-shop-row-for-letter-learning-name-line-is-24-rows-off-when-the).
ROW_DEPENDS_ON_OWNER = "the pointer's row depends on the owner's line"


def hovered_points(description: Description) -> tuple[tuple[int, int], tuple[int, int]]:
    """The two points the mouse can be on while this description shows, in the reader's area's pixels of the interface: the
    lower one from the name alone, `HOVERED` from the dot, and the higher one `OWNER` rows above it, for a box with a line
    above the name naming the player who made or first owned the item, which begins the box that much higher. `HOVERED` is
    measured from the box's top (the owner's Mac captures of 2026-12-14); the line is not read, so a caller that pairs the
    description with a row checks both (the scrolled-item price item's spec, decision 1). With `at_edge` neither point holds."""
    return _points(description.place)


def _points(place: Sequence[int]) -> tuple[tuple[int, int], tuple[int, int]]:
    x, y = place[0] + DOT_AT[0] + HOVERED[0], place[1] + DOT_AT[1] + HOVERED[1]
    return (x, y), (x, y - OWNER)


def _tinted(pixels: np.ndarray, wider: int = 0) -> np.ndarray:
    return np.all([(pixels[..., i] >= low - wider) & (pixels[..., i] <= high + wider) for i, (low, high) in enumerate(TINTED)], axis=0)


def _box_end(tinted: np.ndarray) -> int:
    """One past the last pixel of the box that begins at the first of these pixels. The box ends with its tint, one pixel of
    what is behind it, and one more pixel of tint, so a single pixel without the tint does not end it."""
    two = np.flatnonzero(~tinted[:-1] & ~tinted[1:])
    inside = np.flatnonzero(tinted[:two[0] if len(two) else len(tinted)])
    return int(inside[-1]) + 1 if len(inside) else 0


def _box_touches_edge(picture: np.ndarray, x: int, y: int, after: int | None = None, known: bool = False) -> bool:
    """Whether the box of the description whose dot is at (x, y) reaches near the frame's right or bottom edge: its right edge
    is where its colour ends along the row above the name, its bottom the lowest end of its colour down its left and right
    margins, where there is no text. The pointer can lie over one margin (in a box pushed up, over the left one; Mac
    recording, frame 624), never over both. Scenery that happens to have the box's colours makes the box look larger, so a box
    is taken to touch the edge rather than wrongly not to.

    The pointer's hand can also cut the row at the name short, so the box is never taken for narrower than boxes are. With the stats read
    (`known`) it is `NARROWEST` wide. Without them it is taken to be `WIDEST`, unless one of two rows ends where a box of `NARROWEST`
    does: the row at the name, when the box's colour does not stand again at the other width's right margin, as it would beyond a hand;
    or a row near the box's foot, which has no text either and is too far down for the same hand. Where the row at the name shows the
    box's colour farther than that, with the stats read or not, the farther end counts.

    The right margin is looked for where those widths put it, not where the colour ends, since scenery beside the name makes the box look
    wider than it is, and a hand can lie over the left margin. Where no margin shows a box as tall as boxes are (a light line behind
    the box can break them all) and the stats are not read, the box is taken to touch the edge.

    The descriptions reader gives the picture from its own area's corner on (`_to_the_picture_s_end`). That begins at the name's top, so
    it has no row above the name: there `after`, the first column right of what was read (the white line's end, or the name's), is
    given, and the right edge is where the colour ends along the name's top row from that column on, where only the box's margin is.
    It also begins at the box's left, `DOT_AT[0]` columns left of the dot, so the left margin's columns 6 and 4 left of the dot are
    outside it; there the left margin is measured 3 and 2 left of the dot instead, its first two columns, which on the edge-guard
    frames hold the box's tint from its top to its bottom as the outer columns do."""
    height, width = picture.shape[:2]
    wider = NEAR_TINT if extend.from_browser() else 0

    def end(line: np.ndarray) -> int:
        return _box_end(_tinted(line, wider))

    begins = x - DOT_AT[0]
    if after is None:
        row, start, left = max(0, y - 3), x, (x - 6, x - 4)
    else:
        row, start, left = y - DOT_AT[1], after, (x - 6, x - 4) if x - 6 >= 0 else (begins, begins + 1)
    first = start + end(picture[row, start:])
    below_hand = y + pointer.SIZE + FOOT
    box = NARROWEST
    if not known:
        foot = max([y + end(picture[y:, c]) for c in left if c >= 0], default=y) - FOOT
        again = _tinted(picture[row, begins + WIDEST - 6:begins + WIDEST - 3], wider).any()
        ends = [first] * (not again) + [x + end(picture[foot, x:])] * (foot >= below_hand)
        if not any(abs(one - begins - NARROWEST) <= 2 for one in ends):
            box = WIDEST
    margins = [c for c in (*left, *(begins + one - n for one in {NARROWEST, box} for n in (6, 4))) if 0 <= c < width]
    right, bottom = max(first, begins + box), max(y + end(picture[y:, c]) for c in margins)
    if not known and bottom - FOOT < below_hand:
        return True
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
    white (an improved item's is orange), another description's covered dot beside it, a box at the frame's edge, or the worn item's
    beside it there (the game may have pushed it away from the mouse), not exactly one row or slot under the mouse that shows a text, or a row that depends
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
    if _line_left(picture, x - DOT_AT[0] - BESIDE, y - DOT_AT[1]) is not None:
        return "another description beside it"
    if _box_touches_edge(picture, x, y):
        return "the box is at the frame's edge"
    if _worn_box_at_edge(picture, x, y, {at: _box_touches_edge(picture, *at) for at in ((left + a, top + b) for a, b in dots[1:])}):
        return "the worn item's box beside it is at the frame's edge"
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
                      values=[ValueDefinition("descriptions", announced=False), ValueDefinition("equipment_numbers", announced=False)], reasons=REASONS)
