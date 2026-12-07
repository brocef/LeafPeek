# Implement round 4

Answers `review/round-3.md` (rejected).

## What was done

- **The bar's count is taken before filtering.** The raw readings from `texts` are counted, and the bar refuses at 65, before
  readings that begin with a space are dropped.
- **New test, `test_too_many_readings_on_the_bar_give_none`:** a font whose search fills up with readings that begin with a space
  is refused. With the count taken after the filter, as in round 3, the test fails (seen just now).
- **The `FIRST` comment** now says it is measured from `left`, 2 columns right of the icon.

## Tests (run just now)

- `.venv/bin/pytest`: **944 passed, 4 skipped** (3 min 30 s).
- `tests/test_minimap.py`: 28 passed.
- `check-rules`: no forbidden names. `tcw validate`: 0 errors.

## What the plan or spec got wrong

Nothing new.

## Records changed

None.
