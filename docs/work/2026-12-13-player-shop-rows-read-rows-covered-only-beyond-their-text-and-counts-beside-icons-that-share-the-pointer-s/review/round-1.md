---
verdict: accepted
judges: 2
---

# Review round 1: player shop rows covered only beyond their text, and counts beside icons sharing the hand's colours

**Who reviewed:** read-only reviewers that did not write the code, each checking against the code and running the tests.

- The adversarial code reviewer on the Mac: merge, with notes. Its own sweep covered all 5,100 drawable item names, shortened as
  the game shows them, at every cover column from 2 to 160, plain and with a 1- or 2-column outline, in both font sets: about
  537,000 and 541,000 covered lines read, 0 wrong values from this change. The 10 Mac places where the hand rule decides a
  count have 21 or more body-colour pixels; the uncovered path calls `_line` exactly as before.
- The Windows session's reviewer: sound on the windows font set. Every Windows crop reads as before except shop-covers rows 0
  and 2 to 5, which now read exactly criterion 1's values; its own sweep of all names gave 0 wrong values.
- Criterion 8, on Windows (comment 20261213T233027Z): the owner's captures read past the text where the cover is past it,
  give None where the text is covered, and never read a count short.
- Implement round 2 fixed the notes: the HAND_BODY comments say what the data shows, a test holds the Mac letters leaving the
  Windows crops unread, and the spec covers the game's own "....". Codex had reached its usage limit, so it did not review.
- Suites: Mac 2514 passed, 45 skipped (round 2); Windows 2196 passed, 249 skipped (round 1). No commit carries a
  co-authoring line.

## Left for other items

- with_capital_i reads "Blue One-lined T-Shirt" as "One-Iined", so that row is never read (filed, low).
- The white-filled hand reading "15" short: the see-through-hand item.

## Verdict

Accepted.
