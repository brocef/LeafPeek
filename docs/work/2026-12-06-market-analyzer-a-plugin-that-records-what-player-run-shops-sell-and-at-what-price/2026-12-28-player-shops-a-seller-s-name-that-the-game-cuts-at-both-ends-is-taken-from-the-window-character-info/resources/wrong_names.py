"""How often another player's window Character Info would pass for a shop's seller. Prints counts only, never a name. About a minute, on one core.

Run in the repository's top folder with version 0.3's Python: PYTHONPATH=. .venv/bin/python <this file> <a scans.sqlite3> ...
The databases are opened to be read only. The made names have the lengths of the recorded ones, and each letter follows the one before it as often as there."""
import sqlite3
import sys
from collections import Counter, defaultdict

import numpy as np

from leafpeek.engine.glyphs import Font

SHOP, WINDOW, LONGEST = 85, 106, 12
MADE = 100_000
random = np.random.default_rng(20261228)


class Names:
    """Names as numbers of letters, -1 after the end, with where each letter stands in the shop's box."""

    def __init__(self, letters, glyphs):
        self.letters, self.count = letters, (letters >= 0).sum(1)
        advance = np.array([g.before + g.ink.shape[1] + g.after for g in glyphs] + [0])
        self.wide = advance[letters]
        self.pens = np.concatenate([np.zeros((len(letters), 1), int), self.wide.cumsum(1)], 1)
        self.advance = self.pens[:, -1]
        self.start = (SHOP - self.advance) // 2
        its_first, its_width = (np.array([of(g) for g in glyphs] + [0]) for of in (lambda g: g.before, lambda g: g.ink.shape[1]))
        self.begins = self.start[:, None] + self.pens[:, :-1] + its_first[letters]  # where each letter's ink begins and ends
        self.ends = self.begins + its_width[letters]
        room = 80
        ink = np.zeros((len(letters), SHOP + 2 * room), np.uint64)
        bits = [(g.ink * (1 << np.arange(g.ink.shape[0]))[:, None]).sum(0).astype(np.uint64) for g in glyphs]
        for place in range(LONGEST):
            for number, columns in enumerate(bits):
                its = np.flatnonzero(letters[:, place] == number)
                first = room + self.start[its] + self.pens[its, place] + glyphs[number].before
                for column, value in enumerate(columns):
                    ink[its, first + column] |= value
        self.ink = ink[:, room:room + SHOP]


def as_numbers(texts, order):
    found = np.full((len(texts), LONGEST), -1)
    for row, text in enumerate(texts):
        found[row, :len(text)] = [order[c] for c in text]
    return found


def made(real, size, number):
    """New names: a length of a recorded one, and each letter by the one before it; one letter in five is any letter."""
    first, after = np.ones(size) * 0.02, np.ones((size, size)) * 0.002
    everywhere = np.bincount(real[real >= 0], minlength=size) + 0.2
    np.add.at(first, real[:, 0], 1)
    for place in range(LONGEST - 1):
        both = real[(real[:, place] >= 0) & (real[:, place + 1] >= 0)]
        np.add.at(after, (both[:, place], both[:, place + 1]), 1)
    after = 0.8 * after / after.sum(1, keepdims=True) + 0.2 * everywhere / everywhere.sum()
    lengths = random.choice((real >= 0).sum(1), number)
    found = np.full((number, LONGEST), -1)
    found[:, 0] = random.choice(size, number, p=first / first.sum())
    steps = after.cumsum(1)
    for place in range(1, LONGEST):
        drawn = (random.random(number)[:, None] > steps[found[:, place - 1]]).sum(1).clip(0, size - 1)
        found[:, place] = np.where(place < lengths, drawn, -1)
    return np.unique(found, axis=0)


def between(names, first, last):
    """Where the letters that are whole in these columns begin and end, and how many they are. A letter seen in part counts for nothing, nor does one whose ink
    touches the cover: that white can be the cover's own. At the edge of the box nothing touches it."""
    whole = (names.begins >= first + (first > 0)) & (names.ends <= last - (last < SHOP)) & (names.letters >= 0)
    return np.where(whole, names.begins, SHOP).min(1), np.where(whole, names.ends, 0).max(1), whole.sum(1)


def fits(names, ours, theirs, places):
    """Of these pairs, how many also agree beside the whole letters: where a column in sight shows ground, the other name has no ink. Ink there can be the cover's
    white, so it says nothing. `places`: where the sight begins, where the whole letters begin and end, and where the sight ends."""
    column, (first, begin, end, last) = np.arange(SHOP)[None], places.T[:, :, None]
    beside = (column >= first) & (column < begin) | (column >= end) & (column < last)
    return int((~((names.ink[theirs] & ~names.ink[ours] != 0) & beside).any(1)).sum())


