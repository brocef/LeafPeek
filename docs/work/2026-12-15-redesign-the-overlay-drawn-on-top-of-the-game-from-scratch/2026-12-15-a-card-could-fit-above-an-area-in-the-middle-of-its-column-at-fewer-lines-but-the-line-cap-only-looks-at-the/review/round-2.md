---
verdict: rejected
judges: 1
---

# Review round 2

Reviewed at c5216e10 (64bd2f27..c5216e10) by a separate, read-only agent (the `linecap-review2` reviewer). Its verdict: NOT
DONE ("merge after the fix below"). The orchestrator accepted findings 1 to 3, and decided finding 2 as below. The
reviewer's separate finding (a card folded for room is placed with no column hold) was already possible on `main`; it is
not part of this change and the orchestrator files it on its own.

## Checks the reviewer ran

- Overlay layout tests on copies (main, round 1, round 2, and mutants): 81 passed on the fixed copy.
- Sweeps: `fuzz.py` seeds 0 to 999, 0 overlaps and 0 cards past their column's end; `fuzz3.py` (400 seeds), column moves
  1704 on `main`, 888 in round 1, 739 in round 2, and back-and-forth within 3 s 170, 69 and 4.
- The column hold still stops back-and-forth in every case it could build: a move back needs 3 s since the last move.
- Mutants: round 1's code fails the changed hold test and tests 14 and 15; without the cut-back at the column's end test 14
  fails; without the 8 u gap test 16 fails.
- Not run: the full suite, `tcw validate` and `check-rules` (it relied on implement/round-2.md), Windows.

## Findings

1. **Accepted (blocking). An open "N more" card in a chat-box column lost its held height.** The new cut-back at the column's
   end applied to open cards too. An open card shows its lines down to the band, past the column's end on purpose, so any
   held height passed the end and was cut back to the height now, every picture, for as long as "N more" stayed open. In
   the reviewer's `q2open.py` (a 28-line open card, one line wrapping on every other picture, 4 s): 40 height changes,
   against 1 on `main` and in round 1.
   **Fix:** the column's-end test applies to closed cards only. The obstacle test still covers the band for an open card. A
   test from `q2open.py` is added: at most 1 height change in 4 s.
2. **Accepted, a trade to decide. A closed card cut back at the column's end changes height every picture for up to 3 s.**
   Cut back to its height now, a card whose lines' heights change from picture to picture follows them: 150 / 160 on every
   picture from 1.0 to 4.1 s in `q2c.py`.
   **Decision: cut back to the room's end** (`end - y`). The card keeps a steady height there (163 in test 14's setup until
   its held height shrinks at 4.0 s), never past the column's end. Test 14's expected height changes to 163 until 4.0 s and
   150 after, and a test pins the steady height while line heights alternate. The spec's criterion 14 is updated.
3. **Accepted. Stale wording.** The `HOLD` comment in `overlay_layout.py` said columns change at most once every 3 s, and the
   criterion 2 test's docstring promised at most one move in 3 s. Neither is true any more: a card goes back to an earlier
   column only 3 s after its last move, but moves on at once. Both now say that.

## Separate (not this change)

- A card folded for room is placed with no column hold (the `if for_room:` search in `place`, the same on `main`). With the
  cut-back making a neighbour's drawn height follow its height now, a folded title bar can flip between columns on every
  picture (`oscx.py` seed 26, round 1 and round 2). To be filed: put the folded-for-room search under the column hold.

DONE/NOT DONE from the reviewer: NOT DONE, with finding 1 the only item it held to this change.
