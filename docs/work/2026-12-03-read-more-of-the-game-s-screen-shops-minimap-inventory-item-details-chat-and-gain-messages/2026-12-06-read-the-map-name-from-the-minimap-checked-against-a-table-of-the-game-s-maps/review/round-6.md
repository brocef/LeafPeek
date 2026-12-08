---
verdict: accepted
judges: 7
---

# Review, round 6 (of implement round 7)

Separate read-only reviewer (tcw:reviewer): `tests/test_minimap.py` 71 passed; full suite 1060 passed, 4 skipped;
check-rules clean; tcw validate 0 errors.

- The bar's colon rule cannot give a wrong map: the reviewer's own check blanked the last 1-5 columns of every
  street's ink (3,444 cases, gaps 2-5 kept within 6): none read at all, none wrongly.
- The new letters (G, ', -, O) share ink with no other letter (only I and l still do); the apostrophe's single column
  inside 7, N and V does no harm, since a letter is matched only between empty columns, and every covered title reads
  back as itself.
- The Golem's Temple captures read their title in both states; every recorded entry gives its map or None.
- Criterion 4: 356 of 359 titles; the other three are the two Yellow Mushroom House titles (Y, never shown in the
  full state, by the owner's report) and "G* Coconut Season". The spec's criterion 4 and goal 5 asked for 358 and 61;
  they are amended to what the game can show (the reviewer's one finding belonging to this change), so criterion 4 is
  met as amended.
- The capability record matches.

Separate: none.
