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

Two letters can touch, with no empty column between them, as the tt of "Attack" does on Windows. Once nothing more is learned
with single letters, the lines left are tried again with one adjacent pair of a word's letters as one entry, by minimap-font's
rules (`leafpeek.tools.letter_groups`: the pair is one piece, unlike every known entry, and wider than its known letters), and
only when no candidate fits the line without one. A pair is learned, like a letter, when lines of two different names agree
on it. What the lines taken so teach is kept only when it changes nothing learned without them that reading depends on (no
disagreement, the same ink for every letter, the same gap between any two letters whose sides the gaps linked, and the
space's width when a word gap settled it); otherwise they are set aside, saying so.

An improved item's name is orange and ends in "(+N)". No row shows the N, so such a line is never learned from in play: only a
committed one, whose N was typed from its picture, teaches (`Line.improved`). One item's name with two N counts as one name.

The description follows the pointer one frame late, so in a recording a line counts only when the frame before showed the same
line over the same row's text; a single picture (a report's, a task's) was checked by eye and counts alone. A run never drops
letters the overlay has unless `--allow-fewer` is given, since each run learns from nothing again.
"""

from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from leafpeek.builtin import descriptions, inventory, player_shop, shop
from leafpeek.builtin.descriptions import candidates
from leafpeek.engine.analysis import ReadArea, analyse
from leafpeek.engine.glyphs import SHARED, Font, columns, overlaid, overlay_path, tool_font_set, write_letters
from leafpeek.engine.spacing import SPACES, solve
from leafpeek.frames import data, pictures
from leafpeek.tables import items
from leafpeek.tools import letter_groups
from leafpeek.tools.letter_groups import EmptyWord  # noqa: F401 (what `_fits` raises for a name with an empty word)
from leafpeek.tools.minimap_font import frames

EXTENSIONS = (descriptions.EXTENSION, player_shop.EXTENSION, shop.EXTENSION, inventory.EXTENSION)
# The name lines of the pictures learned from, committed (only their white ink), read by every run with `names.json` (file to
# name), so that each run solves the spacing from every line again
FIXTURES = Path(__file__).resolve().parents[2] / "tests" / "fixtures"

DEFAULT_SPACE = 4  # the Mac's, taken when the pictures do not settle the space's width
SPACE = {14: DEFAULT_SPACE, 12: 3}  # the Mac's space of each size of bold letters (`descriptions._bold`)
HEIGHTS = {14: descriptions.NAME_HEIGHT, 12: descriptions.HEIGHT}  # the rows of each size's letters
MOST_GROUPINGS = 2  # a line is taken only with exactly one; looking further is not needed
MOST_COMPARED = 200  # ways one text may fit a line that are compared with the lines taken; with more, the line stays unsettled


@dataclass(frozen=True)
class Line:
    ink: np.ndarray  # the line's exact-white ink: a name line's (`descriptions.NAME_HEIGHT` rows) or a stat value's (bold12, `HEIGHT`)
    candidates: tuple[str, ...]  # the texts it can show
    label: str  # where it came from, for the report
    # bold12 only: whether the candidates came from the equipment and item tables (a Type, or an unchanged stat's standard)
    # rather than from the line's own ink, and the IDs of the item the description names
    table: bool = False
    item: tuple[int, ...] = ()
    # bold14 only: whether the name may end in "(+N)", as an improved item's does. No table and no list shows the N, so only a
    # committed line, whose N was typed from its picture, may have one; a line kept in play never does
    improved: bool = False

    @property
    def speed(self) -> bool:
        """Whether this is an Attack Speed's line: its text is one of five fixed ones (`descriptions.SPEEDS`, none of them a Type)."""
        return bool(self.candidates) and set(self.candidates) <= descriptions.SPEEDS


IMPROVED = re.compile(r" \(\+\d+\)$")  # what an improved item's name ends in


class Clash(Exception):
    """What the pictures teach does not agree with itself; nothing may be written."""


# Cutting a line into words and grouping a word's pieces into its entries are shared with minimap-font
# (leafpeek/tools/letter_groups.py). What stays here: how few pieces a line may have (counted word by word, where
# minimap-font counts over the whole line), and how a line's candidates and groupings are settled.
def _words(ink: np.ndarray, text: str, pairs: bool = False) -> tuple[list[list[tuple[int, int]]], list[int]] | None:
    """The pieces of ink of each word, and the gaps between words; None when the spaces are not the widest gaps or a word has
    fewer pieces than letters (letters that touch), or the ink has fewer gaps than the text has spaces. With `pairs`, a word
    may have one piece fewer than its letters: two of them may touch. Raises `EmptyWord`."""
    split = letter_groups.words(ink, text)
    if isinstance(split, str):
        return None
    if any(len(pieces) < len(word) - pairs for pieces, word in zip(split[0], text.split(" "))):
        return None
    return split


Placed = letter_groups.Placed  # an entry (a letter, or two that touch) and its ink's columns: first, one past the last
_same = letter_groups.same
_groupings = letter_groups.groupings  # single letters, or with `pairs` one touching pair as one entry
_settled = letter_groups.settled  # single letters; one touching pair only when no grouping of single letters fits


def _fits(ink: np.ndarray, text: str, known: Mapping[str, np.ndarray], pairs: bool = False,
          most: int = MOST_GROUPINGS) -> list[list[list[Placed]]] | None:
    """Up to `most` ways the text fits the line (each a grouping of every word), or None when it cannot be cut so at all.
    With `pairs`, a word that no grouping of single letters fits may have two letters that touch, as one entry."""
    split = _words(ink, text, pairs)
    if split is None:
        return None
    found: list[list[list[Placed]]] = []

    def extend(done: list[list[Placed]], inks: dict[str, np.ndarray], left: list[tuple[list[tuple[int, int]], str]]) -> None:
        if len(found) >= most:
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


def _settle(line: Line, known: Mapping[str, np.ndarray], pairs: bool = False, size: int = 14) -> tuple[str, list[list[Placed]]] | str:
    """The text the line shows and how its letters lie, or why it cannot be taken (yet). With `pairs`, when no candidate fits
    with single letters, two letters of a word may touch: a line single letters fit is settled the same either way. A name
    line's (bold14) candidates are checked against the item table; a stat value's (bold12) are its labels, as given."""
    names = _names(line, size)
    if isinstance(names, str):
        return names
    fits = {name: _fits(line.ink, name, known) for name in names}
    fitting = {name: found for name, found in fits.items() if found}
    if not fitting and pairs:
        fitting = {name: found for name in names if (found := _fits(line.ink, name, known, pairs=True))}
    if not fitting:
        return "touching letters" if all(found is None for found in fits.values()) else "none fits"
    if len(fitting) > 1:
        return SEVERAL
    (name, found), = fitting.items()
    return (name, found[0]) if len(found) == 1 else SEVERAL


def _names(line: Line, size: int) -> list[str] | str:
    """The texts the line can show, or why it has none."""
    if size == 12:
        names = list(dict.fromkeys(line.candidates))
        if not names:
            return "no label"
    else:
        # an improved item's name is checked, and its gender found, without the "(+N)", which is put back after both
        ends = {name: found[0] for name in line.candidates if line.improved and (found := IMPROVED.search(name))}
        names = [name for name in dict.fromkeys(line.candidates)
                 if items.known(name.removesuffix(ends.get(name, ""))) and not name.endswith("...")]
        if not names:
            return "not in the table"
        # the line shows "(M)" or "(F)" after the name of equipment only one gender can wear, though the row does not
        names = list(dict.fromkeys(form + ends.get(name, "") for name in names
                                   for form in descriptions.shown_forms(name.removesuffix(ends.get(name, "")))))
    return names


Taken = dict[int, tuple[str, list[list[Placed]]]]
SEVERAL = "several fit"


def _held(taken: Taken, lines: Sequence[Line], known: Mapping[str, np.ndarray], settled_by: set[int]) -> dict[str, np.ndarray]:
    """The letters that a taken line shows and that are not known yet, for want of a second text: only where it is the one
    letter of the line not known, so that all the others check the line's label. Not from the lines `settled_by` these."""
    held = {}
    for i, (_, grouping) in taken.items():
        new = {c: lines[i].ink[:, a:b] for word in grouping for c, a, b in word if c not in known}
        if i not in settled_by and len(new) == 1:
            held |= new  # two lines never show two inks for one letter here: `_agreed` has raised `Clash`
    return held


def _settle_by_held(line: Line, known: Mapping[str, np.ndarray], held: Mapping[str, np.ndarray],
                    size: int) -> tuple[str, list[list[Placed]]] | None:
    """The one way a line that fits several ways can lie, when every other way contradicts a taken line (`held`): it gives a
    held letter a wider ink, so the letter swallowed its neighbour. None when not exactly one way is left. A way that makes
    the letter narrower, or as wide with other ink, still counts: then the taken line may be the one that is wrong, by a wrong
    label, and the two cannot be told apart."""
    names = _names(line, size)
    left: list[tuple[str, list[list[Placed]]]] = []
    for name in names if isinstance(names, list) else ():
        ways = _fits(line.ink, name, known, most=MOST_COMPARED) or []
        if len(ways) == MOST_COMPARED:
            return None
        left += [(name, way) for way in ways
                 if not any(c in held and b - a > held[c].shape[1] for word in way for c, a, b in word)]
        if len(left) > 1:
            return None
    return left[0] if left else None


WITH_PAIRS_DISAGREES = "touching letters (taken with two letters as one entry, it disagrees with the other lines: {})"


def learn(lines: Sequence[Line], letters: Mapping[str, np.ndarray] | None = None,
          notes: list[str] | None = None, size: int = 14, one_text: list[str] | None = None) -> tuple[dict[str, dict], list[tuple[str, str]]]:
    """The letters the lines teach, as a letters file of bold letters of this size (14, names; 12, stat values), with the space
    as a letter " ", and what became of each line
    ("taken: NAME" or why not), in order. `letters` are inks known before; `notes`, when given, gets what the report should
    say about the spacing, and `one_text` what it should say about letters learned from one text (`_one_text_letters`).
    Raises `Clash` when the lines disagree.

    The lines are learned first with single letters only. Then the lines left may take two touching letters as one entry
    (the tt of Attack), and what they teach is kept only when it leaves what reading depends on, of everything learned
    without them, as it was (`_changed`): no disagreement, every letter's ink the same, every gap between letters whose sides
    the gaps linked the same, and the space's width when a word gap settled it. Otherwise the lines taken with a pair are
    set aside, and the rest is written as learned without them; a line taken only after them, with single letters, keeps
    the reason it had. (A side no gap set, a group's free offset, and a space no word gap settled are chosen only for want
    of a gap; the new lines may settle them. A space's width is settled by them only when no word gap was seen before: once
    one was, every width it allows moves the sides it links, so a pair line that settles another width changes a linked
    group and is set aside, even though it only contradicts the width chosen.)

    Last, a line that still fits several ways is taken when all but one of them contradict a line already taken
    (`_settle_by_held`). What that teaches is kept under the same condition; otherwise those lines are set aside. This starts
    only when nothing more can be taken without it, and each step looks at every line before any is taken, so the order of the
    lines does not matter."""
    known = {c: np.asarray(ink, bool) for c, ink in (letters or {}).items()}
    taken: Taken = {}
    why: dict[int, str] = {}
    _rounds(lines, known, taken, why, pairs=False, size=size)
    said: list[str] = []
    written, sides, space_settled = _written(lines, taken, known, said, size)
    if len(taken) < len(lines):
        known_more, taken_more, why_more, said_more = dict(known), dict(taken), dict(why), []
        try:
            _rounds(lines, known_more, taken_more, why_more, pairs=True, size=size)
            more, sides_more, settled_more = _written(lines, taken_more, known_more, said_more, size)
            changed = _changed(written, more, sides, space_settled)
            if changed:
                raise Clash(f"it changes {', '.join(map(repr, changed))}")
        except Clash as clash:
            for i in set(taken_more) - set(taken):
                if _with_pair(taken_more[i][1]):  # a line single letters fitted, once a pair line taught a letter, keeps its reason
                    why[i] = WITH_PAIRS_DISAGREES.format(clash)
        else:
            written, sides, space_settled = more, sides_more, settled_more
            known, taken, why, said = known_more, taken_more, why_more, said_more
    if SEVERAL in why.values():
        known_more, taken_more, why_more, said_more = dict(known), dict(taken), dict(why), []
        settled_by: set[int] = set()
        try:
            while held := _held(taken_more, lines, known_more, settled_by):
                found = {i: way for i, reason in why_more.items()
                         if reason == SEVERAL and (way := _settle_by_held(lines[i], known_more, held, size))}
                if not found:
                    break
                taken_more |= found
                settled_by |= set(found)
                for i in found:
                    del why_more[i]
                known_more |= _agreed(lines, taken_more, known_more, size)
                _rounds(lines, known_more, taken_more, why_more, pairs=True, size=size)
            if settled_by:
                more, _, _ = _written(lines, taken_more, known_more, said_more, size)
                changed = _changed(written, more, sides, space_settled)
                if changed:
                    raise Clash(f"it changes {', '.join(map(repr, changed))}")
        except Clash as clash:
            for i in settled_by:
                why[i] = f"{SEVERAL} (taken as the one way no other line contradicts, it disagrees with the other lines: {clash})"
        else:
            if settled_by:
                written, taken, why, said = more, taken_more, why_more, said_more
    if notes is not None:
        notes += said
    if one_text is not None and size == 12:
        one_text += _one_text_letters(lines, taken, set(written) - set(letters or {}) - {" "})
    report = [(line.label, f"taken: {taken[i][0]}" if i in taken else why[i]) for i, line in enumerate(lines)]
    return written, report


def _rounds(lines: Sequence[Line], known: dict[str, np.ndarray], taken: Taken, why: dict[int, str], pairs: bool, size: int = 14) -> None:
    """Settles the lines not taken yet, and learns what the taken lines agree on, again until nothing more is taken or
    learned. Raises `Clash` when the lines disagree."""
    while True:
        before = (len(taken), len(known))
        for i, line in enumerate(lines):
            if i not in taken:
                outcome = _settle(line, known, pairs, size)
                if isinstance(outcome, str):
                    why[i] = outcome
                else:
                    taken[i] = outcome
                    why.pop(i, None)
        known.update(_agreed(lines, taken, known, size))
        if (len(taken), len(known)) == before:
            break


def _written(lines: Sequence[Line], taken: Taken, known: Mapping[str, np.ndarray],
             notes: list[str], size: int = 14) -> tuple[dict[str, dict], list[set[tuple[str, str]]], bool]:
    """The letters file of what was learned, with the spacing solved from the taken lines' gaps; the groups of sides
    (("before", c) or ("after", c)) that the gaps link; and whether a word gap settled the space's width. Raises `Clash`.

    An entry whose spacing no gap measured is marked `"predicted": true` (`leafpeek.engine.glyphs`): a letter with a side that
    no gap set, and the space when no word gap settled its width. Reading never looks at the mark. Each run learns from
    nothing again, so a later run whose pictures measure the spacing writes the entry without it."""
    observed, spaces = _gaps(lines, taken, known)
    said = len(notes)
    befores, afters, width = spacing(observed, spaces, notes, SPACE[size])
    sides = _linked([*observed, *spaces])
    measured = set().union(*sides)
    settled = len(notes) == said and bool(spaces)
    written = {c: {"rows": ["".join("#" if p else "." for p in row) for row in ink], "before": befores.get(c, 0),
                   "after": afters.get(c, 0)} for c, ink in sorted(known.items())}
    for c, entry in written.items():
        if ("before", c) not in measured or ("after", c) not in measured:
            entry["predicted"] = True
    if written:
        written[" "] = {"rows": [""] * HEIGHTS[size], "before": 0, "after": width} | ({} if settled else {"predicted": True})
    return written, sides, settled


def _linked(pairs: Iterable[tuple[str, str]]) -> list[set[tuple[str, str]]]:
    """The groups of sides that gaps link: a gap between a and b links ("after", a) with ("before", b)."""
    group: dict[tuple[str, str], set[tuple[str, str]]] = {}
    for a, b in pairs:
        one, two = group.get(("after", a), {("after", a)}), group.get(("before", b), {("before", b)})
        if one is not two:
            one |= two
        for side in one:
            group[side] = one
    return list({id(found): found for found in group.values()}.values())


def _changed(before: Mapping[str, dict], after: Mapping[str, dict], sides: list[set[tuple[str, str]]],
             space_settled: bool) -> list[str]:
    """The entries learned without pair lines that learning with them changes, as reading sees them: an entry's ink; a
    group of sides the gaps linked, unless it moved as one (its befores down and its afters up by the same amount, which
    keeps every sum `after[a] + before[b]` inside it, and so every gap read between its letters); and the space's width,
    when a word gap settled it. A side no gap set (a capital's before when the capital only ever starts a word) may be
    set; groups may join. Both only settle what was chosen for want of a gap."""
    changed = {c for c, entry in before.items() if entry["rows"] != after[c]["rows"]}
    for group in sides:
        moves = {after[c][side] - before[c][side] if side == "after" else before[c][side] - after[c][side]
                 for side, c in group}
        if len(moves) > 1:
            changed |= {c for side, c in group if after[c][side] != before[c][side]}
    # Never true while `learn` calls this: the lines taken with pairs give every gap of those taken without, and more gaps only
    # leave fewer widths, so a width a word gap settled is kept or the pair pass is a Clash. Kept to guard that assumption.
    if space_settled and before[" "] != after[" "]:
        changed.add(" ")
    return sorted(changed)


def _with_pair(grouping: list[list[Placed]]) -> bool:
    return any(len(c) == 2 for word in grouping for c, _, _ in word)


def _one_speed(line: Line, known: Mapping[str, np.ndarray]) -> str | None:
    """The one of the five Attack Speeds that fits the line's ink with the letters known, in one way; None when several do or
    one does in several ways. All five are tried also for a committed line, whose text was typed: the ink has to say it."""
    fitting = [(text, len(ways)) for text in sorted(descriptions.SPEEDS) if (ways := _fits(line.ink, text, known))]
    return fitting[0][0] if len(fitting) == 1 and fitting[0][1] == 1 else None


def _one_text_letters(lines: Sequence[Line], taken: Taken, letters: Iterable[str]) -> list[str]:
    """What the report says of the letters learned that only one text shows, an Attack Speed's, each time by two items or more."""
    texts: dict[str, set[str]] = defaultdict(set)
    shown_by: dict[str, set[tuple[int, ...]]] = defaultdict(set)
    for i, (name, grouping) in taken.items():
        for c in {c for word in grouping for c, _, _ in word}:
            texts[c].add(name)
        if lines[i].item:
            shown_by[name].add(lines[i].item)
    alone: dict[str, set[str]] = defaultdict(set)
    for c in letters:
        if len(texts[c]) == 1 and (text := next(iter(texts[c]))) in descriptions.SPEEDS:
            alone[text].add(c)
    return [f"learned from one text, the Attack Speed {text!r}, on {len(shown_by[text])} different items: {_shown(found)}"
            for text, found in sorted(alone.items())]


def _agreed(lines: Sequence[Line], taken: Mapping[int, tuple[str, list[list[Placed]]]], known: Mapping[str, np.ndarray],
            size: int = 14) -> dict[str, np.ndarray]:
    """The letters the taken lines agree on: the ink of each letter that lines of two different texts show (or that was known).
    Stat values (bold12) also agree on a letter when descriptions of two different items show it in the same text, and that
    text came from the tables, not from the line's ink (`Line.table`): the two items vouch for the label each on its own.
    So do two items for an Attack Speed's line, once the letters known leave only one of the five fixed texts (`_one_speed`):
    no weapon is "Very Slow", so the V and y of "Very Fast" never get a second text. Raises `Clash` when lines show two inks for one letter."""
    shown: dict[str, dict[bytes, tuple[np.ndarray, set[str], list[str]]]] = defaultdict(dict)
    vouched: dict[tuple[str, bytes], dict[str, set[tuple[int, ...]]]] = defaultdict(lambda: defaultdict(set))
    speeds = {i for i, (name, _) in taken.items() if size == 12 and lines[i].item and lines[i].speed and _one_speed(lines[i], known) == name}
    for i, (name, grouping) in taken.items():
        for c, a, b in (one for word in grouping for one in word):
            ink = lines[i].ink[:, a:b]
            key = ink.tobytes() + bytes(str(ink.shape), "ascii")
            entry = shown[c].setdefault(key, (ink, set(), []))
            entry[1].add(IMPROVED.sub("", name))  # one item's name with two N is one witness, not two
            if lines[i].label not in entry[2]:
                entry[2].append(lines[i].label)
            if size == 12 and lines[i].item and (lines[i].table or i in speeds):
                vouched[c, key][name].add(lines[i].item)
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
        (key, (ink, names, _)), = inks.items()
        if len(names) >= 2 or any(len(items_shown) >= 2 for items_shown in vouched.get((c, key), {}).values()):
            agreed[c] = ink
    # A grouping never gives a new letter a known pair's ink, nor a new pair a known letter's; a pair and a letter agreed in
    # the same round are both new to it, so they are compared here
    for c, ink in agreed.items():
        for other, same_ink in {**known, **agreed}.items():
            if len(c) != len(other) and letter_groups.same(ink, same_ink):
                raise Clash(f"the pair {max(c, other, key=len)!r} has the ink of the letter {min(c, other, key=len)!r}")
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
            notes: list[str] | None = None, default: int = DEFAULT_SPACE) -> tuple[dict[str, int], dict[str, int], int]:
    """Each letter's `before` and `after`, and the space's width, that give every gap seen: `after[a] + before[b]` between
    neighbours a and b, and `after[a] + space + before[b]` across a space. The gaps fix only sums, so each group of letters they
    link has one free offset; it is chosen so that the group's smallest `before` is 0 (the reader needs none below -1). When
    no word gap settles the space's width, `default` (the Mac's) is taken, and `notes` (when given) says so. Raises `Clash` when no
    spacing gives every gap."""
    edges = [(a, b, single(gaps), False) for (a, b), gaps in observed.items()] + \
            [(a, b, single(gaps), True) for (a, b), gaps in spaces.items()]
    solutions = {width: solved for width in SPACES if (solved := solve(edges, width)) is not None}
    if not solutions:
        raise Clash("no spacing of the letters gives every gap seen")
    width = next(iter(solutions)) if len(solutions) == 1 else default if default in solutions else min(solutions)
    if len(solutions) > 1 and notes is not None:
        notes.append("the Mac's: no word gap settles it" if width == default else "the narrowest: no word gap settles it")
    return solutions[width].before, solutions[width].after, width


