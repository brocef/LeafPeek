---
verdict: accepted
judges: 1
---

# Review round 1

Reviewed on the Mac by the orchestrator, who did not write the code: branch `layout-hex` at `30f92c40`.

## What changed

- `without_addresses` (`tests/test_overlay_layout.py:1705`) takes `0x[0-9A-Fa-f]+`. Only the address's letters widen; the
  `<function ` start, the name and the closing `>` are as before, so no drawn text can be stripped.
- A new test feeds the helper a Mac-style and a Windows-style address. Implement round 1 shows it failing with the old pattern.
- The spec's "Sweep" names `tests/test_task_folders.py:183` as a git commit id, lower case everywhere, as the plan review asked.

## Checks

- Mac: `tests/test_overlay_layout.py` from the branch: 108 passed, 3 skipped. `tcw validate`: 0 errors.
- Windows (implement round 1): the same file, 109 passed, 2 skipped; the two drawing tests passed 5 runs in a row.
- The full suite was not run for this item (plan step 4): the change is one test file's pattern and a new test, and the file
  passes on both systems.
- No commit carries a co-author line.

## Decision

Accepted: criteria met on both systems.
