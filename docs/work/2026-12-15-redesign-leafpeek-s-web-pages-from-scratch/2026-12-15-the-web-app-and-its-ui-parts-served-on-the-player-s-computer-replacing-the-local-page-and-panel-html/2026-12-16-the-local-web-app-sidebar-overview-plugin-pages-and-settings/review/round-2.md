---
verdict: rejected
judges: 2
---

# Review round 2

Reviewed by a read-only `adversarial-code-reviewer` that did not write the code: implement round 2 (`ceb3008c..4ca392dc`),
with HEAD at `ef78b690`. It answered seven questions, one per fix, and ran the checks.

## Checks

- `.venv/bin/pytest -q` (main checkout's environment, from the worktree): 4,353 passed, 112 skipped.
- `npm test`: library 395 tests, local app 6 tests, passed. `npm run check:next`: exit 0.
- `tcw validate`: 0 errors. `leafpeek check-rules leafpeek/`: exit 0.
- `git status` clean before and after.

## The fixes from round 1

All eight hold. The key on `PluginPage` was removed in a scratch copy and the new test failed, so the test guards it. The
slower polling is exact at 300,000 and 300,001 bytes and touches nothing else. The Settings fixes never replace a sent value
with an older one. `_plain` refuses no real built file.

## Findings

### Belongs to this change

1. **Defect: a search with `many_rows` on goes over 20,000 letters** (`tests/plugins/every_part/main.py:22-30, 87-101`). Round 2
   left 111 letters of room (19,889). The search notice, the input's value and later pages' longer row names add more: searching
   "Item 12" counts 20,003, and the host refuses the drawing. Counted with the real `check_panel`. The test checks only the
   default state. Fix: leave at least 200 letters of room (for example `ID_LETTERS = 101`), and test the count after a search that
   matches only 9-letter names and after paging to the last full page.
2. **Nit: `Thumbs.db` is not in `.gitignore`**, though `IGNORED` now hides it from the build tests. Add it.

### Needs a separate change

3. **Nit: the parent item's spec (line 575) and plan (line 264)** still say to poll less often only over 100 ms. Brought in line
   by the orchestrator when the parent closes.

## Decision

Rejected for finding 1, which QA's search step would hit. Findings 1 and 2 go to implement round 3; 3 is noted for the parent.
