# Implement, round 4

Answers review round 3, which found that browser pictures still read some counts short, for example 22 as 2. The Mac was
clean in every measurement.

## What was done

The owner decided on 2026-12-06 to narrow this item to the Mac and move the browser remainder into its own item. The code
did not change in this round.

1. The browser remainder is filed as
   `2026-12-06-never-read-a-count-short-in-browser-pictures-when-the-pointer-s-hand-covers-its-next-digit`. It records
   the cases review round 3 confirmed, the cause, and the scripts to measure it with.
2. The spec gains a note on the narrowed scope. Criterion 5 is narrowed to the Mac; in browser pictures it now covers only
   the counts the test names.
3. `reading/inventory` and `reading/shops` gaps now say: "A count partly under the mouse pointer is left unread; from a
   browser's screen sharing a few such counts are still read short."

The browser rule stays as round 3 left it. Short reads in browser pictures are rarer than at HEAD: about 240 per seed fell
to 0 with seeds 0 and 1 and to 1 with seed 2, in the round-3 sweep. No count is lost: 1,585 read, 0 lost, in browser-like
copies of recorded frames.

## Tests, run just now

- `pytest`: 158 passed for the build-templates, shop, state, extension and status-bar recording tests. The full suite gave
  780 passed, 4 skipped in round 3, and no code has changed since.
- `tcw validate`: 0 errors.

## Records changed

The `reading/inventory` and `reading/shops` gaps, as above.

## Autonomous decisions

None. The narrowing is the owner's decision.
