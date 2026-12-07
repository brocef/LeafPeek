# Implement round 3

Answers `review/round-2.md` (rejected).

## What was done

- **Finding 1.** `TitleFont.readings` returns None when any run has more than 64 readings. The bar asks `texts` for 65 and
  gives "unreadable" when it gets them. Both readers now refuse rather than choosing from a partial list. Tested with the
  reviewer's made font (an H in two strokes, and l as one stroke): seven H's give None, four give readings.
- **Finding 2.** The covered-beginning test now includes a cover in the panel's own colour (153). Widening `FIRST` to
  `range(0, 900)` makes both cases fail.
- **Finding 3.** The plan's amendment and the test comment are corrected: 8 or 9 columns after the icon's last dark column, which
  is 6 or 7 after `left`.
- **Finding 4.** `test_no_street_ends_with_another`.
- **Finding 5** is filed as its own item.

**Tests seen failing:**
- the covered-beginning tests, with `FIRST` widened (2 failed);
- the too-many test, with the None removed (1 failed).

## Tests (run just now)

- `.venv/bin/pytest`: **943 passed, 4 skipped** (3 min 33 s).
- `tests/test_minimap.py`: 27 passed.
- `check-rules`: no forbidden names. `tcw validate`: 0 errors.

## What the plan or spec got wrong

The plan's start measurement was given from the wrong column (finding 3), and is corrected.

## Records changed

None. One follow-up item was filed (finding 5).
