# Implement, round 2

This round answers review round 1, which found 5 counts still read short on the Mac with the pointer at odd pixels.

## What was done

1. `leafpeek/builtin/slots.py`, `_tinted`:
   - It now looks across the whole 8-column place of a further digit, not only its first 3 columns.
   - It now uses only `FILL` rows 5 to 8, peach to orange. Row 4's colour, 255, 255, 238, is nearly white and is left out.
   - It still needs at least 2 pixels, each exactly the colour of its own row.

   Two steps along the way were measured and dropped:
   - **The whole place, with row 4 kept.** It lost 362 recorded counts: every "1" in slot 29 of
     `auto-session-20261204-105026`. That item's picture has a line of row 4's colour where a second digit would be.
   - **The whole place, with tinted pixels required on 2 different rows.** It left White Potion 72 read as 7 at (141, 149).
     There only the bottom row of the "2" shows: 3 pixels of the last tinted colour.
2. `tests/test_inventory.py`: `SHORT` gains the 5 odd places from the review: (213, 115), (105, 149), (141, 149),
   (177, 149) and (141, 183).
   - The test passes with the change.
   - With HEAD's `slots.py` put back (stashed), both its Mac and browser versions fail.
3. The spec's rule 1 now describes the wider look, and criterion 2 now covers all four starting offsets. Both are marked as
   changed after review round 1.

## Measured on the final code

| Check | Result |
| ----- | ------ |
| Hand sweep on the Mac, at each of the four starting offsets (even or odd x, even or odd y; 7,500 places each) | No wrong count at any offset |
| Hand sweep in browser pictures, odd x with even y, and even x with odd y | No wrong count or name |
| Every count in `auto-session-20261204-105026` and `sweatbottom-shop` on the Mac, against the baseline | 23,487 read before, 0 lost, 0 read differently |

The browser rule did not change. Its even/even sweep was measured in round 1 and its odd/odd sweep in the review, both with
no wrong count. The scripts are in `/private/tmp/claude-501/s/974008623165/scratchpad/`:
- `review-shortcount/invmac_any.py X Y` for the Mac sweeps;
- `br_any.py X Y` for the browser sweeps;
- `countbase.py` and `countcmp.py` for the recorded counts, compared with `counts-before.jsonl`.

## Tests, run just now

- `pytest -q`: 778 passed, 4 skipped. The count includes the other uncommitted items' tests.
- `check-rules`: "No forbidden names found.", exit 0.

## Records changed

None beyond round 1. `reading/inventory`'s gap, "A count partly under the mouse pointer is left unread", is now true at
every offset measured.

## Autonomous decisions

No advisor was consulted: the review named the fault and its cause, and each choice below was decided by measurement.
- I rejected the review round myself, as the reviewer recommended, and fixed the hole here instead of filing it separately.
- I left row 4's colour out rather than requiring tinted pixels on 2 different rows. The 2-rows version left one count read
  short; the row-4 version leaves none and loses none.
