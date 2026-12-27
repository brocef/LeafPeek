"""What does not read, said by the Debugger: an outline at each part's place, a line beside it, and the same line in the panel with all that is known. The parts
come from `State.unread` (docs/plugins.md, "Parts that do not read"), each picture's as they are, without the waiting times of the Market Analyzer's "Under the mouse".

- **A line** says the part, the reason and how far the reading came in plain words, and behind them the reader's own words in brackets, by which the code is found.
  The words say what the reader saw where it gives that code, and no more: `tests/test_debugger_unread.py` has a picture for each.
- **Parts of one kind that fail for one reason are one line,** which names each of them. Every one keeps its outline.
- **On the game** the lines stand beside the open boxes, or beside the shop's window, and never over the item details or over a line that is there already (`free`).
  Nor do they lie over the other texts that the Debugger draws in that picture (`taken`), such as HP or a row's number.
  A line that cannot stand level with its part has a letter, which stands at the part's height too. At most `MOST_LABELS` lines are drawn for one reader,
  and the last one says how many more the panel has.
- **Without room** a line is shortened before it changes sides, and left out where even that does not fit. A row of a shop then has its number alone, another part its letter,
  and where these would lie over something too, the outline stands alone.
- **The panel** has every line. A card that is too short for them says itself how many more there are.
- **A reader of others** can say anything that it declares. What cannot be drawn is left out and counted, since the host refuses a drawing that is too large as a whole.

What the Market Analyzer knows of a hover, such as which row it belongs to, is not said here: only what the reader says.

Work item: 2026-12-23-leafpeek-says-what-it-is-reading-now-and-exactly-which-part-of-it-cannot-be-read-and-why-on-the-web-page-and, its spec's section 4."""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from functools import lru_cache
from itertools import product
from string import ascii_lowercase
from typing import Any

from leafpeek.builtin.descriptions import ABOVE_NAME, LAST_LINE, PITCH, WIDEST, WIDTH
from leafpeek.host.ui_parts import FARTHEST
from leafpeek.plugin import Box, Row, State, Text, Unread

MOST_LABELS = 6  # lines on the game for one reader
MOST_OUTLINES = 60  # of one line
MOST_DRAWN = 400  # outlines of all lines
MOST_LETTERS = 9_000  # of all lines, on the game and in the panel; the host takes 20,000 in a whole drawing
MOST_NAMED = 6  # different values of one fact in one line
LONGEST_FACT, LONGEST_WORDS, LONGEST_LINE = 40, 360, 480  # letters; the host takes 500 in one text
SHORTEST = 24  # letters: a line cut to fewer says nothing
# How wide a label is, for its size, since a plugin cannot measure a text. Each letter's width is at least that of the Mac's font at 15 pixels; Windows' font is narrower
# (tests/test_canvas_widths.py). Below 15 pixels the font is set wider, by `SMALLER` a letter for each pixel. `OTHER` is any other letter's width, `SIDES` the label's two sides.
LETTERS = {letter: width for width, letters in (
    (0.28, " ijl|"), (0.32, "',./:;I\\"), (0.36, "!"), (0.40, "()[]ft{}"), (0.44, "r"), (0.48, "*-"), (0.52, '"`'), (0.56, "?_acsvxyz"), (0.60, "EFJLehknou"),
    (0.65, "#$+0123456789<=>Tbdgpq~"), (0.69, "BKPRSVYZ"), (0.72, "&ACX^"), (0.76, "DGHNU"), (0.80, "OQ"), (0.84, "w"), (0.88, "M"), (0.92, "@m…"), (1.00, "%W")) for letter in letters}
SMALLER, OTHER, SIDES = 0.0065, 1.0, 0.85
LINE = 4 / 3  # a label's height, for its size
GAP, TAG = 4, 14  # between a box and its lines, in pixels of the interface, and where a letter stands between them
FOOT, TALLEST = 6, 265  # of a box of item details: from its last line to its end, and from its name to there where the lines do not say it
SIDE, RIM = 4, 3  # how far such a box goes to the left of its white line, and to the right of its width
Edges = tuple[float, float, float, float]  # a rectangle's left, top, right and bottom, in the picture's pixels

