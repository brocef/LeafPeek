---
verdict: accepted
judges: 2
---

# Review round 1

Written on 23 December 2026, after the merge, from the reviewers' kept reports. Nobody reviewed anything anew for it. The verdict is theirs: both ended with DONE, which they were asked to write when nothing blocks.

**Six findings of the second review had no recorded decision.** They got one on 23 December; see below.

## Who reviewed

| Reviewer | What it read | Result |
|---|---|---|
| A separate reviewer, which also ran old and new code on made-up pictures | 0c788548 | DONE. Nothing blocks, two findings to fix, four minor. Round 2 accepted and settled all six |
| Codex, reading only, 22 December, 23:26 | The branch after round 2 (c09d4af8) | DONE. Nothing blocks, six findings to fix |
| The local model, three parts of the change | Before round 2 | One finding, on which answer leaves the memory first. No decision on it was found |

## Codex's six findings

1. **The 10 MB can be passed.** An array over a `memoryview` is counted without what it holds. Tried for this round: 20,000,000 bytes were counted as 1,174.
2. **A kept answer can be changed** by a receiver that makes the array writeable again. Tried for this round: the next asker got the changed answer.
3. **The key lacks `BROWSER_FORMS_ONLY_UNCOVERED`** (`leafpeek/builtin/pointer.py`). It is a constant, and nothing in LeafPeek changes it while running.
4. **The key does not tell arrays of named fields apart** where only the names differ.
5. **With a limit of 0, `places_or_near` finds no exact place.** LeafPeek's four callers give limits of 220, 400, 400 and 800.
6. **Two threads on one memory** can count an answer twice. The first reviewer found this safe today, since each engine has its own memory and reads from one thread.

**Decided by the orchestrator on 23 December 2026:**

- **1 and 5 are mended,** each with a test, on the branch `after-reviews-1223`.
- **2 stays:** only a receiver that makes the array writeable on purpose can do it, and none does.
- **3 and 4 stay:** the constant never changes while LeafPeek runs, and no step is given such an array.
- **6 stays,** for the first reviewer's reason: each engine has a memory of its own and reads from one thread.

The local model's finding, on which answer leaves the memory first, does not hold: the one asked for longest ago goes, whatever its step, and `tests/test_kept.py` tests it.

## Acceptance criteria

Neither report goes through them one at a time. This is what the implement rounds say:

| Criterion | Evidence |
|---|---|
| 1 to 3, the same values | Round 2: 0 differences on the desktop; in the browser the 10 reasons that criterion 1 excepts |
| 4, the memory's rules | `tests/test_kept.py`, `tests/test_kept_readers.py`; but see findings 1 and 2 |
| 5, times | Measured. **A player shop without the inventory open misses goal 2:** 43% faster at the 95th percentile, not 50% |
| 6, tests, and no change that gains too little | Round 2, and the table in the spec |

## Runs of the full tests

- The branch by itself, 22 December: 1 failed, 10,893 passed. The failure was a missing import line in the measuring scripts, mended by d2006bfc.
- 87bccb84, which holds this change: 12,201 passed, 156 skipped; the timing tests, 141 passed, 2 skipped.

**Capabilities:** none declared, none changed.
