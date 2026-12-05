# Implement round 2: read messages and shops at every window size

Answers review round 1. Commits 78609a8 (finding 1) and fd9264d (findings 2, 3 and 5), with tests that failed before.

**Also fixed, found by the project owner while playing (5294665):** an EXP that begins with 1 was never read, at any size, because that digit is narrower. On the recording of that fight at 2560 × 1440, the
messages and the status bar now both give 2,946 EXP.

## Known limits

Finding 4, and 800 × 600, which was not recorded.

## Test results (run just now, 2026-12-03)

`.venv/bin/pytest -q`: 398 passed, 4 skipped. `check-rules` and `tcw validate` are clean.