# The words for each part and code of LeafPeek's own readers. One that is not here is said by its own words (`_other`).
BOX = {
    "covered": "the pointer lies on the place of the name's dot: nothing reads",
    "no_dot": "no dot is found before the name: nothing reads",
    "gave_up": "too many places look like an item's details: none is read",
    "normal_size": "item details are not read in a browser's picture with the game's interface at its normal size",
}
NAME = {
    "covered": "the pointer lies on its line",
    "no_ink": "nothing white or orange where it begins",
    "letters_unread": "the known letters do not fit all of it",
    "several_texts": "it reads in more than one way",
    "no_such_item": "it reads, but LeafPeek's list has no such item",
    "wrong_colour": "it reads, but is orange without a (+N), or white with one",
    "end_hidden": "it reads, but something right after it may hide another word",
}
STAT = {
    "label_unread": "label not read",
    "no_value": "nothing white in it, so no value; label not tried",  # the reader looks for the value first
    "value_unread": "label read, value not",
    "change_unread": "label and value read, what stands after them not",
    "sum_differs": "all read, but the value is not the sum of what is in brackets",
    "word_unread": "label read, no known word after it",
}
STATS = {"no_type": "none of the {} lines found is the Type", "no_last_line": f"the last of the {{}} lines found is not {LAST_LINE}, so some can be missing"}
NEEDS = {"level": "level", "str": "STR", "dex": "DEX", "int": "INT", "luk": "LUK", "fame": "fame"}
ROW = {"covered": "covered", "in_view": "in plain view, but not read", "perhaps_covered": "not read, perhaps covered"}
SHORT_ROW = {"covered": "covered", "in_view": "not read", "perhaps_covered": "perhaps covered"}
NO_OUTLINE = "outside the picture as far as is known, or of size 0, so perhaps without an outline to see"
CAME = {"read": "read", "not_read": "not read", "not_known": "fits no item, or several"}


# --- what is said ------------------------------------------------------------------------------------------------------------------


def box_of(one: Unread) -> int | None:
    """Which description a part is of: 1 is the item under the mouse. Only LeafPeek's own reader means that by its fact `box`."""
    found = one.facts.get("box")
    return found if one.reader == "descriptions" and type(found) is int and found >= 1 else None


@dataclass(frozen=True)
class Said:
    """One line: the parts it is of, which are of one kind and fail for one reason."""
    parts: tuple[Unread, ...]
    words: str
    more: str = ""  # what only the panel says
    short: str = ""  # the words where the line has to be cut, if it has others then
    places: tuple[Edges, ...] = ()  # those that are outlined

    @property
    def box(self) -> int | None:
        return box_of(self.parts[0])

    @property
    def code(self) -> str:
        return f"{self.parts[0].part} {self.parts[0].code}"


def drawable(place: Any) -> bool:
    """Whether the host takes an outline there."""
    if place is None:
        return False
    x, y, width, height = place
    return -FARTHEST <= x <= FARTHEST and -FARTHEST <= y <= FARTHEST and 0 <= width <= FARTHEST and 0 <= height <= FARTHEST


def edges(place: Sequence[float]) -> Edges:
    x, y, width, height = place
    return x, y, x + width, y + height


def listed(words: Sequence[str]) -> str:
    return " and ".join([", ".join(words[:-1]), words[-1]] if len(words) > 1 else words)


def cut(text: str, longest: int) -> str:
    return text if len(text) <= longest else text[:max(longest - 1, 0)] + "…"


def _count(one: Unread, name: str) -> int | None:
    """A fact that is a count or a number of a line, or None where it is anything else."""
    found = one.facts.get(name)
    return found if type(found) is int and 0 <= found < 1000 else None


