# Find pictures near a place, also in a browser's Python

## What and why
LeafPeek's search for a small picture near a known place (`Finder.near`) makes a view of the whole picture that is over 2 GB in name. Python in a browser counts memory in 32
bits, so NumPy refuses it there on a large picture, and the search says "failed" instead of "not open".

The repair is written: commit `ecf590b7` on the branch `read-faster-2`, with its test. This part takes that one commit alone, so that reading in the browser does not wait
for the faster reader.

## Product changes
None on the desktop: the same answers in the same time. In a browser, large pictures are read.

## Out of scope
Everything else on `read-faster-2`.

## What must hold
- The parent's spec gives this part no criterion of its own. It must hold what the commit's test says (`tests/test_find.py`), with the desktop's answers and time unchanged.
- Criterion 1 (child 3) rests on it.

## Its own spec settles
- Nothing that is open. It only says that the commit applies to main alone (checked on 2026-12-22: without a conflict) and which tests prove it.

## Constraints
- The item for the faster reader is told, so that its branch takes main in again. If that branch is merged first, this part is already done.
- No player's name and no picture of the game goes into the repository.

## References
- The parent's spec, `../spec/spec.md`: "Children, in the order to build them".
- `leafpeek.work/2026-12-22-read-each-picture-faster-second-round-skip-what-did-not-change-and-make-npc-shops-cheap-enough-for-a-browser`: whose branch holds the commit.
