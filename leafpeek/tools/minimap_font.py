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
or a letter's ink is unlike the one known. So does a line whose spaces are not its widest gaps, or whose ink has fewer gaps than its title
has spaces. The cutting and grouping are shared with `leafpeek description-font` (`leafpeek.tools.letter_groups`).

The gap of each pair of letters is kept too, inside words and across a space, so that the reader can tell when something hidden has
widened one. Every pair has one gap, and one spacing of the letters gives them all (`leafpeek.engine.spacing`); gaps that disagree stop
the run, and nothing is written.
"""

from __future__ import annotations

import argparse
import re
from collections.abc import Iterable, Iterator, Mapping
from pathlib import Path

import numpy as np

from leafpeek.frames import pictures
from leafpeek.builtin import minimap
from leafpeek.engine.analysis import ReadArea, analyse, corner, interface
from leafpeek.engine.glyphs import SHARED, columns, overlaid, overlay_path, tool_font_set, write_letters
from leafpeek.frames import data
from leafpeek.tables import maps, straight
from leafpeek.tools import letter_groups
from leafpeek.tools.letter_groups import EmptyWord  # what `learn` turns into its stop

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
    """The title's two lines and their texts. A curly apostrophe typed as the table writes it ("Zelya\N{RIGHT SINGLE QUOTATION MARK}s
    Home") is taken as the straight one: learned as a letter of its own, it would have the straight one's ink."""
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
    return [(street_ink, straight(street)), (name_ink, straight(name))]


# Cutting a line into words and grouping a word's pieces into its entries are shared with description-font
# (leafpeek/tools/letter_groups.py). What stays here: how few pieces a line may have (counted over the whole line, below,
# where description-font counts word by word), the shape `_groupings` gives, and what `learn` does with each refusal.
def _words(ink: np.ndarray, text: str) -> tuple[list[list[tuple[int, int]]], list[int]] | str:
    """The pieces of ink of each word, and the gaps between words; or why the line cannot be cut so: the spaces are not the
    widest gaps, or the whole line has fewer pieces than its letters less one per word (said as the first), or its ink has
    fewer gaps than the text has spaces. The allowance for two letters that touch is checked over the whole line, not word by
    word: one word may be short by more than one piece if another is not short; `_groupings` decides. Raises `EmptyWord`."""
    letter_groups.refuse_empty_word(text)
    spaces = text.count(" ")
    if len(columns(ink)) < len(text.replace(" ", "")) - (spaces + 1):
        return letter_groups.WIDEST
    return letter_groups.words(ink, text)


def _groupings(ink: np.ndarray, runs: list[tuple[int, int]], word: str, known: Mapping[str, np.ndarray],
               pairs: bool = False) -> Iterator[tuple[dict[str, np.ndarray], list[int]]]:
    """Every way to group the word's pieces into its letters that fits the known letters, as (letter inks, gaps between letters).
    With `pairs`, one adjacent pair of letters is one entry instead (`letter_groups.groupings` gives the rules)."""
    return _inks(ink, letter_groups.groupings(ink, runs, word, known, pairs))


def _inks(ink: np.ndarray, found: Iterable[list[letter_groups.Placed]]) -> Iterator[tuple[dict[str, np.ndarray], list[int]]]:
    """Groupings as placements turned, one at a time as they come, into (entry inks, gaps between entries)."""
    for placed in found:
        yield {c: ink[:, a:b] for c, a, b in placed}, [start - end for (_, _, end), (_, start, _) in zip(placed, placed[1:])]


def _measured(gaps: dict[str, int], a: str, b: str, gap: int, space: str = "") -> None:
    """Keeps the gap between a and b, or stops the run when another was measured."""
    if gaps.setdefault(a + b, gap) != gap:
        seen = ", ".join(map(str, sorted((gap, gaps[a + b]))))
        raise SystemExit(f"the pair {a + space + b!r} shows two gaps ({seen}); nothing was written")


def learn(lines: list[Line], font: minimap.TitleFont) -> tuple[minimap.TitleFont, list[str]]:
    """The font with what the lines teach, and the words it could not settle."""
    known = dict(font.letters)
    letter_gaps, space_gaps = set(font.letter_gaps), set(font.space_gaps)
    pair_gaps, word_pair_gaps = dict(font.pair_gaps), dict(font.word_pair_gaps)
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
        texts = text.split(" ")
        for first, second, gap in zip(texts, texts[1:], spaces):
            _measured(word_pair_gaps, first[-1], second[0], gap, " ")
        pending += [(ink, runs, word) for runs, word in zip(words, texts)]
    while True:
        left = []
        for ink, runs, word in pending:
            found = list(letter_groups.settled(ink, runs, word, known))  # two of its letters may touch
            if not found:
                raise SystemExit(f"{word!r}: no grouping of its {len(runs)} pieces fits the letters already known, even with two letters"
                                 " touching; nothing was written")
            if len(found) == 1:
                known.update({c: ink[:, a:b] for c, a, b in found[0]})
                for (first, _, end), (second, begin, _) in zip(found[0], found[0][1:]):
                    letter_gaps.add(begin - end)
                    _measured(pair_gaps, first[-1], second[0], begin - end)
            else:
                left.append((ink, runs, word))
        if len(left) == len(pending):
            break
        pending = left
    learned = minimap.TitleFont(known, frozenset(letter_gaps), frozenset(space_gaps), pair_gaps, word_pair_gaps)
    if not learned.spacings():
        raise SystemExit("no spacing of the letters gives every gap seen; nothing was written")
    return learned, [w for _, _, w in pending]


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
    print(f"pairs of letters with a measured gap: {len(font.pair_gaps)} inside words, {len(font.word_pair_gaps)} across a space")
    if unsettled:
        print(f"not settled yet, for want of other titles: {', '.join(unsettled)}")
    if not args.dry_run:
        path = write_letters("minimap", font_set, font.dump(), left_out_missing=True)
        print(f"wrote {path}")
    return 0


COMMAND = ("minimap-font", "learn the full minimap title's letters from recordings whose titles you name", _arguments, _run)