def _fact(value: Any) -> str:
    """Python refuses to write a number of some thousand digits."""
    return "a number too long to show" if isinstance(value, int) and abs(value) >= 10 ** 20 else cut(str(value), LONGEST_FACT)


def _other(parts: Sequence[Unread]) -> str:
    """A part or code without words here: the part by its own name, and its facts, so that one of a newer reader or of others is told too."""
    values: dict[str, list[str]] = {}
    for one in parts:
        for name, value in one.facts.items():
            if (name != "box" or box_of(one) is None) and (shown := _fact(value)) not in values.setdefault(name, []):
                values[name].append(shown)
    facts = [f"{name.replace('_', ' ')} {', '.join(found[:MOST_NAMED])}" + (f" and {len(found) - MOST_NAMED} more" if len(found) > MOST_NAMED else "")
             for name, found in values.items()]
    return "; ".join([f"{parts[0].part.replace('_', ' ')} does not read" + (f" in {len(parts)} places" if len(parts) > 1 else ""), *facts])


def _description(parts: Sequence[Unread], names: bool = True) -> tuple[str, str]:
    """The words for parts of one box that fail for one reason, and what the panel adds. `names`: whether they name the stats."""
    first = parts[0]
    part, code, count, read = first.part, first.code, _count(first, "lines"), _count(first, "read")
    if part == "box" and code in BOX:
        return BOX[code], ""
    if part == "name" and code in NAME:
        return f"name: {NAME[code]}", ""
    if part == "stat" and code in STAT and all(_count(one, "line") is not None for one in parts):
        lines = [f"{one.facts['line']}" + (f" ({_fact(one.facts['stat'])})" if names and "stat" in one.facts else "") for one in parts]
        of = "" if count is None else f" of {count} found"  # a line whose mark is hidden is not counted, nor those below it
        return f"line{'s' * (len(lines) > 1)} {listed(lines)}{of}: {STAT[code]}", "" if None in (count, read) else f"{read} of the {count} read"
    if part == "stats" and code in STATS and count is not None:
        return f"stats: {STATS[code].format(count)}", ""
    if part == "requirement" and code == "unread" and all(one.facts.get("need") in NEEDS for one in parts):
        return f"the {listed([NEEDS[one.facts['need']] for one in parts])} it needs: not read", ""
    if part == "jobs" and code == "unread":
        return "the row of its jobs: not read", ""
    return _other(parts), ""


def row_words(one: Unread) -> str:
    """Why a row of a player's shop does not read, and how far the reading came."""
    if one.part != "row" or one.code not in ROW:
        return cut(_other([one]), LONGEST_WORDS)
    came: dict[str, list[str]] = {}
    for name in ("name", "price", "count"):
        if name in one.facts:
            came.setdefault(CAME.get(str(one.facts[name]), _fact(one.facts[name])), []).append(name)
    if one.code == "covered" and came == {"not read": ["name", "price"]}:
        return "covered, nothing read"
    return ": ".join([ROW[one.code], ", ".join(f"{listed(names)} {how}" for how, names in came.items())]) if came else ROW[one.code]


def _hidden(place: Edges, end: tuple[float, float]) -> bool:
    """Whether no outline can be seen there, as far as is known (`picture_end`)."""
    left, top, right, bottom = place
    return right <= 0 or bottom <= 0 or left >= end[0] or top >= end[1] or (left, top) == (right, bottom)


