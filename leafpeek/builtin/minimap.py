"""The minimap's title: which map the player is on (measured on the recordings named in `tests/test_minimap.py`).

The minimap has three states, told apart by its "–" and "+" buttons beside the "WORLD" button:

- **full**: the street over the map's name, in smoothed white letters on a light blue panel the scene shows through a little;
- **minimized**: one grey bar, "Street: Name", in the pixel letters of names and gain messages;
- **compact**: the map's picture, with no name at all.

A title is given only when it is read exactly and is in the table of the game's maps (`leafpeek/tables/maps.json`).
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from functools import cache, cached_property
from itertools import product

import numpy as np

from leafpeek.frames import pictures
from leafpeek.builtin.gain_messages import font
from leafpeek.engine.find import Finder
from leafpeek.engine.glyphs import TEMPLATES, columns, overlaid, per_set
from leafpeek.engine.spacing import SPACES, Spacing, solve
from leafpeek.extend import AreaSpec, Extension, PanelDefinition, PanelPlace, Reader, Reading, ValueDefinition
from leafpeek.tables import maps, straight

REACH = 520  # columns left of the "WORLD" button that the area takes in: the longest title, "Street: Name", needs about 420
AREA = AreaSpec(0, 0, REACH + 40, 66, cut=True)
TOP = 5  # rows above the "WORLD" button that the area begins, when the picture has them
# Relative to the "WORLD" button's top left:
MINUS, PLUS = (-25, 5), (-13, 5)  # a pixel inside each of the "–" and "+" buttons (x, y)
BLUE, GREY = (221, 170, 51), (170, 170, 170)  # a button that can be pressed, and one that cannot
BAR_TEXT = 1  # the minimized bar's letters begin a row below the button's top
BAR_END = -29  # and end left of the "–" button
BAR_BELOW = 13  # a row of the bar under its letters, which shows where the bar begins on the left
DARK = 68  # the bar's letters are black; the bar is 136 or lighter
BAR = 221  # the bar's grey, which is all there is after its name
COLON_GAP = 6  # the most empty columns before the bar's colon; up to 5 are seen
BAR_START = 6  # the street's first letter, with the space before it, begins this many columns into the bar
AFTER_COLON = 3  # and the name's, after the colon
LINES = (23, 37)  # the full title's two lines begin this many rows below the button's top
LINE_ROWS = 11
ICON = (19, 56)  # rows the map's icon takes, left of the full title
ICON_EDGE = 25  # of those rows, how many are near black in a column of the icon's dark frame
RIGHT = 38  # the title box ends this many columns right of the button's left
FIRST = range(5, 9)  # a full title's line begins this many columns after `left`, 2 right of the icon (6 or 7 in every recording)
SHADOW = 3  # columns right of a full title's letters that its shadow can take
INK = 0.5  # in the full title, a pixel is ink when it is at least this much of the way from the panel's colour to white
MOST = 64  # readings of one line looked at, at most

REASONS = ("not_open", "no_name_shown", "unreadable", "not_in_table")


@dataclass(frozen=True)
class MapTitle:
    """A title that several maps share, such as Hidden Street's "Coconut Harvest": the minimap cannot tell which one it is."""

    street: str
    name: str
    ids: tuple[int, ...]
    id: None = None


@cache
def _world() -> Finder:
    return Finder(pictures.read(str(TEMPLATES / "minimap-world.png")))


def _button(area: np.ndarray) -> tuple[int, int] | None:
    found = _world().places(area)
    return found[0] if len(found) == 1 else None


class MinimapPanel(PanelDefinition):
    name = "minimap"
    areas = {"top": AREA}

    def locate(self, pixels: np.ndarray) -> PanelPlace | Reading:
        found = _world().places(pixels)
        if len(found) != 1:
            return Reading.none("not_open")
        x, y = found[0]
        return PanelPlace(max(0, x - REACH), max(0, y - TOP))


def state(area: np.ndarray, x: int, y: int) -> str | None:
    """"full", "minimized" or "compact", from the "–" and "+" buttons; None when they show neither colour."""
    colours = [tuple(area[y + dy, x + dx].tolist()) if 0 <= x + dx < area.shape[1] else None for dx, dy in (MINUS, PLUS)]
    return {(BLUE, GREY): "full", (GREY, GREY): "minimized", (GREY, BLUE): "minimized", (BLUE, BLUE): "compact"}.get(tuple(colours))