def single(gaps: Iterable[int]) -> int:
    (gap,) = set(gaps)
    return gap


def font(letters: Mapping[str, Mapping]) -> Font:
    """The letters of a bold14 letters file as a font that reads, the space included."""
    return Font.parse(letters)


def ink_of(path: Path) -> np.ndarray | None:
    """A name line kept as a black-and-white picture: its white; None when the picture is missing or cannot be read."""
    picture = pictures.read(str(path)) if path.exists() else None
    return None if picture is None else (picture == 255).all(axis=-1)


def committed(font_set: str, letters: str = "bold14") -> list[Line]:
    """The committed lines of these letters: bold14's name lines (`names.json`, file to name), or bold12's stat values
    (`lines.json`, file to its text, whether the text came from the tables, and the IDs of its item)."""
    folder = FIXTURES / font_set / letters
    about = folder / ("names.json" if letters == "bold14" else "lines.json")
    if not about.exists():
        return []
    entries = json.loads(about.read_text(encoding="utf-8"))
    found = []
    for file, entry in sorted(entries.items()):
        ink = ink_of(folder / file)
        if ink is None:
            raise SystemExit(f"description-font: the committed line {folder / file} cannot be read; nothing was written")
        if letters == "bold14":
            found.append(Line(ink, (entry,), f"committed {file}", improved=IMPROVED.search(entry) is not None))
        else:
            found.append(Line(ink, (entry["text"],), f"committed {file}", entry["table"], tuple(entry["item"])))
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
    sources = list(sources)
    nothing: list[str] = []
    for source in sources:
        before = (len(found), len(said))
        path = Path(source).expanduser()
        if path.is_dir() and not (path / "frames").is_dir():
            found += kept_samples(path, said)
        else:
            found += from_pictures(source, font_set, said)
        if (len(found), len(said)) == before:
            _gave_nothing(source, "bold14", said, nothing)
    _unless_all_gave_nothing(sources, nothing)
    distinct: dict[tuple, Line] = {}
    for line in found:
        distinct.setdefault((line.ink.shape, line.ink.tobytes(), line.candidates), line)
    return list(distinct.values()), said