def said(unread: Iterable[Unread], outlines: int = MOST_DRAWN, end: tuple[float, float] = (FARTHEST, FARTHEST)) -> list[Said]:
    """The lines for one reader's parts, the hovered item's box first, and from the top down. `outlines`: how many places may be drawn at most. `end`: the picture's."""
    together: dict[tuple, list[Unread]] = {}
    for one in unread:
        together.setdefault((box_of(one) or 0, one.part, one.code), []).append(one)
    found = []
    for (box, _, _), parts in sorted(together.items(), key=lambda one: (one[0][0], min((part.place[1] for part in one[1] if drawable(part.place)), default=0))):
        words, more = _description(parts) if parts[0].reader == "descriptions" else (_other(parts), "")
        places = [part.place for part in parts if part.place is not None]
        drawn = tuple(edges(place) for place in places if drawable(place))[:min(MOST_OUTLINES, outlines)]
        outlines -= len(drawn)
        if len(drawn) < len(places):
            more = "; ".join(filter(None, [more, f"{len(places) - len(drawn)} of its {len(places)} place{'s' * (len(places) > 1)} not outlined"]))
        if hidden := sum(_hidden(place, end) for place in drawn):
            more = "; ".join(filter(None, [more, f"{f'{hidden} of its {len(places)} places' if len(places) > 1 else 'its place'} {NO_OUTLINE}"]))
        short = _description(parts, names=False)[0] if parts[0].reader == "descriptions" else words
        found.append(Said(tuple(parts), cut(words, LONGEST_WORDS), more, short, drawn))
    return found


def tag(number: int) -> str:
    """A line's letter, from 0."""
    return ascii_lowercase[number] if number < len(ascii_lowercase) else f"z{number - len(ascii_lowercase) + 1}"


def _whose(line: Said) -> str:
    return "" if line.box is None else {1: "under the mouse, ", 2: "worn, "}.get(line.box, f"box {_fact(line.box)}, ")


def in_panel(number: int, line: Said) -> str:
    more = f" ({line.more})" if line.more else ""
    return cut(f"{tag(number)}. {_whose(line)}{line.words}{more} [{line.parts[0].reader} {line.code}]", LONGEST_LINE)


def within(lines: Sequence[Said], letters: int) -> tuple[Sequence[Said], int]:
    """The first of these lines that have no more letters than that, on the game and in the panel together, and how many are left."""
    for number, line in enumerate(lines):
        if (cost := 2 * len(in_panel(number, line))) > letters:
            return lines[:number], letters
        letters -= cost
    return lines, letters


def panel(lines: Sequence[Said], tone: str = "bad") -> Iterator[Row]:
    """Every line with all that is known. A row too long for the card goes on in the next line, and is not cut."""
    for number, line in enumerate(lines):
        yield Row(in_panel(number, line), tone=tone, mark="none", mono=True, wrap=True)


# --- where it stands ---------------------------------------------------------------------------------------------------------------


def picture_end(state: State) -> tuple[float, float]:
    """How far the picture goes at least to the right and down: a plugin is not told its size, but every area lies in it. Without an area nothing is known of it."""
    return max((area.x + area.width for area in state.areas.values()), default=FARTHEST), max((area.y + area.height for area in state.areas.values()), default=FARTHEST)


def outlines(line: Said, colour: str) -> Iterator[Box]:
    for left, top, right, bottom in line.places:
        yield Box(left, top, right - left, bottom - top, colour)


@lru_cache(maxsize=512)  # one drawing asks several times for each of its texts, and most stay the same from one drawing to the next
def _letters(text: str) -> float:
    return sum([LETTERS.get(letter, OTHER) for letter in text])


def wide(text: str, size: float) -> float:
    """At least the width of a text's label, and at most about a seventh more."""
    return (_letters(text) + max(15 - size, 0) * SMALLER * len(text) + SIDES) * size


def rect(x: float, y: float, text: str, size: float, right: bool = False) -> Edges:
    """Where a text is drawn at most."""
    width = wide(text, size)
    return (x - width if right else x), y, (x if right else x + width), y + size * LINE


def meet(a: Edges, b: Edges) -> bool:
    return a[0] < b[2] - 0.01 and b[0] < a[2] - 0.01 and a[1] < b[3] - 0.01 and b[1] < a[3] - 0.01


def free(at: Edges, end: tuple[float, float], taken: Iterable[Edges]) -> bool:
    """Whether a text can stand there: all of it in the picture, and over nothing that is there already."""
    return at[0] >= 0 and at[1] >= 0 and at[2] <= end[0] + 0.01 and at[3] <= end[1] + 0.01 and not any(meet(at, one) for one in taken)


