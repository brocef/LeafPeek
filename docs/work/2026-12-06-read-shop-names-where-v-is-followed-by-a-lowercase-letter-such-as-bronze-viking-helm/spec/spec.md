# Spec: the game's spacing of "V"

## Measured

In picture 030, "Bronze Viking Helm": 4 empty columns between the "e" of Bronze and the "V" (the font gives 3: e's after 1,
a space 3, V's before -1), and 2 between the "V" and the "i" (the font gives 3: V's after 2, i's before 1). The V's shape
matches pixel for pixel. Both gaps are explained by one change: the game draws the V a column further right, with the same
advance (8 columns): `before` 0 and `after` 1 instead of -1 and 2. This is the same kind of difference as the "A" already
corrected in `tools/build_letters.py`.

## Design

`tools/build_letters.py` sets "V" to before 0, after 1, with a comment naming the evidence; `names.json` gets the same two
numbers (the tool is not run again: it needs the system's Arial and would rewrite every file).

"J" is the only other letter whose drawing starts left of its place (before -1). No game text with a J has been seen, so it
is left as it is and noted.

## Acceptance criteria

1. A test with the game's own ink of "Bronze Viking Helm" (an item name, 11 rows of text, nothing private) reads exactly that
   text, and the font draws exactly that ink. It fails before the change.
2. Picture 030 reads all 12 rows of the shop, "Bronze Viking Helm" at 3,600 among them.
3. Every reading of every frame of ten recordings (shops, gain messages, names, gameplay; 3,700 frames or so) is the same
   with the old and the new V, except readings that were missing before.
4. The existing tests pass.

## Records

No capability's wording changes: shops (`reading/shops`) already claim item names; this fixes a letter.