# The stat values' letters (bold12). A value labels itself from its own line and, when the description's name reads, from the
# tables (`descriptions.value_boxes`; the bold12 item's spec, "Labels").
def _pictures(source: str) -> list[Path]:
    """A source's pictures: one picture, a folder of pictures (the debug pictures), or a recording's, task result's or report's
    frames (or those of `NAME:FIRST-LAST`)."""
    path = Path(source).expanduser()
    if path.is_file():
        return [path]
    if path.is_dir() and not (path / "frames").is_dir():
        return sorted(path.glob("*.png"))
    return frames(source)


def value_lines_of(pixels: np.ndarray, font_set: str, label: str, said: list[tuple[str, str]]) -> list[Line]:
    """The stat value lines of every equipment description in one picture, each with its labels; what became of each box or line
    that gives none is added to `said`."""
    areas: dict[str, ReadArea] = {}
    analyse(pixels, (descriptions.EXTENSION,), areas=areas, font_set=font_set)
    found = []
    for box in descriptions.value_boxes(pixels, areas, font_set):
        where = f"{label} at {box.at[0]},{box.at[1]} ({box.name or 'name not read'})"
        if box.skipped:
            said.append((where, box.skipped))
        for one in box.lines:
            if one.texts:
                found.append(Line(one.line.ink, one.texts, f"{where} {one.line.label or '?'}", one.table, one.item))
            else:
                said.append((f"{where} {one.line.label or '?'}", one.why))
    return found


