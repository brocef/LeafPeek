"""What does not read, said by the Debugger: an outline at each part's place, a line beside it, and the same line in the panel with all that is known. The parts
come from `State.unread` (docs/plugins.md, "Parts that do not read"), each picture's as they are, without the waiting times of the Market Analyzer's "Under the mouse".

- **A line** says the part, the reason and how far the reading came in plain words, and behind them the reader's own words in brackets, by which the code is found.
- **Parts of one kind that fail for one reason are one line,** which names each of them. Every one keeps its outline.
- **On the game** the lines stand beside the open boxes, or beside the shop's window, and never over what they are about where the picture has room elsewhere.
  A line that cannot stand level with its part has a letter, which stands at the part's height too. At most `MOST_LABELS` lines are drawn for one reader,
  and the last one says how many more the panel has.
- **The panel** has every line. A card that is too short for them says itself how many more there are.

What the Market Analyzer knows of a hover, such as which row it belongs to, is not said here: only what the reader says.

Work item: 2026-12-23-leafpeek-says-what-it-is-reading-now-and-exactly-which-part-of-it-cannot-be-read-and-why-on-the-web-page-and, its spec's section 4."""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from string import ascii_lowercase

from leafpeek.builtin.descriptions import PITCH, WIDTH
from leafpeek.plugin import Box, Row, State, Text, Unread

MOST_LABELS = 6  # lines on the game for one reader
MOST_OUTLINES = 60  # of one line: a reader of others could name any number of parts, and a drawing that is too large is refused whole
MOST_NAMED = 6  # different values of one fact in one line
LETTER, SIDES, LINE = 0.56, 1.0, 4 / 3  # at least a letter's width, a label's two sides and its height, for its size: a plugin cannot measure a text
GAP, TAG = 4, 14  # between a box and its lines, in pixels of the interface, and where a letter stands between them
FOOT, TALLEST = 6, 265  # of a box of item details: from its last line to its end, and from its name to there where the lines do not say it
Edges = tuple[float, float, float, float]  # a rectangle's left, top, right and bottom, in the picture's pixels

# The words for each part and code of LeafPeek's own readers. One that is not here is said by its own words (`_other`).
BOX = {
    "covered": "an item's details are open, but the pointer hides the dot before its name, so nothing of them reads",
    "no_dot": "an item's details are open, but no dot is found before its name, so nothing of them reads",
    "gave_up": "too many places look like an item's details, so none is read",
    "normal_size": "item details do not read in a browser's picture with the game's interface at its normal size",
}
NAME = {
    "covered": "the pointer lies on it",
    "no_ink": "no letters where it begins",
    "letters_unread": "not all of its letters read",
    "several_texts": "it reads in more than one way",
    "no_such_item": "it reads, but no item is called that",
    "wrong_colour": "it reads, but its colour does not fit its (+N)",
}
STAT = {
    "label_unread": "label not read",
    "no_value": "label read, no value found",
    "value_unread": "label read, value not",
    "change_unread": "value read, the change in brackets not",
    "sum_differs": "the value is not the sum in its brackets",
    "word_unread": "label read, the word after it not",
}
STATS = {"no_type": "none of them is the Type", "no_last_line": "some are missing"}
NEEDS = {"level": "level", "str": "STR", "dex": "DEX", "int": "INT", "luk": "LUK", "fame": "fame"}
ROW = {"covered": "covered", "in_view": "in plain view, but not read", "perhaps_covered": "not read, perhaps covered"}
CAME = {"read": "read", "not_read": "not read", "not_known": "fits no item, or several"}


@dataclass(frozen=True)
class Said:
    """One line: the parts it is of, which are of one kind and fail for one reason."""
    parts: tuple[Unread, ...]
    words: str
    more: str = ""  # what only the panel says

    @property
    def box(self) -> int | None:
        found = self.parts[0].facts.get("box")
        return found if isinstance(found, int) else None

    @property
    def code(self) -> str:
        return f"{self.parts[0].part} {self.parts[0].code}"

    @property
    def places(self) -> list[Edges]:
        return [edges(one.place) for one in self.parts if one.place is not None]


def edges(place: Sequence[float]) -> Edges:
    x, y, width, height = place
    return x, y, x + width, y + height


def listed(words: Sequence[str]) -> str:
    return " and ".join([", ".join(words[:-1]), words[-1]] if len(words) > 1 else words)