def boxes(state: State) -> list[Edges]:
    """Where the open item details lie, the hovered item's box first. Where its stats do not read, a line of them that has its place tells where the box ends,
    and without one it is taken at its tallest. A box of which nothing reads is known by its own part."""
    area, numbers, end = state.areas.get("descriptions"), state.values.get("equipment_numbers"), picture_end(state)
    its = [one for one in state.unread if one.reader == "descriptions" and drawable(one.place)]
    if area is None or numbers is None or not numbers.visible:
        scale = state.scale if area is None else area.scale
        return [(x, y, x + width, min(y + TALLEST * scale, max(end[1], y + height))) for x, y, width, height in (one.place for one in its if one.part == "box")]
    ends = {box_of(one): one.place[1] + (_count(one, "lines") - _count(one, "line") + 1) * PITCH * area.scale
            for one in its if None not in (_count(one, "line"), _count(one, "lines"))}
    equipment = {box_of(one) for one in its if one.part != "name"}
    entries = [one for one in numbers.value or () if isinstance(one, Mapping) and one.get("place")]
    found = []
    for number, one in enumerate(entries, 1):
        x, y, width, height = one["place"]
        left, top, stats = area.x + x * area.scale, area.y + y * area.scale, one.get("stats") is not None
        foot = top + height * area.scale if stats else ends.get(number, top + (TALLEST - FOOT) * area.scale)
        least = WIDTH if stats or number in equipment or len(entries) > 1 else WIDEST  # only equipment has a worn one beside it, and its box is narrower
        right, bottom = left + max(width, least) * area.scale, foot + FOOT * area.scale
        found.append((left, top, max(min(right, end[0]), left), max(min(bottom, end[1]), top)))
    return found


def _whole(box: Edges, unit: float) -> Edges:
    """A box of item details with its margins."""
    left, top, right, bottom = box
    return left - SIDE * unit, top - ABOVE_NAME * unit, right + RIM * unit, bottom


def details(around: Iterable[Edges], unit: float) -> list[Edges]:
    """The open item details (`boxes`) with their margins, over which no line may lie."""
    return [_whole(box, unit) for box in around]


def texts(drawn: Iterable[Any]) -> list[Edges]:
    """Where the texts among these shapes are, over which no other line may lie."""
    return [rect(one.x, one.y, one.text, one.size, one.right) for one in drawn if isinstance(one, Text)]


def beside(lines: Sequence[Said], around: Sequence[Edges], state: State, colour: str, others: Sequence[Edges] = (), taken: Sequence[Edges] = ()) -> Iterator[Box | Text]:
    """The lines of one reader on the game: an outline at each place, and the words beside `around`, the boxes they are about. They lie over none of `others`, nor, like
    the letters, over the texts at `taken`.
    Where there is no room for the words, each part has its letter, and the panel says the rest."""
    unit, size, end = state.scale, 10 * state.scale * state.text_size, picture_end(state)
    placed = [(number, line) for number, line in enumerate(lines) if line.places]
    for _, line in placed:
        yield from outlines(line, colour)
    if not placed:
        return
    shown = placed[:MOST_LABELS] if len(placed) <= MOST_LABELS else placed[:MOST_LABELS - 1]
    two = len({line.box for _, line in placed}) > 1 or len(around) > 1
    begin = [f"{tag(number)}. {_whose(line) if two else ''}" for number, line in shown]
    plain, short = ([start + words for start, words in zip(begin, its)] for its in ([line.words for _, line in shown], [line.short for _, line in shown]))
    whole = [f"{text} [{line.code}]" for text, (_, line) in zip(plain, shown)]
    more = [f"{len(placed) - len(shown)} more in the Debugger's panel"] if len(shown) < len(placed) else []
    every = [*around, *(place for _, line in placed for place in line.places)]
    wanted = [(line.places[0][1] + line.places[0][3] - size * LINE) / 2 for _, line in shown]
    blocked = [*others, *taken, *(_whole(box, unit) for box in around)]
    side, column = next(((side, column) for side, column in _columns([[*whole, *more], [*plain, *more]], [*short, *more], every, bool(around), wanted, unit, size, end)
                         if all(free(rect(x, y, text, size, side == "left"), end, blocked) for x, y, text in column)), ("", []))
    drawn = []
    for x, y, text in column:
        yield Text(x, y, text, colour, size, right=side == "left")
        drawn.append(rect(x, y, text, size, side == "left"))
    left, right = min(one[0] for one in every), max(one[2] for one in every)
    for n, (number, line) in enumerate(placed):
        own = _box_of(line, around)
        beside_it = side == "right" and own[2] >= right - 1 or side == "left" and own[0] <= left + 1
        if n >= len(shown) or len(line.places) > 1 or not beside_it or abs(column[n][1] - wanted[n]) > unit:
            for place in line.places:
                if (letter := _letter(tag(number), place, own, unit, colour, end, [*taken, *drawn])) is not None:
                    yield letter
                    drawn.append(rect(letter.x, letter.y, letter.text, letter.size, letter.right))