def kept_value_samples(folder: Path, said: list[tuple[str, str]] | None = None) -> list[Line]:
    """The stat value samples LeafPeek kept while the owner played (`samples/bold12/` in the data folder,
    `leafpeek.engine.samples.ValueSamples`). One that cannot be read is skipped and added to `said`."""
    found = []
    for path in sorted(folder.glob("*.json"), key=lambda p: (len(p.stem), p.stem)):
        try:
            about = json.loads(path.read_text(encoding="utf-8"))
            texts, table, item, label = about["texts"], about["table"], about["item"], about["label"]
            if not (isinstance(texts, list) and texts and all(isinstance(t, str) for t in texts) and isinstance(table, bool)
                    and isinstance(item, list) and all(isinstance(i, int) for i in item) and isinstance(label, str)):
                raise TypeError("not a stat value sample")
        except (OSError, ValueError, KeyError, TypeError):
            about = None
        ink = ink_of(path.with_suffix(".png")) if about is not None else None
        if ink is None:
            if said is not None:
                said.append((f"sample {path.stem}", f"unreadable (its description or its picture {path.with_suffix('.png').name})"))
            continue
        # named by its path, so that a sample that makes a run clash (a pointer over its value, say) can be found and deleted
        found.append(Line(ink, tuple(texts), f"sample {path.with_suffix('')} ({label})", table, tuple(item)))
    return found


