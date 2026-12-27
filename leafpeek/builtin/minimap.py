"""The minimap's title: which map the player is on (measured on the recordings named in `tests/test_minimap.py`).

The minimap has three states, told apart by its "–" and "+" buttons beside the "WORLD" button:

- **full**: the street over the map's name, in smoothed white letters on a light blue panel the scene shows through a little;
- **minimized**: one grey bar, "Street: Name", in the pixel letters of names and gain messages;
- **compact**: the map's picture, with no name at all.

While an announcement runs across the top of the screen, the buttons are dark (`_dark_world`). A full title is read then too, the minimized bar's is not.

A title is given only when it is read exactly and is in the table of the game's maps (`leafpeek/tables/maps.json`).

A browser's pictures have no exact colours. At double size the button and the title are read there by near ones, held closely in
brightness, which a browser sends for every pixel (the part "A browser's pictures", below). At normal size nothing is read from them.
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
from leafpeek.engine.colours import Ink, brightness, in_inks
from leafpeek.engine.find import Finder
from leafpeek.engine.glyphs import TEMPLATES, columns, overlaid, per_set
from leafpeek.engine.kept import kept
from leafpeek.engine.spacing import SPACES, Spacing, solve
from leafpeek.extend import AreaSpec, Extension, PanelDefinition, PanelPlace, Reader, Reading, ValueDefinition, _frame, from_browser
from leafpeek.tables import maps, straight

REACH = 520  # columns left of the "WORLD" button that the area takes in: the longest title, "Street: Name", needs about 420
AREA = AreaSpec(0, 0, REACH + 40, 66, cut=True)
TOP = 5  # rows above the "WORLD" button that the area begins, when the picture has them
# Relative to the "WORLD" button's top left:
MINUS, PLUS = (-25, 5), (-13, 5)  # a pixel inside each of the "–" and "+" buttons (x, y)
BLUE, GREY = (221, 170, 51), (170, 170, 170)  # a button that can be pressed, and one that cannot
DARK_BLUE, DARK_GREY = (tuple(value // 2 for value in colour) for colour in (BLUE, GREY))  # the same under an announcement (`_dark_world`)
BAR_TEXT = 1  # the minimized bar's letters begin a row below the button's top
BAR_END = -29  # and end left of the "–" button
BAR_BELOW = 13  # a row of the bar under its letters, which shows where the bar begins on the left
DARK = 68  # the bar's letters are black; the bar is 136 or lighter
BAR = 221  # the bar's grey, which is all there is after its name
COLON_GAP = 7  # the most empty columns before the bar's colon: up to 5 on the Mac, and 7 in "Victoria Road :" on Windows
BAR_START = 6  # the street's first letter, with the space before it, begins this many columns into the bar
AFTER_COLON = 3  # and the name's, after the colon
LINES = (23, 37)  # the full title's two lines begin this many rows below the button's top
LINE_ROWS = 11
ICON = (19, 56)  # rows the map's icon takes, left of the full title
# Of those rows, how many at least are near black in the last column of the icon's dark frame: 33 for most icons, and 23 for Forgotten Hollow's
# wreath, which has white pixels there. Right of the frame no icon has any. A dark cover can pass for the frame, whatever this number is:
# then too both lines must begin where the game puts them after it, and no street ends with another, so none of the street can be hidden.
ICON_EDGE = 20
# A map without an icon, such as Hidden Street's Marr's Forest: the ink begins 11 columns right of the panel's white left border, and nothing is
# drawn before it (two of the owner's own captures, 2026-12-26). `NO_ICON` leaves it 6 columns, as an icon does.
NO_ICON, BARE = 5, 8  # columns from the border to `left`, and the bare ones asked for after the border's darker column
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


@cache
def _dark_world() -> Finder:
    """The "WORLD" button under an announcement across the top of the screen, which halves the brightness of what is there, rounded down. It reaches
    the minimap's buttons and the minimized bar, and leaves a full title as it is."""
    return Finder(pictures.read(str(TEMPLATES / "minimap-world.png")) // 2)


# --- A browser's pictures at double size (work item 2026-12-06-read-the-map-name-from-a-browser-s-screen-sharing). The minimap's title
# and bar let nothing of the scene through, so each pixel's brightness is the game's to a step or two, while its colour is shared with
# its neighbours. Measured on Chrome's pictures from a Mac and on own captures sent as both systems send them, at every start.
# The button differs by at most 602 (mean squared). At normal size, where nothing is to be read, it differs by 983 or more, and any other
# place by 4,500.
N_WORLD, WORLD_ROUGH = 800, (110, 12, 55)
N_BLUE, N_GREY = Ink(BLUE, 4, 40), Ink(GREY, 4, 24)
# The bar, the two columns of its edge, and the white line beside that. Any other pixel counts as ink, as a dark cover does in the own capture.
N_BAR = (Ink((BAR,) * 3, 3, 24), Ink((136,) * 3, 3, 110), Ink((255,) * 3, 6, 40))
# Where nothing is drawn, the panel and the bar are far nearer to their colours (within 1 in every channel), so a cover of another colour
# shows there: the nearest other grey of the game's windows is 2 from the bar's. Only in the 2 columns beside the icon and the last one
# does the panel take some of another colour.
N_PANEL, N_PANEL_EDGE = Ink((204, 187, 153), 3, 5), Ink((204, 187, 153), 3, 24)
EMPTY_BAR = 1  # how far an empty pixel of the bar may be off, in every channel
# The panel's left border on a map without an icon: a browser mixes the scene's colour into the white column, but leaves both columns' brightness
# (as Chrome sends them the white one's is at least 239 beside mixed scenery and 228 beside the strongest colours, and the darker one's within
# 3 of its own, with its colours at most 21 off).
N_DARKER = Ink((153, 119, 85), 5, 28)
N_DARK = 24  # the icon's frame is darker than this
N_INK = (215.2, 219.8)  # brighter is ink, darker is not; between them are soft edges that can be either
SURE = 2 / 3  # the least part of a letter's ink that must be ink for certain (0.78 or more in every title measured)


def _places(pixels: np.ndarray) -> list[tuple[int, int]]:
    """Where the "WORLD" button is, in the game's own pictures also under an announcement."""
    return _world().places_or_near(pixels, N_WORLD, WORLD_ROUGH) if from_browser() else _world().places(pixels) or _dark_world().places(pixels)


def _button(area: np.ndarray) -> tuple[int, int] | None:
    found = _places(area)
    return found[0] if len(found) == 1 else None


class MinimapPanel(PanelDefinition):
    name = "minimap"
    areas = {"top": AREA}

    def locate(self, pixels: np.ndarray) -> PanelPlace | Reading:
        found = _places(pixels)
        if len(found) != 1:
            return Reading.none("not_open")
        x, y = found[0]
        return PanelPlace(max(0, x - REACH), max(0, y - TOP))


def state(area: np.ndarray, x: int, y: int) -> str | None:
    """"full", "minimized" or "compact", from the "–" and "+" buttons, both bright or both under an announcement; None when they show neither colour."""
    pixels = [area[y + dy, x + dx] if 0 <= x + dx < area.shape[1] else None for dx, dy in (MINUS, PLUS)]
    if from_browser():
        pixels = [None if p is None else in_inks(p[None, None], (N_BLUE, N_GREY))[0, 0] for p in pixels]
    colours = [None if p is None else tuple(p.tolist()) for p in pixels]
    states = {(BLUE, GREY): "full", (GREY, GREY): "minimized", (GREY, BLUE): "minimized", (BLUE, BLUE): "compact"}
    return states.get(tuple(colours)) or states.get(tuple({DARK_BLUE: BLUE, DARK_GREY: GREY}.get(colour) for colour in colours))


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
    seen, off = area, 0
    if from_browser():
        rows, area, off = slice(y + BAR_TEXT, y + BAR_BELOW + 1), area.copy(), EMPTY_BAR
        area[rows, :end] = in_inks(area[rows, :end], N_BAR)
    below = area[y + BAR_BELOW, :end].astype(int)
    grey = (below.max(axis=1) == below.min(axis=1)) & (below[:, 0] >= 130)
    left = end
    while left > 0 and grey[left - 1]:
        left -= 1
    text = area[y + BAR_TEXT:y + BAR_TEXT + LINE_ROWS, left:end]
    ink = text.min(axis=2) < DARK
    filled = np.flatnonzero(ink.any(axis=0))
    if not len(filled):
        return Reading.none("unreadable")
    after = seen[y + BAR_TEXT:y + BAR_TEXT + LINE_ROWS, left + filled[-1] + 2:end].astype(np.int16)
    if not (np.abs(after - BAR) <= off).all():  # something covers the bar after the name, or its end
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

    def near_readings(self, sure: np.ndarray, may_be: np.ndarray, panel: np.ndarray) -> list[tuple[str, tuple[int | None, ...]]] | None:
        """`readings` for a browser's picture, where a soft edge is sometimes ink and sometimes not (`may_be`, which holds the `sure` ink
        too). A letter fits when all the sure ink in its columns is its own, all its ink may be ink, and most of it is sure, since a cover
        can be as bright as a soft edge. Nothing between two letters is sure ink. Each reading must begin where the game puts a line,
        with only the `panel` before it, and have only the panel after its last letter and its shadow, as `title_lines` asks of the own capture."""
        any_sure, width = sure.any(axis=0), sure.shape[1]
        empty = panel.all(axis=0)
        gaps = sorted(self.letter_gaps | self.space_gaps)
        rests: dict[int, list[tuple[str, tuple[int | None, ...]]]] = {}
        too_many = False

        def rest(start: int) -> list[tuple[str, tuple[int | None, ...]]]:
            nonlocal too_many
            if start in rests:
                return rests[start]
            found: list[tuple[str, tuple[int | None, ...]]] = []
            for c in self.alike():
                g = self.letters[c]
                end = start + g.shape[1]
                if end > width or (sure[:, start:end] & ~g).any() or (g & ~may_be[:, start:end]).any() or sure[:, start:end].sum() < SURE * g.sum():
                    continue
                inside = (None,) * (len(c) - 1)
                if empty[end - 1 + SHADOW:].all() and not any_sure[end:].any():
                    found.append((c, inside))
                for gap in gaps:
                    if any_sure[end:end + gap].any() or end + gap >= width:
                        break
                    found += [(c + text, (*inside, gap, *more)) for text, more in rest(end + gap)]
            too_many |= len(found) > MOST
            rests[start] = found[:MOST]
            return rests[start]

        found = [one for start in FIRST if empty[:start - 1].all() and not any_sure[:start].any() for one in rest(start)]
        return None if too_many or len(found) > MOST else found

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


def _title_left(area: np.ndarray, x: int, y: int, dark: np.ndarray) -> int | None:
    """Where the full title's lines are measured from: 2 columns right of the icon's dark frame, or as far left of the ink on a map without an
    icon; None when neither place is certain."""
    if y + ICON[1] > area.shape[0]:
        return None
    edges = np.flatnonzero(dark.sum(axis=0) >= ICON_EDGE)
    border = _bare_border(area, int(edges[-1]) + 1 if len(edges) else 0, x, y)  # what is dark left of a border is the scene
    if border is not None:
        return border + NO_ICON
    return int(edges[-1]) + 2 if len(edges) else None


def _bare_border(area: np.ndarray, first: int, x: int, y: int) -> int | None:
    """The column, from `first` on, of the panel's white left border on a map without an icon: the border, a darker column, and then the bare panel up to where the
    title begins, whole in every row an icon would take. None where that is not so: beside an icon only 4 columns are bare."""
    part = area[y + ICON[0]:y + ICON[1] - 1, first:x]  # the last row has the light line under the title
    if from_browser():
        white, darker = (brightness(part) > N_INK[1]).all(axis=0), (in_inks(part, (N_DARKER,)) == N_DARKER.colour).all(axis=(0, 2))
    else:
        white, darker = ((part == FRAME_COLOURS[c]).all(axis=(0, 2)) for c in "we")
    for border in np.flatnonzero(white[:-1] & darker[1:])[::-1]:
        bare = part[:, border + 2:border + 2 + BARE]
        if bare.shape[1] < BARE:
            continue
        if from_browser():
            one = (in_inks(bare, (N_PANEL_EDGE,)) == N_PANEL_EDGE.colour).all()
        else:
            one = (bare == bare[0, 0]).all()
        if one:
            return first + int(border)
    return None


def title_lines(area: np.ndarray, x: int, y: int) -> tuple[np.ndarray, np.ndarray] | None:
    """The full title's two lines as on/off ink, or None when it is not certain where they begin (`_title_left`), or something covers a line's end."""
    left = _title_left(area, x, y, area[y + ICON[0]:y + ICON[1], :x].min(axis=2) < 30)
    if left is None:
        return None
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


def near_title_lines(area: np.ndarray, x: int, y: int) -> list[tuple[np.ndarray, np.ndarray, np.ndarray]] | None:
    """`title_lines` for a browser's picture: for each line, the pixels that are ink for certain, those that may be, and the bare panel's."""
    light = brightness(area)
    left = _title_left(area, x, y, light[y + ICON[0]:y + ICON[1], :x] < N_DARK)
    if left is None:
        return None
    lines = []
    for top in LINES:
        rows, across = slice(y + top, y + top + LINE_ROWS), slice(left, x + RIGHT)
        line = light[rows, across]
        sure, may_be = line > N_INK[1], line >= N_INK[0]
        panel, edge = ((in_inks(area[rows, across], (ink,)) == ink.colour).all(axis=-1) for ink in (N_PANEL, N_PANEL_EDGE))
        panel[:, :2], panel[:, -1] = edge[:, :2], edge[:, -1]
        lines.append((sure, may_be, panel))
    return lines


def _full(area: np.ndarray, x: int, y: int) -> Reading:
    lines = near_title_lines(area, x, y) if from_browser() else title_lines(area, x, y)
    if lines is None:
        return Reading.none("unreadable")
    return _titled_by(*(np.array(line) for line in lines))


@kept(most=8)
def _titled_by(street: np.ndarray, name: np.ndarray) -> Reading:
    """The map with these two lines of title: each a line's ink, or in a browser's picture its three masks (`near_title_lines`). They seldom
    change while a player stays on a map, and finding their letters and the map takes longest of all here."""
    letters = title_font()
    read = [letters.near_readings(*line) if from_browser() else letters.readings(line) for line in (street, name)]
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

# Where the minimap ends below (work item 2026-12-15-read-the-minimap-s-height-so-cards-start-below-its-map-picture): the open minimap's
# frame lets nothing of the scene through. Its right border runs unbroken in two columns down to its lower right corner, which is always
# the same 8 rows, one drawing for the full minimap and one for the compact one. While the pointer is on the "–" or "+" button the state
# is not known, and the frame alone says which of the three it is, the minimized bar by its own right end (`BAR_FRAME`). An announcement across
# the top darkens the border's first rows, and the whole bar, as it does the button (`_dark_world`).
BORDER = (38, 39)  # the border's columns, right of the button's left
BORDER_TOP = 5  # the first row looked at, below the button's top
BAR_BOTTOM = 15  # the minimized bar ends this many rows below the button's top
CORNER_LEFT = 28  # the corner's first column, right of the button's left; its last is the border's
IN_THE_CORNER = 3  # rows of the corner in which the border still runs straight
N_FRAME = 16  # how far a browser's pixel may be off, in every channel (14 at most in the pictures measured)
FRAME_COLOURS = {"e": (153, 119, 85), "w": (255, 255, 255), "b": (221, 204, 187), "c": (221, 221, 204), "d": (221, 204, 204),
                 "a": (204, 187, 170), "g": (204, 204, 204), "h": (221, 221, 221), "l": (187, 187, 187), "k": (136, 136, 136),
                 ".": (0, 0, 0)}  # "." is the button or lies outside the curve, and is not compared
CORNERS = {
    "full": ("eeeeeeeeeeew", "bbbbbbbbbbew", "ccccccccdeew", "bbbbbbbbbeww", "aaaaaaaeeeww", "eeeeeeeewww.", "wwwwwwwwwww.", "wwwwwwwww..."),
    "compact": ("eeeeeeeeeeew", "bbbbbbbbbbew", "ccccccccdeew", "bbbbbbbbbegw", "aaaaaaaeeeww", "eeeeeeeeggw.", "ggggggggwww.", "wwwwwwwww..."),
}
# The bar's right border and lower right corner, from the row BORDER_TOP to its last, in the corner's columns: the same in the 197 bars
# of the own capture and the 16 from a browser in the recordings looked at.
BAR_FRAME = (*[".......hlhk."] * 6, ".......lhhk.", "lllllllhhk..", "hhhhhhhhkk..", "kkkkkkkk....")


@cache
def _frames() -> tuple[np.ndarray, dict[str, tuple[np.ndarray, np.ndarray]]]:
    """The two border pixels of a row, and the pixels of each state's drawing with which of them are compared."""
    def drawn(rows: Iterable[str]) -> np.ndarray:
        return np.array([[FRAME_COLOURS[c] for c in row] for row in rows], np.int16)

    return drawn(["ew"])[0], {name: (drawn(rows), np.array([[c != "." for c in row] for row in rows]))
                                for name, rows in {**CORNERS, "minimized": BAR_FRAME}.items()}


def _bottom(pixels: np.ndarray, x: int, y: int, shown: str | None) -> int | None:
    """The first row below the minimap whose button is at (x, y) in the picture, or None when it is not certain: something covers the
    border or the corner, or the picture ends before them. It is never guessed from a part. When the state is not known (`shown` is None),
    the whole border and one whole corner, or the bar's whole right end, still say it."""
    if shown == "minimized":
        return y + BAR_BOTTOM
    if x + EDGE > pixels.shape[1]:
        return None
    border, drawings = _frames()
    off = N_FRAME if from_browser() else 0

    def drawn(name: str, top: int, dark: bool = False) -> bool:
        drawing, compared = drawings[name]
        drawing = drawing // 2 if dark else drawing
        seen = pixels[max(0, top):top + len(drawing), x + CORNER_LEFT:x + EDGE].astype(np.int16)
        return seen.shape == drawing.shape and not (np.abs(seen - drawing)[compared] > off).any()

    top = y + BORDER_TOP
    if shown is None and (drawn("minimized", top) or not from_browser() and drawn("minimized", top, dark=True)):
        return y + BAR_BOTTOM
    column = pixels[top:, x + BORDER[0]:x + BORDER[1] + 1].astype(np.int16)
    if not from_browser():  # where the button is not found under an announcement
        lit = (column != border // 2).any(axis=(1, 2))
        darkened = int(lit.argmax()) if lit.any() else len(lit)
        top, column = top + darkened, column[darkened:]
    broken = (np.abs(column - border) > off).any(axis=(1, 2))
    if not broken.any():
        return None
    top += int(broken.argmax()) - IN_THE_CORNER
    for name in CORNERS if shown is None else (shown,):
        if drawn(name, top):
            return top + len(CORNERS[name])
    return None


class MinimapReader(Reader):
    """The map, and where the minimap ends, in pixels of the interface from the area's left and top edges: `minimap_edge` on the right,
    the WORLD button's x plus 40, and `minimap_bottom` below, from its frame (`_bottom`). The overlay keeps clear of the minimap up to
    there, puts its dock beside it and its cards below it. The map comes first: an area's reason is taken from the first output listed
    that has no value.

    The frame reaches below the area, which stays as high as the title, since every display keeps clear of the areas it is given. So it
    is looked for in the whole picture (`leafpeek.extend._frame`); without that, there is no lower edge."""

    name, panel, area, produces = "minimap", "minimap", "top", ("map", "minimap_edge", "minimap_bottom")

    def read(self, area: np.ndarray) -> dict[str, Reading]:
        found = _button(area)
        if found is None:
            return {"map": read_title(area, found), "minimap_edge": Reading.none("not_open"), "minimap_bottom": Reading.none("not_open")}
        x, y = found
        return {"map": read_title(area, found), "minimap_edge": Reading.of(int(x) + EDGE), "minimap_bottom": self._lower_edge(area, x, y)}

    @staticmethod
    def _lower_edge(area: np.ndarray, x: int, y: int) -> Reading:
        frame = _frame()
        at = None if frame is None else frame.place(area)
        end = None if at is None else _bottom(frame.pixels, at[1] + x, at[0] + y, state(area, x, y))
        # With no reason: with one, the area would count as not read although its map was, and the Debugger would draw it red.
        return Reading() if end is None else Reading.of(int(end) - at[0])


# The edges make no events: plugins find them in the state, but are not told when they change.
EXTENSION = Extension("minimap", panels=[MinimapPanel()], readers=[MinimapReader()],
                      values=[ValueDefinition("map"), ValueDefinition("minimap_edge", announced=False),
                              ValueDefinition("minimap_bottom", announced=False)])
