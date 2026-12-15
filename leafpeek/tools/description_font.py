"""`leafpeek description-font`: learns the bold letters of item descriptions' names (bold14) from pictures that name their own item.

A description's first line is the item's name, in bold. In most pictures of a description LeafPeek already knows the item from
something it reads with the letters it has: the player-shop or NPC-shop row, or the inventory slot, under the mouse. That row's
text gives the names the line can show (one, or several when the row shortens the name with "..."), so the line labels itself
and nobody has to name it (`leafpeek.builtin.descriptions.name_line` finds the line and its row).

A line is cut at the gaps of each candidate name: its words at the widest gaps, each word's pieces of ink grouped into its
letters. A candidate fits when every letter it already knows has the same ink and each new letter has one ink throughout. A
line is taken only when exactly one candidate fits, in exactly one way; lines left are tried again after the others have
taught more letters. A letter's ink is learned only when lines of two different names agree on it, since a picture can name
the wrong item and a wrong label is rarely repeated with another name. The spacing is learned from the gaps between
neighbouring letters: a gap is the `after` of one letter plus the `before` of the next, and a word gap adds the space's width,
so all of them are solved together (`spacing`). Nothing is written when a letter would get two inks, a pair two gaps, or the
gaps no spacing at all; then `Clash` names the pictures and the letter or pair.

The description follows the pointer one frame late, so in a recording a line counts only when the frame before showed the same
line over the same row's text; a single picture (a report's, a task's) was checked by eye and counts alone. A run never drops
letters the overlay has unless `--allow-fewer` is given, since each run learns from nothing again.
"""

from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path

import numpy as np

from leafpeek.builtin import descriptions, inventory, player_shop, shop
from leafpeek.builtin.descriptions import candidates
from leafpeek.engine.analysis import ReadArea, analyse
from leafpeek.engine.glyphs import SHARED, Font, columns, overlaid, overlay_path, tool_font_set, write_letters
from leafpeek.frames import data, pictures
from leafpeek.tables import items
from leafpeek.tools.minimap_font import EmptyWord, _empty_word, frames

EXTENSIONS = (descriptions.EXTENSION, player_shop.EXTENSION, shop.EXTENSION, inventory.EXTENSION)
# The name lines of the pictures learned from, committed (only their white ink), read by every run with `names.json` (file to
# name), so that each run solves the spacing from every line again
FIXTURES = Path(__file__).resolve().parents[2] / "tests" / "fixtures"

SPACES = range(1, 16)  # the widths of the space the solver tries; one of 0 would not move the pen, and reading would go round forever
DEFAULT_SPACE = 4  # the Mac's, taken when the pictures do not settle the space's width
MOST_GROUPINGS = 2  # a line is taken only with exactly one; looking further is not needed


@dataclass(frozen=True)
class Line:
    ink: np.ndarray  # the name line's exact-white ink, `descriptions.NAME_HEIGHT` rows
    candidates: tuple[str, ...]  # the names it can show
    label: str  # where it came from, for the report


class Clash(Exception):
    """What the pictures teach does not agree with itself; nothing may be written."""


