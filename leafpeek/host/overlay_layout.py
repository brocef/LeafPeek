"""The overlay's layout (the new overlay layout's spec): sizes, keep-out areas, placement, steady places, and turning a plugin's
card, the notices, the dock and the shapes on the game into the canvas's shapes.

Nothing here draws or touches the platform. It is given a `measure(text, size, *, face, weight)` function, which gives a
text's width in pixels of the picture as the canvas draws it, and the time as a number, so that every rule can be tested
without a canvas and with a clock the test moves.

Sizes follow the shared look's Decision 3: interface pixels times the view's scale (`u`), and type and the space around text
times the text size too (`t`). Borders, outlines, the mark's corners and hit targets are not multiplied by the text size.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import Any

from leafpeek import look
from leafpeek.host.ui_parts import age_text, clock_text, number_text, price_range_text, price_text
from leafpeek.overlay import Box, Button, Dot, Line, Picture, RoundedBox, ScrollArea, Shape, Text

Measure = Callable[..., float]  # measure(text, size, *, face, weight): a width in pixels of the picture

# Times, in seconds (spec "Steady places" and "Cards")
SETTLE = 0.5  # an area moves things only once it has been in the view this long
# A settled area that is gone or replaced is still kept clear this long; sizes shrink after this long; a card goes back to an
# earlier column only this long after its last move (it moves on to a later one at once).
HOLD = 3.0
RISE = 60.0  # the cards move up again only once no minimap has reached as far down as the held one for this long
SAME = 2  # a rectangle that moved by this many pixels or fewer is the same area
MINIMAP_PICTURE = "minimap_picture"  # the whole open minimap, in what is kept clear
DESCRIPTIONS = "descriptions"  # the reader of the description under the mouse: the only area that dims rather than moves things

# Places and counts, in interface pixels (u) unless said
DOCK_Y, DOCK_FALLBACK_X, DOCK_AFTER_MINIMAP = 6, 182, 10
COLUMN_X, COLUMN_TOP, CHAT = 8, 142, 150  # the cards' first column, lower under a taller minimap; the chat box allowance
CHAT_WIDTH = 500  # the mockups' chat box reaches this far from the left: a column right of it runs down to the band
BAND_MARGIN, BAND_UNFOUND = 24, 55  # above the status bar; the band's height from the picture's bottom when it is not found
AREA_MARGIN = 4  # every read area is kept clear by this much on each side
GAP = 8  # between cards, and between columns
MOST_LINES, FEWEST_LINES = 14, 4  # a card's line cap, and the least it shrinks to in a short column
TABLE_ROWS = 8  # rows of a table the overlay shows
NOTICES_SHOWN = 3
NOTICE_LINES = 3
MOST_BUTTONS = 30  # the plugins' buttons on the whole overlay: each is a window of its own on the Mac

# LeafPeek's own notices: the look's marks for bad and warning, and an "i" for info, which is LeafPeek's own and drawn only on them
MARKS = {"bad": look.tone("bad").mark, "warning": look.tone("warning").mark, "info": "i"}
CHEVRON_OPEN, CHEVRON_FOLDED = "▾", "▸"


def _hex(name: str) -> str:
    return look.colour(name).hex


VELLUM, LICHEN, MOSS, LANTERN, BARK, UNDERSTORY, CANOPY = (_hex(n) for n in ("vellum", "lichen", "moss", "lantern", "bark", "understory", "canopy"))
GLASS = look.colour("glass")
CHIP_RING = look.colour("chip-ring")


# ------------------------------------------------------------------------------------------------------------------ sizes


@dataclass(frozen=True)
class Font:
    size: float  # in pixels of the picture
    line: float
    face: str
    weight: int


class Sizes:
    """Every size of the spec's "Sizes" table, in pixels of the picture, for one scale and text size."""

    def __init__(self, scale: float, text_size: float) -> None:
        self.u, self.t = float(scale), float(text_size)
        u, t = self.u, self.t
        self.hit = look.HIT_TARGET * u
        self.border = look.BORDER * u
        self.item = max(20, 16 * t + 4) * u  # the dock's items: chips, buttons and the grip's square
        self.dock_pad, self.dock_left, self.dock_right, self.dock_gap = 3 * u, 6 * u, 4 * u, 4 * u
        self.chip_pad = 16 * t * u  # a chip's or button's width beyond its text
        self.dot, self.dot_gap = 7 * u, 5 * u
        self.chip_title = 96 * t * u  # a chip's title is cut to this
        self.card_least, self.card_most = 180 * t * u, 360 * t * u
        self.card_side = 10 * t * u
        self.bar = max(24 * t * u, self.hit)  # a card's title bar
        self.body_top, self.body_bottom, self.part_gap = 8 * t * u, 10 * t * u, 8 * t * u
        self.icon = 20 * t * u  # the square place of an item's icon in a table (docs/look.md)
        self.column_gap = 12 * t * u  # between a table's columns and a row's pieces
        self.notice_most = 400 * t * u
        self.notice_v, self.notice_h = 5 * t * u, 10 * t * u
        self.stripe, self.notice_gap = 3 * u, 4 * u
        self.track = 4 * u
        self.gap, self.margin = GAP * u, AREA_MARGIN * u

    def font(self, step: str) -> Font:
        found = look.step(step)
        return Font(found.size * self.u * self.t, found.line * self.u * self.t, found.face, found.weight)

    def corners(self, kind: str) -> tuple[float, float]:
        found = look.corners(kind)
        return found.large * self.u, found.small * self.u


def width(measure: Measure, text: str, font: Font) -> float:
    return measure(text, font.size, face=font.face, weight=font.weight) if text else 0.0


def cut(measure: Measure, text: str, font: Font, most: float) -> str:
    """The text, or its longest start ending in "…" that the measure says fits in `most`."""
    most += 1e-6  # a text measured exactly as wide as the room fits
    if width(measure, text, font) <= most:
        return text
    low, high = 0, len(text)
    while low < high:  # the longest start that fits with the "…"
        middle = (low + high + 1) // 2
        if width(measure, text[:middle].rstrip() + "…", font) <= most:
            low = middle
        else:
            high = middle - 1
    return text[:low].rstrip() + "…"


def break_word(measure: Measure, text: str, font: Font, most: float) -> tuple[str, str]:
    """The longest start of `text` that the measure says fits in `most` (at least one letter), and the rest. No "…"."""
    most += 1e-6
    low, high = 1, len(text)
    while low < high:
        middle = (low + high + 1) // 2
        if width(measure, text[:middle], font) <= most:
            low = middle
        else:
            high = middle - 1
    return text[:low], text[low:]


def wrap(measure: Measure, text: str, font: Font, most: float, lines: int = NOTICE_LINES) -> list[str]:
    """The text in lines that fit in `most`, broken at spaces, at most `lines` of them, the last ending in "…" when more is left.
    A word too long for a line on its own is cut."""
    found: list[str] = []
    words = text.split()
    while words and len(found) < lines:
        line = words.pop(0)
        while words and width(measure, f"{line} {words[0]}", font) <= most:
            line += " " + words.pop(0)
        found.append(cut(measure, line, font, most))
    if words:  # more than fits: the last line ends in "…", since its next word did not fit
        found[-1] = cut(measure, f"{found[-1]} {' '.join(words)}", font, most)
    return found or [""]


# ---------------------------------------------------------------------------------------------------------------- the mark


@dataclass(frozen=True)
class Mark:
    """`leafpeek/look/mark.svg` in its 32-unit box: the leaf's path runs round `leaf` (x, y, width, height), with these corner
    radii, stroked `stroke` wide in `border`; then three circles, each (x, y, radius, colour name). A test reads mark.svg and
    fails when these differ."""

    leaf: tuple[float, float, float, float] = (2, 2, 28, 28)
    large: float = 14.5  # the top-left and bottom-right corners
    small: float = 2.5
    stroke: float = 2
    fill: str = "canopy"
    border: str = "good"
    circles: tuple[tuple[float, float, float, str], ...] = ((16, 16, 7.5, "vellum"), (16, 16, 4.75, "canopy"), (17.5, 17, 2, "lantern"))


MARK = Mark()


def mark_shapes(x: float, y: float, side: float) -> list[Shape]:
    """The mark drawn from shapes in a square of `side` at (x, y). The path's stroke is centred on it, so the rounded box, whose
    border lies inside its edge, is half the stroke larger on every side."""
    k = side / 32
    lx, ly, lw, lh = MARK.leaf
    half = MARK.stroke / 2
    shapes: list[Shape] = [RoundedBox(x + (lx - half) * k, y + (ly - half) * k, (lw + MARK.stroke) * k, (lh + MARK.stroke) * k,
                                      fill=_hex(MARK.fill), large=(MARK.large + half) * k, small=(MARK.small + half) * k,
                                      border=look.tone(MARK.border).colour.hex, border_width=MARK.stroke * k)]
    for cx, cy, radius, colour in MARK.circles:
        shapes.append(Dot(x + cx * k, y + cy * k, 2 * radius * k, fill=_hex(colour)))
    return shapes


# --------------------------------------------------------------------------------------------------------------- rectangles


@dataclass(frozen=True)
class Rect:
    x: float
    y: float
    width: float
    height: float

    @property
    def right(self) -> float:
        return self.x + self.width

    @property
    def bottom(self) -> float:
        return self.y + self.height

    def meets(self, other: Rect) -> bool:
        """Whether they share any area (touching edges do not)."""
        return self.x < other.right and other.x < self.right and self.y < other.bottom and other.y < self.bottom

    def grown(self, by: float) -> Rect:
        return Rect(self.x - by, self.y - by, self.width + 2 * by, self.height + 2 * by)

    def holds(self, point: tuple[float, float] | None) -> bool:
        return point is not None and self.x <= point[0] < self.right and self.y <= point[1] < self.bottom


def inside(rect: Rect, picture: tuple[float, float]) -> Rect:
    """Moved as little as needed to lie inside the picture; its top-left corner first when the picture is smaller."""
    x = max(0.0, min(rect.x, picture[0] - rect.width))
    y = max(0.0, min(rect.y, picture[1] - rect.height))
    return replace(rect, x=x, y=y)


# ---------------------------------------------------------------------------------------------------------------- keep-out


@dataclass(frozen=True)
class KeepOut:
    rect: Rect
    name: str
    dims: bool = False  # only dims what meets it (the description under the mouse); every other area moves things
    dims_dragged: bool = True  # whether it dims what the player dragged onto it; the map's picture does not, since it is not read


def band_top(view: Mapping[str, Any], sizes: Sizes, picture: tuple[float, float]) -> float:
    """Where the status bar's band begins: 24 u above the status bar, or 55 u above the picture's bottom when it is not found."""
    status_bar = view.get("status_bar")
    if isinstance(status_bar, (int, float)) and not isinstance(status_bar, bool):
        return status_bar - BAND_MARGIN * sizes.u
    return picture[1] - BAND_UNFOUND * sizes.u


def keep_out(view: Mapping[str, Any], sizes: Sizes, picture: tuple[float, float], areas: Mapping[str, Sequence[Rect]],
             minimap_right: float | None, minimap_picture: Rect | None = None) -> list[KeepOut]:
    """What the overlay keeps clear: the status bar's band across the whole width, and every area (as steadied), grown by 4 u,
    the minimap's cut at its right edge. `minimap_picture` is the whole open minimap (`MinimapPicture`), whose lower part no area
    covers."""
    top = band_top(view, sizes, picture)
    found = [KeepOut(Rect(0, top, picture[0], max(picture[1] - top, 0)), "status_bar")]
    for name, rects in areas.items():
        for rect in rects:
            if name == "minimap" and minimap_right is not None and rect.x < minimap_right < rect.right:
                rect = replace(rect, width=minimap_right - rect.x)
            found.append(KeepOut(rect.grown(sizes.margin), name, name == DESCRIPTIONS))
    if minimap_picture is not None:
        found.append(KeepOut(minimap_picture.grown(sizes.margin), MINIMAP_PICTURE, dims_dragged=False))
    return found


def beside_the_minimap(keep: Sequence[KeepOut], minimap_right: float | None, sizes: Sizes) -> list[KeepOut]:
    """What to keep clear for the dock, the notices and the quiet line. The minimap's picture is held as wide as it was for up to a minute, for
    the cards. These three follow the edge it has now, so for them it ends there."""
    return [replace(k, rect=replace(k.rect, width=max(0, min(k.rect.width, minimap_right + sizes.margin - k.rect.x))))
            if k.name == MINIMAP_PICTURE and minimap_right is not None else k for k in keep]


