# Implement, round 1

## What was done, by plan step

1. `tests/test_inventory.py`: `test_a_count_whose_next_digit_the_hand_hides_is_never_read_short[mac|browser]`, the hand at
   the 17 places the old reader read short (14 from the full sweep with an early version of this change, 3 from the first
   look). Both fail with HEAD's `slots.py` (checked by stashing it) and pass with the change.
2. `leafpeek/builtin/slots.py`: `_tinted` (the Mac: 2 exact tinted-fill pixels in the first 3 columns of a further digit's
   place) and `_beside_hand` (a browser's pictures: a digit fitting where the widened hand leaves it showing, 70% right and
   4 fill pixels at least, only where the hand is there), called first in `_partly_hidden`.
3. Measured on the final code:
   - Hand sweep, the Mac (`invmac.py`, 7,500 places): `{'runs': 7500}`, no wrong count (HEAD: 62).
   - Hand sweep, browser pictures (`invsweep.py`, 7,500 places): no wrong count or name (HEAD: 79 short); the "empty lost"
     and "unnamed" tallies are slots under the hand, left unread.
   - Every count in `auto-session-20261204-105026` and `sweatbottom-shop` on the Mac, against HEAD's readings: 23,487 read
     before, 0 lost, 0 read differently.
4. `reading/inventory`: "A count partly under the mouse pointer is left unread."

## Tests, run just now

`pytest -q`: 756 passed, 4 skipped. `check-rules`: "No forbidden names found." `tcw validate`: 0 errors.

## What the plan or spec got wrong

The first design applied the tinted rule to browser pictures too (with the browser's tolerance); it lost the counts of the
Horny Mushroom Cap (145) and Stiff Feather (91) in the browser recording sample, so the spec was changed to rule 2 before
the plan was written. Scripts used for the measurements are in the session's scratch folder
(`/private/tmp/claude-501/s/974008623165/scratchpad/`: `review/invmac.py`, `review/invsweep.py`, `countbase.py`,
`countcmp.py`, baseline `counts-before.jsonl`).

## Records changed

`reading/inventory`, as `capabilities.yaml` declares.

## Autonomous decisions

Made during an unattended run (the owner away); no advisor was consulted because no question was left open: each choice
was decided by measurement, recorded in the spec's "Rejected" list.
- The request's limit of 1% counts lost on the Mac is an assumption written into the request; the change loses none.
- The rules for the Mac and for browser pictures differ (exact tinted pixels versus a hand-aware fit), as the rest of the
  count reader already does.
