---
verdict: rejected
judges: 1
---

# Review, round 1

A separate read-only agent (tcw:reviewer) reviewed this change. The author then checked its findings against the code.

## Checks, run by the reviewer

- `pytest`: 756 passed, 4 skipped.
- `check-rules`: exit 0.
- `tcw validate`: 0 errors.

## Acceptance criteria

1. **Met.** The reviewer ran the new test against a copy of HEAD's code:
   - on the Mac, 17 of 17 places were read short;
   - in browser pictures, 14 of 17 were read short with seed 0, and 11 to 12 of 17 with seeds 1 to 3.
   With the change, none are read short, on the Mac and for browser seeds 0 to 3.
2. **Met as written.** The sweep 2 pixels apart, starting at even pixels, found no wrong count on the Mac or in browser
   pictures.
3. **Met.** On the Mac, 23,487 counts were read before; with the change, 0 are lost and 0 are read differently.
4. **Met.**

## Findings

**Belonging to this change, accepted.** On the Mac, counts are still read short when the pointer is at odd pixels. Moving
the sweep one pixel down and one to the right (7,500 places) gives 5 wrong counts:

| Pointer place | Count | Read as |
| ------------- | ----- | ------- |
| (213, 115)    | 63    | 6       |
| (105, 149)    | 79    | 7       |
| (141, 149)    | 72    | 7       |
| (177, 149)    | 552   | 5       |
| (141, 183)    | 55    | 5       |

HEAD reads the same 5 short.

The cause: `_tinted` looks only at the first 3 columns of the next digit's place, and a 2, 3, 5 or 7 has little fill on its
left. The author confirmed both with the reviewer's script (`review-shortcount/invmac_odd.py` in the scratch folder): the 5
places come out the same.

As a result, the request's "never read short" is false on the Mac, and so is the capability record's new gap, "A count
partly under the mouse pointer is left unread". The spec's criterion 2 is too narrow to back "never".

**Needing a separate change:** none.

## Decision

The reviewer ended with NOT DONE. Rejected; the item goes back to implement to close the hole on the Mac and to widen
criterion 2 to the odd offsets.