def view_areas(view: Mapping[str, Any]) -> dict[str, Rect]:
    """The view's `areas`, read leniently: an older host sends none, and a wrong entry is left out."""
    found = {}
    areas = view.get("areas")
    if isinstance(areas, Mapping):
        for name, entry in areas.items():
            if isinstance(name, str) and isinstance(entry, (list, tuple)) and len(entry) == 4 and \
                    all(isinstance(n, (int, float)) and not isinstance(n, bool) and math.isfinite(n) for n in entry):
                found[name] = Rect(*map(float, entry))
    return found


def _number(value: Any) -> float | None:
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) else None


# ------------------------------------------------------------------------------------------------------------------ steady


@dataclass
class _Seen:
    rect: Rect
    first: float
    gone: float | None = None  # when it was first missed from the view, or replaced


class Steady:
    """The areas that move things, steadied: an area counts once it has been in the view for 0.5 s; a settled one that is gone,
    or replaced by another rectangle under the same name, is held for 3 s more. A rectangle within 2 pixels of a settled one is
    the same area. The minimap's right edge is held with its area."""

    def __init__(self) -> None:
        self._seen: dict[str, list[_Seen]] = {}
        self._edge: float | None = None

    def update(self, areas: Mapping[str, Rect], minimap_right: float | None, now: float) -> tuple[dict[str, list[Rect]], float | None]:
        for name in set(self._seen) | set(areas):
            kept = []
            current = areas.get(name)
            matched = None
            for seen in self._seen.get(name, []):
                if current is not None and matched is None and seen.gone is None and _close(seen.rect, current):
                    matched = seen
                    kept.append(seen)
                    continue
                if seen.gone is None:
                    seen.gone = now
                if seen.gone - seen.first >= SETTLE and now - seen.gone < HOLD:  # settled, and gone or replaced: held 3 s
                    kept.append(seen)
            if current is not None and matched is None:
                kept.append(_Seen(current, now))
            if kept:
                self._seen[name] = kept
            else:
                self._seen.pop(name, None)
        found = {}
        for name, seens in self._seen.items():
            rects = [s.rect for s in seens if (s.gone if s.gone is not None else now) - s.first >= SETTLE]
            if rects:
                found[name] = rects
        if minimap_right is not None and "minimap" in areas:
            self._edge = minimap_right
        elif "minimap" not in self._seen:
            self._edge = None
        return found, self._edge


def _close(a: Rect, b: Rect) -> bool:
    return all(abs(p - q) <= SAME for p, q in ((a.x, b.x), (a.y, b.y), (a.width, b.width), (a.height, b.height)))


class Held:
    """Sizes that grow at once and shrink only after they have been smaller for 3 s, or for `hold` seconds."""

    def __init__(self) -> None:
        self._held: dict[Any, tuple[float, float | None]] = {}  # the size held, and since when a smaller one has been asked

    def see(self, key: Any, value: float, now: float, hold: float = HOLD) -> float:
        """What `keep` would give, without keeping it."""
        held, since = self._held.get(key, (value, None))
        if value >= held or since is not None and now - since >= hold:
            return value
        return held

    def keep(self, key: Any, value: float, now: float, hold: float = HOLD) -> float:
        held, since = self._held.get(key, (value, None))
        if value >= held:
            self._held[key] = (value, None)
            return value
        if since is None:
            since = now
        if now - since >= hold:
            self._held[key] = (value, None)
            return value
        self._held[key] = (held, since)
        return held

    def forget(self, key: Any) -> None:
        """Drop the size held for `key`, so that the next one asked is taken as it is."""
        self._held.pop(key, None)

    def forget_card(self, name: str) -> None:
        """Drop every size held for a card: under its name, or under a key that starts with it."""
        for key in [key for key in self._held if key == name or isinstance(key, tuple) and key and key[0] == name]:
            del self._held[key]


class MinimapPicture:
    """The open minimap, from its area's top left corner to where it ends on the right and below, held so that the cards do not move
    at each change of map. It grows at once, and shrinks only after 60 s in which no minimap reached as far. It is dropped 3 s after a
    minimap last reached the cards' column, and at once when the picture's size or the interface's scale changes, or the minimap is
    moved up or down, since the held edges are places in the old picture."""

    def __init__(self) -> None:
        self._edges = Held()
        self._of: tuple[tuple[float, float], float] | None = None  # the picture's size and the scale the edges are for
        self._rect: Rect | None = None
        self._top = 0.0  # the area's top that the edges are for
        self._reached = 0.0  # when a minimap last reached the column

    def update(self, area: Rect | None, right: float | None, bottom: float | None, sizes: Sizes, picture: tuple[float, float],
               now: float) -> Rect | None:
        """What to keep clear on this picture, from the minimap's area and its two edges there, or None for nothing."""
        if self._of != (picture, sizes.u):
            self._of = (picture, sizes.u)
            self._drop()
        # One that ends higher than this leaves the column's top where it is
        if area is not None and right is not None and bottom is not None and bottom + sizes.margin + sizes.gap > COLUMN_TOP * sizes.u:
            # Its left says nothing: it differs from map to map where the minimap is very wide.
            if self._rect is not None and abs(area.y - self._top) > SAME * sizes.u:
                self._drop()
            if self._rect is None:
                self._top = area.y
            self._reached = now
            self._rect = Rect(area.x, area.y, self._edges.keep("right", right, now, RISE) - area.x,
                              self._edges.keep("bottom", bottom, now, RISE) - area.y)
        elif now - self._reached >= HOLD:
            self._drop()
        return self._rect

    def _drop(self) -> None:
        self._edges, self._rect = Held(), None


# ------------------------------------------------------------------------------------------------------------- card content


@dataclass
class CardLine:
    """One line of a card's body as it is laid out: how many of the cap's lines it counts as, its height, the width it needs,
    whether a part begins with it (with the gap between parts above), and what draws it at (x, y, width) with what is left of
    the 30 buttons, giving its shapes and the buttons it used."""

    units: int
    height: float
    width: float
    starts: bool
    draw: Callable[[float, float, float, int], tuple[list[Shape], int]]
    buttons: int = 0
    of: tuple[int, ...] = ()  # the numbers of the card's parts that it draws, from 0: two for two stats side by side


@dataclass(frozen=True)
class Scroll:
    """A card's scroll position, kept by the screen, and how to move it. `at` is the first line shown, counted in the card's
    lines. `by(lines, most)` moves it by that many lines, never below 0 or past `most`, the last position of the drawing it
    came from; `wheel(steps, most)` hands on a wheel turn, positive steps showing later lines. Moves are differences, so that
    several wheel turns between two drawings add up."""

    at: int
    by: Callable[[int, int], object]
    wheel: Callable[[float, int], object]


def tone_of(tone: str, strength: int = 3) -> str:
    """Strength 0 is drawn neutral."""
    return "neutral" if strength == 0 and tone in look.WITH_STRENGTH else tone


def mark_of(tone: str, mark: str) -> str:
    """The mark before a toned text: `down` ▼, `up` ▲, `none` nothing; `auto` the tone's own (none for info, neutral and
    remembered)."""
    if mark == "down":
        return "▼"
    if mark == "up":
        return "▲"
    if mark == "none":
        return ""
    return look.tone(tone).mark or ""


WORDS = {"remembered": "remembered", "info": "info"}  # what stands for a whole part's tone where the look gives it no mark


def sign_of(tone: str) -> str:
    """What shows the tone of a whole pairs, section, table or chart beside its colour, as `Sign` in the web library's Toned.tsx:
    the tone's mark, or a word where it has none; nothing for neutral."""
    return look.tone(tone).mark or WORDS.get(tone, "")


def in_part_tone(value: Mapping[str, Any], tone: str, own_mark: bool = True) -> Mapping[str, Any]:
    """A value inside a toned part (a stat, pairs, a table row): drawn in the part's tone when its own is neutral, as `inPartTone` in the
    web library's tone.ts. A value with a tone of its own keeps it. `own_mark=False` leaves the part's mark off the value, for a
    part that draws its mark once itself (pairs, a table row); a mark the value names (up, down, none) stays."""
    if tone == "neutral" or value.get("tone", "neutral") != "neutral":
        return value
    mark = value.get("mark", "auto")
    return {**value, "tone": tone, "mark": "none" if not own_mark and mark == "auto" else mark}


def colour_of(tone: str, colour: str | None = None) -> str:
    return colour or look.tone(tone).colour.hex


def value_text(value: Mapping[str, Any], wall: float) -> str:
    """A value as its text: part 3's formats, ages from the wall clock `wall`, the unit after it."""
    if value.get("button"):
        return value["button"]["text"]
    if value.get("text") is not None:
        found = value["text"]
    elif value.get("number") is not None:
        found = number_text(value["number"], value.get("decimals", 0))
    elif value.get("price") is not None:
        found = price_text(value["price"], value.get("approx", False))
    elif value.get("price_range") is not None:
        found = price_range_text(*value["price_range"], value.get("approx", False))
    elif value.get("time") is not None:
        found = age_text(wall - value["time"]) if value.get("time_form") == "age" else clock_text(value["time"])
    else:
        found = ""
    return f"{found} {value['unit']}" if value.get("unit") and found else found


@dataclass(frozen=True)
class Piece:
    """A piece of a line: text in a font and colour, a plugin's button (`click`), or a chip (`fill`)."""

    text: str
    font: Font
    colour: str
    click: Callable[[], object] | None = None
    fill: str | None = None
    ring: bool = False


