# Review round 1

Two code reviews read 1196259b to c12b6733, with the item `2026-12-25-faster-third-round-...`. Both say: merge, nothing blocking. The agent that mended their notes wrote this round from the orchestrator's summary of them.

**No verdict stands here yet.** The mend below was not reviewed, and the last word is the orchestrator's.

## The finding

**No test guarded the bracket shortcut's strength.** With `top` in place of `top - lower`, all 414 tests passed.

**Done** (ac283614): an item line whose last bracket stands on something bright, at two brightnesses. It reads only at a lower strength than the bracket's own. With that break both cases fail. The code did not change.

## The criteria

| Criterion | Result | Evidence |
|---|---|---|
| 1, the same answers | met | 10,731 stored pictures, 225,351 values: none differs between 1196259b and ac283614 |
| 2, a quarter less time | nearly met | not measured again. Implement round 1 has 24.6 % and 33 % |
| 3, a test of the sums | met | its tests pass |

The full suite: at a0d00b76, 15948 passed, 226 skipped; the timing tests: 141 passed, 4 skipped, 16172 deselected.
