# Implement, round 1

- `leafpeek/host/screen.py`: `delay` (0-30 s, `MOST_DELAY`), read from and saved to `overlay.json` as
  `capture_delay`; after Capture the buttons "▾", "N s" (back to 0) and "▴"; `_press_capture` saves at once with no
  delay, else notes when it is due, and cancels when clicked again ("Cancel capture"); `_counting`, called on each
  drawing, takes the capture when due and otherwise puts "Capture in N" first in the toolbar's notice.
- `tests/test_host.py`: the toolbar's order (criterion 1, 6) and
  `test_a_delayed_capture_counts_down_on_the_overlay_and_can_be_cancelled` (criteria 2-5).
- Documents: docs/plugins.md, docs/recordings.md, README.md, `tools/overlay`'s description.

Note: the item moved to review once before this round was written (an extra `tcw work advance`); this round
describes the code as it was then.

Checks: `tests/test_host.py` 36 passed; full suite, check-rules and tcw validate below.
