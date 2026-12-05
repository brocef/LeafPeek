# Plan: measuring tolerant reading offline

1. Write `tools/measure_tolerant_reading.py` (simulation, repair, brightness lettering, table). Done when it runs on
   3 recordings and 150 pictures (criterion 1).
2. Write `docs/findings-browser-pictures.md` with the table and what the other readers test exactly (criterion 2),
   and link it from the epic's `spec/browser-capture-findings.md` and from design section 18, question 13.
3. Check that nothing in `leafpeek/` changed for this item (criterion 3).

## Documentation Sync

No entries declared. The design's open question 13 gets a pointer to the report.

## Verification

Only the owner's run of `browser-check` with the real game shows whether the simulation is close enough.
