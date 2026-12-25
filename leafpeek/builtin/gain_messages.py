"""The EXP, meso and item messages at the bottom right of the game (found on `gameplay-2026-12-03`).

The newest line is at the bottom and pushes the others up. All lines end at the same column. The letters are Arial at 12 pixels without smoothing, with a black
shadow one pixel down and right, and the whole line fades into the background. Blending can only make ink brighter than its own share of the colour, so ink is
looked for in a range, not in one colour.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass, replace
from itertools import product

import numpy as np

from leafpeek.builtin.status_bar import MATCH, NEAR, _find, brightness, expected_place, find_above_black_bar
from leafpeek.engine.glyphs import SPACE, Font, Glyph, per_set
from leafpeek.extend import AreaSpec, Extension, PanelDefinition, PanelPlace, Reader, Reading, ValueDefinition, from_browser
from leafpeek.tables import items, straight

LINES, PITCH, ROWS, WIDTH = 6, 14, 11, 300
COLOURS = (np.array([32.0, 255.0, 255.0]), np.array([255.0, 255.0, 255.0]))  # yellow and white, as blue, green, red
PHRASES = {"exp": "You received EXP (+", "party_exp": "Bonus EXP for PARTY (+", "mesos": "You have gained mesos (+"}
ITEM = re.compile(r"(.+) x(\d+) earned\. \((\w+)\)")
FAINTEST = 0.45  # weaker lines are not read
FRESH = 0.85  # a line this strong, ending in a bracket, should have been read: it is told as unread
SLACK = 8  # how far ink may be from the range

# In a browser's pictures (`from_browser`) colour is kept only once per 2 x 2 block and spread into the pixels around it, while
# brightness is kept for every pixel. Measured on Chrome's pictures on Windows of a doubled interface, halved (2026-12-18, 240
# pictures): yellow ink at strength 0.88, about (28, 224, 224) in the game, came as blue 65 to 111, green 227 to 253 and red 195 to
# 243; white ink at 0.95 as blue 230 to 243. So ink is taken by brightness (BT.709), and yellow told from white by blue alone.
BROWSER_SLACK = 12  # how far ink's brightness may be from the range
BLUE_GAP = 60  # yellow ink's blue is at least this far below its brightness; white ink's is nearer


@dataclass(frozen=True)
class GainLine:
    kind: str  # "exp", "party_exp", "mesos" or "item"
    amount: int  # or how many of the item
    item: str = ""  # the game shortens long names
    category: str = ""
    strength: float = 1.0  # 1 when new, falling to 0
    drawn: bool = False  # an item found by drawing a whole known name (`_item_drawn`), not read letter by letter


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

    def _in_a_part(self, pixels: np.ndarray, found: PanelPlace) -> list[PanelPlace]:
        """One for each column where the game's picture can end: in a part, a column can be black because it was not sent."""
        (height, width), taken = pixels.shape[:2], _right_edge(pixels)
        return [replace(found, x=found.x - taken + end) for end in (*_ends_before_bars(height, width), width)]