def _other(parts: Sequence[Unread]) -> str:
    """A part or code without words here: the part by its own name, and its facts, so that one of a newer reader or of others is told too."""
    values: dict[str, list[str]] = {}
    for one in parts:
        for name, value in one.facts.items():
            if name != "box" and str(value) not in values.setdefault(name, []):
                values[name].append(str(value))
    facts = [f"{name.replace('_', ' ')} {', '.join(found[:MOST_NAMED])}" + (f" and {len(found) - MOST_NAMED} more" if len(found) > MOST_NAMED else "")
             for name, found in values.items()]
    return "; ".join([f"{parts[0].part.replace('_', ' ')} does not read" + (f" in {len(parts)} places" if len(parts) > 1 else ""), *facts])


def _description(parts: Sequence[Unread]) -> tuple[str, str]:
    """The words for parts of one box that fail for one reason, and what the panel adds."""
    first, facts = parts[0], parts[0].facts
    part, code = first.part, first.code
    if part == "box" and code in BOX:
        return BOX[code], ""
    if part == "name" and code in NAME:
        return f"name: {NAME[code]}", ""
    if part == "stat" and code in STAT and all("line" in one.facts for one in parts):
        lines = [f"{one.facts['line']}" + (f" ({one.facts['stat']})" if "stat" in one.facts else "") for one in parts]
        of = f" of {facts['lines']}" if "lines" in facts else ""
        return f"line{'s' * (len(lines) > 1)} {listed(lines)}{of}: {STAT[code]}", f"{facts['read']} of the {facts['lines']} lines read" if {"read", "lines"} <= facts.keys() else ""
    if part == "stats" and code in STATS and "read" in facts:
        return f"stats: {facts['read']} lines read, but {STATS[code]}", ""
    if part == "requirement" and code == "unread":
        return f"the {listed([NEEDS.get(str(one.facts.get('need')), '?') for one in parts])} it needs: not read", ""
    if part == "jobs" and code == "unread":
        return "the row of its jobs: not read", ""
    return _other(parts), ""


def row_words(one: Unread) -> str:
    """Why a row of a player's shop does not read, and how far the reading came."""
    if one.part != "row" or one.code not in ROW:
        return _other([one])
    if one.code == "covered" and set(one.facts.values()) - {one.facts.get("row")} == {"not_read"}:
        return "covered, nothing read"
    came: dict[str, list[str]] = {}
    for name in ("name", "price", "count"):
        if name in one.facts:
            came.setdefault(CAME.get(str(one.facts[name]), str(one.facts[name])), []).append(name)
    return ": ".join([ROW[one.code], ", ".join(f"{listed(names)} {how}" for how, names in came.items())]) if came else ROW[one.code]


def said(unread: Iterable[Unread]) -> list[Said]:
    """The lines for one reader's parts, the hovered item's box first, and from the top down."""
    together: dict[tuple, list[Unread]] = {}
    for one in unread:
        together.setdefault((one.facts.get("box", 0), one.part, one.code), []).append(one)
    found = [Said(tuple(parts), *(_description(parts) if parts[0].reader == "descriptions" else (_other(parts), ""))) for parts in together.values()]
    return sorted(found, key=lambda line: (line.box or 0, min((top for _, top, _, _ in line.places), default=0)))


def tag(number: int) -> str:
    """A line's letter, from 0."""
    return ascii_lowercase[number] if number < len(ascii_lowercase) else f"z{number - len(ascii_lowercase) + 1}"


def _whose(line: Said) -> str:
    return "" if line.box is None else "worn, " if line.box > 1 else "under the mouse, "


def panel(lines: Sequence[Said], tone: str = "bad") -> Iterator[Row]:
    """Every line with all that is known. A row too long for the card goes on in the next line, and is not cut."""
    for number, line in enumerate(lines):
        more = f" ({line.more})" if line.more else ""
        yield Row(f"{tag(number)}. {_whose(line)}{line.words}{more} [{line.parts[0].reader} {line.code}]", tone=tone, mark="none", mono=True, wrap=True)


def picture_end(state: State) -> tuple[float, float]:
    """How far the picture goes at least to the right and down: a plugin is not told its size, but every area lies in it."""
    return max((area.x + area.width for area in state.areas.values()), default=0), max((area.y + area.height for area in state.areas.values()), default=0)


def outlines(line: Said, colour: str) -> Iterator[Box]:
    for left, top, right, bottom in line.places[:MOST_OUTLINES]:
        yield Box(left, top, right - left, bottom - top, colour)


def wide(text: str, size: float) -> float:
    return (LETTER * len(text) + SIDES) * size


