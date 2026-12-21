"""Fonts stored as small bitmaps, and reading text with them (design section 10).

A character is accepted only when its pixels match exactly and it stands exactly as far from its neighbour as the game puts it.
A hidden character therefore always shows, as a gap that is too wide. A text can still be cut short at its end, so readers must also
check how it ends (for example with a closing bracket), and give `start` so that it cannot be cut short at its beginning.
"""

from __future__ import annotations

import functools
import json
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from leafpeek import extend

TEMPLATES = Path(__file__).parent.parent / "builtin" / "templates"

# Text the operating system draws looks different depending on how the game is run (design section 9). The files in TEMPLATES
# are the `crossover` set (the Mac's, learned from CrossOver pictures) and everything shared. Another set keeps, in
# TEMPLATES / <set> / <name>.json, an overlay of only the letters that differ there:
#     {"letters": {letter: entry, ...}, "left_out": [letter, ...]}
# Its letters replace the shared file's, and the left-out ones are removed, so a later correction to the shared file reaches
# every set. An entry may carry "predicted": true, for spacing no picture measured yet: taken from Windows' own drawing, or
# chosen by `leafpeek description-font` for want of a gap. Reading never looks at it.
# A file whose letters sit under a "letters" key (the minimap title) is overlaid there, and the overlay's other keys
# replace the shared file's.
FONT_SETS = ("crossover", "windows")
SHARED = "crossover"


CHOICES = ("auto", *FONT_SETS)  # the values of the core's `font_set` setting and of the tools' `--font-set`
FROM = {"mac": "crossover", "windows": "windows"}  # the font set of pictures from each computer


def choose_set(setting: str | None, pictures_from: str | None) -> str:
    """The font set to read with: the one the setting forces, or, with `auto` (or anything else), the one of the computer the
    pictures come from (`FrameInput.pictures_from`), and the shared set when that is not known. Nothing is detected from the
    pictures themselves (a later work item)."""
    if setting in FONT_SETS:
        return setting
    return FROM.get(pictures_from or "", SHARED)


def current_set() -> str:
    """The font set of the picture being read (`leafpeek.extend.font_set`)."""
    return extend.font_set()


def overlay_path(name: str, font_set: str) -> Path:
    return TEMPLATES / font_set / f"{name}.json"


def overlaid(name: str, font_set: str | None = None) -> dict[str, Any]:
    """The template file `name` for a font set: the shared file, with the set's overlay merged over it when it has one."""
    font_set = current_set() if font_set is None else font_set
    if font_set not in FONT_SETS:
        raise ValueError(f"unknown font set {font_set!r}; known: {', '.join(FONT_SETS)}")
    data = json.loads((TEMPLATES / f"{name}.json").read_text(encoding="utf-8"))
    path = overlay_path(name, font_set)
    if font_set == SHARED or not path.exists():
        return data
    overlay = json.loads(path.read_text(encoding="utf-8"))
    return merged(data, overlay)


def merged(shared: dict[str, Any], overlay: Mapping[str, Any]) -> dict[str, Any]:
    """`shared` with an overlay's letters in place of its own and its left-out letters removed."""
    nested = "letters" in shared
    letters = dict(shared["letters"] if nested else shared)
    letters.update(overlay.get("letters", {}))
    for c in overlay.get("left_out", ()):
        letters.pop(c, None)
    if not nested:
        return letters
    rest = {key: value for key, value in overlay.items() if key not in ("letters", "left_out")}
    return {**shared, **rest, "letters": letters}


def overlay_for(shared: Mapping[str, Any], learned: Mapping[str, Any], left_out_missing: bool) -> dict[str, Any]:
    """The overlay that turns `shared` into `learned`: the letters that differ, and, with `left_out_missing`, the shared letters
    that `learned` lacks as left out. For a file whose letters sit under a "letters" key, `learned`'s other keys go in the
    overlay as they are. `merged(shared, overlay_for(shared, learned, True))` is `learned`."""
    nested = "letters" in shared
    old, new = (shared["letters"], learned["letters"]) if nested else (shared, learned)
    overlay: dict[str, Any] = {"letters": {c: entry for c, entry in new.items() if old.get(c) != entry}}
    if left_out_missing:
        overlay["left_out"] = sorted(c for c in old if c not in new)
    if nested:
        overlay.update({key: value for key, value in learned.items() if key != "letters"})
    return overlay