def _ends_before_bars(height: int, width: int) -> list[int]:
    """Where the game's picture can end when it is narrower than the screen. The game's resolutions are 4:3, 16:10 and 16:9."""
    return [end for shape in (4 / 3, 16 / 10, 16 / 9) if (end := (width + round(height * shape)) // 2) < width - 8]


def _right_edge(pixels: np.ndarray) -> int:
    """Where the game's picture ends. In full screen, a picture narrower than the screen has black bars left and right."""
    height, width = pixels.shape[:2]
    for end in _ends_before_bars(height, width):
        if not (pixels[:, end + 4:] > 12).any() and not (pixels[:, :width - end - 4] > 12).any():
            return end
    return width


@per_set
def font() -> Font:
    """The letters with a space, and without the capital I, which looks exactly like a lowercase l."""
    letters = Font.load("names")
    letters.glyphs[" "] = Glyph(np.zeros((ROWS, 0), bool), 0, SPACE)
    letters.glyphs.pop("I", None)
    return letters


def with_curly(letters: Font) -> Font:
    """The letters with the curly apostrophe in the straight one's place. In the shops' rows and in a description's name it has the same ink and
    one more empty column after it (seen on Windows, "Zelya's Golden Statue"; Arial at 12 pixels moves on by 3 columns for it, and by 2 for the
    straight one)."""
    letters = Font(letters.glyphs)
    if "'" in letters.glyphs:
        letters.glyphs["'"] = replace(letters.glyphs["'"], after=letters.glyphs["'"].after + 1)
    return letters


@per_set
def _curly() -> Font:
    return with_curly(font())


def shop_texts(ink: np.ndarray, start: int | None = None, limit: int = 2) -> list[str]:
    """The texts of a shop's line (`Font.texts`). Where the letters read nothing, its apostrophes may be curly ones; they are given as straight ones,
    the form in which names are looked up (`leafpeek.tables.straight`)."""
    return font().texts(ink, start=start, limit=limit) or _curly().texts(ink, start=start, limit=limit)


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
    """The name a message (or a shop's row) shows, with each l that could be a capital I tried both ways against the table
    of the game's items, in the category (any, when None), whole or shortened with "..." (`items.known`). The one reading the
    table has; None when it has several, since either could be wrong; and with_capital_i's guess when it has none, so that the
    helper can say the name is not in the table."""
    found = _known_readings(text, category)
    if len(found) > 1:
        return None
    return found.pop() if found else with_capital_i(text)


def _known_readings(text: str, category: str | None) -> set[str]:
    """The names the table has among those the text can be, with each l an l or a capital I. With more l's than `MOST_READINGS` allows,
    only with_capital_i's guess is tried."""
    places = [i for i, c in enumerate(text) if c == "l"]
    if 2 ** len(places) > MOST_READINGS:
        guess = with_capital_i(text)
        return {guess} if guess and items.known(guess, category) else set()
    found = set()
    for capitals in product("lI", repeat=len(places)):
        letters = list(text)
        for place, letter in zip(places, capitals):
            letters[place] = letter
        if items.known(reading := "".join(letters), category):
            found.add(reading)
    return found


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
def _brighter() -> np.ndarray:
    """One row for each of `_layouts`: multiplied with a line's brightness, pixel by pixel, it gives how much brighter the phrase's ink is than its shadow."""
    shares = [layout.ink / layout.ink.sum() - layout.shadow / layout.shadow.sum() for layout in _layouts()]
    return np.array(shares).reshape(len(shares), ROWS * WIDTH)


@per_set
def _digits() -> dict[str, np.ndarray]:
    return {c: font().draw(c, width=font().advance(c), start=0) for c in "0123456789" if font().can_draw(c)}


def _in_range(pixels: np.ndarray, colour: np.ndarray, strength: float) -> np.ndarray:
    """Which pixels can be ink of this colour at this strength, whatever is behind it."""
    if from_browser():
        return _in_range_browser(pixels, colour, strength)
    low = strength * colour
    return ((pixels >= low - SLACK) & (pixels <= low + (1 - strength) * 255 + SLACK)).all(axis=-1)


def _in_range_browser(pixels: np.ndarray, colour: np.ndarray, strength: float) -> np.ndarray:
    """`_in_range` for a browser's pictures: brightness near the colour's at this strength, and blue far below it for yellow."""
    light = brightness(pixels)
    low = strength * float(brightness(colour))
    ink = (light >= low - BROWSER_SLACK) & (light <= low + (1 - strength) * 255 + BROWSER_SLACK)
    blue = pixels[..., 0]
    return ink & (blue <= light - BLUE_GAP if colour[0] < colour[1] / 2 else blue > light - BLUE_GAP)


@per_set
def _apart() -> dict[str, tuple[np.ndarray, np.ndarray, np.ndarray]]:
    """For each digit, each other one: the pixels that only one of the two has, how many they are, and the other one's ink."""
    digits = _digits()
    found = {}
    for digit, ink in digits.items():
        others = np.array([other for c, other in digits.items() if c != digit])
        differ = others ^ ink
        found[digit] = differ, differ.sum(axis=(1, 2)), others
    return found


DARKER = 40  # how much darker than ink at the line's strength a pixel may be and still look like ink: the strength is an estimate, often too high
SHADOW = 0.3  # ink is brighter than its shadow by at least this share of its brightness
FOR_ANOTHER = 0.8  # a digit is refused when this share of the pixels in which it differs from another one speaks for that one


def _could_be_another(line: np.ndarray, columns: slice, digit: str, low: float) -> bool:
    """Whether the digit read in these columns could be another one, by brightness and shadow alone. `low` is how bright the line's ink is
    at least. What is behind a line can change the colour of its ink, most of all in a browser's pictures, and then the ink left over
    can be that of a smaller digit: an 8 without its left side is a 3. Such ink is still bright and has its shadow.

    Of 96,000 lines drawn over recorded ground and read in 1,429,000 pictures of them, 378 gave a wrong number, nearly always a 3 for an 8, and
    6 with this check; about 1 right line in 1,000 is refused, and none of the 4,621 recorded ones (2026-12-19)."""
    light = brightness(line[:, columns])
    looks = np.zeros(light.shape, bool)
    looks[:-1, :-1] = (light[:-1, :-1] >= low - DARKER) & (light[:-1, :-1] - light[1:, 1:] >= SHADOW * low)
    differ, many, others = _apart()[digit]
    return bool((((looks == others) & differ).sum(axis=(1, 2)) >= FOR_ANOTHER * many).any())


BRIGHTER = 50  # how much brighter than its shadow a phrase's ink is at least


def _phrase(line: np.ndarray) -> GainLine | None:
    light = line[..., 1:].min(axis=-1)
    best = None
    # One multiplication asks all the phrases at once. Its sums can differ from the exact ones below in their last digits, so it only rules out
    # what is clearly under their limit, and they still decide.
    for layout, brighter in zip(_layouts(), (_brighter() @ light.reshape(-1)).tolist()):
        if brighter < BRIGHTER - 1:
            continue
        if light[layout.ink].mean() - light[layout.shadow].mean() < BRIGHTER:  # most places hold no such phrase, and this is quick to see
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
        if _could_be_another(line, slice(layout.first_digit + i * wide, layout.first_digit + (i + 1) * wide), costs[0][1], strength * float(brightness(colour))):
            return None
        amount += costs[0][1]
    return GainLine(layout.kind, int(amount), strength=float(strength))


MOST_LIT = 3  # the most pixels a name may have gained from what is behind it
# How much brighter than a shadow can be at the line's strength a pixel must be to be no shadow. The strength is an estimate: of the 487
# item lines read right in the recordings none is over by more than 30, and the two with a wrong letter are by 60 and 205 (2026-12-19).
NO_SHADOW = 30


def _made_from(line: np.ndarray, text: str, strength: float) -> list[list[tuple[str, int]]]:
    """For each letter of the whole line `text`, the letters that something bright behind it made it from, each with how many pixels were
    added (`Font.lit_from`). Ink casts a shadow and light does not, so only a letter that lacks the shadow of its added ink has any."""
    pen = WIDTH - font().advance(text)
    shadow, brightest = _shadow(font().draw(text, width=WIDTH, start=pen)), (1 - strength) * 255 + NO_SHADOW
    made_from = []
    for letter in text:
        ways = []
        for other, added in font().lit_from(letter):
            new = font().draw(letter, width=WIDTH, start=pen) & ~font().draw(other, width=WIDTH, start=pen)
            cast = np.zeros_like(new)  # where the added ink alone casts a shadow
            cast[1:, 1:] = new[:-1, :-1]
            if (line[cast & shadow] > brightest).any():
                ways.append((other, added))
        made_from.append(ways)
        pen += font().advance(letter)
    return made_from


def _put_right(line: np.ndarray, text: str, name: str, category: str, strength: float) -> str | None:
    """The one known name that a name no item has really shows, or None. Something bright behind a letter can make it look like another:
    an i whose gap below the dot is lit up is an l, and "Orange Potion" was read "Orange Potlon". Only a letter that lacks the shadow of
    its added ink is tried as the letters it could have been made from (`_made_from`). `text` is the whole line as read, beginning with `name`,
    its capital I's still as l's."""
    could_be = [[(other, added) for other, added in ways if added <= MOST_LIT] for ways in _made_from(line, text, strength)[:len(name)]]

    def tries(i: int, left: int) -> Iterator[str]:
        if i == len(name):
            yield ""
            return
        for letter, added in ((name[i], 0), *could_be[i]):
            if added <= left:
                yield from (letter + rest for rest in tries(i + 1, left - added))

    found = set().union(*(_known_readings(each, category) for each in tries(0, MOST_LIT))) if any(could_be) else set()
    return found.pop() if len(found) == 1 else None


def _letters(text: str) -> str:
    """The text as it is drawn: a capital I as an l, a curly apostrophe as a straight one."""
    return straight(text).replace("I", "l")


def _one_letter(one: str, other: str) -> bool:
    """Whether two readings of a letter can be of the same one: equal, or both made from one letter by something bright behind it."""
    return one == other or not {one, *(c for c, _ in font().lit_from(one))}.isdisjoint((other, *(c for c, _ in font().lit_from(other))))


def alike(one: GainLine, other: GainLine) -> bool:
    """Whether two readings of item lines can be of one message, by their names and categories: equal, one a shortened form of the other, or,
    when the tables lack one of them, with letters that something bright behind them changed. Two known names that differ are two items,
    even when they differ in one letter. The letters are those of the font set in use."""
    if (one.item, one.category) == (other.item, other.category):
        return True
    misread = not (items.known(one.item, one.category) and items.known(other.item, other.category))

    def same(a: str, b: str) -> bool:
        return a == b or misread and len(a) == len(b) and all(map(_one_letter, a, b))

    a, b = _letters(one.item), _letters(other.item)
    ends = [len(text) - 3 for text in (a, b) if text.endswith("...")]
    if ends:  # shortened: only the letters both show are compared
        shown = min(ends)
        if min(len(a.removesuffix("...")), len(b.removesuffix("..."))) < shown:  # the whole name is shorter than the shortened one
            return False
        a, b = a[:shown], b[:shown]
    return same(a, b) and same(_letters(one.category), _letters(other.category))


SHORT = (70, 105)  # how wide a shortened name with its "..." may be; the two seen were 85 and 86 columns before the "..."
MOST_THERE = 0.5  # a longer name's beginning is taken as there when this share of its lower right edge is brighter than its shadow
FAINT = 0.15  # by at least this share of the line's strength: a see-through window of the game leaves about 0.3 of it, a solid one nothing


@per_set(maxsize=1024)
def _longer(name: str, category: str) -> tuple[str, ...]:
    """The ways the game can show the category's names, whole or shortened, that end with a space and `name`: "Blue Snail Shell" for
    "Snail Shell". All as they are drawn (`_letters`), `name` too."""
    found, stem = set(), name.removesuffix("...")
    for whole in map(_letters, items.names(category)):
        if whole.endswith(" " + name):
            found.add(whole)
        if stem != name:
            found.update(whole[:at.end()] + "..." for at in re.finditer(" " + re.escape(stem), whole) if at.end() < len(whole))
    return tuple(sorted(text for text in found if font().can_draw(text)
                        and (not text.endswith("...") or SHORT[0] <= font().advance(text) <= SHORT[1])))


def _there(line: np.ndarray, text: str, longer: str, strength: float) -> bool:
    """Whether the line can say `longer`, which ends with `text`, both whole lines: at least MOST_THERE of the lower right edge of its extra
    letters is brighter by FAINT than the pixel below and to the right, as ink is beside its shadow, also under a see-through window. False
    when it is wider than the area, as the game shortens such a name."""
    pen = WIDTH - font().advance(longer)
    if pen < 8:  # no room for the empty columns a line begins after (`_first_column`)
        return False
    ink = font().draw(longer, width=WIDTH, start=pen)
    edge = ink & ~font().draw(text, width=WIDTH, start=WIDTH - font().advance(text))
    edge[:-1, :-1] &= ~ink[1:, 1:]
    edge[-1], edge[:, -1] = False, False  # their shadow is outside the line
    light = line.min(axis=-1)
    drop = np.zeros_like(light)
    drop[:-1, :-1] = light[:-1, :-1] - light[1:, 1:]
    return bool(edge.any() and (drop[edge] >= FAINT * 255 * strength).mean() >= MOST_THERE)


def _doubtful(line: np.ndarray, name: str, rest: str, digits: int, category: str, strength: float, proved: bool) -> bool:
    """Whether a line read with a name that the tables have could really say something else. `rest` is the line after the name, with the
    count in its first 2 + `digits` characters. Such a line counts as not read, since one reading is enough for `Gains`. It is, when

    - a letter of the name or a digit of the count was made by something bright behind it, such as an 8 from a 3 (the name's letters
      are not asked about when it is `proved`: put right, as the only known name that fits);
    - a shortened name is not as wide as the game cuts names, so its beginning is lost; or
    - a longer name that ends with this one can be there: where the last bracket is on something bright, the strength comes out too high,
      and the beginning of a name on darker ground is then too dark to be ink ("Blue Snail Shell" read as "Snail Shell").

    On the recordings no reading is doubtful. Of 33,278 lines drawn over recorded ground, 37 were read with a wrong known name, all of them
    doubtful, and 0.4 % of the right ones are doubtful too (2026-12-19)."""
    name = _letters(name)
    if name.endswith("...") and not SHORT[0] <= font().advance(name) <= SHORT[1]:
        return True
    if any(_made_from(line, name + rest, strength)[len(name) if proved else 0:len(name) + 2 + digits]):
        return True
    return any(_there(line, name + rest, longer + rest, strength) for longer in _longer(name, category))


def _item(line: np.ndarray) -> GainLine | None:
    """An item line, read letter by letter. Every pixel of its ink must be explained. A name that no item has is put right when a letter
    of it turns out to be a smaller one with something bright behind it (`_put_right`), and is otherwise given as it is. A line with a
    known name that could really say something else is not read (`_doubtful`). When no text is found, as over pale ground, whose colour
    passes as ink, the line is tried by its shadows (`_item_by_shadow`)."""
    if not font().can_draw(")"):
        return None
    bracket = font().draw(")", width=WIDTH, start=WIDTH - font().advance(")"))
    top = line[bracket][:, 1:].min() / 255
    for colour in COLOURS if top >= FAINTEST else ():
        for lower in (0.0, 0.03, 0.06, 0.11):  # the bracket may be on something bright
            if not _in_range(line[bracket], colour, top - lower).all():  # of the bracket alone first: most places hold no message
                continue
            ink = _in_range(line, colour, top - lower)
            start = _first_column(ink)
            if start is None:  # its beginning may be left of the area
                continue
            texts = font().texts(ink[:, start:], limit=2)
            if len(texts) == 1:
                if (found := ITEM.fullmatch(texts[0])) and (name := item_name(found[1], found[3])):
                    put_right = None if items.known(name, found[3]) else _put_right(line, texts[0], found[1], found[3], top - lower)
                    name = put_right or name
                    if items.known(name, found[3]) and _doubtful(line, name, texts[0][found.end(1):], len(found[2]), found[3], top - lower,
                                                                 proved=put_right is not None):
                        return None
                    strength = np.percentile(line[:, start:][ink[:, start:]][:, 1:].min(axis=-1), 5) / 255
                    return GainLine("item", int(found[2]), name, found[3], float(strength))
    return _item_by_shadow(line)


SHARP = 0.7  # a pixel of ink's colour is letter-like when it is this share of the line's strength brighter than the pixel down-right of it


def _item_by_shadow(line: np.ndarray) -> GainLine | None:
    """The second try for a line of LeafPeek's own capture that could not be taken apart by colour: over almost white ground the ground
    passes as ink, but only ink casts a shadow. The line is read by drawing, as in a browser's pictures (`_item_drawn`), and then has to
    say exactly that (`_says`), since a name is told at its first reading. A name that ends a longer known one ("Leaf" of "Maple Leaf") is
    never read here: a window over its beginning can look just like ground."""
    bracket = font().draw(")", width=WIDTH, start=WIDTH - font().advance(")"))
    if _cast(line, bracket) < FAINTEST:  # most places hold no message, and this is quick to see
        return None
    found = _item_drawn(line)
    if found is None:
        return None
    name, rest = _letters(found.item), f" x{found.amount} earned. ({found.category})"
    strength = _says(line, name, rest)
    if strength is None or _longer(name, found.category) or _doubtful(line, name, rest, len(str(found.amount)), found.category, strength, proved=False):
        return None
    return replace(found, strength=strength)


def _cast(line: np.ndarray, ink: np.ndarray) -> float:
    """The strength of this ink, judged by how much brighter it is than its own shadow: what is behind a line adds about the same to both."""
    rows, columns = np.nonzero(ink[:-1, :-1] & ~ink[1:, 1:])
    light = line[..., 1:].min(axis=-1)
    return min(1.0, float(np.median(light[rows, columns] - light[rows + 1, columns + 1])) / 255)


def _says(line: np.ndarray, name: str, rest: str) -> float | None:
    """The strength at which a line says exactly `name` and `rest`, the rest of the line from its count on, or None. All of the text's ink
    must have the colour, and the columns of the name and the count may hold nothing else that looks like ink beside its shadow: that would
    be another letter, such as the g of a name the tables lack where the known one has an a."""
    text, pen = name + rest, WIDTH - font().advance(name + rest)
    ink = font().draw(text, width=WIDTH, start=pen)
    strength = _cast(line, ink)
    light = line[..., 1:].min(axis=-1)
    sharp = np.zeros_like(ink)
    sharp[:-1, :-1] = light[:-1, :-1] - light[1:, 1:] >= SHARP * strength * 255
    shown = slice(int(np.flatnonzero(ink.any(axis=0))[0]), WIDTH - font().advance(rest[rest.index(" earned"):]))
    for colour in COLOURS:
        passes = _in_range(line, colour, strength)
        if passes[ink].all() and not (passes & sharp & ~ink)[:, shown].any():
            return strength
    return None


# Item lines in a browser's pictures are read by drawing what could be there and asking whether it fits, not letter by letter: pale
# ground behind a name passes any white rule loose enough for a browser's ink, so the text cannot be taken apart (2026-12-18).
CATEGORIES = ("Equip", "Use", "Setup", "Etc", "Cash")
MOST_ITEMS = 999  # the largest count tried
LEAD = 4  # how many fewer pixels the count read must differ by than any other count
EXTRA = 14  # letter-like pixels in a drawing's columns that may not be its ink: on 240 pictures 10 read 38 item lines, 14 and 20 read 45, none wrongly
BEGINS = 3  # a name's first ink is letter-like within this many columns of where it begins
CLEARLY_ABSENT = 0.5  # a longer name's hidden beginning is taken as absent only when less of its ink than this is bright


PAD = 4  # columns drawn on each side of a text: a letter's ink can reach past its advance


@dataclass(frozen=True)
class _Drawing:
    """A text drawn with its pen starting at column PAD. Placed with its pen at column `pen` of a line, its column c is the line's
    column pen - PAD + c."""

    text: str  # as the game shows it, with "..." when shortened
    advance: int
    ink: np.ndarray
    edge: np.ndarray  # its ink whose down-right neighbour is not ink
    first: int  # its first and last columns with ink
    last: int


@per_set(maxsize=4096)
def _drawing(text: str) -> _Drawing | None:
    """The text drawn as the letters can, a capital I as an l and a curly apostrophe as a straight one; None when they cannot
    draw it."""
    letters = straight(text).replace("I", "l")
    if not font().can_draw(letters):
        return None
    advance = font().advance(letters)
    ink = font().draw(letters, width=advance + 2 * PAD, start=PAD)
    below = np.zeros_like(ink)
    below[:-1, :-1] = ink[1:, 1:]
    filled = np.flatnonzero(ink.any(axis=0))
    return _Drawing(text, advance, ink, ink & ~below, int(filled[0]), int(filled[-1]))


@dataclass(frozen=True)
class _Counts:
    """" x1" to " x999" (index 0 is " x1"), each drawn ending at the same column of one window, so that all can be compared with
    the line at once. The window's column `widest + PAD` is where every count ends (the pen of the ending)."""

    drawings: tuple[_Drawing, ...]
    amounts: np.ndarray
    ink: np.ndarray  # (count, ROWS, widest + 2 * PAD)
    own: np.ndarray  # (count, widest + 2 * PAD): the columns from the count's pen on, its space included
    widest: int


@per_set
def _counts() -> _Counts | None:
    drawn = [(n, d) for n in range(1, MOST_ITEMS + 1) if (d := _drawing(f" x{n}")) is not None]
    if not drawn:
        return None
    widest = max(d.advance for _, d in drawn)
    ink = np.zeros((len(drawn), ROWS, widest + 2 * PAD), bool)
    own = np.zeros((len(drawn), widest + 2 * PAD), bool)
    for i, (_, d) in enumerate(drawn):
        start = widest - d.advance  # where its drawing's column 0 goes
        ink[i, :, start:start + d.ink.shape[1]] = d.ink
        own[i, start + PAD:] = True
    return _Counts(tuple(d for _, d in drawn), np.array([n for n, _ in drawn]), ink, own, widest)


def _count(lit: _Lit, end_pen: int) -> tuple[int, _Drawing] | None:
    """The count ending at `end_pen`: the one whose drawing differs from the line in the fewest pixels (its ink that is not bright,
    and letter-like pixels from its pen on that are not its ink), LEAD fewer than any other, and that fits. A 3 also fits an 8, and
    a 0 a 3, so fitting alone cannot choose."""
    counts = _counts()
    if counts is None or end_pen - counts.widest - PAD < 0 or end_pen + PAD > WIDTH:
        return None
    left = end_pen - counts.widest - PAD
    columns = slice(left, end_pen + PAD)
    bright, letter = lit.bright[:, columns], lit.letter[:, columns]
    differ = ((counts.ink & ~bright).sum(axis=(1, 2))
              + (letter[None] & ~counts.ink & counts.own[:, None, :]).sum(axis=(1, 2)))
    best, second = np.argsort(differ, kind="stable")[:2]
    drawing = counts.drawings[best]
    if differ[second] - differ[best] < LEAD or not _fits(lit, drawing, end_pen - drawing.advance):
        return None
    return int(counts.amounts[best]), drawing


@per_set
def _endings() -> dict[str, _Drawing]:
    """Each category's " earned. (Category)"."""
    return {category: end for category in CATEGORIES if (end := _drawing(f" earned. ({category})")) is not None}


@dataclass(frozen=True)
class _Names:
    shown: tuple[str, ...]  # every way the category's names can be shown, whole and shortened
    reach: np.ndarray  # for each, how far left of its pen's end its first ink is
    longer: dict[str, tuple[str, ...]]  # for each shown text, the others that end with a space and it ("Blue Axe" for "Axe")


@per_set
def _names(category: str) -> _Names:
    """The category's names as the game can show them. Made the first time a line of the category is seen, so nothing is drawn here: Equip
    has 16,000 shown forms, and only those that begin where a line does are ever drawn. A beginning hidden behind something would leave a
    longer name that ends with a space and a shorter one looking like the shorter one, so those are kept too."""
    glyphs, dots = font().glyphs, font().advance("...") if font().can_draw(".") else None
    shown: dict[str, int] = {}
    for name in items.names(category):
        ends, letters = [0], straight(name).replace("I", "l")  # where the pen is after each letter, up to the first that cannot be drawn
        for letter in letters:
            if letter != " " and letter not in glyphs:
                break
            ends.append(ends[-1] + font().advance(letter))
        first = glyphs[letters[0]].before if len(ends) > 1 else 0  # the column of the first ink
        if len(ends) > len(letters) and name not in shown:
            shown[name] = ends[-1] - first
        for cut in range(3, len(name)) if dots is not None else ():
            stem = name[:cut].rstrip()
            if len(stem) < len(ends) and SHORT[0] <= ends[len(stem)] + dots <= SHORT[1] and stem + "..." not in shown:
                shown[stem + "..."] = ends[len(stem)] + dots - first
    longer: dict[str, list[str]] = {}
    for text in shown:
        for space in (i for i, c in enumerate(text) if c == " "):
            if text[space + 1:] in shown:
                longer.setdefault(text[space + 1:], []).append(text)
    return _Names(tuple(shown), np.array(list(shown.values()), int), {text: tuple(found) for text, found in longer.items()})


@dataclass(frozen=True)
class _Lit:
    """What a line looks like to the drawings: which pixels are bright, which have their shadow, and which are both (letter-like)."""

    bright: np.ndarray
    shaded: np.ndarray
    letter: np.ndarray


def _lit(line: np.ndarray, low: float) -> _Lit:
    light = brightness(line)
    drop = np.zeros_like(light)
    drop[:-1, :-1] = light[:-1, :-1] - light[1:, 1:]
    bright, shaded = light >= low - 20, drop >= 0.3 * low
    return _Lit(bright, shaded, bright & shaded)


def _fits(lit: _Lit, drawing: _Drawing, pen: int) -> bool:
    """Whether the drawing with its pen at `pen` explains the columns its ink covers: 90 % of its ink bright, 85 % of its lower
    right edge with the shadow, and at most EXTRA letter-like pixels there that are not its ink."""
    left, right = pen - PAD + drawing.first, pen - PAD + drawing.last + 1
    if left < 0 or right > WIDTH:
        return False
    ink, edge = drawing.ink[:, drawing.first:drawing.last + 1], drawing.edge[:, drawing.first:drawing.last + 1].copy()
    edge[ROWS - 1] = False  # the bottom row's shadow is outside the line
    if right == WIDTH:
        edge[:, -1] = False
    columns = slice(left, right)
    return (lit.bright[:, columns][ink].mean() >= 0.90 and edge.any() and lit.shaded[:, columns][edge].mean() >= 0.85
            and int((lit.letter[:, columns] & ~ink).sum()) <= EXTRA)


def _clearly_absent(lit: _Lit, other: _Drawing, drawing: _Drawing, count_pen: int) -> bool:
    """Whether a longer name that ends with a space and `drawing`'s text ("Blue Axe" for "Axe") is clearly not there: the part of it
    left of where `drawing` begins is inside the line and less than CLEARLY_ABSENT of its ink is bright. Something covering that
    beginning would leave the shorter name looking whole."""
    start = count_pen - other.advance - PAD + other.first  # the line's column of the longer name's first ink
    split = other.advance - drawing.advance + drawing.first  # the column of `other` where `drawing`'s first ink is
    beginning = other.ink[:, other.first:max(other.first, split)]
    if not beginning.any() or start < 0:  # a beginning left of the line could be anything
        return False
    return bool(lit.bright[:, start:start + beginning.shape[1]][beginning].mean() < CLEARLY_ABSENT)


def _the_one(named: list[_Drawing], category: str) -> _Drawing | None:
    """The drawing a line is read as, from all those of the category's names that fit it. Several can fit and still be one item: the
    dots of "Blue Seraph..." lie inside the "is" of "Blue Seraphis". Then it is the whole name, when each of them is that same item by
    the rule that names a shortened one (`items.identify`). None when any could be another: "Bloody Mant..." is also Bloody Mantis Pants."""
    if len(named) < 2:
        return named[0] if named else None
    item, *others = (items.identify(drawing.text, category) for drawing in named)
    if item is None or any(other != item for other in others):
        return None
    return next((drawing for drawing in named if drawing.text == item.name), None)


def _item_drawn(line: np.ndarray) -> GainLine | None:
    """An item line in a browser's picture, found by drawing: the ending " earned. (Category)", then the count " xN" that differs
    least (`_count`), then the category's names, whole or shortened, with nothing letter-like in the 8 columns left of them: one that fits, or several
    that are all one item (`_the_one`). Unread when any step finds none or several, and when a longer name that ends with one that fits could be there
    with its beginning hidden."""
    if not font().can_draw(")"):
        return None
    bracket = font().draw(")", width=WIDTH, start=WIDTH - font().advance(")"))
    if line[bracket][:, 1:].min() / 255 < FAINTEST:
        return None
    low = float(np.percentile(brightness(line)[bracket], 10))  # the line's own brightness, from its last bracket
    lit = _lit(line, low)
    for category, end in _endings().items():
        end_pen = WIDTH - end.advance
        if not _fits(lit, end, end_pen):
            continue
        found = _count(lit, end_pen)
        if found is None:
            return None
        amount, count = found
        count_pen = end_pen - count.advance
        names = _names(category)
        free = np.zeros(WIDTH + 1, bool)  # columns with 8 columns free of anything letter-like left of them, where a name can begin
        letters = np.flatnonzero(lit.letter.any(axis=0))
        for column in range(8, WIDTH + 1):
            free[column] = not ((letters >= column - 8) & (letters < column)).any()
        letters_near = np.lib.stride_tricks.sliding_window_view(np.pad(lit.letter.any(axis=0), (0, BEGINS - 1)), BEGINS).any(axis=1)
        begins = np.zeros(WIDTH + 1, bool)  # where a name can begin: letter-like there or in the next BEGINS - 1 columns, none in the 8 before
        begins[:WIDTH] = free[:WIDTH] & letters_near
        lefts = count_pen - names.reach
        candidates = np.flatnonzero((lefts >= 8) & begins[np.clip(lefts, 0, WIDTH)])
        named = [shown for i in candidates if _fits(lit, shown := _drawing(names.shown[i]), count_pen - shown.advance)]
        drawing = _the_one(named, category)
        if drawing is None:
            return None
        if any(not _clearly_absent(lit, _drawing(other), shown, count_pen) for shown in named for other in names.longer.get(shown.text, ())):
            return None
        ink = np.zeros((ROWS, WIDTH + 2 * PAD), bool)  # with PAD columns on each side
        for d, pen in ((drawing, count_pen - drawing.advance), (count, count_pen), (end, end_pen)):
            ink[:, pen:pen + d.ink.shape[1]] |= d.ink
        ink = ink[:, PAD:PAD + WIDTH]
        strength = min(1.0, np.percentile(line[ink][:, 1:].min(axis=-1), 5) / 255)
        return GainLine("item", amount, drawing.text, category, float(strength), drawn=True)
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
        items_from = _item_drawn if from_browser() else _item
        read = tuple(_phrase(line) or items_from(line) for line in lines)
        unread = tuple(place for place, (line, found) in enumerate(zip(lines, read)) if found is None and _unread(line))
        return {"gain_lines": Reading.of(read), "gain_unread": Reading.of(unread)}


EXTENSION = Extension("gain_messages", panels=[GainMessages()], readers=[GainLines()], values=[ValueDefinition("gain_lines", announced=False), ValueDefinition("gain_unread", announced=False)])
