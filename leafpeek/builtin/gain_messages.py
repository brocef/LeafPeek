"""The EXP, meso and item messages at the bottom right of the game (found on `gameplay-2026-12-03`).

The newest line is at the bottom and pushes the others up. All lines end at the same column. The letters are Arial at 12 pixels without smoothing, with a black
shadow one pixel down and right, and the whole line fades into the background. Blending can only make ink brighter than its own share of the colour, so ink is
looked for in a range, not in one colour.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from itertools import product

import numpy as np

from leafpeek.builtin.status_bar import MATCH, NEAR, _find, expected_place, find_above_black_bar
from leafpeek.engine.glyphs import SPACE, Font, Glyph, per_set
from leafpeek.extend import AreaSpec, Extension, PanelDefinition, PanelPlace, Reader, Reading, ValueDefinition
from leafpeek.tables import items

LINES, PITCH, ROWS, WIDTH = 6, 14, 11, 300
COLOURS = (np.array([32.0, 255.0, 255.0]), np.array([255.0, 255.0, 255.0]))  # yellow and white, as blue, green, red
PHRASES = {"exp": "You received EXP (+", "party_exp": "Bonus EXP for PARTY (+", "mesos": "You have gained mesos (+"}
ITEM = re.compile(r"(.+) x(\d+) earned\. \((\w+)\)")
FAINTEST = 0.45  # weaker lines are not read
FRESH = 0.85  # a line this strong, ending in a bracket, should have been read: it is told as unread
SLACK = 8  # how far ink may be from the range


@dataclass(frozen=True)
class GainLine:
    kind: str  # "exp", "party_exp", "mesos" or "item"
    amount: int  # or how many of the item
    item: str = ""  # the game shortens long names
    category: str = ""
    strength: float = 1.0  # 1 when new, falling to 0


class GainMessages(PanelDefinition):
    name = "gain_messages"
    areas = {"lines": AreaSpec(1064 - WIDTH, -208, WIDTH, PITCH * (LINES - 1) + ROWS + 1)}

    def locate(self, pixels: np.ndarray) -> PanelPlace | Reading:
        """The messages are as high above the status bar's badge at every size, and end near the right edge of the game's picture."""
        x, y = expected_place(pixels.shape)
        score, left, top = _find(pixels, "lv", x, y, NEAR)
        if score < MATCH:
            score, left, top = find_above_black_bar(pixels)
        if score < MATCH:
            return Reading.none("no_status_bar")
        return PanelPlace(_right_edge(pixels) + left - x - 1070, top)


def _right_edge(pixels: np.ndarray) -> int:
    """Where the game's picture ends. In full screen, a picture narrower than the screen has black bars left and right. The game's resolutions are 4:3, 16:10 and 16:9."""
    height, width = pixels.shape[:2]
    for shape in (4 / 3, 16 / 10, 16 / 9):
        end = (width + round(height * shape)) // 2
        if end < width - 8 and not (pixels[:, end + 4:] > 12).any() and not (pixels[:, :width - end - 4] > 12).any():
            return end
    return width


@per_set
def font() -> Font:
    """The letters with a space, and without the capital I, which looks exactly like a lowercase l."""
    letters = Font.load("names")
    letters.glyphs[" "] = Glyph(np.zeros((ROWS, 0), bool), 0, SPACE)
    letters.glyphs.pop("I", None)
    return letters


def with_capital_i(text: str) -> str | None:
    """The text with the capital I's that were read as l, which looks the same. None when a word could be either, such as "VI" and "Vl".
    Words are taken to begin with a capital, as the game's item names do."""
    words = re.split("([A-Za-z]+)", text)
    for i in range(1, len(words), 2):
        word = words[i]
        capitals = sum(c != "l" for c in word)
        if re.fullmatch("[A-Zl]+", word) and "l" in word and capitals != 1:
            words[i] = word.replace("l", "I")
        elif re.fullmatch("[A-Z]l+", word) and word != "All":
            return None
        elif word[0] == "l":
            words[i] = "I" + word[1:]
    return "".join(words)


MOST_READINGS = 256  # a name with more l's than this allows (8) is left to with_capital_i alone


def item_name(text: str, category: str | None) -> str | None:
    """The name a message (or a player shop's row) shows, with each l that could be a capital I tried both ways against the table
    of the game's items, in the category (any, when None), whole or shortened with "..." (`items.known`). The one reading the
    table has; None when it has several, since either could be wrong; and with_capital_i's guess when it has none, so that the
    helper can say the name is not in the table."""
    places = [i for i, c in enumerate(text) if c == "l"]
    if not places or 2 ** len(places) > MOST_READINGS:
        return with_capital_i(text)
    found = set()
    for capitals in product("lI", repeat=len(places)):
        letters = list(text)
        for place, letter in zip(places, capitals):
            letters[place] = letter
        if items.known(reading := "".join(letters), category):
            found.add(reading)
    if len(found) > 1:
        return None
    return found.pop() if found else with_capital_i(text)


def _shadow(ink: np.ndarray) -> np.ndarray:
    moved = np.zeros_like(ink)
    moved[1:, 1:] = ink[:-1, :-1]
    return moved & ~ink


@dataclass(frozen=True)
class _Layout:
    """Where a phrase with a number of digits must be."""

    kind: str
    digits: int
    ink: np.ndarray
    shadow: np.ndarray
    first_digit: int