def write_letters(name: str, font_set: str, learned: Mapping[str, Any], left_out_missing: bool = False) -> Path:
    """Writes a font's letters for a font set: the shared file itself for the shared set, and otherwise that set's overlay
    against the shared file, which is never changed then. Returns the path written."""
    if font_set not in FONT_SETS:
        raise ValueError(f"unknown font set {font_set!r}; known: {', '.join(FONT_SETS)}")
    if font_set == SHARED:
        path, content = TEMPLATES / f"{name}.json", dict(learned)
    else:
        shared = json.loads((TEMPLATES / f"{name}.json").read_text(encoding="utf-8"))
        path, content = overlay_path(name, font_set), overlay_for(shared, learned, left_out_missing)
        path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(content, indent=1) + "\n", encoding="utf-8", newline="\n")
    return path


def tool_font_set(given: str | None) -> str:
    """The font set a tool that learns letters writes: the one given, or on a Mac the shared set. On Windows a set must be
    given, so that letters measured from Windows pictures never replace the shared ones by mistake."""
    if given is not None:
        if given not in FONT_SETS:
            raise ValueError(f"unknown font set {given!r}; known: {', '.join(FONT_SETS)}")
        return given
    from leafpeek import platform  # only the tools need to know where they run

    if platform.here() == "windows":
        raise ValueError("on Windows, say which font set the letters are for with --font-set (windows, for letters measured"
                         " from Windows pictures)")
    return SHARED


def per_set(function: Callable | None = None, *, maxsize: int | None = None) -> Callable:
    """Like `functools.cache` (or `lru_cache(maxsize)`), but with the current font set as part of the key, for anything made
    from templates that a font set can change. Inside, `Font.load` and `overlaid` use the same current set."""

    def wrap(function: Callable) -> Callable:
        @functools.lru_cache(maxsize=maxsize)
        def of(font_set: str, *args: Any) -> Any:
            return function(*args)

        @functools.wraps(function)
        def cached(*args: Any) -> Any:
            return of(current_set(), *args)

        cached.cache_clear = of.cache_clear  # type: ignore[attr-defined]
        _CACHES.append(of)
        return cached

    return wrap(function) if function is not None else wrap


_CACHES: list = []  # every cache `per_set` made


def clear_caches() -> None:
    """Forgets everything `per_set` caches, for when the template files change (tests that write their own)."""
    for cache in _CACHES:
        cache.cache_clear()


SPACE = 3  # columns, for Arial at 12 pixels


@dataclass(frozen=True)
class Glyph:
    ink: np.ndarray
    before: int  # empty columns the character keeps on its left and right
    after: int