def _spellings(text: str) -> list[str]:
    """The text with each lowercase l also as a capital I, which the pixel letters draw the same."""
    places = [i for i, c in enumerate(text) if c == "l"][:8]
    found = []
    for choice in product("lI", repeat=len(places)):
        letters = list(text)
        for i, c in zip(places, choice):
            letters[i] = c
        found.append("".join(letters))
    return found


def _titled(streets: list[str], names: list[str]) -> Reading:
    """The one map, or one shared title, that the readings can be; otherwise why there is none."""
    titles = {(s, n): found for s, n in product(streets, names) if (found := maps.titled(s, n))}
    if not titles:
        return Reading.none("not_in_table" if streets and names else "unreadable")
    if len(titles) > 1:
        return Reading.none("unreadable")
    (street, name), found = next(iter(titles.items()))
    return Reading.of(found[0] if len(found) == 1 else MapTitle(street, name, tuple(m.id for m in found)))


def _minimized(area: np.ndarray, x: int, y: int) -> Reading:
    end = x + BAR_END
    below = area[y + BAR_BELOW, :end].astype(int)
    grey = (below.max(axis=1) == below.min(axis=1)) & (below[:, 0] >= 130)
    left = end
    while left > 0 and grey[left - 1]:
        left -= 1
    text = area[y + BAR_TEXT:y + BAR_TEXT + LINE_ROWS, left:end]
    ink = text.min(axis=2) < DARK
    filled = np.flatnonzero(ink.any(axis=0))
    if not len(filled) or not (text[:, filled[-1] + 2:] == BAR).all():  # something covers the bar after the name, or its end
        return Reading.none("unreadable")
    letters = font()
    colon = letters.glyphs[":"].ink
    found_colon = next(((a, b) for a, b in columns(ink) if b - a == colon.shape[1] and (ink[:, a:b] == colon).all()), None)
    if found_colon is None:
        return Reading.none("unreadable")
    before, split = found_colon
    street_end = max((b for a, b in columns(ink) if b <= before), default=0)
    # The game's gap before the colon is not fixed: 2 columns in "Dungeon:", 3 in "Florina Road:", 4 or 5 in "Hidden Street :" and
    # "Victoria Road :". So the street is read up to its last ink, alone. No street begins with another (a test checks this), so a
    # cover over a street's end cannot leave another real street.
    if not 1 <= before - street_end <= COLON_GAP:
        return Reading.none("unreadable")
    # Both parts must begin exactly where the game puts them, so that a cover over a beginning cannot leave a shorter title.
    # A space has no ink, so a reading that begins with one would let the first letter begin anywhere.
    found = letters.texts(ink[:, :street_end], start=BAR_START, limit=MOST + 1), letters.texts(ink[:, split:], start=AFTER_COLON, limit=MOST + 1)
    if len(found[0]) > MOST or len(found[1]) > MOST:  # the search stopped: the true reading may be among those left out
        return Reading.none("unreadable")
    streets = [s for s in found[0] if s[0] != " " and s[-1] != " "]
    names = [n for n in found[1] if n[0] != " "]
    return _titled([t for s in streets for t in _spellings(s)], [t for n in names for t in _spellings(n)])


