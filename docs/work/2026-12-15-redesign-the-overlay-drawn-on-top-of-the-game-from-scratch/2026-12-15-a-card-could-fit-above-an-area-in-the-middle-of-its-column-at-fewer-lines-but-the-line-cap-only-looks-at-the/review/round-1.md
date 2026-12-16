---
verdict: rejected
judges: 1
---

# Review round 1

Reviewed at 64bd2f27 (cbd80877..64bd2f27) by a separate, read-only agent (the `linecap-review` reviewer). Its verdict: NOT
DONE ("merge after the fixes below"). The orchestrator checked each finding and accepted findings 1 to 3 and the duplication
note, with the decisions below. The reviewer's separate findings S1 to S3 describe behaviour that was already on `main`;
they are not part of this change and the orchestrator files them on their own.

## Checks the reviewer ran

- The overlay tests in a copy: 104 passed, 3 skipped. `check-rules` on a copy: exit 0.
- Every new test fails without its fix (mutants of the room above, the held fewest-lines height, the open branch, the cut-back,
  and the column's end in the room above), except the 8 u gap (finding 3).
- The earlier layout reviews' sweeps (flicker, key flips, the player folding, reopening, stale heights) give the same output
  on `main` and on the branch. A random sweep of 400 seeds of 20 s: moves went down from 2290 to 1412.
- Not run: the full suite and `tcw validate` (it relied on implement/round-1.md), the Windows overlay, a dragged card moved
  slowly (QA only).

## Criteria

| Criterion | Result |
|---|---|
| 1-10, 12 | met: the numbers come out as written |
| 11. The 150% test | met, but only because the band counts as something a card meets (finding 1) |
| 13. Everything else | not checked by the reviewer (see above) |
| Documents | not met: design 12.8, section 19, the spec and the parent spec's note say the column's end keeps its own rule, which the code does not do (finding 1) |
| Goal: the column hold adds no moves | not met on a free place (finding 2) |

## Findings

1. **Accepted. The column's end follows the new rule whenever the held height reaches the band.** The band is an obstacle,
   so a card whose held rectangle reaches it takes the room above it and gets shorter in place, while a card in a chat-box
   column whose held rectangle ends short of the band folds for 3 s. In every column right of the chat box the column's end
   is the band, so the documented rule never applied there, and criterion 11 depends on it.
   **Decision: option (b), one rule.** A card whose room shrinks at the column's end gets shorter in place, down to its
   fewest lines, exactly as above an area, and folds only when fewer than those fit. The spec's section "The column's end is
   different" is replaced by "The column's end follows the same rule"; design 12.8, section 19, the parent spec's note,
   plugins.md, the release note and the capability are updated. The test that pinned the 3 s fold at the column's end changes
   to pin the new behaviour. Criterion 11 and the 150% test must still hold.
2. **Accepted. The column hold still keeps a card past its column's end, reached through the room above.** With `force`, a
   free place ignored the column's end. In `holdend.py`, card "b" was drawn open in the first column with its bottom at 713,
   150 u into the chat box allowance, then moved at 3.0 s: two moves, the first past the column's end.
   **Decision: the column hold never places a card past its column's end, on any path.** If the held column has no place
   within its end, the hold gives up and the card takes its natural place at once. The existing hold test that breaks is to
   be looked at: if its scenario relied on passing the column's end, its setup changes to test the hold within the end. A
   test from `holdend.py` is added: no card drawn past its column's end, one move, not two.
3. **Accepted. No test pins the 8 u gap above what a card meets.** A test is added whose line count changes when the gap
   goes.

## Duplicated logic

- **Accepted.** `_above` is to share `_fit`'s "N more" block, and `place` is to use `_fewest` rather than writing out its
  formula.
- The two cap loops (held heights against the column's end, heights now against the room's end) differ in their measure on
  purpose; a comment is enough.

## Separate (not this change)

- S1: the forced fit can return a place below the picture. S2: when the forced fit fails, `_hold` returns the natural place
  without recording it. S3: the hold keeps a column's index, whose x is worked out again from the cards before it. All seen
  on `main` too; filed separately by the orchestrator.
