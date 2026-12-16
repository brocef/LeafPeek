---
verdict: accepted
judges: 5
---

# Review round 5

Reviewed at 0b7b390 (the changes since e62b265) by the orchestrator.

## Why no fifth reviewer round

Rounds 2 to 4 each found a defect brought in by the previous round's fix, in the way the card's held height is kept. Round 4's
reviewer tried its own fix in a copy (all layout tests passed, its reproductions matched a fresh layout, and round 3's
flicker sweep still held). Round 5 applies exactly that fix, so it was checked against the reviewer's own evidence rather than
by another round.

## What was checked

- The code change is one new method, `Layout._keep_height`, used in the three places that keep a card's height. For an unfolded
  card it drops the height held under the other "N more" key, then keeps the height as before. Nothing else in the product
  changed.
- The reviewer's scripts (stale.py, stale_wide.py, reopen.py) now give the same result as a fresh layout.
- Four new tests, each shown to fail with its fix undone.
- Full suite in the worktree: 4021 passed, 65 skipped. `check-rules` exits 0; `tcw validate` shows 0 errors.
- Windows (peer session): rounds 1 to 4 passed there, with only the old width test failing, which main's widths fix replaces.
  The two Windows-only tests with the real GDI measure pass, worst case about 2.4 ms against a 10 ms limit.

## For the owner at qa

- Design section 2: the pointer step (b5ebdb1) and the Windows canvas colours (77843cd) change the platform layer, and need a
  person's review.
- The 30 plugin buttons are a cost limit on the Mac, not a hard limit; with LeafPeek's own buttons the Mac may show about 47
  button windows. Decide whether that is acceptable.
- Cards with no room fold to their title bar (decided during review round 1). Check how that looks at 150% in the game.
- Mid-column line cap: filed as its own item (review round 2, finding 4).