# `_words` and `_groupings` here have a sister copy in leafpeek/tools/minimap_font.py (its `_words` and `_groupings`).
# The two copies share three parts: the test that the spaces are the widest gaps, the loop that cuts the line into words,
# and the loop over `combinations` that tries each way to group a word's pieces. They differ on purpose:
#
#   W1  too few pieces      here: refused when any one word has fewer pieces than its letters
#                           there: refused only when the whole line has fewer pieces than its letters less one per word
#   W2  fewer gaps than     here: refused
#       spaces              there: not refused; the line is cut at every gap it has, so it gives fewer words than the text
#   G1  touching pairs      here: never; every entry is one letter
#                           there: with `pairs`, one adjacent pair of letters may be one entry of one piece (`_units`)
#   G2  a new letter with   here: never checked
#       a known pair's ink  there: refused whenever `known` holds a two-letter entry
#   `_groupings` returns    here: a list of (letter, first column, one past the last column)
#                           there: (each entry's ink, the gaps between entries)
#
# W1, G1 and G2 exist because minimap titles have letters that touch (Wa in Warning) and this tool does not learn touching
# letters yet (the tt of Attack is set aside). W2 is a side effect of minimap-font's W1 and is to be fixed by its own work
# item. A fix to one of the three shared parts must be made in both copies. The two are to become one helper once this
# tool learns touching letters.
def _words(ink: np.ndarray, text: str, pairs: bool = False) -> tuple[list[list[tuple[int, int]]], list[int]] | None:
    """The pieces of ink of each word, and the gaps between words; None when the spaces are not the widest gaps or a word has
    fewer pieces than letters (letters that touch), or the ink has fewer gaps than the text has spaces. With `pairs`, a word
    may have one piece fewer than its letters: two of them may touch. Raises `EmptyWord`."""
    _empty_word(text)
    runs = columns(ink)
    words = text.split(" ")
    gaps = [b[0] - a[1] for a, b in zip(runs, runs[1:])]
    spaces = len(words) - 1
    order = sorted(range(len(gaps)), key=lambda i: -gaps[i])
    if len(gaps) < spaces or (spaces and len(gaps) > spaces and gaps[order[spaces - 1]] <= gaps[order[spaces]]):
        return None
    cuts = sorted(order[:spaces])
    found, start = [], 0
    for cut in [*cuts, len(runs) - 1]:
        found.append(runs[start:cut + 1])
        start = cut + 1
    if any(len(pieces) < len(word) - pairs for pieces, word in zip(found, words)):
        return None
    return found, [gaps[c] for c in cuts]


Placed = tuple[str, int, int]  # a letter and its ink's columns: first, one past the last


# Sister copy in leafpeek/tools/minimap_font.py; the comment above `_words` lists how the two differ (G1, G2, what is
# returned). A fix to the loop over `combinations` must be made in both.
def _same(a: np.ndarray, b: np.ndarray) -> bool:
    return a.shape == b.shape and bool((a == b).all())


def _units(word: str, pairs: bool) -> list[list[str]]:
    """The ways to cut the word into its entries: its letters, or with `pairs` its letters with one adjacent pair as one entry."""
    if not pairs:
        return [list(word)]
    return [[*word[:i], word[i:i + 2], *word[i + 2:]] for i in range(len(word) - 1)]


def _groupings(ink: np.ndarray, runs: list[tuple[int, int]], word: str, known: Mapping[str, np.ndarray],
               pairs: bool = False) -> Iterator[list[Placed]]:
    """Every way to group a word's pieces into its letters that fits the known letters and gives a letter one ink. With
    `pairs`, one adjacent pair of letters is one entry instead: it must be exactly one piece, must not have the ink of any
    known entry, and must be wider than each of its letters that is known. A new letter never has a known pair's ink."""
    for units in _units(word, pairs):
        for cuts in combinations(range(1, len(runs)), len(units) - 1):
            bounds = [0, *cuts, len(runs)]
            inks: dict[str, np.ndarray] = {}
            placed: list[Placed] = []
            for c, a, b in zip(units, bounds, bounds[1:]):
                left, right = runs[a][0], runs[b - 1][1]
                piece = ink[:, left:right]
                if len(c) == 2 and (b - a != 1 or any(_same(piece, g) for k, g in known.items() if k != c)
                                    or any(piece.shape[1] <= known[k].shape[1] for k in c if k in known)):
                    break
                ref = known.get(c, inks.get(c))
                if ref is not None and not _same(ref, piece):
                    break
                if ref is None and len(c) == 1 and any(len(k) == 2 and _same(piece, g) for k, g in known.items()):
                    break  # a new letter with a pair's ink: the other way round of a pair with a letter's ink
                inks[c] = piece
                placed.append((c, left, right))
            else:
                yield placed


def _settled(ink: np.ndarray, runs: list[tuple[int, int]], word: str, known: Mapping[str, np.ndarray]) -> Iterator[list[Placed]]:
    """Every grouping of the word into single letters; only when there is none, every grouping with one touching pair."""
    found = False
    for placed in _groupings(ink, runs, word, known):
        found = True
        yield placed
    if not found:
        yield from _groupings(ink, runs, word, known, pairs=True)


