---
verdict: rejected
judges: 1
---

# Review round 1: read the status bar at 1×

**Who reviewed:** a separate read-only agent that did not write the change. It recommended `rejected`. The session that wrote the change
wrote a test for each of the six findings below and accepts them all.

Checks run by the reviewer: `.venv/bin/pytest -q` 130 passed, 4 skipped; `check-rules` and `tcw validate` clean; 12,396 random covers on real
frames gave no wrong value.

Criteria 1, 3, 5, 6 and 7 are met. **Criterion 2 is not met** (finding 1). Criterion 4 is met, but no committed test showed it (finding 6).

## Belongs to this change

1. A cover across the top or bottom rows of a name can turn it into another name ("hana" into "nana").
2. Some mistakes in an extension stop the whole analysis, and so does a check on a value that is an array.
3. A third level tile on the right would be ignored, so level 140 could read as 14. Where the game draws it is not known.
4. Ctrl+C while reading a recording prints a traceback.
5. A name of identical letters takes 0.3 s to refuse.
6. No test reads another extension alongside the status bar.

## Needs a separate change

- Searching the whole frame for the "LV." badge takes 104 ms at 3840 × 2160.
- From milestone 0 part 2's second review: a fully covered status bar is reported as `unsupported_display_mode`.