@dataclass(frozen=True)
class TitleFont:
    """The full title's letters, each as on/off ink of LINE_ROWS rows. A letter can be several pieces at the INK level, such as the two
    strokes of an H, so letters are matched as the columns from their first piece to their last. The empty columns between two letters
    of a word are one of `letter_gaps`, and between two words one of `space_gaps`; both are as measured, and may overlap.

    `pair_gaps` has the gap measured for each pair of letters of a word, and `word_pair_gaps` for the last letter of a word and the
    first of the next. Two letters of a word are never read when they are further apart than expected (`expected_gap`): something that
    is not ink can hide a narrow letter between them, and "VII" would read as "VI"."""

    letters: dict[str, np.ndarray]
    letter_gaps: frozenset[int]
    space_gaps: frozenset[int]
    pair_gaps: Mapping[str, int] = field(default_factory=dict)
    word_pair_gaps: Mapping[str, int] = field(default_factory=dict)

    def spacings(self) -> dict[int, Spacing]:
        """Each width of the space with which some spacing of the letters gives every gap measured, and that spacing."""
        edges = [(a, b, gap, False) for (a, b), gap in self.pair_gaps.items()]
        edges += [(a, b, gap, True) for (a, b), gap in self.word_pair_gaps.items()]
        return {width: found for width in SPACES if (found := solve(edges, width)) is not None}

    @cached_property
    def _spacing(self) -> Spacing | None:
        found = self.spacings()
        if len(found) == 1:
            return next(iter(found.values()))
        # The space's width is not settled, so the gaps between words say nothing about those inside one.
        return solve([(a, b, gap, False) for (a, b), gap in self.pair_gaps.items()], 0)

    def expected_gap(self, a: str, b: str) -> int | None:
        """The gap between a and b inside a word: the one measured, or the one the other pairs settle; None when they do not."""
        if a + b in self.pair_gaps:
            return self.pair_gaps[a + b]
        return self._spacing.gap(a, b) if self._spacing is not None else None

    def _joined(self, a: str, b: str, gap: int) -> bool:
        """Whether a and b can be neighbours in a word with this gap. A narrower gap than expected is allowed, since something hidden
        only widens one, and a gap of 1 always is, since it is the narrowest there is between two pieces of ink."""
        expected = self.expected_gap(a, b)
        return gap in self.letter_gaps and (expected is None or gap <= max(1, expected))

    def alike(self) -> dict[str, list[str]]:
        """Each letter that stands for others with the same ink, such as I for l, and all of them."""
        found: dict[tuple, list[str]] = {}
        for c in sorted(self.letters):
            g = self.letters[c]
            found.setdefault((g.shape, g.tobytes()), []).append(c)
        return {group[0]: group for group in found.values()}

    def readings(self, ink: np.ndarray) -> list[tuple[str, tuple[int | None, ...]]] | None:
        """Every way the line's ink can be letters, up to MOST, each with the gaps between its letters. Spaces are not decided here: a
        gap can be one between letters or between words, and the table decides (`fitting`). Letters with the same ink are given as the
        first of them (`alike`). An entry can be two letters that touch, such as Windows' "Wa": the gap inside it is None, as there is
        no space there. None when there are more than MOST: the true one may be among those left out."""
        runs = columns(ink)
        if not runs:
            return []
        by_width: dict[int, list[tuple[str, np.ndarray]]] = {}
        for c in self.alike():
            by_width.setdefault(self.letters[c].shape[1], []).append((c, self.letters[c]))
        rests: dict[int, list[tuple[str, tuple[int | None, ...]]]] = {}  # every reading from each run to the end, worked out once
        too_many = False

        def rest(i: int) -> list[tuple[str, tuple[int | None, ...]]]:
            nonlocal too_many
            if i in rests:
                return rests[i]
            found: list[tuple[str, tuple[int | None, ...]]] = []
            start = runs[i][0]
            for j in range(i, len(runs)):
                end = runs[j][1]
                for c, g in by_width.get(end - start, ()):
                    if not (ink[:, start:end] == g).all():
                        continue
                    inside = (None,) * (len(c) - 1)
                    if j + 1 == len(runs):
                        found.append((c, inside))
                        continue
                    gap = runs[j + 1][0] - end
                    if gap in self.letter_gaps | self.space_gaps:
                        found += [(c + text, (*inside, gap, *gaps)) for text, gaps in rest(j + 1)]
            too_many |= len(found) > MOST
            rests[i] = found[:MOST]
            return rests[i]

        found = rest(0)
        return None if too_many else found

    def fitting(self, readings: list[tuple[str, tuple[int | None, ...]]], texts: Iterable[str]) -> list[str]:
        """The texts that one of the readings can be: the same letters, a gap between words wherever a text has a space, and a gap
        its two letters can have everywhere else. The gap inside an entry of two letters (None) fits only where the text has no space."""
        same = {c: group[0] for group in self.alike().values() for c in group}

        def letters_of(text: str) -> str:
            return "".join(same.get(c, c) for c in text if c != " ")

        by_letters: dict[str, list[str]] = {}
        for text in texts:
            by_letters.setdefault(letters_of(text), []).append(text)
        found = []
        for letters, gaps in readings:
            for text in by_letters.get(letters_of(letters), ()):
                plain = text.replace(" ", "")
                spaced = [text[i + 1] == " " for i, c in enumerate(text[:-1]) if c != " "]
                if all(not space if g is None else (g in self.space_gaps if space else self._joined(a, b, g))
                       for a, b, g, space in zip(plain, plain[1:], gaps, spaced)):
                    found.append(text)
        return found

    @staticmethod
    def parse(data: dict) -> TitleFont:
        letters = {c: np.array([[p == "#" for p in row] for row in rows]) for c, rows in data["letters"].items()}
        return TitleFont(letters, frozenset(data["letter_gaps"]), frozenset(data["space_gaps"]),
                         data.get("pair_gaps", {}), data.get("word_pair_gaps", {}))

    def dump(self) -> dict:
        return {"letter_gaps": sorted(self.letter_gaps), "space_gaps": sorted(self.space_gaps),
                "pair_gaps": dict(sorted(self.pair_gaps.items())), "word_pair_gaps": dict(sorted(self.word_pair_gaps.items())),
                "letters": {c: ["".join("#" if p else "." for p in row) for row in g] for c, g in sorted(self.letters.items())}}


