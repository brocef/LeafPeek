# Implement round 2

The notes of review round 1, all five:

1. `plan/plan.md` step 2 and the spec's Design now say `WHITE` stays, with `DIGIT = 215`.
2. `tests/test_status_bar.py`: the normal-size browser test also asserts the name is not read.
3. `docs/design.md` section 18, question 13: says the status bar is read from browser pictures, doubled and at normal
   size, except name and job at normal size, and that the inventory, shops and item names are not yet.
4. `tools/measure_tolerant_reading.py`: `_luma` is `status_bar.brightness`; the docstring says the package's readers
   now use brightness too.
5. `docs/capabilities/reading/status-bar/tcw-capability.yaml`: "Level digits other than 0 to 4".

Checks: `.venv/bin/pytest` 667 passed, 4 skipped; `measure_tolerant_reading.py --help` runs; `check-rules` exits 0;
`tcw validate` 0 errors.