class Cards:
    """Turns a plugin's parts into card lines. `click(id)` gives what a plugin's button with that id does.

    `icon(item)` gives the pixels of an item's icon, or None while it is not there. It is asked while a table's row is drawn, so only
    about items that show. Without it icons are off, and a table with items is drawn as one without."""

    def __init__(self, sizes: Sizes, measure: Measure, wall: float, icon: Callable[[int], Any] | None = None) -> None:
        self.sizes, self.measure, self.wall, self.icon = sizes, measure, wall, icon
        self.body, self.mono, self.caption = sizes.font("body"), sizes.font("mono"), sizes.font("caption")
        self.label, self.small, self.figure, self.chip = sizes.font("label"), sizes.font("small"), sizes.font("figure"), sizes.font("chip")
        self.inner = sizes.card_most - 2 * sizes.card_side  # the widest a line may be

    # pieces

    def _sides(self, piece: Piece) -> float:
        """What a button or a chip needs beside its text."""
        return max(self.sizes.chip_pad, 0) if piece.click is not None or piece.fill is not None else 0

    def _piece_width(self, piece: Piece) -> float:
        found = width(self.measure, piece.text, piece.font) + self._sides(piece)
        return max(found, self.sizes.hit) if piece.click is not None else found

    def _pieces_width(self, pieces: Sequence[Piece]) -> float:
        return sum(self._piece_width(p) for p in pieces) + self.sizes.column_gap / 2 * max(len(pieces) - 1, 0)

    def _draw_pieces(self, pieces: Sequence[Piece], x: float, y: float, height: float, budget: int,
                     most: float | None = None, cell: bool = False) -> tuple[list[Shape], int]:
        """Left to right from x; past `most`, the last text is cut. In a table's cell a button is never wider than `most`, even
        where that is narrower than the least size to click: the next column's button would lie under it."""
        shapes: list[Shape] = []
        used = 0
        right = x + most if most is not None else None
        for piece in pieces:
            w = self._piece_width(piece)
            if right is not None and x + w > right:
                text = cut(self.measure, piece.text, piece.font, max(right - x - self._sides(piece), 0))
                piece, w = replace(piece, text=text), max(right - x, 0)
            if piece.click is not None and used < budget:
                bw, bh = max(w, self.sizes.hit), max(height, self.sizes.hit)
                if cell and right is not None:
                    bw = min(bw, right - x)
                shapes.append(leaf_button(self.sizes, self.measure, x, y + (height - bh) / 2, bw, bh, piece.text, piece.click, piece.font))
                used += 1
                w = bw
            elif piece.fill is not None:
                shapes.extend(chip_shapes(self.sizes, self.measure, x, y, w, height, piece))
            else:
                pad = self.sizes.chip_pad / 2 if piece.click is not None else 0  # a button past the 30: its text where it was
                if cell:  # a column narrower than a button's sides
                    pad = min(pad, max(w - width(self.measure, piece.text, piece.font), 0) / 2)
                shapes.append(Text(x + pad, y, piece.text, piece.colour, piece.font.size, face=piece.font.face, weight=piece.font.weight,
                                   backed=False, line=height))
            x += w + self.sizes.column_gap / 2
        return shapes, used

    def _fitted(self, pieces: Sequence[Piece], room: float) -> Sequence[Piece]:
        """The pieces of a line, texts and buttons (never filled chips), made to fit in `room`. Buttons stay whole and the texts give
        way: the first that does not fit is cut, and its "…" stands for the texts after it too. Where the buttons and one "…" do not fit,
        the line ends in a "…" at the first button that does not; a first button too wide for that is cut instead."""
        room += 5e-7  # a card is as wide as its widest line, which rounding must not cut; less than `cut` allows
        if self._pieces_width(pieces) > room:
            pieces = [piece for piece in pieces if piece.text or piece.click is not None]  # an empty text asks for no gap
        if self._pieces_width(pieces) <= room:
            return pieces
        gap = self.sizes.column_gap / 2
        sign = Piece("…", pieces[0].font, LICHEN)
        least = self._piece_width(sign)
        buttons = [piece for piece in pieces if piece.click is not None]
        if self._pieces_width([*buttons, sign] if len(buttons) < len(pieces) else buttons) > room:
            pieces = self._ended([*pieces], sign, room)
        stays = [piece.click is not None or piece is sign for piece in pieces]
        texts = [piece for piece, whole in zip(pieces, stays) if not whole]
        left = room - sum(self._piece_width(piece) + gap for piece, whole in zip(pieces, stays) if whole)
        shown: list[Piece] = []
        short: Piece | None = None  # the text that is cut
        while texts:
            piece = texts.pop(0)
            w = self._piece_width(piece)
            if self._pieces_width([piece, *texts]) > left and w + gap + least > left:
                short = replace(piece, text=cut(self.measure, piece.text, piece.font, min(left, w - 0.01)))  # also where it alone would fit
                shown.append(short)
                break
            shown.append(piece)
            left -= w + gap
        # each text that is shown in its place, and none for the others
        rest = iter(shown)
        found = [one for piece, whole in zip(pieces, stays) if (one := piece if whole else next(rest, None)) is not None]
        if len(found) > 1 and found[-1] is sign and found[-2] is short:
            found.pop()  # the text's own "…" stands for the rest
        return found

    def _ended(self, pieces: list[Piece], sign: Piece, room: float) -> list[Piece]:
        """The first of the pieces, whose buttons fit whole beside one "…" for the texts and `sign` at the end."""
        gap = self.sizes.column_gap / 2
        least = self._piece_width(sign)
        used, texts, buttons = 0.0, False, False
        for number, piece in enumerate(pieces):
            if piece.click is None:
                used, texts = used if texts else used + least + gap, True
                continue
            free = room - used - (gap + least if number < len(pieces) - 1 else 0)
            w = self._piece_width(piece)
            if w > free:
                if buttons:
                    return [*pieces[:number], sign]
                pieces[number] = piece = replace(piece, text=cut(self.measure, piece.text, piece.font, free - self._sides(piece)))
                w = self._piece_width(piece)
            used, buttons = used + w + gap, True
        return pieces

    def _line(self, pieces: list[Piece], font: Font, starts: bool, units: int = 1) -> CardLine:
        buttons = sum(p.click is not None for p in pieces)
        height = max(font.line, self.sizes.hit) if buttons else font.line
        line_width = self._pieces_width(pieces)
        return CardLine(units, height, line_width, starts,
                        lambda x, y, w, budget: self._draw_pieces(self._fitted(pieces, w), x, y, height, budget, w), buttons)

    def _wrapped(self, pieces: Sequence[Piece]) -> list[list[Piece]]:
        """The pieces laid into lines no wider than a card's widest line. Text breaks at spaces, the words of one text on one
        line joined into one piece; a word wider than a whole line breaks between letters at the last that fits. A button is
        never split: one that does not fit after what is on its line starts the next."""
        most = self.inner + 1e-6
        gap = self.sizes.column_gap / 2
        lines: list[list[Piece]] = [[]]
        done = 0.0  # the width of the current line's pieces before the one still growing, with the gap after them

        def close(piece: Piece) -> None:
            nonlocal done
            lines[-1].append(piece)
            done += self._piece_width(piece) + gap

        def new_line() -> None:
            nonlocal done
            lines.append([])
            done = 0.0

        for piece in pieces:
            if piece.click is not None or piece.fill is not None:
                if lines[-1] and done + self._piece_width(piece) > most:
                    new_line()
                close(piece)
                continue
            growing = ""  # the words of this text on the current line
            for word in piece.text.split():
                joined = f"{growing} {word}" if growing else word
                if done + width(self.measure, joined, piece.font) <= most:
                    growing = joined
                    continue
                if width(self.measure, word, piece.font) <= most:  # the word starts the next line
                    if growing:
                        close(replace(piece, text=growing))
                    new_line()
                    growing = word
                    continue
                # a word wider than a whole line: it starts in the room left on this line, and breaks between letters
                head = f"{growing} " if growing else ""
                if lines[-1] or growing:
                    if done + width(self.measure, head + word[:1], piece.font) > most:
                        if growing:
                            close(replace(piece, text=growing))
                        new_line()
                        head = ""
                text = head + word
                while done + width(self.measure, text, piece.font) > most:
                    start, text = break_word(self.measure, text, piece.font, most - done)
                    close(replace(piece, text=start))
                    new_line()
                growing = text
            if growing:
                close(replace(piece, text=growing))
        return [line for line in lines if line] or [[]]

    def value_pieces(self, value: Mapping[str, Any], font: Font, click: Callable[[str], Callable[[], object]]) -> list[Piece]:
        tone = tone_of(value.get("tone", "neutral"), value.get("strength", 3))
        text = value_text(value, self.wall)
        mark = mark_of(tone, value.get("mark", "auto"))
        if value.get("button"):
            return [Piece(text, font, LANTERN, click(value["button"]["id"]))]
        if value.get("chip"):
            colours = look.tone(tone, value.get("strength", 3) if tone in look.WITH_STRENGTH and value.get("strength", 3) else 3)
            return [Piece(f"{mark} {text}" if mark else text, self.chip, colours.text.hex, fill=colours.fill.hex, ring=True)]
        return [Piece(f"{mark} {text}" if mark else text, font, colour_of(tone))]

    # parts

    def lines(self, parts: Sequence[Mapping[str, Any]], click: Callable[[str], Callable[[], object]]) -> list[CardLine]:
        """The card's lines, part by part. Rows one after another read as one list, so no gap between parts opens between them
        (today's panels are all rows: a gap per row would cost a card half its room)."""
        found: list[CardLine] = []
        stats: list[Mapping[str, Any]] = []
        last = None  # the type of the part before
        for at, part in enumerate([*parts, None]):
            kind = part.get("type") if part is not None else None
            if part is not None and kind == "row" and last == "row":
                found.extend(replace(line, starts=line.starts and number > 0, of=(at,)) for number, line in enumerate(self._part(part, click)))
                continue
            last = kind
            if part is not None and part.get("type") == "stat" and len(stats) < 2:
                stats.append(part)
                continue
            if stats:
                found.append(replace(self._stats(stats), of=tuple(range(at - len(stats), at))))
                stats = []
                if part is not None and part.get("type") == "stat":
                    stats.append(part)
                    continue
            if part is not None:
                found.extend(replace(line, of=(at,)) for line in self._part(part, click))
        return found

    def _sign(self, tone: str) -> list[Piece]:
        """What shows a whole part's tone before its heading: its mark, or its word, smaller; nothing for neutral."""
        sign = sign_of(tone)
        return [Piece(sign, self.label if look.tone(tone).mark else self.caption, colour_of(tone))] if sign else []

    def _heading(self, text: str, font: Font, colour: str, tone: str) -> list[Piece]:
        """A part's heading: in its tone after the sign, or in `colour` when it has no tone."""
        return [*self._sign(tone), Piece(text, font, colour if tone == "neutral" else colour_of(tone))]

    def _part(self, part: Mapping[str, Any], click: Callable[[str], Callable[[], object]]) -> list[CardLine]:
        kind = part.get("type")
        tone = part.get("tone", "neutral")
        if kind == "row":
            font = self.mono if part.get("mono") else self.body
            colour = colour_of(tone, part.get("colour"))
            mark = mark_of(tone, part.get("mark", "auto"))
            pieces = [Piece(p["button"], font, LANTERN, click(p["id"])) if "button" in p else Piece(p["text"], font, colour)
                      for p in part.get("pieces", [])]
            if mark:
                pieces.insert(0, Piece(mark, font, colour))
            if part.get("wrap") and self._pieces_width(pieces) > self.inner:
                return [replace(self._line(line, font, number == 0), width=self.inner) for number, line in enumerate(self._wrapped(pieces))]
            return [self._line(pieces, font, True)]
        if kind == "pairs":
            return [self._pair(pair, click, number == 0, tone) for number, pair in enumerate(part.get("pairs", []))]
        if kind == "progress":
            return [self._progress(part)]
        if kind == "notice":
            return [self._notice(part.get("text", ""), tone, mark_of(tone, "auto"))]
        if kind == "table":
            return self._table(part, click)
        if kind == "section":
            found = [self._line(self._heading(part.get("title", ""), self.label, VELLUM, tone), self.label, True)]
            if not part.get("folded"):
                inner = self.lines(part.get("parts", []), click)
                found.extend(inner)
            return found
        if kind == "chart":
            return [self._line(self._heading("Open the web page for the chart", self.caption, LICHEN, tone), self.caption, True)]
        return []  # chips and input are not drawn on the overlay

    def _pair(self, pair: Mapping[str, Any], click: Callable[[str], Callable[[], object]], starts: bool,
              tone: str) -> CardLine:
        """A label and its value. In toned pairs the sign is before the first label, and a value with no tone of its own is in the
        pairs' tone. A value too wide for the card leaves room for the label's "…", and for the sign before it."""
        sign = self._sign(tone) if starts else []
        label = [*sign, Piece(pair.get("label", ""), self.body, LICHEN)]
        value = self.value_pieces(in_part_tone(pair.get("value", {}), tone, own_mark=False), self.body, click)
        buttons = sum(p.click is not None for p in value)
        height = max(self.body.line, self.sizes.hit) if buttons else self.body.line
        value_width = self._pieces_width(value)
        line_width = self._pieces_width(label) + self.sizes.column_gap + value_width
        least = min(self._pieces_width(label), self._pieces_width([*sign, Piece("…", self.body, LICHEN)]))
        value_width = min(value_width, self.inner - self.sizes.column_gap - least)

        def draw(x: float, y: float, w: float, budget: int) -> tuple[list[Shape], int]:
            shapes, _ = self._draw_pieces(label, x, y, height, 0, max(w - value_width - self.sizes.column_gap, 0))
            more, used = self._draw_pieces(value, x + max(w - value_width, 0), y, height, budget, min(value_width, w))
            return shapes + more, used

        return CardLine(1, height, line_width, starts, draw, buttons)

    def _stats(self, stats: Sequence[Mapping[str, Any]]) -> CardLine:
        """One or two stats side by side: label (caption, Lichen), figure (figure step) and unit (caption, Moss).
        A figure is in its stat's tone unless it has its own. Where the stat's tone adds a mark, the line asks for room for its
        wider stat twice, since each gets half, and a unit with no room left is cut."""
        columns = []
        marked = False  # whether a mark is there only for its stat's tone
        for stat in stats:
            given = stat.get("value", {})
            value = in_part_tone(given, stat.get("tone", "neutral"))
            tone = tone_of(value.get("tone", "neutral"), value.get("strength", 3))
            mark = mark_of(tone, value.get("mark", "auto"))
            figure = value_text({**value, "unit": None}, self.wall)
            figure = f"{mark} {figure}" if mark else figure
            unit = value.get("unit") or ""
            w = max(width(self.measure, stat.get("label", ""), self.caption),
                    width(self.measure, figure, self.figure) + (self.sizes.column_gap / 2 + width(self.measure, unit, self.caption) if unit else 0))
            marked = marked or bool(mark) and value is not given and given.get("mark", "auto") == "auto"
            columns.append((stat.get("label", ""), figure, unit, colour_of(tone), w))
        height = self.caption.line + self.figure.line
        widths = [c[4] for c in columns]
        needed = len(widths) * max(widths) if marked else sum(widths)
        line_width = needed + self.sizes.column_gap * (len(columns) - 1)

        def draw(x: float, y: float, w: float, budget: int) -> tuple[list[Shape], int]:
            shapes: list[Shape] = []
            each = (w - self.sizes.column_gap * (len(columns) - 1)) / len(columns)
            for number, (label, figure, unit, colour, _) in enumerate(columns):
                left = x + number * (each + self.sizes.column_gap)
                shapes.append(_text(left, y, cut(self.measure, label, self.caption, each), self.caption, LICHEN))
                shown = cut(self.measure, figure, self.figure, each)
                shapes.append(_text(left, y + self.caption.line, shown, self.figure, colour))
                if unit:
                    after = left + width(self.measure, shown, self.figure) + self.sizes.column_gap / 2
                    if marked:
                        unit = cut(self.measure, unit, self.caption, max(left + each - after, 0))
                        if after + width(self.measure, unit, self.caption) > left + each + 1e-6:  # not even the "…" fits
                            continue
                    shapes.append(Text(after, y + self.caption.line, unit, MOSS, self.caption.size, face=self.caption.face,
                                       weight=self.caption.weight, backed=False, line=self.figure.line))
            return shapes, 0

        return CardLine(2, height, line_width, True, draw)

    def _progress(self, part: Mapping[str, Any]) -> CardLine:
        """A label and a bar: the label, after the tone's mark, and the filled part in the part's tone."""
        label, text, fraction = part.get("label", ""), part.get("text") or "", part.get("fraction")
        tone = part.get("tone", "neutral")
        mark = mark_of(tone, "auto")
        label = f"{mark} {label}" if mark else label
        label_colour, filled = (VELLUM, LANTERN) if tone == "neutral" else (colour_of(tone), colour_of(tone))
        height = self.caption.line + self.sizes.track + 2 * self.sizes.u
        line_width = width(self.measure, label, self.caption) + self.sizes.column_gap + width(self.measure, text, self.caption)

        def draw(x: float, y: float, w: float, budget: int) -> tuple[list[Shape], int]:
            text_width = width(self.measure, text, self.caption)
            shapes: list[Shape] = [_text(x, y, cut(self.measure, label, self.caption, max(w - text_width - self.sizes.column_gap, 0)),
                                         self.caption, label_colour)]
            if text:
                shapes.append(_text(x + w - text_width, y, text, self.caption, LICHEN))
            top = y + self.caption.line + self.sizes.u
            shapes.append(RoundedBox(x, top, w, self.sizes.track, fill=BARK, large=self.sizes.track / 2, small=self.sizes.track / 2))
            if fraction is not None and fraction > 0:
                shapes.append(RoundedBox(x, top, w * fraction, self.sizes.track, fill=filled, large=self.sizes.track / 2,
                                         small=self.sizes.track / 2))
            return shapes, 0

        return CardLine(1, height, line_width, True, draw)

    def _notice(self, text: str, tone: str, mark: str) -> CardLine:
        """A notice part inside a card: a stripe in its tone, its own mark (none for info), the text wrapped to 3 lines."""
        mark_width = width(self.measure, mark + " ", self.small) if mark else 0
        room = self.inner - self.sizes.stripe - self.sizes.notice_h - mark_width
        lines = wrap(self.measure, text, self.small, room)
        height = len(lines) * self.small.line + 2 * self.sizes.notice_v / 2
        line_width = self.sizes.stripe + self.sizes.notice_h + mark_width + max(width(self.measure, line, self.small) for line in lines)
        colour = colour_of(tone)

        def draw(x: float, y: float, w: float, budget: int) -> tuple[list[Shape], int]:
            shapes: list[Shape] = [RoundedBox(x, y, self.sizes.stripe, height, fill=colour)]
            left = x + self.sizes.stripe + self.sizes.notice_h
            top = y + self.sizes.notice_v / 2
            if mark:
                shapes.append(_text(left, top, mark, self.small, colour))
            for number, line in enumerate(lines):
                shapes.append(_text(left + mark_width, top + number * self.small.line, cut(self.measure, line, self.small, max(x + w - left - mark_width, 0)),
                                    self.small, VELLUM))
            return shapes, 0

        return CardLine(len(lines), height, line_width, True, draw)

    def _cells(self, row: Mapping[str, Any], click: Callable[[str], Callable[[], object]]) -> list[list[Piece]]:
        """A table row's cells, each in the row's tone unless it has its own, with the row's mark as a piece before the first. A
        row with an id is one button, so a button in its cells is plain text."""
        tone = row.get("tone", "neutral")
        cells = [self.value_pieces(in_part_tone(cell, tone, own_mark=False), self.body, click) for cell in row.get("cells", [])]
        mark = mark_of(tone, "auto")
        if mark and cells:
            cells[0].insert(0, Piece(mark, self.body, colour_of(tone)))
        return cells if row.get("id") is None else [[replace(p, click=None) for p in pieces] for pieces in cells]

    def _column_widths(self, titles: Sequence[list[Piece]], rows: Sequence[list[list[Piece]]], places: Mapping[int, float]) -> list[float]:
        """Each column's width: that of its widest title or cell. Where the table would be wider than a card's widest line, the
        widest columns give up room first, and their texts are cut. A column with a button keeps the button whole until the
        others are down to a "…"; every column keeps room for its "…", after the table's sign or the row's mark in the first.
        `places` is the room each column with items keeps for an icon before every cell, which is never given up."""
        widths = [self._pieces_width(pieces) for pieces in titles]
        least = [min(w, self._pieces_width([*pieces[:-1], Piece("…", self.caption, LICHEN)])) for w, pieces in zip(widths, titles)]
        whole = list(least)  # `least`, with the buttons whole
        for cells in rows:
            for number, pieces in enumerate(cells):
                button, place = pieces[-1].click is not None, places.get(number, 0.0)
                w = place + self._pieces_width(pieces)
                cut_down = min(w, place + self._pieces_width([*pieces[:-1], Piece("…", pieces[-1].font, VELLUM)]))
                widths[number] = max(widths[number], w)
                least[number] = max(least[number], cut_down)
                whole[number] = max(whole[number], w if button else cut_down)
        room = self.inner - self.sizes.column_gap * (len(widths) - 1)
        return _narrowed(widths, _narrowed(whole, least, room), room)

    def _icon(self, item: int, x: float, y: float, height: float) -> list[Shape]:
        """An item's icon in the middle of its place, whose left edge is at x in a row at y; nothing while it is not there."""
        pixels = self.icon(item) if self.icon is not None else None
        if pixels is None:
            return []
        rows, columns = pixels.shape[:2]
        side = self.sizes.icon
        larger = min(side / max(rows, columns), self.sizes.u)  # than its own pixels; never beyond the size the game shows it at
        w, h = max(1, round(columns * larger)), max(1, round(rows * larger))
        # on whole pixels of the picture, so that it is not blurred by lying between them
        return [Picture(math.floor(x + (side - w) / 2 + 0.5), math.floor(y + (height - h) / 2 + 0.5), w, h, pixels)]

    def _table(self, part: Mapping[str, Any], click: Callable[[str], Callable[[], object]]) -> list[CardLine]:
        found: list[CardLine] = []
        starts = True
        tone = part.get("tone", "neutral")
        if part.get("title"):
            found.append(self._line(self._heading(part["title"], self.label, VELLUM, tone), self.label, starts))
            starts = False
            tone = "neutral"  # shown: with no title, the column titles are the table's heading
        titles = [self._heading(title, self.caption, LICHEN, tone) if number == 0 else
                  [Piece(title, self.caption, LICHEN if tone == "neutral" else colour_of(tone))]
                  for number, title in enumerate(part.get("columns", []))]
        rows = list(part.get("rows", []))
        shown = rows[:TABLE_ROWS]
        cells = [self._cells(row, click) for row in shown]
        gap = self.sizes.column_gap
        # every given row counts, not only those shown, so that names stay where they are when the rows change places
        pictured = {number for row in rows for number, cell in enumerate(row.get("cells", [])) if "item" in cell} if self.icon is not None else set()
        places = dict.fromkeys(pictured, self.sizes.icon + gap / 2)
        widths = self._column_widths(titles, cells, places)
        if places and sum(widths) + gap * (len(widths) - 1) > self.inner + 1e-6:
            places = {}  # so many columns that the icons' places would push the last out of the card: names alone
            widths = self._column_widths(titles, cells, places)
        if tone != "neutral" and sum(widths) + gap * (len(widths) - 1) > self.inner + 1e-6:
            # so many columns that the sign beside them would push the last out of the card: it gets a line of its own
            found.append(self._line(titles[0][:-1], self.caption, starts))
            starts = False
            titles[0] = titles[0][-1:]
            widths = self._column_widths(titles, cells, places)
        row_width = sum(widths) + gap * max(len(widths) - 1, 0)

        def placed(xs_from: float) -> list[float]:
            xs, x = [], xs_from
            for w in widths:
                xs.append(x)
                x += w + gap
            return xs

        if any(piece.text for pieces in titles for piece in pieces):
            def draw_titles(x: float, y: float, w: float, budget: int) -> tuple[list[Shape], int]:
                return [shape for at, cell_width, pieces in zip(placed(x), widths, titles)
                        for shape in self._draw_pieces(pieces, at, y, self.caption.line, 0, cell_width)[0]], 0

            found.append(CardLine(1, self.caption.line, row_width, starts, draw_titles))
            starts = False
        if not rows and part.get("empty"):
            found.append(self._line([Piece(part["empty"], self.body, LICHEN)], self.body, starts))
            starts = False
        for row, pieces_of in zip(shown, cells):
            row_id = row.get("id")
            items = [cell.get("item") for cell in row.get("cells", [])]
            inner = sum(p.click is not None for pieces in pieces_of for p in pieces)
            height = max(self.body.line, self.sizes.hit if row_id is not None or inner else 0, self.sizes.icon if places else 0)

            def draw_row(x: float, y: float, w: float, budget: int, pieces_of=pieces_of, row_id=row_id, height=height,
                         items=items) -> tuple[list[Shape], int]:
                drawn: list[Shape] = []
                used = 0
                for number, (at, cell_width, pieces) in enumerate(zip(placed(x), widths, pieces_of)):
                    place = places.get(number, 0.0)
                    if place and items[number] is not None:
                        drawn += self._icon(items[number], at, y, height)
                    more, u = self._draw_pieces(pieces, at + place, y, height, budget - used, cell_width - place, cell=True)
                    drawn += more
                    used += u
                if row_id is not None and budget > 0:  # a clickable row is one button drawn from its cells
                    return [Button(x, y, w, height, " ".join(p.text for pieces in pieces_of for p in pieces), click(row_id), self.body.size,
                                   face=self.body.face, weight=self.body.weight, drawn=tuple(drawn))], 1
                return drawn, used

            found.append(CardLine(1, height, row_width, starts, draw_row, 1 if row_id is not None else inner))
            starts = False
        total = part.get("total")
        hidden = (total - len(shown)) if total is not None else len(rows) - len(shown)
        if hidden > 0:
            found.append(self._line([Piece(f"{hidden} more rows", self.caption, LICHEN)], self.caption, starts))
        return found


