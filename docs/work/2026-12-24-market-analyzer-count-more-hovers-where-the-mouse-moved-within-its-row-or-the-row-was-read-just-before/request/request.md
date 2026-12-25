# Market Analyzer: count more hovers, where the mouse moved within its row or the row was read just before

Many hovers in players' shops make no check. Two rules could let more of them count (measured on 495 pictures from Chrome, 97 hovers).

1. **The mouse moved within its row:** two pictures count when both give the same one row and the same numbers, though the point differs. Up to 14 of 21 longer hovers. Both pictures must read the row themselves, never from memory. First test alike neighbouring rows at every height of the mouse, with the description one and two pictures late.
2. **The row was read just before the box covered it:** up to 12 more checks. **As first worded it records wrong prices:** in five made-up shops where the shop changed underneath, or where the player's own inventory lay over the list. Only to be tried when the row was read at most 3 seconds before the box opened, no other row of that name is known and every row of the page was read, the tie is made only when the wait ends with the scroll bar read again on the same page, and no other window can lie there. Its first test: those five shops at every height of the mouse, with no wrong record.

No wrong check is worth one more right one. The page says since 24 December that the right end of a row reads best, which may already do most of it: count again first, with `tools/count_hovers.py` on new pictures.

## Origin

The spec of 2026-12-23-leafpeek-says-what-it-is-reading-now-… (its section 1) and its review.

## References

- `tasks/shop-hovers-browser-windows.yaml` — three minutes of ordinary shopping, to count again
- `leafpeek/plugins/market_analyzer/hovers.py`

No blockers. The first rule changes the same file as "Under the mouse", which is to be merged before.

## Added 2026-12-25: tried, and not to be built with the pictures there are

Rule 1 was tried outside the code on 24 December and again on 25 December on Windows, with the same numbers (the comment of 24 December has them).

- **It adds wrong records.** In 1,000 made-up shops a case, with alike neighbouring rows: with the text two pictures late 62 wrong prices where today's rule has 14, and with pages turned 29 wrong slots where today's has 3.
  Text that is two pictures late was never seen in a real picture.
- **It gains 3 checks** on the stored browser pictures, not 14. In most of the others the row itself did not read in both pictures.
- **Rule 2 stays turned down** for the reason above.

**What the item waits for:** the pictures of `tasks/shop-hovers-browser-windows.yaml`. If ordinary shopping shows many more such hovers, count again, and then only with three pictures in place of two, and no slot while the scroll bar is hidden.
