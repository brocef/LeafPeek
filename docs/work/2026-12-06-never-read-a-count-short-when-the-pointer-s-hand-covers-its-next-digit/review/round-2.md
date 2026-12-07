---
verdict: rejected
judges: 2
---

# Review, round 2

A separate read-only agent (tcw:reviewer) reviewed this change. The author then checked its findings against the code. The
reviewer's report arrived in two parts. The second part, with criteria 3 and 4, the shops finding and the final NOT DONE,
came after this round was first written, and is included here.

## Checks, run by the reviewer

- `pytest`: 778 passed, 4 skipped.
- `check-rules`: exit 0.
- `tcw validate`: 0 errors.

## Acceptance criteria

1. **Met.** All 22 places pass on the Mac and in browser pictures. The test fails with HEAD, and its Mac version fails
   with round 1's `_tinted`.
2. **Met as written.** All four offsets are clean, on the Mac and in browser pictures.
3. **Met.** 23,487 counts read before, 0 lost, 0 read differently.
4. **Met.**

## Findings

**Belonging to this change, accepted.** The criteria are met, but the request's "never read short" is not. The reviewer
moved the hand 1 pixel at a time over every place where it overlaps one slot, for counts ending in each digit 0 to 9
(`review-shortcount/r2/exhaust.py` in the scratch folder):

| Code | Short reads |
| ---- | ----------- |
| HEAD | 8,826 |
| This change | 150 |

In every short case the hidden digit is a 1, 2, 4 or 7. With the hand over its lower stroke it shows 0 or 1 tinted
pixels, so the 2-pixel minimum misses it. Examples: 17 read as 1 with the hand at slot + (7, 5), and 11 at (3, 20).

The whole readers show it as well:
- Mac shops: 48 of 50 such places read short, for example 17 as 1.
- Mac inventory: 3 of 50 read short.
- Browser inventory and shops: short reads too, for example 11, 41 and 551.

The author confirmed this. The reviewer's saved shop check shows 17 read as 1 at those places. A browser version of the
same every-place sweep, written by the author, found 234 and 245 short reads with noise seeds 0 and 1. The inventory sweep
could not find these cases, because the digits hidden in its contents are only 0, 2, 3, 5 and 9.

The reviewer found nothing wrong with leaving out row 4's colour. Putting it back would catch only some cases: it took the
150 down to 105.

**Belonging to this change, accepted.** The request covers shops' counts too, and shops read counts with the same
`slots.count`, but `reading/shops` was not declared in `capabilities.yaml`.

**Needing a separate change:** none.

## Decision

The reviewer ended with NOT DONE. Rejected. Back to implement, to close the hole for every hand place over a slot on the Mac and in browser pictures, and to
add a criterion that measures that.