def _narrowed(widths: Sequence[float], least: Sequence[float], room: float) -> list[float]:
    """The widths, the widest made narrower until all fit in `room`: none passes one common width, but none goes below its own
    `least` (a sum of `least` over `room` stays over it)."""
    if sum(widths) <= room:
        return list(widths)
    low, high = 0.0, max(widths)  # the common width: the largest that fits
    for _ in range(40):
        most = (low + high) / 2
        fits = sum(max(min(w, most), floor) for w, floor in zip(widths, least)) <= room
        low, high = (most, high) if fits else (low, most)
    return [max(min(w, low), floor) for w, floor in zip(widths, least)]


def _text(x: float, y: float, text: str, font: Font, colour: str) -> Text:
    return Text(x, y, text, colour, font.size, face=font.face, weight=font.weight, backed=False, line=font.line)


def leaf_button(sizes: Sizes, measure: Measure, x: float, y: float, w: float, h: float, text: str, action: Callable[[], object],
                font: Font, drag: Callable[[float, float, bool], object] | None = None, colour: str = VELLUM) -> Button:
    """A button drawn from shapes: a leaf-cornered Understory surface with a Bark border, and its text in the middle."""
    large, small = sizes.corners("button")
    text_width = width(measure, text, font)
    drawn = (RoundedBox(x, y, w, h, fill=UNDERSTORY, large=large, small=small, border=BARK, border_width=sizes.border),
             Text(x + (w - text_width) / 2, y, text, colour, font.size, face=font.face, weight=font.weight, backed=False, line=h))
    return Button(x, y, w, h, text, action, font.size, drag, face=font.face, weight=font.weight, drawn=drawn)


def chip_shapes(sizes: Sizes, measure: Measure, x: float, y: float, w: float, h: float, piece: Piece) -> list[Shape]:
    large, small = sizes.corners("chip")
    text_width = width(measure, piece.text, piece.font)
    return [RoundedBox(x, y, w, h, fill=piece.fill, large=large, small=small, border=CHIP_RING.hex if piece.ring else None,
                       border_width=sizes.border, border_opacity=CHIP_RING.opacity),
            Text(x + (w - text_width) / 2, y, piece.text, piece.colour, piece.font.size, face=piece.font.face, weight=piece.font.weight,
                 backed=False, line=h)]


# ---------------------------------------------------------------------------------------------------------------------- cards


