---
verdict: accepted
judges: 2
---

# Review round 1

Written on 23 December 2026, after the merge, from the reviewers' kept reports. Nobody reviewed anything anew for it. The verdict is Codex's, which read the code of round 2 and ended with DONE, the word it was asked to write when nothing blocks.

**One finding of Codex had no recorded decision.** It got one on 23 December; see below.

## Who reviewed

| Reviewer | What it read | Result |
|---|---|---|
| A code reviewer | a4c152d7 (round 1) | Six findings, all accepted and settled in round 2. Its report was not kept; its scripts and round 2's answers were |
| The local model, three parts of the code | After round 2's commits, by the time of its files | Four doubts, among them: the order of a plugin's lines in the log, and a wait without end when a plugin's end hangs. No decision on them was found |
| Codex, reading only, 22 December, 23:26 | 30e58304 (round 2) | DONE. No fault in the desktop's way, the plugins in the host's own Python, the driven host or the tests. One finding to fix |

## Codex's one finding

**An empty file can stay behind when a damaged file is moved aside** (`leafpeek/plugin.py`, `_move_without_link`). It happens when closing the new empty file fails, or when Ctrl+C comes during the rename. The next try takes another
name, so the empty file looks like a damaged copy. It runs only where Python has no `os.link`, as in a browser.

**Decided by the orchestrator on 23 December 2026:** the first half is mended, with a test, on the branch `after-reviews-1223`. The second stays: when Ctrl+C comes, the file may already have its new name, and removing it could lose it.

## Acceptance criteria

No report goes through them one at a time. This is what the records say:

| Criterion | Evidence |
|---|---|
| 1 to 7 | The tests that implement rounds 1 and 2 name. Codex found no fault in how the tests notice a started thread, a plugin that does not run, or drawings that differ |
| 8, existing tests, both systems, no platform change | Round 1: two lines of a fixture changed. `leafpeek/platform/` and the dependencies did not; `pyproject.toml` got a test mark. The handoff of 23 December says that 87bccb84, which holds this change, ran clean in full on the PC |
| 9, by hand | Both rounds in Pyodide; the comparison over the owner's kept pictures in round 1 only |

## Runs of the full tests

87bccb84 on the Mac: 12,201 passed, 156 skipped; the timing tests, 141 passed, 2 skipped.

**Capabilities:** `apps/drive-host` is there, as Partial. `host/isolation` has the gap that round 1 names.
