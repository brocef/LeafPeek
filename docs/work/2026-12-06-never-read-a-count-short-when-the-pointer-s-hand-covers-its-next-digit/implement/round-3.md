# Implement, round 3

Answers review round 2: a 1, 2, 4 or 7 whose lower stroke the hand covers shows almost no fill, so counts were still read
short with the hand at some single-pixel places, on the Mac and in browser pictures.

## What was done

1. `leafpeek/builtin/slots.py`, `_beside_hand`: now used on the Mac too, and called before `_tinted`.
   - **On the Mac:** with the pointer's colours exactly inside a further digit's place, widened by one pixel, a digit is
     taken to be there when every one of its pixels left showing is exactly right and at least 3 show (`EXACT_SHOWN`).
   - **In a browser's pictures:** the 4-fill-pixel minimum (`SHOWN_FILL`) is removed, and the share that must be right
     (`SHOWN_SHARE`) is raised from 0.7 to 0.8.
   - `_tinted` is unchanged from round 2 and still runs on the Mac.
2. `tests/test_inventory.py`: new `test_a_count_is_never_read_short_wherever_the_hand_is_over_its_slot[mac|browser]`. It
   moves the hand to every place, 1 pixel apart, where it overlaps one slot:
   - on the Mac, for counts 11, 14, 17, 41 and 42;
   - in browser pictures, for 11, 17, 44 and 554.

   Both versions fail with round 2's `slots.py` and with HEAD's, and pass with the change. Running all 23 tests in the
   inventory test file takes 34 s.
3. The spec's rule 2 is rewritten, and criteria 5 (every place over one slot) and 6 (nothing lost in browser pictures) are
   added. Each is marked as changed after review round 2.

## How the browser setting was chosen

All runs below are the every-place sweep over one slot, noise seed 0, 198,450 places. The count of unread places includes
places where the hand covers the count itself.

| Fill pixels needed | Share right | Short reads | Unread places |
| ------------------ | ----------- | ----------- | ------------- |
| 4 (round 2)        | 0.7         | 234         | 66,259        |
| 2                  | 0.7         | 75          | 66,418        |
| 1                  | 0.6         | 18          | 66,528        |
| 1                  | 0.5         | 18          | 66,781        |
| 0                  | 0.6         | 0           | 66,564        |
| 0                  | 0.8         | 0           | 66,501        |

I took 0 and 0.8: it has no short reads and the fewest unread places among the settings with none.

## Measured on the final code

| Check | Result |
| ----- | ------ |
| Every place over one slot, Mac (`review-shortcount/r2/exhaust.py`, 595,350 places on 3 backgrounds) | 0 wrong; 204,237 unread, against 204,087 in round 2 |
| Every place over one slot, browser (`r3/brexhaust.py`, 198,450 places, seeds 0 and 1) | 0 wrong at each seed |
| Inventory sweep, Mac, all four offsets (`review-shortcount/invmac_any.py`) | 0 wrong |
| Inventory sweep, browser, all four offsets (`br_any.py`) | 0 wrong count or name |
| The review's 50 places through the whole shop and inventory readers, Mac (`shopcheck.py`) | 0 short of 50 |
| The same 50 places, browser (`brcheck.py`, seeds 0 and 1) | 0 short of 100 |
| Recorded counts, Mac (`countbase.py` and `countcmp.py`) | 23,487 read, 0 lost, 0 read differently |
| Recorded counts, browser-like copies of every 15th frame (`review-shortcount/brloss.py`) | 1,585 read, 0 lost, 0 different |

The scripts are in `/private/tmp/claude-501/s/974008623165/scratchpad/`.

## Tests, run just now

- `pytest -q`: 780 passed, 4 skipped.
- `check-rules`: "No forbidden names found."

## Records changed

`reading/shops` gains the gap "A count partly under the mouse pointer is left unread." and is now declared in
`capabilities.yaml`, as review round 2 asked. The spec's Records section says the same.

## Autonomous decisions

No advisor was consulted: the fault was found and each setting chosen by measurement.
- This is the second rejection on this item for the same claim. The project's procedure treats a third as a hard blocker.
  So the new criterion 5 measures every hand place over a slot, rather than a further set of sampled places.
- I used the exact-fit rule on the Mac as well as the tinted rule, instead of lowering the tinted rule's 2-pixel minimum.
  A single tinted pixel would also match scattered pixels of item pictures. The exact fit only applies where the
  pointer's exact colours are inside the next digit's place.