def _fits(ink: np.ndarray, text: str, known: Mapping[str, np.ndarray], pairs: bool = False) -> list[list[list[Placed]]] | None:
    """Up to `MOST_GROUPINGS` ways the text fits the line (each a grouping of every word), or None when it cannot be cut so at all.
    With `pairs`, a word that no grouping of single letters fits may have two letters that touch, as one entry."""
    split = _words(ink, text, pairs)
    if split is None:
        return None
    found: list[list[list[Placed]]] = []

    def extend(done: list[list[Placed]], inks: dict[str, np.ndarray], left: list[tuple[list[tuple[int, int]], str]]) -> None:
        if len(found) >= MOST_GROUPINGS:
            return
        if not left:
            found.append(done)
            return
        (runs, word), rest = left[0], left[1:]
        for placed in (_settled if pairs else _groupings)(ink, runs, word, {**inks, **known}):
            more = {c: ink[:, a:b] for c, a, b in placed}
            if all(c not in inks or (inks[c].shape == more[c].shape and (inks[c] == more[c]).all()) for c in more):
                extend([*done, placed], {**inks, **more}, rest)

    extend([], {}, list(zip(split[0], text.split(" "))))
    return found


def _settle(line: Line, known: Mapping[str, np.ndarray], pairs: bool = False) -> tuple[str, list[list[Placed]]] | str:
    """The name the line shows and how its letters lie, or why it cannot be taken (yet). With `pairs`, when no candidate fits
    with single letters, two letters of a word may touch: a line single letters fit is settled the same either way."""
    names = [name for name in dict.fromkeys(line.candidates) if items.known(name) and not name.endswith("...")]
    if not names:
        return "not in the table"
    fits = {name: _fits(line.ink, name, known) for name in names}
    fitting = {name: found for name, found in fits.items() if found}
    if not fitting and pairs:
        fitting = {name: found for name in names if (found := _fits(line.ink, name, known, pairs=True))}
    if not fitting:
        return "touching letters" if all(found is None for found in fits.values()) else "none fits"
    if len(fitting) > 1:
        return "several fit"
    (name, found), = fitting.items()
    return (name, found[0]) if len(found) == 1 else "several fit"


Taken = dict[int, tuple[str, list[list[Placed]]]]
WITH_PAIRS_DISAGREES = "touching letters (taken with two letters as one entry, it disagrees with the other lines: {})"


def learn(lines: Sequence[Line], letters: Mapping[str, np.ndarray] | None = None,
          notes: list[str] | None = None) -> tuple[dict[str, dict], list[tuple[str, str]]]:
    """The letters the lines teach, as a bold14 letters file (with the space as a letter " "), and what became of each line
    ("taken: NAME" or why not), in order. `letters` are inks known before; `notes`, when given, gets what the report should
    say about the spacing. Raises `Clash` when the lines disagree.

    The lines are learned first with single letters only. Then the lines left may take two touching letters as one entry
    (the tt of Attack), and what they teach is kept only when it leaves everything learned without them as it was: no
    disagreement, and every letter's ink and spacing (and the space's width) the same. Otherwise the lines taken that way
    are set aside, and the rest is written as learned without them. (A letter no gap placed, and a space no word gap
    settled, have spacing chosen only for want of one; a gap shown by the new lines may settle it.)"""
    known = {c: np.asarray(ink, bool) for c, ink in (letters or {}).items()}
    taken: Taken = {}
    why: dict[int, str] = {}
    _rounds(lines, known, taken, why, pairs=False)
    said: list[str] = []
    written, placed = _written(lines, taken, known, said)
    if len(taken) < len(lines):
        known_more, taken_more, why_more, said_more = dict(known), dict(taken), dict(why), []
        try:
            _rounds(lines, known_more, taken_more, why_more, pairs=True)
            more, _ = _written(lines, taken_more, known_more, said_more)
            changed = sorted(c for c, entry in written.items()
                             if entry["rows"] != more[c]["rows"] or c in placed and entry != more[c])
            if changed:
                raise Clash(f"it changes {', '.join(map(repr, changed))}")
        except Clash as clash:
            for i in set(taken_more) - set(taken):
                why[i] = WITH_PAIRS_DISAGREES.format(clash)
        else:
            written, taken, why, said = more, taken_more, why_more, said_more
    if notes is not None:
        notes += said
    report = [(line.label, f"taken: {taken[i][0]}" if i in taken else why[i]) for i, line in enumerate(lines)]
    return written, report


