"""Fonts stored as small bitmaps, and reading text with them (design section 10).

A character is accepted only when its pixels match exactly and it stands exactly as far from its neighbour as the game puts it.
A hidden character therefore always shows, as a gap that is too wide. A text can still be cut short at its end, so readers must also
check how it ends (for example with a closing bracket), and give `start` so that it cannot be cut short at its beginning.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

TEMPLATES = Path(__file__).parent.parent / "builtin" / "templates"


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

    @classmethod
    def parse(cls, data: Mapping[str, Any]) -> Font:
        return cls({c: Glyph(np.array([[p == "#" for p in row] for row in g["rows"]]), g["before"], g["after"])
                    for c, g in data.items()})

    @classmethod
    def load(cls, name: str) -> Font:
        return cls.parse(json.loads((TEMPLATES / f"{name}.json").read_text(encoding="utf-8")))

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

    def texts(self, ink: np.ndarray, start: int | None = None, limit: int | None = None) -> list[str]:
        """Every text whose drawing is exactly this ink, for fonts whose letters can touch. Two letters can look identical,
        so there may be several; the search stops after `limit` of them. `start` is the column the first letter's space begins at; by default it is not checked."""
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


def columns(ink: np.ndarray) -> list[tuple[int, int]]:
    """The stretches of columns that hold ink, each as (first, one past the last)."""
    edges = np.flatnonzero(np.diff(np.r_[0, ink.any(axis=0), 0]))
    return [(int(a), int(b)) for a, b in zip(edges[::2], edges[1::2])]