class Font:
    def __init__(self, glyphs: Mapping[str, Glyph]) -> None:
        self.glyphs = dict(glyphs)
        self._by_ink = {(g.ink.shape, g.ink.tobytes()): c for c, g in self.glyphs.items()}
        self._lit_from: dict[str, tuple[tuple[str, int], ...]] | None = None  # worked out when first asked for

    @classmethod
    def parse(cls, data: Mapping[str, Any]) -> Font:
        """A letters file's letters; every ink is bool, a space's empty rows too (rows of no columns)."""
        return cls({c: Glyph(np.array([[p == "#" for p in row] for row in g["rows"]], bool), g["before"], g["after"])
                    for c, g in data.items()})

    @classmethod
    def load(cls, name: str, font_set: str | None = None) -> Font:
        """The font `name` of a font set (by default the current one), with the set's overlay merged over the shared file."""
        return cls.parse(overlaid(name, font_set))

    def can_draw(self, text: str) -> bool:
        """Whether every character of the text other than a space is in the font. A reader that draws a fixed text checks
        this first: a font set may leave a letter out, and drawing it would fail."""
        return all(c == " " or c in self.glyphs for c in text) and any(c != " " for c in text)

    def draw(self, text: str, width: int | None = None, start: int | None = None) -> np.ndarray:
        """The text's ink. Letters may overlap or touch, as the game's do. A space is 3 columns, unless the font has its own. With `width`, the picture is
        that wide; with `start`, the first letter's space begins at that column."""
        letters = [(c, self.glyphs[c]) for c in text if c != " "]
        pen = max(0, -letters[0][1].before) if start is None else start
        ink = np.zeros((letters[0][1].ink.shape[0], width or 400), bool)
        for c in text:
            if c != " ":
                g = self.glyphs[c]
                ink[:, pen + g.before:pen + g.before + g.ink.shape[1]] |= g.ink
            pen += self.advance(c)
        return ink if width else ink[:, :max(pen, int(np.flatnonzero(ink.any(axis=0))[-1]) + 1)]

    def advance(self, text: str) -> int:
        """How far the pen moves for this text: for each character, its empty columns on the left, its ink and its empty
        columns on the right; a space moves it by the font's own space's right, or by 3 columns when the font has none."""
        total = 0
        for c in text:
            if c == " ":
                total += self.glyphs[" "].after if " " in self.glyphs else SPACE
            else:
                g = self.glyphs[c]
                total += g.before + g.ink.shape[1] + g.after
        return total

    def lit_from(self, letter: str) -> tuple[tuple[str, int], ...]:
        """The letters that a bright background can make look like this one, each with how many pixels it must light up: those that
        move the pen as far and whose ink, drawn from the same pen, lies inside this one's. Light only ever adds ink."""
        if self._lit_from is None:
            side = max((abs(n) + g.ink.shape[1] for g in self.glyphs.values() for n in (g.before, g.after)), default=0)
            ink = {c: self.draw(c, width=self.advance(c) + 2 * side, start=side) for c in self.glyphs if c != " "}
            self._lit_from = {c: tuple((a, int((whole & ~part).sum())) for a, part in ink.items()
                                       if a != c and part.shape == whole.shape and not (part & ~whole).any())
                              for c, whole in ink.items()}
        return self._lit_from.get(letter, ())

    def texts(self, ink: np.ndarray, start: int | None = None, limit: int | None = None) -> list[str]:
        """Every text whose drawing is exactly this ink, for fonts whose letters can touch. Two letters can look identical,
        so there may be several; the search stops after `limit` of them. `start` is the column the first letter's space begins at; by default it is not checked.

        The search holds the ink, and each letter's, as bits of one Python integer: bit number column × rows + row is the
        pixel at (row, column). Each try of a letter is then a few operations on integers, not several small NumPy calls,
        which is where the time went. The letters are read from `self.glyphs` on every call, because readers change them after
        loading. When a letter's height is not the ink's, the search with arrays below runs instead: NumPy stretches a
        letter of one row over the ink, and raises for other heights, and that is kept exactly."""
        if ink.ndim != 2 or ink.dtype != bool:
            return self._texts_with_arrays(ink, start, limit)
        rows, width = ink.shape
        letters = []
        for c, g in self.glyphs.items():
            shape = g.ink.shape
            if len(shape) != 2 or shape[0] != rows or g.ink.dtype != bool:
                return self._texts_with_arrays(ink, start, limit)
            letters.append((c, g.before, shape[1], g.after, _letter_bits(g.ink)))
        filled = np.flatnonzero(ink.any(axis=0))
        if not len(filled):
            return []
        whole = _bits(ink)
        found: list[str] = []
        dead: set[tuple[int, int]] = set()  # places from which no text fits

        def follow(pen: int, rest: int, text: str) -> None:
            place, before = (pen, rest), len(found)
            if place in dead or (limit is not None and len(found) >= limit):
                return
            if not rest:
                found.append(text)
                return
            first = ((rest & -rest).bit_length() - 1) // rows  # the first column with ink left
            for c, ahead, columns, behind, bits in letters:
                left = pen + ahead
                if left < 0 or left + columns > width or first < left:
                    continue
                placed = bits << (left * rows)
                if placed & ~whole:  # the letter has ink where the picture has none
                    continue
                after = rest & ~placed
                end = left + columns + behind
                if after & ((1 << (min(max(0, end - 1), width) * rows)) - 1):  # ink this letter should have explained
                    continue
                follow(end, after, text + c)
            if len(found) == before:
                dead.add(place)

        pens = {int(filled[0]) - g.before for g in self.glyphs.values()} if start is None else {start}
        for pen in pens:
            follow(pen, whole, "")
        return sorted(set(found))

    def _texts_with_arrays(self, ink: np.ndarray, start: int | None, limit: int | None) -> list[str]:
        """The same search as `texts`, with NumPy arrays, for letters of another height than the ink's."""
        filled = np.flatnonzero(ink.any(axis=0))
        if not len(filled):
            return []
        found: list[str] = []
        dead: set[tuple[int, bytes]] = set()  # places from which no text fits

        def follow(pen: int, rest: np.ndarray, text: str) -> None:
            place, before = (pen, rest.tobytes()), len(found)
            if place in dead or (limit is not None and len(found) >= limit):
                return
            if not rest.any():
                found.append(text)
                return
            first = int(np.flatnonzero(rest.any(axis=0))[0])
            for c, g in self.glyphs.items():
                left, width = pen + g.before, g.ink.shape[1]
                if left < 0 or left + width > ink.shape[1] or first < left or (g.ink & ~ink[:, left:left + width]).any():
                    continue
                after = rest.copy()
                after[:, left:left + width] &= ~g.ink
                end = pen + g.before + width + g.after
                if after[:, :max(0, end - 1)].any():  # ink this letter should have explained
                    continue
                follow(end, after, text + c)
            if len(found) == before:
                dead.add(place)

        pens = {int(filled[0]) - g.before for g in self.glyphs.values()} if start is None else {start}
        for pen in pens:
            follow(pen, ink.copy(), "")
        return sorted(set(found))

    def read(self, ink: np.ndarray, start: int | None = None) -> str | None:
        """The text, or None unless every pixel of ink is explained. `start` is the column the first letter's space must begin at."""
        runs = columns(ink)
        if not runs:
            return None
        text = ""
        for i, (left, right) in enumerate(runs):
            part = ink[:, left:right]
            c = self._by_ink.get((part.shape, part.tobytes()))
            if c is None or (not i and start is not None and left - self.glyphs[c].before != start):
                return None
            if i and (left - runs[i - 1][1] != self.glyphs[text[-1]].after + self.glyphs[c].before):
                return None
            text += c
        return text


def _bits(ink: np.ndarray) -> int:
    """The ink as one integer, column by column: bit number column × rows + row is the pixel at (row, column)."""
    return int.from_bytes(np.packbits(ink.T.reshape(-1), bitorder="little").tobytes(), "little")


_LETTER_BITS: dict[tuple[tuple[int, ...], bytes], int] = {}  # each letter's ink as bits, by the ink's shape and pixels


def _letter_bits(ink: np.ndarray) -> int:
    """A letter's ink as bits, remembered by its shape and pixels, so that a letter replaced or changed after loading gets its own."""
    key = (ink.shape, ink.tobytes())
    bits = _LETTER_BITS.get(key)
    if bits is None:
        if len(_LETTER_BITS) >= 10_000:  # the fonts hold a few hundred letters; only tests that make their own add more
            _LETTER_BITS.clear()
        bits = _LETTER_BITS[key] = _bits(ink)
    return bits


def columns(ink: np.ndarray) -> list[tuple[int, int]]:
    """The stretches of columns that hold ink, each as (first, one past the last)."""
    edges = np.flatnonzero(np.diff(np.r_[0, ink.any(axis=0), 0]))
    return [(int(a), int(b)) for a, b in zip(edges[::2], edges[1::2])]