TITLE_FONT = TEMPLATES / "minimap.json"  # the shared title letters; a font set's overlay is merged over them (engine/glyphs.py)


@per_set
def title_font() -> TitleFont:
    if not TITLE_FONT.exists():
        return TitleFont({}, frozenset(), frozenset())
    return TitleFont.parse(overlaid("minimap"))


def title_lines(area: np.ndarray, x: int, y: int) -> tuple[np.ndarray, np.ndarray] | None:
    """The full title's two lines as on/off ink, or None when the map's icon is not where it should be, or something covers a line's end."""
    if y + ICON[1] > area.shape[0]:
        return None
    dark = (area[y + ICON[0]:y + ICON[1], :x].min(axis=2) < 30).sum(axis=0)
    edges = np.flatnonzero(dark >= ICON_EDGE)
    if not len(edges):
        return None
    left = int(edges[-1]) + 2
    title = area[y + LINES[0]:y + LINES[1] + LINE_ROWS, left:x + RIGHT].min(axis=2).astype(np.int16)
    panel = Counter(title.ravel().tolist()).most_common(1)[0][0]
    if panel >= 230:
        return None
    ink = (title - panel) >= INK * (255 - panel)
    gap = LINES[1] - LINES[0]
    lines = []
    for top in (0, gap):
        filled = np.flatnonzero(ink[top:top + LINE_ROWS].any(axis=0))
        # The line must begin where the game puts it, with only the panel before it, and only the panel may follow its last letter
        # and its shadow; otherwise something covers its beginning or its end, and what is left could be a shorter title.
        if not len(filled) or filled[0] not in FIRST or not (title[top:top + LINE_ROWS, :filled[0] - 1] == panel).all():  # one column of soft edge
            return None
        if not (title[top:top + LINE_ROWS, filled[-1] + SHADOW:] == panel).all():
            return None
        lines.append(ink[top:top + LINE_ROWS])
    return lines[0], lines[1]


def _full(area: np.ndarray, x: int, y: int) -> Reading:
    lines = title_lines(area, x, y)
    if lines is None:
        return Reading.none("unreadable")
    letters = title_font()
    read = letters.readings(lines[0]), letters.readings(lines[1])
    if not read[0] or not read[1]:  # none, or too many to be sure the true one is among them
        return Reading.none("unreadable")
    streets = letters.fitting(read[0], {straight(m.street) for m in maps.table()})  # the letters have only the straight apostrophe
    names = letters.fitting(read[1], {straight(m.name) for m in maps.table()})
    return _titled(streets, names) if streets and names else Reading.none("not_in_table")


def read_title(area: np.ndarray, found: tuple[int, int] | None | bool = True) -> Reading:
    """The map, from the area the panel gives. `found` is the WORLD button's place when the caller already looked for it."""
    if found is True:
        found = _button(area)
    if found is None:
        return Reading.none("not_open")
    x, y = found
    shown = state(area, x, y)
    if shown == "compact":
        return Reading.none("no_name_shown")
    if shown == "minimized":
        return _minimized(area, x, y)
    if shown == "full":
        return _full(area, x, y)
    return Reading.none("unreadable")


EDGE = 40  # the minimap ends this many columns right of the WORLD button's left


class MinimapReader(Reader):
    """The map, and `minimap_edge`: where the minimap ends, the WORLD button's x plus 40, in pixels of the interface from the area's
    left edge. The overlay keeps clear of the minimap up to there and puts its dock beside it. The map comes first: an area's
    reason is taken from the first output listed that has no value."""

    name, panel, area, produces = "minimap", "minimap", "top", ("map", "minimap_edge")

    def read(self, area: np.ndarray) -> dict[str, Reading]:
        found = _button(area)
        edge = Reading.none("not_open") if found is None else Reading.of(int(found[0]) + EDGE)
        return {"map": read_title(area, found), "minimap_edge": edge}


# The edge makes no events: plugins are not told of its changes, and only the host's view uses it.
EXTENSION = Extension("minimap", panels=[MinimapPanel()], readers=[MinimapReader()],
                      values=[ValueDefinition("map"), ValueDefinition("minimap_edge", announced=False)])
