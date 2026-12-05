---
verdict: rejected
judges: 2
---

# Review round 2: Milestone 0 part 2, investigation findings

**Who reviewed:** a second separate read-only agent. It recommended `rejected` for four text errors. The session that wrote the change
checked each one against the repository and the recordings, and accepts all four.

Checks run by the reviewer: `.venv/bin/pytest -q` 120 passed, 4 skipped; `check-rules` exit 0; `tcw validate` 0 errors.

Round 1's findings 1, 3, 4, 5, 6 and 7 are fixed. Finding 2 is fixed except for errors A to C in its new text.

- **Criterion 10: not met,** only because of A.
- **Criterion 11: not met** (B, C, D).
- **Criterion 12: met** in round 1.

## Belongs to this change

- **A.** Findings question 1 points to the wrong recording for the half-changed frame.
- **B.** Design 5.1 says a full-screen frame's size is never one of the game's sizes. 1920 × 1080 is.
- **C.** Design 5.1 says nothing is read without the status bar's artwork. That is true only of the status bar's readers.
- **D.** Design 6.2 says milestone 0 checks a whole-step Default scale. It could not.

## Needs a separate change

- `leafpeek/builtin/status_bar.py` reports a fully covered status bar as `unsupported_display_mode`. Passed to milestone 1 part 1's review.