def is_value_samples(folder: Path) -> bool:
    """Whether a folder holds kept stat value samples: a `.json` there says what a sample shows (its "texts" and "key"). The
    debug folder also keeps a `.json` beside each picture, saying why it was kept; that one is a folder of pictures."""
    for path in folder.glob("*.json"):
        try:
            about = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(about, dict) and "texts" in about and "key" in about:
            return True
    return False


def value_lines_from(sources: Iterable[str], font_set: str) -> tuple[list[Line], list[tuple[str, str]]]:
    """Every source's stat value lines, the committed ones first, each distinct line once; and what gave none, with why. A folder
    of kept samples (samples/bold12 in the data folder, `is_value_samples`) is read as samples; any other folder as pictures."""
    said: list[tuple[str, str]] = []
    found = committed(font_set, "bold12")
    sources = list(sources)
    nothing: list[str] = []
    for source in sources:
        before = (len(found), len(said))
        _value_lines_of_source(source, font_set, found, said)
        if (len(found), len(said)) == before:
            _gave_nothing(source, "bold12", said, nothing)
    _unless_all_gave_nothing(sources, nothing)
    distinct: dict[tuple, Line] = {}
    for line in found:
        distinct.setdefault((line.ink.shape, line.ink.tobytes(), line.candidates, line.table, line.item), line)
    return list(distinct.values()), list(dict.fromkeys(said))


