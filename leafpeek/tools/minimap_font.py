"""`leafpeek minimap-font`: learns the letters of the full minimap's title from recordings whose titles a person names.

Each `--title RECORDING "Street" "Name"` says that every frame of the recording showing the full minimap shows that title. A recording
whose frames show more than one title is refused; give a range of its frames as `RECORDING:FIRST-LAST`. A title that is not in the table
of the game's maps is refused too.

A letter can fall apart into several pieces of ink, such as the two strokes of an H, so each word's pieces are grouped into its letters.
A grouping is taken only when exactly one fits the letters already known and gives the same ink for a letter each time it appears. Words
that cannot be settled yet are tried again after the others have taught more letters, and those still unsettled at the end are reported.
Nothing is written when a letter would get two different inks.

Two letters can also touch, with no empty column between them, as the W and a of "Warning" do on Windows. A word that no grouping of
single letters fits is tried with one adjacent pair of its letters as one piece, learned as an entry of two characters. The pair must be
exactly one piece, must not have the ink of any known letter, and must be wider than each of its letters that is known; it is taken only
when exactly one grouping fits. A word that nothing fits even then stops the run, and nothing is written: the title was named wrongly,
or a letter's ink is unlike the one known.
"""

from __future__ import annotations

import argparse
import re
from itertools import combinations
from pathlib import Path

import numpy as np

from leafpeek.frames import pictures
from leafpeek.builtin import minimap
from leafpeek.engine.analysis import ReadArea, analyse, corner, interface
from leafpeek.engine.glyphs import SHARED, columns, overlaid, overlay_path, tool_font_set, write_letters
from leafpeek.frames import data
from leafpeek.tables import maps

Line = tuple[np.ndarray, str]  # a line's ink, and its text