def boxes(state: State) -> list[Edges]:
    """Where the open item details lie, the hovered item's box first. Where its stats do not read, a line of them that has its place tells where the box ends,
    and without one it is taken at its tallest."""
    area, numbers = state.areas.get("descriptions"), state.values.get("equipment_numbers")
    if area is None or numbers is None or not numbers.visible:
        return []
    ends = {one.facts["box"]: one.place[1] + (one.facts["lines"] - one.facts["line"] + 1) * PITCH * area.scale
            for one in state.unread if one.reader == "descriptions" and one.place is not None and {"box", "line", "lines"} <= one.facts.keys()}
    found = []
    for number, one in enumerate((one for one in numbers.value or () if isinstance(one, Mapping) and one.get("place")), 1):
        x, y, width, height = one["place"]
        left, top = area.x + x * area.scale, area.y + y * area.scale
        end = top + height * area.scale if one.get("stats") is not None else ends.get(number, top + (TALLEST - FOOT) * area.scale)
        found.append((left, top, left + max(width, WIDTH) * area.scale, end + FOOT * area.scale))
    return found


def beside(lines: Sequence[Said], around: Sequence[Edges], state: State, colour: str) -> Iterator[Box | Text]:
    """The lines of one reader on the game: an outline at each place, and the words beside `around`, the boxes they are about."""
    unit, size = state.scale, 10 * state.scale * state.text_size
    placed = [(number, line) for number, line in enumerate(lines) if line.places]
    for _, line in placed:
        yield from outlines(line, colour)
    if not placed:
        return
    every = [*around, *(place for _, line in placed for place in line.places)]
    left, top, right, bottom = (pick(one[n] for one in every) for n, pick in enumerate((min, min, max, max)))
    shown = placed[:MOST_LABELS] if len(placed) <= MOST_LABELS else placed[:MOST_LABELS - 1]
    two = len({line.box for _, line in placed}) > 1 or len(around) > 1
    texts = [f"{tag(number)}. {_whose(line) if two else ''}{line.words} [{line.code}]" for number, line in shown]
    if len(shown) < len(placed):
        texts.append(f"{len(placed) - len(shown)} more in the Debugger's panel")
    height, widest, (picture_right, picture_bottom) = size * LINE, max(wide(text, size) for text in texts), picture_end(state)
    wanted = [(line.places[0][1] + line.places[0][3] - height) / 2 for _, line in shown]
    order = sorted(range(len(shown)), key=wanted.__getitem__)
    at, low = {}, float("-inf")
    for n in order:  # from the top down, each below the one before
        at[n] = low = max(wanted[n], low)
        low += height + unit
    if len(texts) > len(shown):
        at[len(shown)] = low
    room = GAP + TAG  # for the letters between the box and the words
    if right + room * unit + widest <= picture_right:
        side, x = "right", right + room * unit
    elif left - GAP * unit - widest >= 0:
        side, x = "left", left - GAP * unit
    else:  # neither side has room: below or above the boxes, as a list
        side, whole = "", len(texts) * (height + unit)
        x = max(0, min(left, picture_right - widest))
        start = bottom + GAP * unit if bottom + GAP * unit + whole <= picture_bottom or top - whole < 0 else top - GAP * unit - whole
        at = {n: start + n * (height + unit) for n in range(len(texts))}
    for n, text in enumerate(texts):
        yield Text(x, at[n], text, colour, size, right=side == "left")
    for n, (number, line) in enumerate(placed):
        own = _box_of(line, around)
        beside_it = side == "right" and own[2] >= right - 1 or side == "left" and own[0] <= left + 1
        if n >= len(shown) or len(line.places) > 1 or not beside_it or abs(at[n] - wanted[n]) > unit:
            for place in line.places[:MOST_OUTLINES]:
                yield Text(own[2] + unit, place[1], tag(number), colour, 8 * unit)


def _box_of(line: Said, around: Sequence[Edges]) -> Edges:
    """The box that a line's parts are in, or its first place where that is not known."""
    number = (line.box or 1) - 1
    return around[number] if number < len(around) else line.places[0]


def rows_beside(rows: Sequence[tuple[Edges, str, str]], window: Edges, state: State) -> Iterator[Text]:
    """The words of the rows of a shop, each level with its row: (the row's place, words, colour). Beside the shop's window, on the left where there is room, since
    the item details open on the right."""
    size, (left, _, right, _) = 10 * state.scale * state.text_size, window
    widest, gap = max((wide(text, size) for _, text, _ in rows), default=0), GAP * state.scale
    on_the_left = left - gap - widest >= 0
    if not on_the_left and right + gap + widest > picture_end(state)[0]:
        right = max((place[2] for place, _, _ in rows), default=right)  # inside the window, but not over the row
    for (_, top, _, bottom), text, colour in rows:
        yield Text(left - gap if on_the_left else right + gap, (top + bottom - size * LINE) / 2, text, colour, size, right=on_the_left)
