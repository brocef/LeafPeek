---
verdict: accepted
judges: 1
decided-by: "orchestrator, 2026-12-19 (autonomous run)"
---
# Review round 1

## How it was checked

- **The orchestrator,** who did not write it, read the spec and all of the code, and checked that the committed data holds no player's name, seller or title. No second reviewer.
- **Full test suite** on the Mac at df129f73, with main merged in: 7087 passed, 150 skipped, exit code 0.
- Nothing under `leafpeek/platform/` and no dependency changed.

### The check on the Windows computer

Run by the session on the Windows computer at df129f73, on 534 pairs: a picture as Chrome shared it, and LeafPeek's own capture taken right after it. One more pair was left out, since its capture was half written.

Reader wrong: 0

| | Right | Unread | Different | Only in the shared picture | In neither |
|---|---|---|---|---|---|
| Window | 491 | 0 | 0 | 43 | 0 |
| Rows | 1,831 | 95 | 150 | 156 | 452 |
| Scroll bar | 124 | 26 | 0 | 33 | 308 |
| Title | 478 | 4 | 0 | 0 | 9 |
| Seller | 468 | 1 | 0 | 1 | 21 |

- **The 150 different rows, and 35 lists of another length,** are in 73 pairs. All 73 were looked at side by side: the list was scrolled, an item was added to the owner's shop, or a description covered the list in one of the
  two. Every row the reader gave is what its own picture shows.
- **Rows that only the shared picture gave: 344.** 32 different ones were looked at, chosen among those that no exact reading anywhere confirms. All 32 are right, a bundle of 11 and shortened scroll names included. Of all 2,325
  rows read, 2,235 also occur in some exact reading and 90 do not; the 32 are from these 90, and the other 58 were not looked at.
- **The owner's own shop** was recognised in all 127 pictures that show it, and no other shop was taken for it.
- **12 of the 95 unread rows are not said to be covered.** In 10 the game's hand lies on the row, in one the Windows arrow pointer does, and one is in full view with the hand just above it.
- The 1,831 right rows were compared by the tool, not by eye.

## Findings

None to fix. **Accepted:** every real picture was lined up with the browser's blocks of colour, so a start a row or a column off rests on made pictures, and so does Chrome on a Mac.

## Acceptance criteria

All met, by the builder's figures and the check above. In 495 real pictures 1,700 rows, 468 titles, 470 sellers and 124 scroll bars were read and none wrongly, and 1,676 readings of LeafPeek's own capture stayed the same.

## Autonomous decisions

- **The whole reader was built in one go,** since the Market Analyzer records nothing without a seller.
- **A row is still kept from a single picture.** Waiting for two would lose about half of them, and no wrong row was seen.
- **The state got a second time, `new_picture_time`,** so that a picture the share sends again confirms nothing. `read_at` keeps its meaning.
- **A shop met while the character's name is not read** counts toward the market price, as before.