def _rounds(lines: Sequence[Line], known: dict[str, np.ndarray], taken: Taken, why: dict[int, str], pairs: bool) -> None:
    """Settles the lines not taken yet, and learns what the taken lines agree on, again until nothing more is taken or
    learned. Raises `Clash` when the lines disagree."""
    while True:
        before = (len(taken), len(known))
        for i, line in enumerate(lines):
            if i not in taken:
                outcome = _settle(line, known, pairs)
                if isinstance(outcome, str):
                    why[i] = outcome
                else:
                    taken[i] = outcome
                    why.pop(i, None)
        known.update(_agreed(lines, taken, known))
        if (len(taken), len(known)) == before:
            break


def _written(lines: Sequence[Line], taken: Taken, known: Mapping[str, np.ndarray], notes: list[str]) -> tuple[dict[str, dict], set[str]]:
    """The letters file of what was learned, with the spacing solved from the taken lines' gaps; and the entries whose spacing
    a gap placed (the space among them when a word gap settled its width). Raises `Clash`."""
    observed, spaces = _gaps(lines, taken, known)
    said = len(notes)
    befores, afters, width = spacing(observed, spaces, notes)
    placed = {c for pair in [*observed, *spaces] for c in pair} | ({" "} if len(notes) == said and spaces else set())
    written = {c: {"rows": ["".join("#" if p else "." for p in row) for row in ink], "before": befores.get(c, 0),
                   "after": afters.get(c, 0)} for c, ink in sorted(known.items())}
    if written:
        written[" "] = {"rows": [""] * descriptions.NAME_HEIGHT, "before": 0, "after": width}
    return written, placed


def _agreed(lines: Sequence[Line], taken: Mapping[int, tuple[str, list[list[Placed]]]], known: Mapping[str, np.ndarray]) -> dict[str, np.ndarray]:
    """The letters the taken lines agree on: the ink of each letter that lines of two different names show (or that was known).
    Raises `Clash` when lines show two inks for one letter."""
    shown: dict[str, dict[bytes, tuple[np.ndarray, set[str], list[str]]]] = defaultdict(dict)
    for i, (name, grouping) in taken.items():
        for c, a, b in (one for word in grouping for one in word):
            ink = lines[i].ink[:, a:b]
            key = ink.tobytes() + bytes(str(ink.shape), "ascii")
            entry = shown[c].setdefault(key, (ink, set(), []))
            entry[1].add(name)
            if lines[i].label not in entry[2]:
                entry[2].append(lines[i].label)
    agreed = {}
    for c, inks in shown.items():
        if c in known:
            inks = {key: entry for key, entry in inks.items()
                    if entry[0].shape != known[c].shape or not (entry[0] == known[c]).all()}
            if inks:
                labels = [label for entry in inks.values() for label in entry[2]]
                raise Clash(f"the letter {c!r} has another ink than the one known in {', '.join(labels)}")
            continue
        if len(inks) > 1:
            raise Clash(f"the letter {c!r} has {len(inks)} inks: " + "; ".join(", ".join(entry[2]) for entry in inks.values()))
        ink, names, _ = next(iter(inks.values()))
        if len(names) >= 2:
            agreed[c] = ink
    return agreed


Gaps = dict[tuple[str, str], set[int]]


