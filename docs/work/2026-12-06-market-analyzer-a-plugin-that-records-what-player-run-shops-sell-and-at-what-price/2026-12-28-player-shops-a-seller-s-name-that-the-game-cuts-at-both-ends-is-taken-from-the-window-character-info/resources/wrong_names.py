"""How often another player's window Character Info would pass for a shop's seller. Prints counts only, never a name. About 10 seconds, on one core.

Run in the repository's top folder with version 0.3's Python: PYTHONPATH=. .venv/bin/python <this file> <a scans.sqlite3> ...
The databases are opened to be read only. The made names have the lengths of the recorded ones, and each letter follows the one before it as often as there."""
import sqlite3
import sys
from collections import Counter, defaultdict

import numpy as np

from leafpeek.engine.glyphs import Font

SHOP, WINDOW, LONGEST = 85, 106, 12
MADE, JOINED = 100_000, 12_000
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

    def whole(self, first, end):
        """How many letters stand wholly in these columns of the shop's box, with their empty columns."""
        begins = self.start[:, None] + self.pens[:, :-1]
        return ((begins >= first) & (begins + self.wide <= end) & (self.letters >= 0)).sum(1)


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


def pairs_alike(names, first, end):
    """For each name, how many of the others show the same in these columns."""
    mixed = np.zeros(len(names.ink), np.uint64)
    for column in range(first, end):
        mixed = (mixed ^ names.ink[:, column]) * np.uint64(0x9E3779B97F4A7C15)
        mixed ^= mixed >> np.uint64(29)
    _, which, counts = np.unique(mixed, return_inverse=True, return_counts=True)
    return counts[which] - 1


def whole_names(names, covers):
    """By how many letters are whole in sight: how many windows of others pass, of how many."""
    passed, asked, passed_half, asked_half = Counter(), Counter(), Counter(), Counter()
    others = len(names.ink) - 1
    for first, end in covers:
        alike, whole = pairs_alike(names, first, end), names.whole(first, end)
        for letters in range(LONGEST + 1):
            its = whole == letters
            passed[letters] += int(alike[its].sum())
            asked[letters] += int(its.sum()) * others
            its &= 2 * whole >= names.count
            passed_half[letters] += int(alike[its].sum())
            asked_half[letters] += int(its.sum()) * others
    return passed, asked, passed_half, asked_half


def twins(names, covers, least=3):
    """How many pairs look the same under some cover that leaves `least` letters whole in sight: no limit on letters alone tells them apart."""
    found = set()
    for first, end in covers:
        enough = np.flatnonzero(names.whole(first, end) >= least)
        groups = defaultdict(list)
        for row in enough:
            groups[names.ink[row, first:end].tobytes()].append(int(row))
        found |= {(a, b) for its in groups.values() for a in its for b in its if a < b}
    return len(found)


def like_case_b(names):
    """Names of 6 letters of which the shop shows the first 3 and the window the last 4: joined as in `joined`, with the third letter in common."""
    its = np.flatnonzero(names.count == 6)
    passed = 0
    for ours in its:
        fits = its[names.letters[its, 2] == names.letters[ours, 2]]
        advance = names.pens[ours, 3] + names.advance[fits] - names.pens[fits, 3]
        same = (SHOP - advance) // 2 == names.start[ours]
        same &= (WINDOW - advance) // 2 + advance == (WINDOW - names.advance[fits]) // 2 + names.advance[fits]
        passed += int((same & (names.letters[fits, 3:6] != names.letters[ours, 3:6]).any(1)).sum())
    return passed, len(its) * (len(its) - 1)


def joined(shops, windows, each=3):
    """A name joined from a shop's first letters and another player's last ones, by how many letters are whole in both: how often it passes. The places must agree in
    both boxes. `each`: how many covers are tried for each pair of lists."""
    passed, asked = Counter(), Counter()
    for shared in range(1, 7):
        for _ in range(each):
            up_to = np.array([random.integers(shared, count) if count > shared else 0 for count in shops.count])  # letters whole in the shop
            since = np.array([random.integers(1, count - shared + 1) if count > shared else -1 for count in windows.count])  # first whole letter in the window
            groups = defaultdict(lambda: ([], []))
            for row in np.flatnonzero(up_to):
                groups[tuple(shops.letters[row, up_to[row] - shared:up_to[row]])][0].append(row)
            for row in np.flatnonzero(since >= 0):
                groups[tuple(windows.letters[row, since[row]:since[row] + shared])][1].append(row)
            asked[shared] += int((up_to > 0).sum()) * int((since >= 0).sum())
            for ours, theirs in groups.values():
                if not ours or not theirs:
                    continue
                ours, theirs = np.array(ours), np.array(theirs)
                begin = shops.pens[ours, up_to[ours]]
                rest = windows.advance[theirs] - windows.pens[theirs, since[theirs] + shared]
                advance = begin[:, None] + rest[None]
                letters = up_to[ours][:, None] + (windows.count[theirs] - since[theirs] - shared)[None]
                fits = (SHOP - advance) // 2 == shops.start[ours][:, None]
                its = windows.advance[theirs]
                fits &= (WINDOW - advance) // 2 + advance == ((WINDOW - its) // 2 + its)[None]
                fits &= letters <= LONGEST
                for one, other in zip(*np.nonzero(fits)):
                    a, b = ours[one], theirs[other]
                    name = [*shops.letters[a, :up_to[a]], *windows.letters[b, since[b] + shared:windows.count[b]]]
                    passed[shared] += name != [*shops.letters[a, :shops.count[a]]]  # the right name is no fault
    return passed, asked


def said(passed, asked):
    return "  ".join(f"{n}: {passed[n]}/{asked[n]} = {passed[n] / asked[n]:.1e}" for n in sorted(asked) if asked[n])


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
            passed, asked, passed_half, asked_half = whole_names(names, places)
            print(f" {cover}, by letters whole in sight:\n  any share  {said(passed, asked)}\n  half of them  {said(passed_half, asked_half)}")
        part = Names(names.letters[names.advance > SHOP], list(glyphs.values()))
        if len(part.ink) > 1:
            print(f" cut names with nothing over them: {int(pairs_alike(part, 0, SHOP).sum())} of {len(part.ink) * (len(part.ink) - 1)} pairs look the same")
        if names is real:
            print(f" pairs that look the same under some cover with 3 letters whole in sight: {twins(names, ONE_END + BOTH_ENDS)} of {len(names.ink) * (len(names.ink) - 1) // 2}")
        some = names if len(names.ink) <= JOINED else Names(names.letters[random.permutation(len(names.ink))[:JOINED]], list(glyphs.values()))
        print(f" joined, by letters whole in both:\n  {said(*joined(some, some, 40 if names is real else 1))}")
        print(" joined as in case B: {} of {}".format(*like_case_b(names)))
