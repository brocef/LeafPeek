---
verdict: accepted
judges: 1
---

# Review, round 1

Separate read-only reviewer (tcw:reviewer), on the uncommitted tree against 8725880, which holds only this item's
work.

## Checks

- Full suite: 1739 passed, 4 skipped. The three changed test files: 180 passed with none skipped, so the tests on the
  owner's recordings ran.
- check-rules exit 0; `tcw validate` clean.
- With HEAD's code and the new tests, 35 tests fail.
  - The tests labelled as guards fail only on the new field or the six-value `PlayerShop(...)` call.
  - The keeping cases, and criterion 7 at position 40, pass on the old code, as expected.

## Criteria

1-11 met:
- 1: thumb at 0, 1, 92, 93, 185 and 186.
- 2: four cases that give no position.
- 3: the capture tests give 0, 186, None and 93.
- 4: frame 305 fits only 93 and frame 304 only 186.
- 5: plugins receive the position or None.
- 6: the move case, and the keeping cases labelled as guards.
- 7: see below.
- 8: a position that is no longer known counts as a change.
- 9: the Debugger line, with the saved drawing fixture unchanged.
- 10: the checks above.
- 11: the capability record matches the code.

All seven plan review edits are in place.

## Trying to break it

- **Reading the bar.** The pointer over the bar gives None. A thumb at 1 or 185 is tested. A track that is partly
  hidden gives None. The 2× case relies on plan review 1's measurement.
- **Wrong labels.** `_unmoved` only gains one more value that must be equal, so it can withhold a label but never
  place one on a new row.
- **Plugins that ignore the field.** The key arrives through `asdict`, and the Market Analyzer reads it with `.get`.
- **Criterion 7.** The plugin sees the same rows as in criterion 6, because the row that differs is under the pointer.
  So only the position can catch the jump.

## Findings

Belongs to this change: none that block. The new text in the capability description and its Gaps is not wrapped to
the width of the lines around it, which is optional to fix.

Needs a separate change, already recorded: the follow-up item on keeping a covered row's label while the thumb has not
moved, and recordings of a short list and of the player shop at 2×.