@per_set
def _layouts() -> tuple[_Layout, ...]:
    """Each phrase's place for each number of digits. A phrase the font set cannot draw is left out, so its lines are not read."""
    found = []
    for kind, phrase in PHRASES.items():
        if not font().can_draw(phrase + ")0"):
            continue
        for digits in range(1, 8):
            first = WIDTH - font().advance(")") - digits * font().advance("0")
            ink = font().draw(phrase, width=WIDTH, start=first - font().advance(phrase)) | font().draw(")", width=WIDTH, start=WIDTH - font().advance(")"))
            found.append(_Layout(kind, digits, ink, _shadow(ink), first))
    return tuple(found)


@per_set
def _digits() -> dict[str, np.ndarray]:
    return {c: font().draw(c, width=font().advance(c), start=0) for c in "0123456789" if font().can_draw(c)}


def _in_range(pixels: np.ndarray, colour: np.ndarray, strength: float) -> np.ndarray:
    """Which pixels can be ink of this colour at this strength, whatever is behind it."""
    low = strength * colour
    return ((pixels >= low - SLACK) & (pixels <= low + (1 - strength) * 255 + SLACK)).all(axis=-1)


def _phrase(line: np.ndarray) -> GainLine | None:
    light = line[..., 1:].min(axis=-1)
    best = None
    for layout in _layouts():
        if light[layout.ink].mean() - light[layout.shadow].mean() < 50:  # most places hold no such phrase, and this is quick to see
            continue
        strength = min(1.0, np.percentile(light[layout.ink], 5) / 255)  # some of the ink is always on something dark
        for colour in COLOURS if strength >= FAINTEST else ():
            missing = 1 - _in_range(line[layout.ink], colour, strength).mean()
            if best is None or missing < best[0]:
                best = (missing, layout, colour, strength)
    if best is None or best[0] > 0.08:
        return None
    _, layout, colour, strength = best
    ink, amount, wide = _in_range(line, colour, strength), "", font().advance("0")
    for i in range(layout.digits):
        cell = ink[:, layout.first_digit + i * wide:layout.first_digit + (i + 1) * wide]
        costs = sorted((2 * int((d & ~cell).sum()) + int((cell & ~d).sum()), c) for c, d in _digits().items())
        if len(costs) < 10 or costs[0][0] > 6 or costs[1][0] - costs[0][0] < 3:  # a digit the font set lacks could be any
            return None
        amount += costs[0][1]
    return GainLine(layout.kind, int(amount), strength=float(strength))


def _item(line: np.ndarray) -> GainLine | None:
    """An item line, read letter by letter. Every pixel of its ink must be explained."""
    if not font().can_draw(")"):
        return None
    bracket = font().draw(")", width=WIDTH, start=WIDTH - font().advance(")"))
    top = line[bracket][:, 1:].min() / 255
    for colour in COLOURS if top >= FAINTEST else ():
        for lower in (0.0, 0.03, 0.06, 0.11):  # the bracket may be on something bright
            ink = _in_range(line, colour, top - lower)
            if not ink[bracket].all():
                continue
            start = _first_column(ink)
            if start is None:  # its beginning may be left of the area
                continue
            texts = font().texts(ink[:, start:], limit=2)
            if len(texts) == 1:
                if (found := ITEM.fullmatch(texts[0])) and (name := item_name(found[1], found[3])):
                    strength = np.percentile(line[:, start:][ink[:, start:]][:, 1:].min(axis=-1), 5) / 255
                    return GainLine("item", int(found[2]), name, found[3], float(strength))
    return None


def _unread(line: np.ndarray) -> bool:
    """Whether a line that was not read ends in a fresh bracket, as every message LeafPeek reads does: a message of another kind, or one
    it could not read."""
    if not font().can_draw(")"):
        return False
    bracket = font().draw(")", width=WIDTH, start=WIDTH - font().advance(")"))
    top = line[bracket][:, 1:].min() / 255
    return top >= FRESH and any(_in_range(line, colour, top)[bracket].all() and not _in_range(line, colour, top)[_shadow(bracket)].any() for colour in COLOURS)


def _first_column(ink: np.ndarray) -> int | None:
    """Where the text starts: after the last 8 empty columns in a row. None when the area's left edge comes first: the line may
    go on left of the area, and if it is cut there inside a word space (at most 7 empty columns), its last words would be read
    as the whole message. Every item line seen has its first ink at area column 93 or later."""
    filled = ink.any(axis=0)
    column, empty = WIDTH - 1, 0
    while column >= 0 and empty < 8:
        empty = 0 if filled[column] else empty + 1
        column -= 1
    return column + 1 if empty == 8 else None


class GainLines(Reader):
    name, panel, area, produces = "gain_lines", "gain_messages", "lines", ("gain_lines", "gain_unread")

    def read(self, area: np.ndarray) -> dict[str, Reading]:
        pixels = area.astype(float)
        lines = [pixels[top:top + ROWS] for top in range(PITCH * (LINES - 1), -1, -PITCH)]
        read = tuple(_phrase(line) or _item(line) for line in lines)
        unread = tuple(place for place, (line, found) in enumerate(zip(lines, read)) if found is None and _unread(line))
        return {"gain_lines": Reading.of(read), "gain_unread": Reading.of(unread)}


EXTENSION = Extension("gain_messages", panels=[GainMessages()], readers=[GainLines()], values=[ValueDefinition("gain_lines", announced=False), ValueDefinition("gain_unread", announced=False)])
