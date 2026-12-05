# Implement round 1

Commit 697af08, as planned. What is worth knowing:

- All 107 different descriptions in the two recordings have a name, and all equipment among them has its requirements and stats.
- The worn item always came second, in 15 different pairs.
- Searching the picture is faster for every reader: they share one conversion of the picture. A black picture of 2560 × 1440 takes 10 ms for all built-in readers (it was 54 ms with the new reader before that), and other pictures 27 to 39 ms, on a very busy Mac.
- `AreaSpec` has a new option `cut`, for panels whose size varies and that can reach the picture's edge.
- Nine more items have a picture in the table, and two have their full name instead of the shop's shortened one.

## Test results (2026-12-04)

`.venv/bin/pytest -q`: 526 passed, 4 skipped. `check-rules` and `tcw validate` are clean.