@dataclass
class Card:
    """A plugin's card, laid out but not placed."""

    name: str
    title: str
    lines: list[CardLine]
    width: float  # from the widest line, within the bounds

    @property
    def units(self) -> int:
        return sum(line.units for line in self.lines)


def make_card(name: str, title: str, parts: Sequence[Mapping[str, Any]], cards: Cards,
              click: Callable[[str], Callable[[], object]]) -> Card:
    lines = cards.lines(parts, click)
    sizes = cards.sizes
    title_width = width(cards.measure, title, cards.label) + width(cards.measure, CHEVRON_OPEN, cards.label) + sizes.column_gap
    widest = max([line.width for line in lines] + [title_width])
    return Card(name, title, lines, min(max(widest + 2 * sizes.card_side, sizes.card_least), sizes.card_most))


def shown_lines(card: Card, cap: int) -> tuple[list[CardLine], int]:
    """The lines within the cap, and how many lines (by the cap's count) are left out."""
    shown, used = [], 0
    for line in card.lines:
        if used + line.units > cap and shown:
            break
        shown.append(line)
        used += line.units
    return shown, card.units - used


def card_height(card: Card, sizes: Sizes, cap: int, folded: bool, more_open: bool = False) -> float:
    """The card's height with its lines cut at `cap`. With "N more" open the cap is the lines that fit below the card's place,
    and "Fewer" is drawn whatever is left out. Placement decides both, and opens "N more" only for a card with more lines than
    it shows closed there (`Placed.opened`), so "Fewer" is never drawn with nothing to fold."""
    if folded:
        return sizes.bar
    if not card.lines:
        return sizes.bar
    shown, hidden = shown_lines(card, cap)
    height = sizes.bar + sizes.body_top + sizes.body_bottom
    for number, line in enumerate(shown):
        height += line.height + (sizes.part_gap if number and line.starts else 0)
    if hidden > 0 or more_open:
        height += sizes.part_gap + more_height(sizes)
    return height


def _body_height(lines: Sequence[CardLine], sizes: Sizes) -> float:
    return sum(line.height + (sizes.part_gap if number and line.starts else 0) for number, line in enumerate(lines))


def scroll_window(card: Card, sizes: Sizes, cap: int, at: int) -> tuple[int, int, int]:
    """For a card with "N more" open at `cap`: the first line shown from position `at`, how many whole lines are shown, and the
    last position (`most`), from which the window reaches the card's last line. The window has the height of the body the cap
    shows (as `card_height` adds it); from the first line, whole lines are taken while they fit, at least one."""
    lines = card.lines
    if not lines:
        return 0, 0, 0
    room = _body_height(shown_lines(card, cap)[0], sizes) + 1e-6
    most, height = len(lines) - 1, lines[-1].height
    while most > 0:
        more = lines[most - 1].height + (sizes.part_gap if lines[most].starts else 0)
        if height + more > room:
            break
        height += more
        most -= 1
    first = min(max(at, 0), most)
    count, height = 1, lines[first].height
    while first + count < len(lines):
        line = lines[first + count]
        more = line.height + (sizes.part_gap if line.starts else 0)
        if height + more > room:
            break
        height += more
        count += 1
    return first, count, most


def in_window(card: Card, sizes: Sizes, cap: int, more_open: bool, scroll: Scroll | None) -> tuple[list[CardLine], int, int]:
    """The lines that an open card draws, the number of the first of them, and how far it scrolls (0 where it does not)."""
    if more_open and scroll is not None:
        first, count, most = scroll_window(card, sizes, cap, scroll.at)
        if most > 0:
            return card.lines[first:first + count], first, most
    return shown_lines(card, cap)[0], 0, 0


def parts_in_sight(card: Card, sizes: Sizes, cap: int, more_open: bool, scroll: Scroll | None) -> set[int]:
    """The numbers of the parts of which an open card draws every line, and not only what "N more" would show."""
    lines, first, _ = in_window(card, sizes, cap, more_open, scroll)
    hidden = {at for line in (*card.lines[:first], *card.lines[first + len(lines):]) for at in line.of}
    return {at for line in lines for at in line.of} - hidden


def more_height(sizes: Sizes) -> float:
    return max(sizes.font("caption").line, sizes.hit)


def card_shapes(card: Card, sizes: Sizes, measure: Measure, rect: Rect, cap: int, folded: bool, more_open: bool, budget: int,
                fold: Callable[[], object], more: Callable[[], object], drag: Callable[[float, float, bool], object] | None,
                scroll: Scroll | None = None) -> tuple[list[Shape], int]:
    """The card's one surface, its title bar (a button that folds it, and drags it), and its lines within the cap with "N more"
    or "Fewer". Gives the shapes and how many of the plugins' buttons it used, of `budget`.

    With `scroll`, a card whose "N more" is open and whose lines still do not all fit scrolls: it shows a window of its lines
    from the scroll position, at the same height, with its place in them, Up and Down at its foot, and a `ScrollArea` over its
    body that takes the wheel. Up and Down are LeafPeek's own buttons, not among the plugins'."""
    large, small = sizes.corners("surface")
    label = sizes.font("label")
    shapes: list[Shape] = [RoundedBox(rect.x, rect.y, rect.width, rect.height, fill=GLASS.hex, opacity=GLASS.opacity, large=large,
                                      small=small, border=BARK, border_width=sizes.border)]
    chevron = CHEVRON_FOLDED if folded else CHEVRON_OPEN
    chevron_width = width(measure, chevron, label)
    inner = rect.width - 2 * sizes.card_side
    title = cut(measure, card.title, label, max(inner - chevron_width - sizes.column_gap / 2, 0))
    drawn = (Text(rect.x + sizes.card_side, rect.y, title, VELLUM, label.size, face=label.face, weight=label.weight, backed=False,
                  line=sizes.bar),
             Text(rect.right - sizes.card_side - chevron_width, rect.y, chevron, LICHEN, label.size, face=label.face, weight=label.weight,
                  backed=False, line=sizes.bar))
    shapes.append(Button(rect.x, rect.y, rect.width, sizes.bar, card.title, fold, label.size, drag, face=label.face, weight=label.weight,
                         drawn=drawn))
    used = 0
    if folded or not card.lines:
        return shapes, used
    hidden = shown_lines(card, cap)[1]
    top = rect.y + sizes.bar + sizes.body_top
    shown, first, most = in_window(card, sizes, cap, more_open, scroll)
    y, x = top, rect.x + sizes.card_side
    for number, line in enumerate(shown):
        if number and line.starts:
            y += sizes.part_gap
        drawn_line, took = line.draw(x, y, inner, budget - used)
        shapes.extend(drawn_line)
        used += took
        y += line.height
    caption = sizes.font("caption")
    if hidden > 0 or more_open:
        text = "Fewer ▴" if more_open else f"{hidden} more ▾"
        w = max(width(measure, text, caption) + sizes.chip_pad, sizes.hit)
        if most > 0:  # the foot stays where the body the cap shows ends, whichever lines are in the window
            assert scroll is not None
            y = top + _body_height(shown_lines(card, cap)[0], sizes) + sizes.part_gap
            shapes.insert(1, ScrollArea(rect.x, rect.y + sizes.bar, rect.width, rect.height - sizes.bar,
                                        lambda steps, most=most: scroll.wheel(steps, most)))
            shapes.extend(_scroll_foot(sizes, measure, rect, x + w, y, first, len(shown), len(card.lines), scroll, most))
        else:
            y += sizes.part_gap
        shapes.append(leaf_button(sizes, measure, x, y, w, more_height(sizes), text, more, caption, colour=LANTERN))
    return shapes, used


def _scroll_foot(sizes: Sizes, measure: Measure, rect: Rect, left: float, y: float, first: int, count: int, total: int,
                 scroll: Scroll, most: int) -> list[Shape]:
    """A scrolling card's foot after "Fewer ▴" (which ends at `left`): its place in its lines, then Up and Down at the right
    end, whose places depend only on the card's rectangle so that neither moves under the mouse."""
    caption, height, gap = sizes.font("caption"), more_height(sizes), sizes.column_gap / 2
    down_w = max(width(measure, "Down", caption) + sizes.chip_pad, sizes.hit)
    up_w = max(width(measure, "Up", caption) + sizes.chip_pad, sizes.hit)
    down_x = rect.right - sizes.card_side - down_w
    up_x = down_x - gap - up_w
    place = cut(measure, f"Lines {first + 1}–{first + count} of {total}", caption, max(up_x - gap - (left + gap), 0))
    found: list[Shape] = [_text(left + gap, y, place, caption, LICHEN)] if place.strip("…") else []  # a narrow card has no room for it
    return [*found, leaf_button(sizes, measure, up_x, y, up_w, height, "Up", lambda: scroll.by(-1, most), caption, colour=LANTERN),
            leaf_button(sizes, measure, down_x, y, down_w, height, "Down", lambda: scroll.by(1, most), caption, colour=LANTERN)]


# -------------------------------------------------------------------------------------------------------------------- notices


@dataclass(frozen=True)
class Notice:
    text: str
    tone: str  # bad, warning or info
    left: float | None = None  # seconds left, for the screen's own reports only


ORDER = {"bad": 0, "warning": 1, "info": 2}


def ordered(notices: Iterable[Notice]) -> list[Notice]:
    """`bad`, then `warning`, then `info`; within a tone, as given."""
    return sorted(notices, key=lambda n: ORDER.get(n.tone, 1))


@dataclass
class NoticeBlock:
    """Up to three notices, each wrapped, and "N more in Settings"; laid out but not placed."""

    notices: list[tuple[Notice, list[str]]]
    more: int
    width: float
    height: float


def notice_block(notices: Sequence[Notice], sizes: Sizes, measure: Measure) -> NoticeBlock | None:
    if not notices:
        return None
    small, caption = sizes.font("small"), sizes.font("caption")
    notices = ordered(notices)
    shown = notices[:NOTICES_SHOWN]
    laid = []
    widest, height = 0.0, 0.0
    for notice in shown:
        mark = width(measure, MARKS.get(notice.tone, "!") + " ", small)
        seconds = width(measure, _seconds(notice), caption) + sizes.column_gap / 2 if notice.left is not None else 0
        room = sizes.notice_most - sizes.stripe - 2 * sizes.notice_h - mark - seconds
        lines = wrap(measure, notice.text, small, room)
        widest = max(widest, sizes.stripe + 2 * sizes.notice_h + mark + seconds + max(width(measure, line, small) for line in lines))
        height += len(lines) * small.line + 2 * sizes.notice_v + (sizes.notice_gap if laid else 0)
        laid.append((notice, lines))
    more = len(notices) - len(shown)
    if more:
        text = f"{more} more in Settings"
        widest = max(widest, width(measure, text, caption) + sizes.chip_pad)
        height += sizes.notice_gap + more_height(sizes)
    return NoticeBlock(laid, more, min(widest, sizes.notice_most), height)


@dataclass(frozen=True)
class NowLine:
    """What does not read now, in one line near the dock: quiet, without a mark and not among the notices, since nothing is wrong with LeafPeek."""

    text: str
    width: float
    height: float


def now_line(text: str, sizes: Sizes, measure: Measure) -> NowLine:
    small = sizes.font("small")
    text = cut(measure, text, small, sizes.notice_most - 2 * sizes.notice_h)
    return NowLine(text, width(measure, text, small) + 2 * sizes.notice_h, small.line + 2 * sizes.notice_v)


def now_place(line: NowLine, dock: Rect, notices: Rect | None, keep: Sequence[KeepOut], taken: Sequence[Rect], sizes: Sizes, picture: tuple[float, float]) -> Placed | None:
    """Where the line stands: under the dock, else under the notices, right of the dock, or above it. It is placed last and moves nothing, so that no card jumps when it comes or goes.
    It lies over nothing: without a free place it is left out. Over the item details, which open anywhere, it is dimmed like everything else, and does not go to another place, since they move with the mouse."""
    gap = sizes.notice_gap
    places = [(dock.x, dock.bottom + gap), *([(notices.x, notices.bottom + gap)] if notices is not None else []), (dock.right + gap, dock.y + (dock.height - line.height) / 2), (dock.x, dock.y - gap - line.height)]
    blocking = [*(k.rect for k in keep if not k.dims), dock, *([notices] if notices is not None else []), *taken]
    rect = next((rect for rect in (Rect(x, y, line.width, line.height) for x, y in places) if inside(rect, picture) == rect and _first(rect, blocking) is None), None)
    return None if rect is None else Placed(rect, _first(rect, (k.rect for k in keep if k.dims)) is not None)