def _gaps(lines: Sequence[Line], taken: Mapping[int, tuple[str, list[list[Placed]]]], known: Mapping[str, np.ndarray]) -> tuple[Gaps, Gaps]:
    """The gaps between neighbouring known letters in the taken lines: within words, and across a space."""
    observed: Gaps = defaultdict(set)
    spaces: Gaps = defaultdict(set)
    where: dict[tuple[str, str, bool], list[str]] = defaultdict(list)
    for i, (_, grouping) in taken.items():
        for word in grouping:
            for (a, _, end), (b, start, _) in zip(word, word[1:]):
                if a in known and b in known:
                    observed[a, b].add(start - end)
                    where[a, b, False].append(lines[i].label)
        for first, second in zip(grouping, grouping[1:]):
            (a, _, end), (b, start, _) = first[-1], second[0]
            if a in known and b in known:
                spaces[a, b].add(start - end)
                where[a, b, True].append(lines[i].label)
    for (pairs, word_gap) in ((observed, False), (spaces, True)):
        for (a, b), seen in pairs.items():
            if len(seen) > 1:
                pair = f"{a} {b}" if word_gap else a + b
                raise Clash(f"the pair {pair!r} shows {len(seen)} gaps ({', '.join(map(str, sorted(seen)))}) in "
                            f"{', '.join(dict.fromkeys(where[a, b, word_gap]))}")
    return dict(observed), dict(spaces)


def spacing(observed: Mapping[tuple[str, str], Iterable[int]], spaces: Mapping[tuple[str, str], Iterable[int]],
            notes: list[str] | None = None) -> tuple[dict[str, int], dict[str, int], int]:
    """Each letter's `before` and `after`, and the space's width, that give every gap seen: `after[a] + before[b]` between
    neighbours a and b, and `after[a] + space + before[b]` across a space. The gaps fix only sums, so each group of letters they
    link has one free offset; it is chosen so that the group's smallest `before` is 0 (the reader needs none below -1). When
    no word gap settles the space's width, `DEFAULT_SPACE` is taken, and `notes` (when given) says so. Raises `Clash` when no
    spacing gives every gap."""
    edges = [(a, b, single(gaps), False) for (a, b), gaps in observed.items()] + \
            [(a, b, single(gaps), True) for (a, b), gaps in spaces.items()]
    solutions = {width: solved for width in SPACES if (solved := _solve(edges, width)) is not None}
    if not solutions:
        raise Clash("no spacing of the letters gives every gap seen")
    width = next(iter(solutions)) if len(solutions) == 1 else DEFAULT_SPACE if DEFAULT_SPACE in solutions else min(solutions)
    if len(solutions) > 1 and notes is not None:
        notes.append("the Mac's: no word gap settles it" if width == DEFAULT_SPACE else "the narrowest: no word gap settles it")
    befores, afters = solutions[width]
    return befores, afters, width


def single(gaps: Iterable[int]) -> int:
    (gap,) = set(gaps)
    return gap


def _solve(edges: list[tuple[str, str, int, bool]], width: int) -> tuple[dict[str, int], dict[str, int]] | None:
    """`before` and `after` for a space this wide, or None when no values give every gap."""
    links: dict[tuple[str, str], list[tuple[tuple[str, str], int]]] = defaultdict(list)  # ("after", a) or ("before", b)
    for a, b, gap, word_gap in edges:
        total = gap - width if word_gap else gap
        links["after", a].append((("before", b), total))
        links["before", b].append((("after", a), total))
    value: dict[tuple[str, str], int] = {}
    for start in sorted(links):
        if start in value:
            continue
        group, todo = [start], [start]
        value[start] = 0
        while todo:
            node = todo.pop()
            for other, total in links[node]:
                if other not in value:
                    value[other] = total - value[node]
                    group.append(other)
                    todo.append(other)
                elif value[other] != total - value[node]:
                    return None
        shift = min(value[node] for node in group if node[0] == "before")
        for node in group:  # befores down by the shift, afters up by it: every sum stays
            value[node] += -shift if node[0] == "before" else shift
    letters = {c for _, c in value}
    return ({c: value.get(("before", c), 0) for c in letters}, {c: value.get(("after", c), 0) for c in letters})


def font(letters: Mapping[str, Mapping]) -> Font:
    """The letters of a bold14 letters file as a font that reads, the space included."""
    return Font.parse(letters)


def ink_of(path: Path) -> np.ndarray | None:
    """A name line kept as a black-and-white picture: its white; None when the picture is missing or cannot be read."""
    picture = pictures.read(str(path)) if path.exists() else None
    return None if picture is None else (picture == 255).all(axis=-1)