def _columns(forms: Sequence[Sequence[str]], cuttable: Sequence[str], every: Sequence[Edges], about_boxes: bool, wanted: Sequence[float], unit: float, size: float,
             end: tuple[float, float]) -> Iterator[tuple[str, list[tuple[float, float, str]]]]:
    """Where the texts of one reader can stand, the best place first: right of all that they are about, level with it, then left, then as a list below or above. On each
    side the whole texts come before the short ones, and at last the list is cut to the picture's width: a line without room gives way to its one of `cuttable`, which has less before the reason."""
    left, top, right, bottom = (min(max(pick(one[n] for one in every), 0), end[n % 2]) for n, pick in enumerate((min, min, max, max)))
    top -= ABOVE_NAME * unit if about_boxes else 0
    step, count = size * LINE + unit, len(forms[0])
    order = sorted(range(len(wanted)), key=wanted.__getitem__)
    at, low = {}, 0.0
    for n in [*order, *range(len(wanted), count)]:  # from the top down, each below the one before
        at[n] = low = max(wanted[n], low) if n < len(wanted) else low
        low += step
    high = end[1] - size * LINE
    for n in reversed([*order, *range(len(wanted), count)]):  # and up again where they go past the picture's end
        at[n] = min(at[n], high)
        high = at[n] - step
    for side, x in (("right", right + (GAP + TAG) * unit), ("left", left - GAP * unit)):
        for texts in forms:
            yield side, [(x, at[n], text) for n, text in enumerate(texts)]
    for texts in (*forms, [text if wide(text, size) <= end[0] else _fitting(less, size, end[0]) for text, less in zip(forms[-1], cuttable)]):
        x = max(0, min(left, end[0] - max(wide(text, size) for text in texts)))
        for start in (bottom + GAP * unit, top - GAP * unit - count * step):
            yield "", [(x, start + n * step, text) for n, text in enumerate(texts)]


def _fitting(text: str, size: float, room: float) -> str:
    """The text cut to that width, or whole where less than `SHORTEST` letters of it would be left."""
    longest = next((n for n in range(len(text), SHORTEST - 1, -1) if wide(cut(text, n), size) <= room), len(text))
    return cut(text, longest)


def _letter(text: str, place: Edges, own: Edges, unit: float, colour: str, end: tuple[float, float], drawn: Sequence[Edges]) -> Text | None:
    """A part's letter, at its height: right of its box, else right of the part, else left of the box, smaller where it must be.
    None without room: the outline stands alone then."""
    spots = (own[2] + unit, False), (place[2] + unit, False), (own[0] - unit, True), (place[0] - unit, True)
    for size, (x, right) in product((8 * unit, 6 * unit), spots):
        y = max(0, min(place[1], end[1] - size * LINE))
        if free(rect(x, y, text, size, right), end, drawn):
            return Text(x, y, text, colour, size, right=right)
    return None