def now_shapes(line: NowLine, sizes: Sizes, x: float, y: float) -> list[Shape]:
    small = sizes.font("small")
    large, small_corner = sizes.corners("button")
    return [RoundedBox(x, y, line.width, line.height, fill=GLASS.hex, opacity=GLASS.opacity, large=large, small=small_corner),
            _text(x + sizes.notice_h, y + sizes.notice_v, line.text, small, LICHEN)]


def _seconds(notice: Notice) -> str:
    return f"{math.ceil(notice.left)} s" if notice.left is not None else ""


def notice_shapes(block: NoticeBlock, sizes: Sizes, measure: Measure, x: float, y: float, open_settings: Callable[[], object]) -> list[Shape]:
    small, caption = sizes.font("small"), sizes.font("caption")
    large, small_corner = sizes.corners("button")
    shapes: list[Shape] = []
    for notice, lines in block.notices:
        colour = look.tone(notice.tone).colour.hex
        height = len(lines) * small.line + 2 * sizes.notice_v
        shapes.append(RoundedBox(x, y, block.width, height, fill=GLASS.hex, opacity=GLASS.opacity, large=large, small=small_corner))
        shapes.append(RoundedBox(x, y, sizes.stripe, height, fill=colour, large=min(large, sizes.stripe / 2), small=0))
        mark = MARKS.get(notice.tone, "!")
        left = x + sizes.stripe + sizes.notice_h
        top = y + sizes.notice_v
        shapes.append(_text(left, top, mark, small, colour))
        mark_width = width(measure, mark + " ", small)
        seconds = _seconds(notice)
        seconds_width = width(measure, seconds, caption) if seconds else 0
        room = block.width - sizes.stripe - 2 * sizes.notice_h - mark_width - (seconds_width + sizes.column_gap / 2 if seconds else 0)
        for number, line in enumerate(lines):
            shapes.append(_text(left + mark_width, top + number * small.line, cut(measure, line, small, max(room, 0)), small, VELLUM))
        if seconds:
            shapes.append(Text(x + block.width - sizes.notice_h - seconds_width, top, seconds, MOSS, caption.size, face=caption.face,
                               weight=caption.weight, backed=False, line=small.line))
        y += height + sizes.notice_gap
    if block.more:
        text = f"{block.more} more in Settings"
        shapes.append(leaf_button(sizes, measure, x, y, max(width(measure, text, caption) + sizes.chip_pad, sizes.hit), more_height(sizes),
                                  text, open_settings, caption, colour=LANTERN))
    return shapes


# ----------------------------------------------------------------------------------------------------------------------- dock


@dataclass(frozen=True)
class DockItem:
    """`grip` (the mark, which drags the dock), `chip` (a plugin's, with a dot), `divider`, `quiet` (the countdown) or `button`."""

    kind: str
    text: str = ""
    action: Callable[[], object] | None = None
    dot: str | None = None  # for a chip: "bad", "off" (a ring), "folded" or "on"; for Show: a waiting notice's tone
    drag: Callable[[float, float, bool], object] | None = None


def chip_label(sizes: Sizes, measure: Measure, short_title: str | None, title: str) -> str:
    """The short title, or the title cut with "…" to 96t u."""
    return short_title if short_title else cut(measure, title, sizes.font("label"), sizes.chip_title)


def _item_width(item: DockItem, sizes: Sizes, measure: Measure) -> float:
    label = sizes.font("label")
    if item.kind == "grip":
        return sizes.item
    if item.kind == "divider":
        return sizes.border
    extra = sizes.dot + sizes.dot_gap if item.dot is not None else 0
    return max(width(measure, item.text, label) + sizes.chip_pad + extra, sizes.hit)


def dock_size(items: Sequence[DockItem], sizes: Sizes, measure: Measure) -> tuple[float, float]:
    widths = [_item_width(i, sizes, measure) for i in items]
    return sizes.dock_left + sum(widths) + sizes.dock_gap * max(len(widths) - 1, 0) + sizes.dock_right, sizes.item + 2 * sizes.dock_pad


DOTS = {"bad": ("bad", None), "off": (None, "moss"), "folded": ("lichen", None), "on": ("good", None),
        "warning": ("warning", None)}


def dock_shapes(items: Sequence[DockItem], sizes: Sizes, measure: Measure, x: float, y: float) -> list[Shape]:
    w, h = dock_size(items, sizes, measure)
    large, small = sizes.corners("surface")
    label = sizes.font("label")
    shapes: list[Shape] = [RoundedBox(x, y, w, h, fill=GLASS.hex, opacity=GLASS.opacity, large=large, small=small, border=BARK,
                                      border_width=sizes.border)]
    at, top = x + sizes.dock_left, y + sizes.dock_pad
    button_large, button_small = sizes.corners("button")
    for item in items:
        iw = _item_width(item, sizes, measure)
        if item.kind == "grip":
            side = sizes.item * 0.7
            drawn = tuple(mark_shapes(at + (iw - side) / 2, top + (sizes.item - side) / 2, side))
            shapes.append(Button(at, top, iw, sizes.item, "", item.action or (lambda: None), label.size, item.drag, face=label.face,
                                 weight=label.weight, drawn=drawn))
        elif item.kind == "divider":
            shapes.append(Line(at, top + sizes.item * 0.15, at, top + sizes.item * 0.85, BARK, thickness=sizes.border))
        else:
            quiet = item.kind == "quiet"
            drawn: list[Shape] = [RoundedBox(at, top, iw, sizes.item, fill=CANOPY if quiet else UNDERSTORY, large=button_large,
                                             small=button_small, border=BARK, border_width=sizes.border)]
            left = at + sizes.chip_pad / 2
            if item.dot is not None:
                fill, ring = DOTS.get(item.dot, ("lichen", None))
                drawn.append(Dot(left + sizes.dot / 2, top + sizes.item / 2, sizes.dot, fill=_tone_or_colour(fill) if fill else None,
                                 ring=_tone_or_colour(ring) if ring else None, ring_width=sizes.border))
                left += sizes.dot + sizes.dot_gap
            drawn.append(Text(left, top, item.text, LICHEN if quiet else VELLUM, label.size, face=label.face, weight=label.weight,
                              backed=False, line=sizes.item))
            shapes.append(Button(at, top, iw, sizes.item, item.text, item.action or (lambda: None), label.size, face=label.face,
                                 weight=label.weight, drawn=tuple(drawn)))
        at += iw + sizes.dock_gap
    return shapes


def _tone_or_colour(name: str) -> str:
    return look.tone(name).colour.hex if name in look.TONES else _hex(name)


# ----------------------------------------------------------------------------------------------------------------- placement


@dataclass
class CardBox:
    """A card to place: its width, its height for a line cap (`height(cap)`), its lines, and its kept place if dragged.
    `open_height(cap)` is its height with "N more" open (its "Fewer" button in place of "N more"); without one, `height`."""

    name: str
    width: float
    height: Callable[[int], float]
    units: int
    folded: bool = False
    more_open: bool = False
    dragged: tuple[float, float] | None = None
    unfold: bool = False  # the player unfolded it while it was folded for want of room: placed open, dimmed if need be
    open_height: Callable[[int], float] | None = None

    def opened_height(self, cap: int) -> float:
        return (self.open_height or self.height)(cap)


@dataclass
class Placed:
    rect: Rect
    dimmed: bool = False
    cap: int = MOST_LINES
    folded: bool = False  # folded to its title bar because the open card had no free place
    opened: bool = False  # "N more" open with more lines than the card shows closed here: drawn with "Fewer"


@dataclass
class Placement:
    dock: Placed
    notices: Placed | None
    cards: dict[str, Placed] = field(default_factory=dict)


@dataclass
class _Column:
    x: float
    cursor: float | None = None
    widest: float = 0.0


