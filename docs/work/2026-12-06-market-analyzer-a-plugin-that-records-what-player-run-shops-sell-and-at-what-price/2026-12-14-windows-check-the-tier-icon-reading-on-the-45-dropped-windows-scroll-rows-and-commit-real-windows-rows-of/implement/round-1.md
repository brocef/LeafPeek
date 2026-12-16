# Implement round 1

Done by the Windows session on branch `win-tier-icons` (721fb5f, off 1044de2): tests and fixtures only, no product code.

- Every Windows recording and report scanned again with the windows font set: exactly 45 rows have a shortened name that names
  nothing alone (9 recordings; the spec's 8 names and counts). Each now reads with exactly one tier; none reads otherwise, and
  frames of the same row agree.
- Independent checks: report-item-20261213-184020 row 4 is "Earring Crit. Damage Scroll: Chaos" (the descriptions reader reads
  that name from the open description); report-item-20261214-081847 row 5 is "...: Greater" (its open description, by eye).
- `tests/fixtures/windows/tier-icons/dropped-rows.json`: the 45 rows, no pixels.
- Three crops at `ROW_PLACE` from report-item-20261214-081847: the 450,000 DEX row (Intermediate), a sold Lesser and a sold
  Greater row. Each shows only the picture, name and price.
- `tests/test_tier_icons.py`: the crops read with their tier; the sold icons are the table's computed SOLD fingerprints; the
  list is the measured 45; `owner_data` tests read each row from its frame and check the crops are the report's own pixels.

Windows suite: 2 failed (the old width test, replaced by the width item; and a browser-share connection test that passes 3 of
3 alone, from load), 3742 passed, 298 skipped.