def whole_names(names, covers, share):
    """By how many letters are whole in sight: how many windows of others pass, of how many. `share`: how much of the names is asked, by that number."""
    passed, asked, wanted = Counter(), Counter(), defaultdict(list)
    for first, last in covers:
        begins, ends, whole = between(names, first, last)
        for letters in range(1, LONGEST + 1):
            its = np.flatnonzero((whole == letters) & (random.random(len(whole)) < share.get(letters, 1)))
            asked[letters] += len(its) * (len(names.ink) - 1)
            for begin in np.unique(begins[its]):
                here = its[begins[its] == begin]
                wanted[int(begin)].append(np.stack([here, np.full(len(here), first), begins[here], ends[here], np.full(len(here), last), whole[here]], 1))
    for begin, parts in wanted.items():
        rows = np.concatenate(parts)
        mixed = np.zeros(len(names.ink), np.uint64)
        for column in range(begin, SHOP):
            mixed = (mixed ^ names.ink[:, column]) * np.uint64(0x9E3779B97F4A7C15)
            mixed ^= mixed >> np.uint64(29)
            its = rows[rows[:, 3] == column + 1]
            if not len(its):
                continue
            order = np.argsort(mixed)
            since, until = (np.searchsorted(mixed[order], mixed[its[:, 0]], side) for side in ("left", "right"))
            its, since, many = its[until - since > 1], since[until - since > 1], (until - since)[until - since > 1]
            for some in np.array_split(np.arange(len(its)), max(1, int(many.sum()) // 200_000)):
                pairs = np.repeat(some, many[some])
                theirs = order[since[pairs] + np.arange(len(pairs)) - np.repeat(many[some].cumsum() - many[some], many[some])]
                pairs, theirs = pairs[theirs != its[pairs, 0]], theirs[theirs != its[pairs, 0]]
                for letters in np.unique(its[pairs, 5]):
                    one = its[pairs, 5] == letters
                    passed[int(letters)] += fits(names, its[pairs[one], 0], theirs[one], its[pairs[one], 1:5])
    return passed, asked


def twins(names, covers, least=3):
    """How many pairs look the same under some cover that leaves `least` letters whole in sight: no limit on letters alone tells them apart."""
    found = set()
    for first, end in covers:
        begins, ends, whole = between(names, first, end)
        for row in np.flatnonzero(whole >= least):
            its = slice(begins[row], ends[row])
            same = np.flatnonzero((names.ink[:, its] == names.ink[row, its]).all(1))
            place = np.array([[first, begins[row], ends[row], end]])
            found |= {(min(row, other), max(row, other)) for other in same if other != row and fits(names, np.array([row]), np.array([other]), place)}
    return len(found)


def said(passed, asked):
    return "  ".join(f"{n}: {passed[n]}/{asked[n]} {f' = 1 in {asked[n] / passed[n]:,.0f}' if passed[n] else ''}" for n in sorted(asked) if asked[n])


texts = set()
for path in sys.argv[1:]:
    texts |= {one.replace("I", "l") for (one,) in sqlite3.connect(f"file:{path}?mode=ro&immutable=1", uri=True).execute("select distinct seller from visits")}
ONE_END = [(0, end) for end in range(8, SHOP, 3)] + [(first, SHOP) for first in range(1, SHOP - 8, 3)]
BOTH_ENDS = [(first, end) for first in range(2, SHOP - 8, 6) for end in range(first + 8, SHOP - 1, 6)]
for letter_set in ("crossover", "windows"):
    glyphs = {c: g for c, g in Font.load("names", letter_set).glyphs.items() if c.isalnum() and c != "I"}
    order = {c: number for number, c in enumerate(glyphs)}
    kept = sorted(one for one in texts if 0 < len(one) <= LONGEST and all(c in order for c in one))
    real = Names(as_numbers(kept, order), list(glyphs.values()))
    many = Names(made(real.letters, len(order), MADE), list(glyphs.values()))
    print(f"== {letter_set}: {len(texts)} recorded names, {len(kept)} drawn; {len(many.ink)} made ones")
    for what, names in (("recorded", real), ("made", many)):
        print(f"{what}: letters {sorted(Counter(names.count.tolist()).items())}; wider than the shop's box {int((names.advance > SHOP).sum())},"
              f" than the window's {int((names.advance > WINDOW).sum())}")
        for cover, places in (("one end covered", ONE_END), ("both ends covered", BOTH_ENDS)):
            print(f" {cover}, by letters whole in sight:\n  {said(*whole_names(names, places, {} if names is real else {1: 0.002, 2: 0.03}))}")
        part = Names(names.letters[names.advance > SHOP], list(glyphs.values()))
        if len(part.ink) > 1:
            print(f" cut names with nothing over them: {len(part.ink) - len(np.unique(part.ink, axis=0))} of {len(part.ink)} look like another")
        if names is real:
            print(f" pairs that look the same under some cover with 3 letters whole in sight: {twins(names, ONE_END + BOTH_ENDS)} of {len(names.ink) * (len(names.ink) - 1) // 2}")