def _value_lines_of_source(source: str, font_set: str, found: list[Line], said: list[tuple[str, str]]) -> None:
    """One source's stat value lines, added to `found`; what gave none, with why, added to `said`. Pictures that show no
    equipment description at all are said once for the source, not once each."""
    path = Path(source).expanduser()
    if path.is_dir() and not (path / "frames").is_dir() and is_value_samples(path):
        found += kept_value_samples(path, said)
        return
    paths = _pictures(source)
    before = (len(found), len(said))
    for picture_path in paths:
        pixels = pictures.read(str(picture_path))
        label = f"{picture_path.parent.parent.name if picture_path.parent.name == 'frames' else picture_path.parent.name}/{picture_path.stem}"
        if pixels is None:
            said.append((label, "the picture cannot be read"))
            continue
        found += value_lines_of(pixels, font_set, label, said)
    if paths and (len(found), len(said)) == before:
        said.append((source, f"no equipment description in its {len(paths)} picture{'s' if len(paths) > 1 else ''}"))


def _gave_nothing(source: str, letters: str, said: list[tuple[str, str]], nothing: list[str]) -> None:
    """A source that gave nothing at all, not even a picture without a line: why is added to `said`, so it is printed with the
    other outcomes, and to `nothing`, and the run goes on with the other sources (a samples folder LeafPeek has not made yet,
    or one emptied by hand, is normal). A task's folder stops the run at once, naming its results: giving it is almost always
    a mistake for giving one of them."""
    why, task = _nothing_in(source, letters)
    if task:
        raise SystemExit(f"description-font: {why}; nothing was written")
    said.append((source, why))
    nothing.append(why)


