---
verdict: accepted
judges: 1
---

# Review round 1

Two code reviews read 1196259b to c12b6733, with the item `2026-12-25-faster-third-round-...`. Both say: merge, nothing blocking. The agent that mended their notes wrote this round from the orchestrator's summary of them.

**Accepted by the orchestrator,** who read the code of each mend (ca5fedc8, a0d00b76, e3ee9e16, ac283614, 55ce0f25) and wrote none of it. The merge still waits for the full suite and the comparison of pictures on Windows, at the last commit.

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

## The final version, 503662ac

All branches of 2026-12-25 together. **Windows:** 16,183 passed and 501 skipped, timing 139 passed and 5 skipped. A run before that had one failure, a browser test that got no answer in 180 s; alone it passed 6 of 6. **Mac:** 16,260 passed and 241 skipped, timing 141 passed and 4 skipped. The browser tests that were skipped there for want of the built library passed afterwards, the one that timed out 4 of 4.
