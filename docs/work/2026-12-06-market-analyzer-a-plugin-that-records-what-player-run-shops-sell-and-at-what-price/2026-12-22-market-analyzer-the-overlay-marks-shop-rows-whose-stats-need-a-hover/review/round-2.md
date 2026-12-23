---
verdict: rejected
judges: 3
---

# Review round 2

23 December 2026, after the merge. A separate reviewer that did not write the code read 17020e1d, the mend of Codex's last findings, which nobody had read. It judged that mend as it stands in dbf7829a, not the spec's 20 criteria one by one. The orchestrating session checked the first two findings in the code and wrote this round.

## Codex's three findings

| Finding | Result |
|---|---|
| A visit dated in the future gives its stats | Mended for the case reported, but see finding 2 |
| A locked database stops the drawing | **Not mended,** finding 1 |
| A check that ended leaves its sale without stats | Left on purpose; the sale counts as not checked |

## To be mended

1. **While another program holds the database locked, nothing is drawn.** `rows` in `main.py` counts the visits first, and that read fails: the first picture after 5.2 seconds, each later one after about 1. The mend covers a later read alone, and its test replaces a method in place of holding a lock. Tried with a second
   connection.
2. **A visit dated later than now is left out whole** (`Store.earlier`), so it no longer speaks against an old check. Tried: another piece, alike in item and price, got the old stats without a hover. Rare, since the computer's clock must have been set back, but it gives wrong stats.
3. **Small:** no test fails without `hurry()` in `_remember`.

**Held:** with the lock gone, all four checks came back in their own slots.
