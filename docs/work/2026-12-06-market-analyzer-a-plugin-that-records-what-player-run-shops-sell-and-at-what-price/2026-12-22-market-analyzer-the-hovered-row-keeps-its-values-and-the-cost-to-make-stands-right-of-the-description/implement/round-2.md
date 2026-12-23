# Implement round 2

23 December 2026, on the branch `after-reviews-1223`. It answers review round 1. The change was made together with one of 2026-12-22-market-analyzer-the-overlay-marks-shop-rows-whose-stats-need-a-hover, whose implement rounds 4 and 5 tell more.

1. **The first row keeps its labels** also when no row can be read, because the hand is on row 1 and the description covers the rest (`main._all_covered`). It needs the same seller, as many rows, the whole scroll bar read and unchanged, and a description that begins above the third row.
2. **`docs/design.md`** says that the cost to make stands to the right of the description.
3. **A percent gives way to the lines of the cost to make,** as the other labels do. A deal whose percent is hidden there still counts on the panel.

## Tests

`test_the_first_row_keeps_its_labels_too_…`, `test_no_label_beside_a_row_lies_under_the_verdict` and `test_a_deal_counts_though_…` failed on the code before.

## Good to know

A row that sells or is taken out while nothing is read cannot be seen: its label stays until a row is read again.