def committed(font_set: str) -> list[Line]:
    folder = FIXTURES / font_set / "bold14"
    if not (folder / "names.json").exists():
        return []
    names = json.loads((folder / "names.json").read_text(encoding="utf-8"))
    found = []
    for file, name in sorted(names.items()):
        ink = ink_of(folder / file)
        if ink is None:
            raise SystemExit(f"description-font: the committed name line {folder / file} cannot be read; nothing was written")
        found.append(Line(ink, (name,), f"committed {file}"))
    return found


def kept_samples(folder: Path, said: list[tuple[str, str]] | None = None) -> list[Line]:
    """The samples LeafPeek kept while the owner played (`samples/bold14/` in the data folder). One that cannot be read (its
    description cut short or not as `leafpeek.engine.samples` writes it, its picture missing) is skipped and added to `said`."""
    found = []
    for path in sorted(folder.glob("*.json"), key=lambda p: (len(p.stem), p.stem)):
        try:
            about = json.loads(path.read_text(encoding="utf-8"))
            names, text = about["candidates"], about["text"]
            if not (isinstance(names, list) and names and all(isinstance(n, str) for n in names) and isinstance(text, str)):
                raise TypeError("not a sample's description")
            names = tuple(names)
        except (OSError, ValueError, KeyError, TypeError):
            about = None
        ink = ink_of(path.with_suffix(".png")) if about is not None else None
        if ink is None:
            if said is not None:
                said.append((f"sample {path.stem}", f"unreadable (its description or its picture {path.with_suffix('.png').name})"))
            continue
        found.append(Line(ink, names, f"sample {path.stem} ({text})"))
    return found


def from_pictures(source: str, font_set: str, said: list[tuple[str, str]]) -> list[Line]:
    """The name lines of a recording's, task result's or report's frames (or of `NAME:FIRST-LAST`); see `lines_of_frames`."""
    paths = frames(source)
    return lines_of_frames(paths, Path(source).name, font_set, said, after_failure(source, paths))


def after_failure(source: str, paths: Sequence[Path]) -> set[Path]:
    """The frames that the recording says came after a picture that could not be taken (a `capture_failure` since the frame
    before): they do not follow the frame before. Empty when the recording has no events that can be read."""
    events = data.recording_path(re.fullmatch(r"(.+?)(?::\d+-\d+)?", source)[1]) / "recording.jsonl"
    found: set[Path] = set()
    failed = False
    try:
        lines = events.read_text(encoding="utf-8").splitlines()
    except OSError:
        return found
    for line in lines:
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        if not isinstance(entry, dict):
            continue
        if entry.get("type") == "capture_failure":
            failed = True
        elif entry.get("type") == "frame" and isinstance(entry.get("file"), str):
            if failed:
                found.add(Path(entry["file"]).name)
            failed = False
    return {path for path in paths if path.name in found}


def lines_of_frames(paths: Sequence[Path], name: str, font_set: str, said: list[tuple[str, str]],
                    after_failure: Iterable[Path] = ()) -> list[Line]:
    """The name lines of these frames of one source, each with the candidates of the row under the mouse; what became of each
    frame with no line is added to `said`. With several frames, a line counts only when the frame before showed the same line
    over the same row's text: the description follows the pointer one frame late. A frame that cannot be read, or one that
    came after a picture that could not be taken (`after_failure`), breaks that chain."""
    found = []
    before = None
    broken = set(after_failure)
    for path in paths:
        label = f"{name}/{path.stem}"
        if path in broken:
            before = None
        pixels = pictures.read(str(path))
        if pixels is None:
            said.append((label, "the picture cannot be read"))
            before = None
            continue
        areas: dict[str, ReadArea] = {}
        readings = analyse(pixels, EXTENSIONS, areas=areas, font_set=font_set)
        line = descriptions.why_no_line(pixels, readings, areas, font_set)
        seen = None if isinstance(line, str) else (line[0].shape, line[0].tobytes(), line[1])
        previous, before = before, seen
        if isinstance(line, str):
            said.append((label, line))
            continue
        ink, text = line
        if len(paths) > 1 and seen != previous:
            said.append((f"{label} ({text})", "not in the frame before too"))
            continue
        found.append(Line(ink, tuple(candidates(text)), f"{label} ({text})"))
    return found


