# Implement round 2

Answers `review/round-1.md` (rejected).

## What was done

**Finding 1, a covered start.** Both readers now anchor a line's start:
- **Full state:** each line's first ink must lie 5 to 8 columns after the icon (6 or 7 in every recording), with only the panel
  before it, allowing one column of soft edge.
- **Bar:** the street is read with `texts(start=6)` and the name with `texts(start=3)` after the colon. A reading that begins
  with a space is refused, because a space has no ink and would let the first letter float. The name is no longer `strip()`ped
  at its start.

**Note 3, `MOST` and the I/l doubling.** The full reader no longer decides spaces:
- `TitleFont.readings` gives letters and gaps, and works out each run's readings once.
- `TitleFont.fitting` matches them against the table's streets and names: the same letters, with I and l as one, then a gap
  between words wherever the title has a space and a gap between letters elsewhere.
- Every title drawn with every gap 3 now reads back, at under 50 ms each.

**Finding 2 and note 4, tests.** New and changed tests:
- covered beginnings, for "Swampy Land in a Deep Forest" and "Deep Ant Tunnel I": in the full state, with and without the icon
  covered, and on the bar, each with dark, middle and light covers;
- the bar's covered end, also with covers of 180 and 255;
- every title drawn with gaps of 3;
- `not_in_table` in the full state;
- the compact recording now checks the reason `no_name_shown`.

**Tests seen failing:**
- The covered-beginning tests fail without the full state's start check (2 failed).
- Without the bar's leading-space check they still pass, because the name is no longer stripped at its start. Both guards stay.

## Tests (run just now)

- `.venv/bin/pytest`: **941 passed, 4 skipped** (3 min 32 s).
- `tests/test_minimap.py`: 25 passed.
- Every frame of every recording read again: the same counts as round 1, and no wrong map.
- `check-rules`: no forbidden names. `tcw validate`: 0 errors.

## What the plan or spec got wrong

The plan guarded only a line's end. The start needed the same care, because the table holds titles that are other titles with
leading words removed. The plan's amendments now say so.

## Records changed

None beyond round 1. The capability's gaps are unchanged.
