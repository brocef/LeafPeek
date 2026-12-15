"""Cutting a line of ink into its words, and grouping each word's pieces of ink into its letters: the part that the two tools
that learn letters from pictures share (`leafpeek minimap-font` and `leafpeek description-font`).

A letter can fall apart into several pieces of ink (the two strokes of an H), so a word's pieces are grouped into its letters
in every way that fits. Two letters can also touch, with no empty column between them (Windows' "Wa" of Warning in minimap
titles, the "tt" of Attack in bold item names): such a pair is one piece, and is learned as one entry of two characters.

What each tool keeps of its own: how few pieces a line may have before it is refused (minimap-font counts over the whole
line, description-font word by word), what it does with a refusal, and how it decides between groupings.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from itertools import combinations

import numpy as np

from leafpeek.engine.glyphs import columns

Run = tuple[int, int]  # a piece of ink's columns: first, one past the last
Placed = tuple[str, int, int]  # an entry (a letter, or two that touch) and its ink's columns: first, one past the last
WIDEST = "its spaces are not the widest gaps between its letters"


class EmptyWord(ValueError):
    """A text with an empty word: two spaces in a row, or a space at its start or end."""


def refuse_empty_word(text: str) -> None:
    """Raises `EmptyWord`, naming the text, when it has one."""
    if "" in text.split(" "):
        raise EmptyWord(f"{text!r} has an empty word (two spaces in a row, or a space at its start or end)")


def words(ink: np.ndarray, text: str) -> tuple[list[list[Run]], list[int]] | str:
    """The pieces of ink of each word of the text, and the gaps between words; or why the line cannot be cut so: its ink has
    fewer gaps than the text has spaces, or the spaces are not the widest gaps. Pieces are not counted against letters here.
    Raises `EmptyWord`."""
    refuse_empty_word(text)
    runs = columns(ink)
    spaces = text.count(" ")
    gaps = [b[0] - a[1] for a, b in zip(runs, runs[1:])]
    if len(gaps) < spaces:
        return f"its ink has fewer gaps ({len(gaps)}) than the text has spaces ({spaces})"
    order = sorted(range(len(gaps)), key=lambda i: -gaps[i])
    if spaces and len(gaps) > spaces and gaps[order[spaces - 1]] <= gaps[order[spaces]]:
        return WIDEST
    cuts = sorted(order[:spaces])
    found, start = [], 0
    for cut in [*cuts, len(runs) - 1]:
        found.append(runs[start:cut + 1])
        start = cut + 1
    return found, [gaps[c] for c in cuts]


def same(a: np.ndarray, b: np.ndarray) -> bool:
    return a.shape == b.shape and bool((a == b).all())


def units(word: str, pairs: bool) -> list[list[str]]:
    """The ways to cut the word into its entries: its letters, or with `pairs` its letters with one adjacent pair as one entry."""
    if not pairs:
        return [list(word)]
    return [[*word[:i], word[i:i + 2], *word[i + 2:]] for i in range(len(word) - 1)]


def groupings(ink: np.ndarray, runs: list[Run], word: str, known: Mapping[str, np.ndarray], pairs: bool = False) -> Iterator[list[Placed]]:
    """Every way to group the word's pieces into its letters that fits the known entries and gives an entry one ink. With
    `pairs`, one adjacent pair of letters is one entry instead: it must be exactly one piece, must not have the ink of any
    known entry, and must be wider than each of its letters that is known. A new letter never has a known pair's ink.

    `known` is looked in each time a grouping is tested, never copied: a caller that adds to it while this runs is heard.
    A word with no pieces of ink has no grouping."""
    if not runs:
        return
    for entries in units(word, pairs):
        for cuts in combinations(range(1, len(runs)), len(entries) - 1):
            bounds = [0, *cuts, len(runs)]
            inks: dict[str, np.ndarray] = {}
            placed: list[Placed] = []
            for c, a, b in zip(entries, bounds, bounds[1:]):
                left, right = runs[a][0], runs[b - 1][1]
                piece = ink[:, left:right]
                if len(c) == 2 and (b - a != 1 or any(same(piece, g) for k, g in known.items() if k != c)
                                    or any(piece.shape[1] <= known[k].shape[1] for k in c if k in known)):
                    break
                ref = known.get(c, inks.get(c))
                if ref is not None and not same(ref, piece):
                    break
                if ref is None and len(c) == 1 and any(len(k) == 2 and same(piece, g) for k, g in known.items()):
                    break  # a new letter with a pair's ink: the other way round of a pair with a letter's ink
                inks[c] = piece
                placed.append((c, left, right))
            else:
                yield placed


def settled(ink: np.ndarray, runs: list[Run], word: str, known: Mapping[str, np.ndarray]) -> Iterator[list[Placed]]:
    """Every grouping of the word into single letters; only when there is none, every grouping with one pair of touching
    letters as one entry. Reads `known` as it goes, as `groupings` does."""
    found = False
    for placed in groupings(ink, runs, word, known):
        found = True
        yield placed
    if not found:
        yield from groupings(ink, runs, word, known, pairs=True)
