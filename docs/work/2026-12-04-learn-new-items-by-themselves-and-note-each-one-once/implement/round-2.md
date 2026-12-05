# Implement round 2

Commit c5dc3bf fixes everything that review round 1 found. On the recording, 74 of 75 pictures now get their name, none a wrong one. The last full run of `.venv/bin/pytest -q` had 560 passed, 4 skipped and 2 failed; the two were tests, which were corrected, and their files then passed. `check-rules` and `tcw validate` are clean.