def _box_of(line: Said, around: Sequence[Edges]) -> Edges:
    """The box that a line's parts are in, or its first place where that is not known."""
    number = (line.box or 1) - 1
    return around[number] if number < len(around) else line.places[0]


@dataclass(frozen=True)
class ShopRow:
    """What is said on the game of a row of a shop."""
    place: Edges
    number: str
    one: Unread
    words: str
    colour: str
    since: str = ""  # how old what is shown there is, for a row that is remembered
    past: str = ""  # said of a place that was empty when it was last seen

    @property
    def empty(self) -> bool:
        """Whether the place can be past the list's end: it was empty when last seen, and nothing reads there now. An empty place in plain view is no unread row."""
        return bool(self.past) and self.one.code != "in_view" and not {"read", "not_known"} & {self.one.facts.get(name) for name in ("name", "price", "count")}

    @property
    def forms(self) -> list[str]:
        """Its line, whole and ever shorter, each with the reason. Where nothing says that an item is at a place that was empty, each says so."""
        words = f"{self.number}. {self.words}" + (f"; {self.past}" if self.past else "")
        if self.empty:
            return [cut(f"{words} [row {self.one.code}]", LONGEST_LINE), cut(words, LONGEST_LINE), f"{self.number}. perhaps past the list's end"]
        since = f"; {self.since}" if self.since else ""
        failed = [f"{name} {CAME[how]}" for name in ("name", "price", "count") if (how := self.one.facts.get(name)) in ("not_read", "not_known")]
        reason = f"{self.number}. {SHORT_ROW[self.one.code]}: {', '.join(failed)}" if self.one.code in ROW and self.words.startswith(ROW[self.one.code]) and failed else words
        found = [cut(f"{words}{since}", LONGEST_WORDS) + f" [row {self.one.code}]", f"{words}{since}", words]
        return [*dict.fromkeys(cut(text, LONGEST_LINE) for text in [*found, *([reason] if len(reason) < len(words) else [])])]

    @property
    def short(self) -> str:
        return f"{self.number}. {'no item?' if self.empty else SHORT_ROW.get(self.one.code, 'not read')}"


def rows_beside(rows: Sequence[ShopRow], window: Edges, state: State, others: Sequence[Edges] = ()) -> Iterator[Text]:
    """The words of the rows of a shop, each level with its row and over nothing of `others`: left of the shop's window, since the item details open on the right, else right
    of it. A line is shortened before it changes sides, as long as it keeps its reason. Then comes the short word alone, and at last the row's number, which a
    remembered row has already."""
    unit, size, end = state.scale, 10 * state.scale * state.text_size, picture_end(state)
    gap, height = GAP * unit, size * LINE  # at the largest text size a line is lower than a row, so no two lines meet
    left, right = (window[0] - gap, True), (window[2] + gap, False)
    for row in rows:
        _, top, _, bottom = row.place
        middle, small = (top + bottom - height) / 2, 8 * unit
        levels = (middle, top, bottom - height) if height < bottom - top else (middle,)
        lowest, highest = max(bottom, levels[0] + height), min(top, levels[0])
        near = [one for one in others if one[1] < lowest and one[3] > highest]
        tries = [*product((left, right), row.forms, levels), *product((left, right), (row.short,), levels)]
        found = next((Text(x, y, text, row.colour, size, right=over) for (x, over), text, y in tries if free(rect(x, y, text, size, over), end, near)), None)
        if found is None:
            if row.since:
                continue
            spots = (row.place[0] - unit, True), left, right, (row.place[2] + unit, False)
            y = max(0, min(top + unit, end[1] - small * LINE))
            found = next((Text(x, y, row.number, row.colour, small, right=over) for x, over in spots if free(rect(x, y, row.number, small, over), end, others)), None)
        if found is not None:
            yield found