class Layout:
    """Placement with its memory: the steadied areas, the open minimap as it is held, the held card sizes (each card's
    fewest-lines height among them, which decides whether it fits in the room it is offered, above something in its column or
    before the column's end), each card's column, the title bars past their column's end, and the cards folded for want of room."""

    def __init__(self) -> None:
        self.steady = Steady()
        self.minimap_picture = MinimapPicture()
        self.widths, self.heights = Held(), Held()
        self._columns: dict[str, list[float | None]] = {}  # each card's column: [index, since, wanted elsewhere since]
        self._dimmed: dict[str, tuple[str, bool, bool]] = {}  # the cards last drawn dimmed for want of any place, by `_held_key`
        self._past_end: set[str] = set()  # the cards whose title bar was last placed past its column's end
        self._for_room: dict[str, float | None] = {}  # the cards folded for want of room, and since when the open card has fitted
        self._last_seen: dict[str, tuple[float, bool]] = {}  # each card's last picture, and whether it was dragged there

    def place(self, picture: tuple[float, float], keep: Sequence[KeepOut], sizes: Sizes, dock: tuple[float, float],
              dock_dragged: tuple[float, float] | None, minimap_right: float | None, notices: tuple[float, float] | None,
              cards: Sequence[CardBox], window: Rect | None, now: float) -> Placement:
        """The spec's "Placement": dragged items at their kept places; then the dock, the notices and the cards, each avoiding
        the keep-out areas and everything placed before it; everything inside the picture."""
        u = sizes.u
        blocking = [k.rect for k in keep if not k.dims]
        dims_only = [k.rect for k in keep if k.dims]
        every = [k.rect for k in keep if k.dims_dragged]
        beside = [k.rect for k in beside_the_minimap(keep, minimap_right, sizes) if not k.dims]
        taken: list[Rect] = []
        band = band_of(keep, picture)
        # A card that is missing from this picture, or that the player dragged, is not placed here: when it comes back, nothing
        # is remembered of it having been dimmed, or past its column's end.
        placing = {card.name for card in cards if card.dragged is None}
        dragging = {card.name for card in cards if card.dragged is not None}
        # A card missing from the pictures for 3 s, or whose drag began or ended, comes back as a new card: its column, sizes and
        # fold for want of room are forgotten. Missing for less, it is the same card, as after a plugin's brief restart. Dragged
        # or not, a card's last picture counts, and a drag that began or ended while it was missing counts when it comes back.
        # Times are the pictures': pictures that stop for 3 s end the memory of the cards on them too, as of a card missing.
        for name, (at, was_dragged) in list(self._last_seen.items()):
            if now - at >= HOLD or name in placing and was_dragged or name in dragging and not was_dragged:
                self._forget_card(name)
        self._last_seen.update({name: (now, name in dragging) for name in placing | dragging})
        self._past_end &= placing
        for name in self._dimmed.keys() - placing:
            del self._dimmed[name]
            self.heights.forget((name, "dimmed"))

        def dimmed_by(rect: Rect, dragged: bool) -> bool:
            return any(rect.meets(r) for r in (every if dragged else dims_only))

        # 1. what the player dragged
        placed_cards: dict[str, Placed] = {}
        for card in cards:
            if card.dragged is not None:
                w = self.widths.keep(card.name, card.width, now)
                # "N more" open: the lines that fit down to the band from where the player put it, never fewer than when closed
                opened = card.more_open and not card.folded and card.units > MOST_LINES
                cap = self._open_cap(card, card.dragged[1], band, MOST_LINES) if opened else MOST_LINES
                if card.folded:
                    self._forget_open(card.name)
                h = self._keep_height(_held_key(card), (card.opened_height if opened else card.height)(cap), now)
                rect = inside(Rect(card.dragged[0], card.dragged[1], w, h), picture)
                placed_cards[card.name] = Placed(rect, dimmed_by(rect, True), cap, opened=opened)
                taken.append(rect)
        dock_rect: Rect
        dock_dim = False
        if dock_dragged is not None:
            dock_rect = inside(Rect(dock_dragged[0], dock_dragged[1], *dock), picture)
            dock_dim = dimmed_by(dock_rect, True)
        else:
            # 2. the dock
            first = (minimap_right + DOCK_AFTER_MINIMAP * u) if minimap_right is not None else DOCK_FALLBACK_X * u
            dock_rect = Rect(first, DOCK_Y * u, *dock)
            while (hit := _first(dock_rect, beside + taken)) is not None:
                dock_rect = replace(dock_rect, x=hit.right + sizes.dock_gap)
            if dock_rect.right > picture[0]:
                dock_rect, dock_dim = Rect(first, DOCK_Y * u, *dock), True
            dock_rect = inside(dock_rect, picture)
            dock_dim = dock_dim or dimmed_by(dock_rect, False)
        taken.append(dock_rect)
        # 3. the notices, which also keep clear of the open settings window
        notices_placed = None
        if notices is not None:
            first = Rect(dock_rect.x, dock_rect.bottom + sizes.notice_gap, *notices)
            rect = self._free(first, beside + taken + ([window] if window is not None else []), picture, band, sizes.gap)
            notices_placed = Placed(inside(first, picture), True) if rect is None else Placed(inside(rect, picture), dimmed_by(rect, False))
            taken.append(notices_placed.rect)

        # 4. the cards, in the view's order
        fixed = blocking + taken  # what was placed before the cards: the column's own cards never push its end down

        def end_of(column: _Column, w: float) -> float:
            """Where a column ends for a card `w` wide: above the chat box allowance where it reaches over the chat box, else at
            the band; never above its top plus a title bar. The top here is below the areas, the dock, the notices and the
            dragged cards, not below the cards placed in the column: counted, they moved the end down with each card, so that
            title bars could be stacked past a chat-box column's end, under a card that fills the column."""
            top = self._start(column, w, sizes, fixed)
            return max(band - (CHAT * u if column.x < CHAT_WIDTH * u else 0), top + sizes.bar)

        def end_at_band(column: _Column, w: float) -> float:
            """A column's end with no chat box allowance: the last resort of a title bar with no place before its column's end.
            The chat box is not read; the band, where a card with no place at all would be drawn dimmed, is."""
            return max(band, self._start(column, w, sizes, fixed) + sizes.bar)

        def next_x(last: _Column, w: float, obstacles: list[Rect]) -> float:
            """Where the column after `last` starts: 8 u right of its widest card, or, when it holds none (the card it was opened
            for did not fit), 8 u right of what kept that card out of it between the column's top and the band."""
            if last.widest:
                return last.x + last.widest + sizes.gap
            meeting = [r.right for r in obstacles if r.x < last.x + w and last.x < r.right and r.bottom > COLUMN_TOP * u and r.y < band]
            return max([last.x + w, *meeting]) + sizes.gap

        columns = [_Column(COLUMN_X * u)]
        current = 0

        def drop_empty(k: int) -> None:
            """Drop the columns after column `k` that hold no card yet."""
            while len(columns) > k + 1 and columns[-1].cursor is None and not columns[-1].widest:
                columns.pop()

        for card in cards:
            if card.dragged is not None:
                continue
            w = self.widths.keep(card.name, card.width, now)
            if not card.folded:
                # its height at its fewest lines, held like its other sizes: `_room` judges by it whether the card fits in the
                # room above something it meets or before its column's end, so that a card whose first lines change height
                # does not come and go
                self.heights.keep(_least_key(card.name), card.height(_fewest(card)), now)
            obstacles = blocking + taken
            found = self._search(card, w, columns, current, sizes, obstacles, end_of, next_x, picture, now)
            natural, went_back = found if found is not None else (None, False)
            # Whether it has a free place open is whether the search found one; the column hold then chooses among places only
            # for the way the card is drawn, so that a card drawn folded for want of room keeps its title bar's column, and the
            # open places it is not drawn at never count as moves.
            was_for_room = card.name in self._for_room
            for_room = self._fold_for_room(card, natural is not None, now)
            box = card
            if card.folded or for_room:
                # A card drawn folded, by the player or for want of room, shows no lines: its open heights are not held meanwhile.
                # It then fits again as soon as there is room for it at the lines it would show, not only once there is room for
                # the height it had before it was folded.
                self._forget_open(card.name)
            if for_room:  # no free place for it open: its title bar alone, which usually finds one
                box = replace(card, folded=True, more_open=False, height=lambda cap: sizes.bar)
                found = self._search(box, w, columns, current, sizes, obstacles, end_of, next_x, picture, now)
                natural, went_back = found if found is not None else (None, False)
            ends = end_of
            if box.folded and natural is None:
                # No place for its title bar before any column's end: past a chat-box column's end, over the chat box, which is
                # not read, rather than dimmed in its first slot, which often lies over the band. Held by the same end.
                ends = end_at_band
                found = self._search(box, w, columns, current, sizes, obstacles, ends, next_x, picture, now)
                natural, went_back = found if found is not None else (None, False)
            # The column hold, for the card as it is drawn: open, folded by the player, or its title bar folded for want of room.
            # On the picture where the card folds for want of room, or opens again, it takes its natural place, which counts as a
            # move: the column it held in its other form says nothing about where its new form fits, and holding it there would
            # put its title bar in the room a later card needs, folding that card too.
            if for_room != was_for_room and natural is not None and card.name in self._columns:
                self._columns[card.name] = [natural[0], now, None]
            # A title bar last placed past its column's end is held by the end it was placed by: judged by the ordinary end, it
            # would leave at once, and come back as soon as its other place was gone.
            past_end = box.folded and card.name in self._past_end
            choice = self._hold(card.name, natural, columns, box, w, sizes, obstacles, end_at_band if past_end else ends, next_x, picture,
                                now, end_of if past_end else None)
            self._past_end.discard(card.name)
            if box.folded and choice is not None and choice[1][0].y >= end_of(columns[choice[0]], w):
                self._past_end.add(card.name)
            if choice is None:  # no free place in the picture, even for its title bar: the next slot of its column, dimmed
                # Its column is the one it is held in, so that it stays there while its place comes and goes; without one, or
                # where that one is too narrow for it now, the column of the card before it, where it is held from then on.
                k = self._held_column(card.name, columns, w, obstacles, next_x, picture)
                if k is None:
                    k = current
                    self._columns[card.name] = [k, now, None]
                start = self._start(columns[k], w, sizes, obstacles)
                cursor = max(columns[k].cursor or start, start)
                cap = MOST_LINES if box.folded else _fewest(box)
                opened = box.more_open and not box.folded and box.units > cap  # as on a free place: "Fewer" only with something to fold
                real = (box.opened_height if opened else box.height)(cap)
                h = self._keep_dimmed_height(box, real, now)
                rect = inside(Rect(columns[k].x, cursor, w, real), picture)
                held = inside(Rect(columns[k].x, cursor, w, h), picture)
                # As on a free place, a held height never carries it onto something. What it lies on at its height now does not
                # count, since it has no place clear of that: it is cut back to 8 u above what it would newly meet below, or,
                # where it would be moved up onto something above, to the picture's bottom.
                met = [r for r in obstacles if held.meets(r) and not rect.meets(r)]
                if met:
                    h = max(real, min([picture[1], *(r.y - sizes.gap for r in met if r.y >= rect.bottom)]) - rect.y)
                rect = inside(Rect(columns[k].x, cursor, w, h), picture)
                placed_cards[card.name] = Placed(rect, True, cap, for_room, opened)
                taken.append(rect)
                # Drawn in this column, it counts in the column's width, and the columns its searches made beyond it are
                # dropped, as for a card placed: the next column's x then does not depend on whether it had a place.
                columns[k].widest = max(columns[k].widest, w)
                drop_empty(k)
                current = max(current, k)  # the cards after it go on from its column, as after a card placed there
                continue
            self._dimmed.pop(card.name, None)
            k, (rect, cap, opened) = choice
            h = self._keep_height(_held_key(box), (box.opened_height if opened else box.height)(cap), now)
            if h > rect.height and not opened:
                # A closed card's held height never carries it past its column's end: it is cut back to the room's end, so its
                # height stays steady there while its lines' heights change. A card with "N more" open reaches past the column's
                # end on purpose (down to the band), so only what lies below it limits its held height. One whose "N more" the
                # player opened but whose lines are back at its cap, drawn closed, is cut at the column's end without the chat
                # box allowance, the band: cut at the allowance, it was drawn past it and cut back by turns as its lines crossed
                # its cap. Right of the chat box the two ends are the same.
                end = end_at_band(columns[k], w) if box.more_open else ends(columns[k], w)
                if rect.y + h > end:
                    h = max(rect.height, end - rect.y)
            met = [r for r in obstacles if replace(rect, height=h).meets(r)] if h > rect.height else []
            if met:  # a held height never carries a card onto what lies below it: it is cut back to 8 u above it
                h = max(rect.height, min(r.y for r in met) - sizes.gap - rect.y)
            rect = inside(replace(rect, height=h), picture)
            # never drawn at full strength where it meets something (the place found always lies clear; this is the safety net)
            placed_cards[card.name] = Placed(rect, dimmed_by(rect, False) or _first(rect, obstacles) is not None, cap, for_room, opened)
            taken.append(rect)
            columns[k].cursor = rect.bottom + sizes.gap
            columns[k].widest = max(columns[k].widest, w)
            # A column with no card yet that a search made beyond this one took its x from the column before it as it was then
            # (often empty, while an earlier card looked for room and found none). Made again when next needed, it starts 8 u
            # right of the cards now in the columns before it, so a column's x does not depend on which searches came first.
            drop_empty(k)
            current = max(current, k) if went_back else k  # the cards after one that went back still go on from where it was
        return Placement(Placed(dock_rect, dock_dim), notices_placed, {c.name: placed_cards[c.name] for c in cards if c.name in placed_cards})

    def _keep_height(self, key: tuple[str, bool, bool], value: float, now: float) -> float:
        """Holds the card's height under `key`. An unfolded card's height held under the other "N more" key is dropped: it is
        from before the player opened or closed "N more", and `_fit` would otherwise go on judging by it with no time limit
        (nothing keeps that key while the player leaves "N more" as it is), or show it again when "N more" is next toggled."""
        name, folded, more_open = key
        if not folded:
            self.heights.forget((name, False, not more_open))
        return self.heights.keep(key, value, now)

    def _keep_dimmed_height(self, card: CardBox, value: float, now: float) -> float:
        """Holds the height of a card drawn dimmed, from the picture where it was first drawn so: a height from while it had a
        place, or from before the player folded it or opened or closed its "N more", does not count. The height `_keep_height`
        holds goes on beside it, for when the card has a place again."""
        key = _held_key(card)
        self._keep_height(key, value, now)
        if self._dimmed.get(card.name) != key:
            self.heights.forget((card.name, "dimmed"))
            self._dimmed[card.name] = key
        return self.heights.keep((card.name, "dimmed"), value, now)

    def _forget_card(self, name: str) -> None:
        """Forget all that is remembered of a card: its sizes, its column, its fold for want of room."""
        self.widths.forget_card(name)
        self.heights.forget_card(name)
        self._columns.pop(name, None)
        self._for_room.pop(name, None)
        self._last_seen.pop(name, None)

    def _forget_open(self, name: str) -> None:
        """Drop the card's open heights held, with "N more" closed and open, and its fewest-lines height."""
        self.heights.forget((name, False, False))
        self.heights.forget((name, False, True))
        self.heights.forget(_least_key(name))

    def _search(self, card: CardBox, w: float, columns: list[_Column], current: int, sizes: Sizes, obstacles: list[Rect],
                end_of: Callable[[_Column, float], float], next_x: Callable[[_Column, float, list[Rect]], float],
                picture: tuple[float, float], now: float) -> tuple[tuple[int, tuple[Rect, int, bool]], bool] | None:
        """The first free place from the card's column rightwards, making columns while they fit in the picture; else the first
        in an earlier column. Gives (column, (place, line cap, "N more" opened)) and whether it went back, or None."""
        k = current
        while True:
            if k >= len(columns):
                x = next_x(columns[-1], w, obstacles)
                if x + w > picture[0]:
                    break
                columns.append(_Column(x))
            found = self._fit(columns[k], card, w, sizes, obstacles, end_of, picture, now)
            if found is not None:
                return (k, found), False
            k += 1
        for k in range(current):  # no free place from its column rightwards: the first in an earlier column
            found = self._fit(columns[k], card, w, sizes, obstacles, end_of, picture, now)
            if found is not None:
                return (k, found), True
        return None

    def _fold_for_room(self, card: CardBox, fits: bool, now: float) -> bool:
        """Whether the card is folded to its title bar for want of room: at once when it has no free place open, and until it
        has fitted open again for 3 s, so that it does not fold and unfold with each picture. Never for a card the player
        folded or unfolded."""
        if card.folded or card.unfold:
            self._for_room.pop(card.name, None)
            return False
        if not fits:
            self._for_room[card.name] = None
            return True
        if card.name not in self._for_room:
            return False
        since = self._for_room[card.name]
        if since is None:
            self._for_room[card.name] = since = now
        if now - since >= HOLD:
            del self._for_room[card.name]
            return False
        return True

    def _hold(self, name: str, natural: tuple[int, tuple[Rect, int, bool]] | None, columns: list[_Column],
              card: CardBox, w: float, sizes: Sizes, obstacles: list[Rect], end_of: Callable[[_Column, float], float],
              next_x: Callable[[_Column, float, list[Rect]], float], picture: tuple[float, float], now: float,
              own_end: Callable[[_Column, float], float] | None = None) -> tuple[int, tuple[Rect, int, bool]] | None:
        """A card goes back to an earlier column only after it has fitted there for 3 s, and no sooner than 3 s after it last
        changed column. It is never kept in a column where it no longer fits within the column's end: it then takes its natural
        place at once, and that counts as its last change of column. `card` is the card as it is drawn: a card folded for want
        of room is held by its title bar's place, under the same record.

        `own_end`, the columns' ordinary end, is given for a title bar last placed past it. Such a place is a last resort in
        whichever column it was found, so while its place in its column is still past that end, it is held there from a later
        column as from an earlier one."""
        held = self._columns.get(name)
        if natural is None:
            return None
        k = natural[0]
        if held is None:
            self._columns[name] = [k, now, None]
            return natural
        column, since, wanted = held
        if k == column:
            held[2] = None
            return natural
        # A later column moves at once: either the search tried the held column first and the card did not fit there, or the
        # held column lies behind the card above and the card keeps its order by moving on. An earlier column is held, whether
        # or not it lies behind the card above, so that the card does not jump between two columns as the room in one comes
        # and goes.
        if k > column and own_end is None:
            self._columns[name] = [k, now, None]
            return natural
        if wanted is None:
            held[2] = wanted = now
        if now - wanted >= HOLD and now - since >= HOLD:
            self._columns[name] = [k, now, None]
            return natural
        at = self._held_column(name, columns, w, obstacles, next_x, picture)
        kept = self._fit(columns[at], card, w, sizes, obstacles, end_of, picture, now) if at is not None else None
        if at is None or kept is None or own_end is not None and k > at and kept[0].y < own_end(columns[at], w):
            self._columns[name] = [k, now, None]
            return natural
        return at, kept

    def _held_column(self, name: str, columns: list[_Column], w: float, obstacles: list[Rect],
                     next_x: Callable[[_Column, float, list[Rect]], float], picture: tuple[float, float]) -> int | None:
        """The column the card is held in, made again when it lies beyond those made, or None when it has none or is too wide
        for it inside the picture."""
        held = self._columns.get(name)
        if held is None:
            return None
        column = int(held[0])
        while column >= len(columns):
            x = next_x(columns[-1], w, obstacles)
            if x + w > picture[0]:
                return None
            columns.append(_Column(x))
        return column if columns[column].x + w <= picture[0] + 1e-6 else None

    def _start(self, column: _Column, w: float, sizes: Sizes, obstacles: list[Rect]) -> float:
        """The column's top: 142 u, or below any keep-out area or item that reaches lower across the column's width from above."""
        start = COLUMN_TOP * sizes.u
        changed = True
        while changed:
            changed = False
            for r in obstacles:
                if r.x < column.x + w and column.x < r.right and r.y <= start < r.bottom + sizes.gap:
                    start, changed = r.bottom + sizes.gap, True
        return start

    def _fit(self, column: _Column, card: CardBox, w: float, sizes: Sizes, obstacles: list[Rect], end_of: Callable[[_Column, float], float],
             picture: tuple[float, float], now: float) -> tuple[Rect, int, bool] | None:
        """The card's place in this column below its cursor, its line cap there and whether its "N more" is open there, or None
        when it does not fit even at its fewest lines (4, or all its lines when it has fewer) before the column's end.

        Going down the column, the first place where it fits at its fewest lines wins. At each place tried, the card's rectangle
        (at the lines that fit before the column's end, by held height) is checked against what lies in the column. Where it
        meets something whose top lies below its own, the room above that thing counts as a place, ending 8 u above it or at the
        column's end, whichever comes first. Where it meets nothing, the room ends at the column's end. Both are one rule
        (`_room`): an area opening over the middle of the column and the room shrinking at the column's end both make the card
        shorter in place, down to its fewest lines. Where the room above is too small, it moves past the thing it meets that
        ends highest, the one it can leave soonest, so the order of the obstacles never makes it skip a free place.

        A column too narrow for the card before the picture's right edge is refused: kept inside the picture, the card would be
        slid left onto what this place was chosen to avoid."""
        if column.x + w > picture[0] + 1e-6:
            return None
        end = end_of(column, w)
        start = self._start(column, w, sizes, obstacles)
        y = max(column.cursor if column.cursor is not None else start, start)
        key = (card.name, card.folded, False)  # an open card is placed by its closed height
        while True:
            # `_start` walks down past whatever reaches below the column's top, the band too, and `end_of` always leaves a title
            # bar's room below the column's top: a place found there would lie below the picture, and `inside` would lift it
            # back over the band or a card. The band reaches to the picture's bottom, so no free place starts this low.
            if y >= picture[1]:
                return None
            if card.folded:
                cap = MOST_LINES
            else:
                cap = _fewest(card)
                for trying in range(min(MOST_LINES, max(card.units, 1)), cap - 1, -1):
                    if y + self.heights.see(key, card.height(trying), now) <= end:
                        cap = trying
                        break
            h = self.heights.see(key, card.height(cap), now)
            rect = Rect(column.x, y, w, h)
            met = [r for r in obstacles if rect.meets(r)]
            if not met:
                if card.folded:
                    # A title bar fits where its top lies before the column's end: it may reach past that end by less than
                    # its own height, so a card folded for want of room still finds a place under a column filled almost
                    # to its end, but no second title bar starts below it, past the end, over the chat box.
                    return (rect, cap, False) if y < end else None
                return self._room(column, card, w, y, end, obstacles, picture, now)
            top = min(r.y for r in met)
            if not card.folded and top > y:  # the room above what it meets, at fewer lines
                found = self._room(column, card, w, y, min(top - sizes.gap, end), obstacles, picture, now)
                if found is not None:
                    return found
            y = min(r.bottom for r in met) + sizes.gap  # past the thing it can leave soonest: no free place skipped

    def _room(self, column: _Column, card: CardBox, w: float, y: float, room_end: float, obstacles: list[Rect],
              picture: tuple[float, float], now: float) -> tuple[Rect, int, bool] | None:
        """The unfolded card's place at `y` in the room down to `room_end` (the column's end, or 8 u above something it meets),
        or None when its fewest lines do not fit there. Whether it fits is judged by its fewest-lines height held, so that a card
        whose first lines change height does not come and go; how many lines it shows, by their heights now, so that when the
        room shrinks the card gets shorter in place (its held height is cut back in `place`) rather than folding.

        A card with "N more" open is placed where it is when closed, so it stays under the mouse that opened it, and shows the
        lines that fit below that place, down to the band or the first thing under it. "N more" is open only for a card with
        more lines than its cap there: one with nothing hidden when closed is placed closed, with no "Fewer"."""
        least = _fewest(card)
        if y + self.heights.see(_least_key(card.name), card.height(least), now) > room_end + 1e-6:
            return None
        cap = least
        for trying in range(min(MOST_LINES, max(card.units, 1)), least - 1, -1):  # by heights now, not held as in `_fit`
            if y + card.height(trying) <= room_end + 1e-6:
                cap = trying
                break
        rect = Rect(column.x, y, w, card.height(cap))
        if card.more_open and card.units > cap:
            below = [r.y for r in obstacles if r.x < rect.right and rect.x < r.right and r.bottom > y]
            cap = self._open_cap(card, y, min([*below, picture[1]]), cap)
            return replace(rect, height=card.opened_height(cap)), cap, True
        return rect, cap, False

    @staticmethod
    def _open_cap(card: CardBox, y: float, limit: float, least: int) -> int:
        """The most lines an open "N more" shows with its top at `y` and its bottom at `limit` or above; never fewer than
        `least`, its cap when closed."""
        low, high = least, max(card.units, least)
        while low < high:  # the height grows with the cap: the largest cap that fits
            middle = (low + high + 1) // 2
            if y + card.opened_height(middle) <= limit + 1e-6:
                low = middle
            else:
                high = middle - 1
        return low

    @staticmethod
    def _free(first: Rect, obstacles: list[Rect], picture: tuple[float, float], bottom: float, gap: float) -> Rect | None:
        """The first free place going down from `first`, then in the next column to the right."""
        x = first.x
        while x + first.width <= picture[0]:
            y = first.y
            while y + first.height <= bottom:
                rect = replace(first, x=x, y=y)
                hit = _first(rect, obstacles)
                if hit is None:
                    return rect
                y = hit.bottom + gap
            x += first.width + gap
        return None