def lines_of(pixels: np.ndarray) -> tuple[np.ndarray, np.ndarray] | None:
    """The full title's two lines in one frame, or None when the frame does not show the full minimap."""
    areas: dict[str, ReadArea] = {}
    analyse(pixels, [minimap.EXTENSION], areas=areas)
    if "minimap" not in areas:
        return None
    area = areas["minimap"]
    x, y = corner(area)
    top = interface(pixels, area)[y:y + area.height // area.scale, x:x + area.width // area.scale]
    found = minimap._button(top)
    if found is None or minimap.state(top, *found) != "full":
        return None
    return minimap.title_lines(top, *found)


def frames(source: str) -> list[Path]:
    """A recording's frames, or those of `RECORDING:FIRST-LAST`. Only a range at the end counts, so that a Windows path, with its
    drive letter's colon, is a recording."""
    ranged = re.fullmatch(r"(.+):(\d+)-(\d+)", source)
    name = ranged[1] if ranged else source
    paths = sorted((data.recording_path(name) / "frames").glob("*.png"))
    if ranged:
        first, last = int(ranged[2]), int(ranged[3])
        paths = [p for p in paths if first <= int(p.stem) <= last]
    return paths


def titled_lines(source: str, street: str, name: str) -> list[Line]:
    if not maps.titled(street, name):
        raise SystemExit(f"{street}: {name} is not a title in the table of the game's maps")
    seen = {}
    for path in frames(source):
        found = lines_of(pictures.read(str(path)))
        if found is not None:
            seen[found[0].tobytes() + found[1].tobytes()] = found
    if not seen:
        raise SystemExit(f"{source}: no frame shows the full minimap")
    if len(seen) > 1:
        raise SystemExit(f"{source}: its frames show {len(seen)} different titles; give a range of frames, as {source}:FIRST-LAST")
    street_ink, name_ink = next(iter(seen.values()))
    return [(street_ink, street), (name_ink, name)]


# `_words` and `_groupings` here have a sister copy in leafpeek/tools/description_font.py (its `_words` and `_groupings`).
# The two copies share three parts: the test that the spaces are the widest gaps, the loop that cuts the line into words,
# and the loop over `combinations` that tries each way to group a word's pieces. They differ on purpose:
#
#   W1  too few pieces      here: refused only when the whole line has fewer pieces than its letters less one per word
#                           there: refused when any one word has fewer pieces than its letters
#   W2  fewer gaps than     here: not refused; the line is cut at every gap it has, so it gives fewer words than the text
#       spaces              there: refused
#   G1  touching pairs      here: with `pairs`, one adjacent pair of letters may be one entry of one piece (`_units`)
#                           there: never; every entry is one letter
#   G2  a new letter with   here: refused whenever `known` holds a two-letter entry
#       a known pair's ink  there: never checked
#   `_groupings` returns    here: (each entry's ink, the gaps between entries)
#                           there: a list of (letter, first column, one past the last column)
#
# W1, G1 and G2 exist because minimap titles have letters that touch (Wa in Warning) and description-font does not learn
# touching letters yet. W2 is a side effect of W1 and is to be fixed by its own work item. A fix to one of the three shared
# parts must be made in both copies. The two are to become one helper once description-font learns touching letters.
class EmptyWord(ValueError):
    """A text with an empty word: two spaces in a row, or a space at its start or end."""


def _empty_word(text: str) -> None:
    if "" in text.split(" "):
        raise EmptyWord(f"{text!r} has an empty word (two spaces in a row, or a space at its start or end)")


WIDEST = "its spaces are not the widest gaps between its letters"


def _words(ink: np.ndarray, text: str) -> tuple[list[list[tuple[int, int]]], list[int]] | str:
    """The pieces of ink of each word, and the gaps between words; or why the line cannot be cut so: the spaces are not the
    widest gaps, or the whole line has fewer pieces than its letters less one per word (said as the first), or its ink has
    fewer gaps than the text has spaces. The allowance for two letters that touch is checked over the whole line, not word by
    word: one word may be short by more than one piece if another is not short; `_groupings` decides. Raises `EmptyWord`."""
    _empty_word(text)
    runs = columns(ink)
    spaces = text.count(" ")
    gaps = [b[0] - a[1] for a, b in zip(runs, runs[1:])]
    if len(runs) < len(text.replace(" ", "")) - (spaces + 1):
        return WIDEST
    if len(gaps) < spaces:
        return f"its ink has fewer gaps ({len(gaps)}) than the text has spaces ({spaces})"
    order = sorted(range(len(gaps)), key=lambda i: -gaps[i])
    cuts = sorted(order[:spaces])
    if spaces and len(gaps) > spaces and gaps[order[spaces - 1]] <= gaps[order[spaces]]:
        return WIDEST
    words, start = [], 0
    for cut in cuts:
        words.append(runs[start:cut + 1])
        start = cut + 1
    words.append(runs[start:])
    return words, [gaps[c] for c in cuts]


def _same(a: np.ndarray, b: np.ndarray) -> bool:
    return a.shape == b.shape and bool((a == b).all())


def _units(word: str, pairs: bool) -> list[list[str]]:
    """The ways to cut the word into its entries: its letters, or with `pairs` its letters with one adjacent pair as one entry."""
    if not pairs:
        return [list(word)]
    return [[*word[:i], word[i:i + 2], *word[i + 2:]] for i in range(len(word) - 1)]


# Sister copy in leafpeek/tools/description_font.py; the comment above `_words` lists how the two differ (G1, G2, what is
# returned). A fix to the loop over `combinations` must be made in both.
def _groupings(ink: np.ndarray, runs: list[tuple[int, int]], word: str, known: dict[str, np.ndarray], pairs: bool = False):
    """Every way to group the word's pieces into its letters that fits the known letters, as (letter inks, gaps between letters).
    With `pairs`, one adjacent pair of letters is one entry instead: it must be exactly one piece, must not have the ink of any known
    letter, and must be wider than each of its letters that is known."""
    for units in _units(word, pairs):
        for cuts in combinations(range(1, len(runs)), len(units) - 1):
            bounds = [0, *cuts, len(runs)]
            inks: dict[str, np.ndarray] = {}
            fits = True
            for c, a, b in zip(units, bounds, bounds[1:]):
                piece = ink[:, runs[a][0]:runs[b - 1][1]]
                if len(c) == 2 and (b - a != 1 or any(_same(piece, g) for k, g in known.items() if k != c)
                                    or any(piece.shape[1] <= known[k].shape[1] for k in c if k in known)):
                    fits = False
                    break
                ref = known.get(c, inks.get(c))
                if ref is not None and not _same(ref, piece):
                    fits = False
                    break
                if ref is None and len(c) == 1 and any(len(k) == 2 and _same(piece, g) for k, g in known.items()):
                    fits = False  # a new letter with a pair's ink: the other way round of a pair with a letter's ink
                    break
                inks[c] = piece
            if fits:
                yield inks, [runs[b][0] - runs[b - 1][1] for b in cuts]


def learn(lines: list[Line], font: minimap.TitleFont) -> tuple[minimap.TitleFont, list[str]]:
    """The font with what the lines teach, and the words it could not settle."""
    known = dict(font.letters)
    letter_gaps, space_gaps = set(font.letter_gaps), set(font.space_gaps)
    pending = []
    for ink, text in lines:
        try:
            split = _words(ink, text)
        except EmptyWord as refusal:
            raise SystemExit(f"{refusal}; nothing was written")
        if isinstance(split, str):
            raise SystemExit(f"{text!r}: {split}")
        words, spaces = split
        space_gaps.update(spaces)
        pending += [(ink, runs, word) for runs, word in zip(words, text.split(" "))]
    while True:
        left = []
        for ink, runs, word in pending:
            found = list(_groupings(ink, runs, word, known)) if len(runs) >= len(word) else []
            if not found and len(runs) >= len(word) - 1:  # two of its letters may touch
                found = list(_groupings(ink, runs, word, known, pairs=True))
            if not found:
                raise SystemExit(f"{word!r}: no grouping of its {len(runs)} pieces fits the letters already known, even with two letters"
                                 " touching; nothing was written")
            if len(found) == 1:
                inks, gaps = found[0]
                known.update(inks)
                letter_gaps.update(gaps)
            else:
                left.append((ink, runs, word))
        if len(left) == len(pending):
            break
        pending = left
    return minimap.TitleFont(known, frozenset(letter_gaps), frozenset(space_gaps)), [w for _, _, w in pending]


def _arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--title", nargs=3, action="append", required=True, metavar=("RECORDING", "STREET", "NAME"),
                        help="a recording (or RECORDING:FIRST-LAST) whose frames show this title on the full minimap")
    parser.add_argument("--dry-run", action="store_true", help="say what would be learned, and write nothing")
    parser.add_argument("--font-set", choices=("crossover", "windows"), default=None,
                        help="which computer's letters these titles show (design section 9): the shared ones (crossover, the default on"
                             " a Mac) or an overlay for windows, learned from Windows pictures alone; required on Windows")


