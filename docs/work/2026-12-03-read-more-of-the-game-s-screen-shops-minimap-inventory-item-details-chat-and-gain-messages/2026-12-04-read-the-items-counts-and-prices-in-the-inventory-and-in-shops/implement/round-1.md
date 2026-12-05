# Implement round 1

Commit 4ab0598, as planned, with these differences:

- A count is also refused when the mouse's hand lies right after its last digit. Over the whole recording that left one wrong count: an item being dragged over a slot (13 was read as 1). It is noted in the test.
- A last column that hangs up to 2 pixels over the screen's edge is still read, as in the 1024 × 768 recording.
- 91 items have a picture in the table: 65 from shop rows, 26 by eye from descriptions. About ten of the player's items are still unknown.

## Test results (2026-12-04)

`.venv/bin/pytest -q`: 502 passed, 4 skipped. `check-rules` and `tcw validate` are clean. All built-in readers together take about 22 ms for a picture of 2560 × 1440.