def _unless_all_gave_nothing(sources: list[str], nothing: list[str]) -> None:
    """Stops the run when sources were given and every one of them gave nothing, saying why for each: only the committed lines
    would be read, which is never what was meant."""
    if sources and len(nothing) == len(sources):
        raise SystemExit("description-font: no source gave anything to read (" + "; ".join(nothing) + "); nothing was written")


def _nothing_in(source: str, letters: str = "bold14") -> tuple[str, bool]:
    """Why a source gave nothing at all, not even a picture without a line, and whether it is a task's folder (`tasks/<id>/`
    in the data folder, which holds its results each in a folder of their own; those are named): it is missing, a samples
    folder LeafPeek has not made yet, pictures the bold14 letters are not learned from, or holds nothing that can be read."""
    path = Path(source).expanduser()
    ranged = re.fullmatch(r"(.+):(\d+)-(\d+)", source)
    where = path if path.exists() else data.recording_path(ranged[1] if ranged else source)
    if not where.exists():
        if path.parent.name == "samples" and path.name in ("bold12", "bold14"):
            return (f"{source} was not found: LeafPeek has kept no samples of these letters yet (it makes the folder at the"
                    " first one)", False)
        return f"{source} was not found: there is no such file or folder, and no recording by that name", False
    if ranged and (where / "frames").is_dir():
        return f"{source}: the recording has no frame numbered {ranged[2]} to {ranged[3]}", False
    held = sorted((p.name for p in where.iterdir() if (p / "frames").is_dir()), key=lambda n: (len(n), n)) if where.is_dir() else []
    if held:
        shown = ", ".join(held[:3]) + (f" and {len(held) - 3} more" if len(held) > 3 else "")
        return f"{source} holds no samples, pictures or frames itself, only recordings in folders of their own ({shown}); give those", True
    if letters == "bold14" and (where.suffix.lower() == ".png" if where.is_file() else next(where.glob("*.png"), None) is not None):
        return (f"{source}: the bold14 letters are not learned from single pictures or folders of them; give a recording, a"
                " task result, a report or a samples folder", False)
    return f"{source} holds nothing that can be read: no kept samples, no pictures and no frames", False


