"""How many letters of a name can agree, column for column, with another seller's name in the shop's box. Prints counts only.

Run in the repository's top folder with version 0.3's Python: PYTHONPATH=. .venv/bin/python <this file> <a scans.sqlite3> ..."""
import sqlite3
import sys
from collections import Counter

from leafpeek.builtin.gain_messages import font

WIDTH, ROOM = 85, 60
names = set()
for path in sys.argv[1:]:
    names |= {one for (one,) in sqlite3.connect(f"file:{path}?mode=ro&immutable=1", uri=True).execute("select distinct seller from visits")}
letters = font()
names = sorted({one.replace("I", "l") for one in names if all(c in letters.glyphs for c in one.replace("I", "l"))})


def drawn(name):
    start = (WIDTH - letters.advance(name)) // 2
    ink = letters.draw(name, width=WIDTH + 2 * ROOM, start=ROOM + start)[:, ROOM:ROOM + WIDTH]
    places, pen = [], start
    for c in name:
        glyph = letters.glyphs[c]
        places.append((pen + glyph.before, pen + glyph.before + glyph.ink.shape[1]))
        pen += letters.advance(c)
    return ink, places


made = {name: drawn(name) for name in names}
most, in_a_row = Counter(), Counter()
for one, (ink, _) in made.items():
    for other, (its, places) in made.items():
        if one == other:
            continue
        same = (ink == its).all(axis=0)
        whole = [first >= 0 and last <= WIDTH and same[first:last].all() for first, last in places]
        most[sum(whole)] += 1
        run = best = 0
        for (first, last), fits in zip(places, whole):
            run = run + 1 if fits else 0
            best = max(best, run)
        in_a_row[best] += 1
print("names", len(names), "pairs", sum(most.values()))
print("letters of one that agree with the other, wherever they stand", sorted(most.items()))
print("side by side", sorted(in_a_row.items()))