def _fewest(card: CardBox) -> int:
    """The fewest lines a card shows open: 4, or all its lines when it has fewer (at least 1)."""
    return max(min(card.units, FEWEST_LINES), 1)


def _least_key(name: str) -> tuple[str, str]:
    """The key a card's fewest-lines height is held under."""
    return (name, "least")


def _held_key(card: CardBox) -> tuple[str, bool, bool]:
    """The key a card's height is held under: its name, folded and whether the player opened its "N more". Not whether "N more"
    is drawn open, which changes as its lines cross its cap: the height would then change with each picture, never held."""
    return (card.name, card.folded, card.more_open)


def band_of(keep: Sequence[KeepOut], picture: tuple[float, float]) -> float:
    return next((k.rect.y for k in keep if k.name == "status_bar"), picture[1])


def _first(rect: Rect, obstacles: Iterable[Rect]) -> Rect | None:
    return next((r for r in obstacles if rect.meets(r)), None)


# ------------------------------------------------------------------------------------------------------------ dimming


def dimmed(shapes: Iterable[Shape], opacity: float = look.DIMMED) -> list[Shape]:
    """Every shape at `opacity` (the look's `dimmed`), a button's drawing too: the canvases have no group opacity."""
    found: list[Shape] = []
    for shape in shapes:
        if isinstance(shape, Button):
            found.append(replace(shape, drawn=tuple(dimmed(shape.drawn, opacity))))
        elif isinstance(shape, RoundedBox):
            found.append(replace(shape, opacity=shape.opacity * opacity, border_opacity=shape.border_opacity * opacity))
        elif isinstance(shape, (Box, Line, Text, Dot, Picture)):
            found.append(replace(shape, opacity=shape.opacity * opacity))
        else:
            found.append(shape)
    return found


# ---------------------------------------------------------------------------------------------------------- shapes on the game


def game_shapes(shapes: Iterable[Mapping[str, Any]], sizes: Sizes, picture: tuple[float, float] | None, measure: Measure) -> list[Shape]:
    """A plugin's shapes on the game, as `leafpeek.host.ui_parts.read` gives them, as the spec's "Shapes on the game" table says."""
    found: list[Shape] = []
    for shape in shapes:
        kind = shape["shape"]
        if kind in ("outline", "line"):
            colour = colour_of(shape["tone"], shape.get("colour"))
            thickness = shape.get("thickness", 1) * sizes.u
            dash = 3 * thickness if shape["tone"] == "remembered" else 0
            if kind == "outline":
                found.append(Box(shape["x"], shape["y"], shape["width"], shape["height"], colour, thickness, dash))
            else:
                found.append(Line(shape["x1"], shape["y1"], shape["x2"], shape["y2"], colour, thickness, dash))
        else:
            found.extend(_label(shape, sizes, picture, measure))
    return found


LARGEST_LABEL = 200  # pixels, before the first picture; from then on a label is no larger than the picture is high


def _label(shape: Mapping[str, Any], sizes: Sizes, picture: tuple[float, float] | None, measure: Measure) -> list[Shape]:
    strength = shape.get("strength", 3)
    tone = tone_of(shape["tone"], strength)
    mark = mark_of(tone, shape.get("mark", "auto"))
    text = f"{mark} {shape['text']}" if mark else shape["text"]
    size = min(shape["size"], picture[1] if picture is not None else LARGEST_LABEL)
    chip = shape.get("style") == "chip"
    step = look.step("chip" if chip else "label")
    line = size * step.line / step.size
    pad = size * 0.4
    text_width = measure(text, size, face="system", weight=step.weight)
    w, h = text_width + 2 * pad, line
    x, y = shape["x"], shape["y"]
    anchor = shape.get("anchor", "top-left")
    if anchor.endswith("right"):
        x -= w
    if anchor.startswith("bottom"):
        y -= h
    if picture is not None:
        rect = inside(Rect(x, y, w, h), picture)
        x, y = rect.x, rect.y
    large, small = sizes.corners("chip")
    if chip:
        colours = look.tone(tone, strength if tone in look.WITH_STRENGTH and strength else 3)
        return [RoundedBox(x, y, w, h, fill=shape.get("background") or colours.fill.hex, large=large, small=small, border=CHIP_RING.hex,
                           border_width=sizes.border, border_opacity=CHIP_RING.opacity),
                Text(x + pad, y, text, shape.get("colour") or colours.text.hex, size, face="system", weight=step.weight, backed=False, line=h)]
    return [RoundedBox(x, y, w, h, fill=GLASS.hex, opacity=GLASS.opacity, large=large, small=small),
            Text(x + pad, y, text, colour_of(tone, shape.get("colour")), size, face="system", weight=step.weight, backed=False, line=h)]