def start(font_set: str) -> minimap.TitleFont:
    """What the learning starts from: the letters already known for this font set. Another set's letters are learned from its own
    pictures alone, so the shared letters are not assumed to hold there; its overlay, once written, lists every shared letter
    not learned as left out, so it gives exactly what was learned."""
    if font_set != SHARED and not overlay_path("minimap", font_set).exists():
        return minimap.TitleFont({}, frozenset(), frozenset())
    return minimap.TitleFont.parse(overlaid("minimap", font_set))


def _run(args: argparse.Namespace) -> int:
    try:
        font_set = tool_font_set(args.font_set)
    except ValueError as refusal:
        raise SystemExit(f"minimap-font: {refusal}; nothing was written")
    lines, sources = [], {}
    for source, street, name in args.title:
        found = titled_lines(source, street, name)
        lines += found
        for _, text in found:
            sources.setdefault(text, source)
    before = start(font_set)
    font, unsettled = learn(lines, before)
    new = sorted(set(font.letters) - set(before.letters))
    print(f"letters: {len(font.letters)} ({len(new)} new: {' '.join(new)})")
    for pair in (c for c in new if len(c) == 2):
        texts = [t for t in sources if pair in t]
        print(f"two letters that touch, learned as one entry: {pair!r}, in {', '.join(f'{t!r} ({sources[t]})' for t in texts)}")
    print(f"gaps between letters: {sorted(font.letter_gaps)}; between words: {sorted(font.space_gaps)}")
    if unsettled:
        print(f"not settled yet, for want of other titles: {', '.join(unsettled)}")
    if not args.dry_run:
        path = write_letters("minimap", font_set, font.dump(), left_out_missing=True)
        print(f"wrote {path}")
    return 0


COMMAND = ("minimap-font", "learn the full minimap title's letters from recordings whose titles you name", _arguments, _run)