def lines_of(sources: Iterable[str], font_set: str) -> tuple[list[Line], list[tuple[str, str]]]:
    """Every source's name lines, the committed ones first, each distinct line once; and the pictures that gave none, with why."""
    said: list[tuple[str, str]] = []
    found = committed(font_set)
    for source in sources:
        path = Path(source).expanduser()
        if path.is_dir() and not (path / "frames").is_dir():
            found += kept_samples(path, said)
        else:
            found += from_pictures(source, font_set, said)
    distinct: dict[tuple, Line] = {}
    for line in found:
        distinct.setdefault((line.ink.shape, line.ink.tobytes(), line.candidates), line)
    return list(distinct.values()), said


def _arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("sources", nargs="*", metavar="SOURCE",
                        help="a recording (by name or path, or RECORDING:FIRST-LAST), a task result's or report's folder, or a folder of"
                             " kept samples (samples/bold14 in the data folder); the committed name lines are always read too")
    parser.add_argument("--dry-run", action="store_true", help="say what would be learned, and write nothing")
    parser.add_argument("--allow-fewer", action="store_true",
                        help="write even when letters the overlay has now would be lost (each run learns from nothing again)")
    parser.add_argument("--font-set", choices=("crossover", "windows"), default=None,
                        help="which computer's letters the pictures show (design section 9); only another set than the shared one"
                             " (windows) is written, as an overlay learned from its own pictures alone; required on Windows")


def _run(args: argparse.Namespace) -> int:
    try:
        font_set = tool_font_set(args.font_set)
    except ValueError as refusal:
        raise SystemExit(f"description-font: {refusal}; nothing was written")
    if font_set == SHARED and not args.dry_run:
        raise SystemExit("description-font: the shared bold letters are not rewritten from pictures; give --font-set windows,"
                         " or --dry-run; nothing was written")
    lines, said = lines_of(args.sources, font_set)
    notes: list[str] = []
    try:
        letters, report = learn(lines, notes=notes)
    except Clash as clash:
        print(f"nothing was written: {clash}")
        return 1
    before = set(overlaid("bold14", font_set)) - {" "} if font_set == SHARED or overlay_path("bold14", font_set).exists() else set()
    learned = sorted(set(letters) - {" "})
    lost = _shown(before - set(learned))
    singles = [c for c in learned if len(c) == 1]
    print(f"letters: {len(singles)} ({''.join(singles)}); new: {_shown(set(learned) - before) or 'none'}; lost: {lost or 'none'}")
    if len(singles) < len(learned):
        print(f"two letters that touch, learned as one entry: {_shown(set(learned) - set(singles))}")
    if " " in letters:
        print(f"space: {letters[' ']['after']} columns" + "".join(f" ({note})" for note in notes))
    for label, outcome in [*report, *said]:
        print(f"{label}: {outcome}")
    if not any(outcome.startswith("taken: ") for _, outcome in report):
        print("no line was taken; nothing was written")
        return 1
    if not learned:
        print("lines were taken, but no letter was shown by two names; nothing was written")
        return 1
    if lost and not args.allow_fewer and font_set != SHARED:
        print(f"letters the overlay has would be lost ({lost}); give --allow-fewer to write anyway;"
              f" {'nothing would be written' if args.dry_run else 'nothing was written'}")
        return 0 if args.dry_run else 1
    if not args.dry_run:
        print(f"wrote {write_letters('bold14', font_set, letters, left_out_missing=True)}")
    return 0


def _shown(entries: Iterable[str]) -> str:
    """Letters run together, as "Sab"; two letters that touch (one entry) after them, quoted, as "Sab 'tt'"."""
    entries = sorted(entries)
    return " ".join(part for part in ("".join(c for c in entries if len(c) == 1), " ".join(repr(c) for c in entries if len(c) > 1))
                    if part)


COMMAND = ("description-font", "learn the bold letters of item descriptions' names from pictures that name their own item",
           _arguments, _run)