def _arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("sources", nargs="*", metavar="SOURCE",
                        help="a recording (by name or path, or RECORDING:FIRST-LAST), a task result's or report's folder, or a folder of"
                             " kept samples (samples/bold14 in the data folder); the committed name lines are always read too")
    parser.add_argument("--letters", choices=("bold14", "bold12"), default="bold14",
                        help="the names' letters (bold14, the default), or the stat values' (bold12), learned from the equipment"
                             " descriptions in the sources: recordings, task results, reports, single pictures or folders of them")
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
    which = args.letters
    size = int(which[4:])
    lines, said = lines_of(args.sources, font_set) if size == 14 else value_lines_from(args.sources, font_set)
    notes: list[str] = []
    one_text: list[str] = []
    try:
        letters, report = learn(lines, notes=notes, size=size, one_text=one_text)
    except Clash as clash:
        print(f"nothing was written: {clash}")
        if size == 12 and any(line.label.startswith("sample ") for line in lines):
            print("a kept sample named above can be left out by deleting its .png and .json; when none is named, run again"
                  " without the samples folder to see whether one of them clashes")
        return 1
    before = set(overlaid(which, font_set)) - {" "} if font_set == SHARED or overlay_path(which, font_set).exists() else set()
    learned = sorted(set(letters) - {" "})
    lost = _shown(before - set(learned))
    singles = [c for c in learned if len(c) == 1]
    print(f"letters: {len(singles)} ({''.join(singles)}); new: {_shown(set(learned) - before) or 'none'}; lost: {lost or 'none'}")
    if len(singles) < len(learned):
        print(f"two letters that touch, learned as one entry: {_shown(set(learned) - set(singles))}")
    for line in one_text:
        print(line)
    if " " in letters:
        print(f"space: {letters[' ']['after']} columns" + "".join(f" ({note})" for note in notes))
    predicted = _shown(c for c, entry in letters.items() if entry.get("predicted") and c != " ")
    if predicted:
        print(f"spacing no gap measured, marked predicted: {predicted}")
    for label, outcome in [*report, *said]:
        print(f"{label}: {outcome}")
    if not any(outcome.startswith("taken: ") for _, outcome in report):
        print("no line was taken; nothing was written")
        return 1
    if not learned:
        print(f"lines were taken, but no letter was shown by two {'names' if size == 14 else 'texts'}; nothing was written")
        return 1
    if lost and not args.allow_fewer and font_set != SHARED:
        print(f"letters the overlay has would be lost ({lost}); give --allow-fewer to write anyway;"
              f" {'nothing would be written' if args.dry_run else 'nothing was written'}")
        return 0 if args.dry_run else 1
    if not args.dry_run:
        print(f"wrote {write_letters(which, font_set, letters, left_out_missing=True)}")
    return 0


def _shown(entries: Iterable[str]) -> str:
    """Letters run together, as "Sab"; two letters that touch (one entry) after them, quoted, as "Sab 'tt'"."""
    entries = sorted(entries)
    return " ".join(part for part in ("".join(c for c in entries if len(c) == 1), " ".join(repr(c) for c in entries if len(c) > 1))
                    if part)


COMMAND = ("description-font", "learn the bold letters of item descriptions' names from pictures that name their own item",
           _arguments, _run)
