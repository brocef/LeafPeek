---
verdict: rejected
judges: 1
---

# Review round 1

Two reviews of the code at 2cca5954. **Not accepted by the orchestrator** until these points are mended. The session that mended the findings wrote this round, so it is an account of them and no judgement.

## Runs of the tests at 2cca5954

These were told by the orchestrator, and not run by the writer of this round.

| Where | Result |
|---|---|
| Mac, the full suite | passed, with nothing out of date |
| Windows, the full suite | 16,273 passed, 512 skipped; timing 141 passed, 5 skipped. Ten of the skipped need the Mac's recordings |

## Findings

All were taken. What was done is in `implement/round-2.md`, under the same numbers.

| | Finding | What was done |
|---|---|---|
| 1 | The test of a silent page presses Show first, so nothing tests that `before_play` is dropped | Test added |
| 2 | No test for a badge that is found while the level does not read | Test added |
| 3 | A whole picture sent again that shows the book is ignored | Mended, and the spec's table corrected |
| 4 | No test for rounding the launcher's size, nor for `MATCH` | Tests added |
| 5 | Before the first status bar a failure is noted as saved, but no picture is written, then or later | Mended: nothing counts as a failure until then |
| 6 | A comment in `clips.py` and `docs/recordings.md` say too little of what an automatic recording holds | Texts corrected, and a test added |
| 7 | Grey or float64 pictures make `book_at` raise | Mended |
| 8 | How play goes over into the login was never recorded; a mixed picture could count as play | Measured on Windows at 2560 × 1440 from play to the character screen: no picture showed both. The login itself is assumed to be the same |

## Added after the reviews

2560 × 1440 was added in the same round (`implement/round-2.md`). These two reviews did not see it.
