# Implement round 2: cut recordings into key moments

Answers review round 1. Commit 6280e54.

1. **Finding 1:** what `describe` says is kept in a file of its own (`about.json`), so the recording is never rewritten.
2. **Finding 2:** a part is built under a temporary name and gets its own name when it is complete. Missing pictures are refused before anything is made.
3. **Finding 3:** a warning in `docs/recordings.md`.
4. **Finding 4:** refused.
5. **Finding 5:** the listed size is what deleting that recording alone would free.

Findings 1, 2, 4 and 5 have tests that failed before the fix.

## Known limits

Finding 6.

## Test results (run just now, 2026-12-03)

`.venv/bin/pytest -q`: 365 passed, 4 skipped. `check-rules` and `tcw validate` are clean.
