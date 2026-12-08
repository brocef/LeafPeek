# Implement, round 1

## What was done, step by step

1. **Tests for the sold-row rule, first.** Four tests in `tests/test_market_analyzer.py`, calling `compare` directly
   (spec criteria 1-4): `test_a_row_seen_for_sale_before_and_sold_now_is_a_sale`,
   `test_a_sold_row_the_previous_visit_never_saw_is_no_sale`,
   `test_a_sold_row_beside_the_rows_still_for_sale_that_were_seen_before_is_no_sale`,
   `test_a_sold_row_counts_only_when_as_many_rows_were_seen_as_before`. Before the change the last three failed (each
   recorded a sale) and the first passed, as the plan said.
2. **The rule in `compare`** (`leafpeek/plugins/market_analyzer/visits.py`). `_stacks` takes an optional `sold` to
   count only sold or only unsold rows. A new `_newly_sold` counts at most `sold_now - sold_before` rows and at most
   `unsold_before - unsold_now` rows, taking the newly shown sold rows with the fewest items. `compare` applies both the
   sold rows and the drop only when the item had that price before and at least as many of its rows were seen; the
   docstring says so and names the case still left. The Ruby rows in `test_sales_against_the_shop_s_previous_visit` and
   the Garnet row in `test_sales_are_found_between_two_visits_of_the_same_shop` are now seen for sale in the previous
   visit; their expected sales are unchanged.
3. **Tests for split visits, first.** `test_a_visit_split_in_two_is_one_visit_and_counts_no_sale_against_itself`
   (with and without another seller's shop in between; criterion 5) and
   `test_the_same_shop_seen_again_after_a_while_is_a_new_visit_with_its_sales` (criterion 6). With `JOIN` defined but
   no joining, criterion 5 failed for the right reason (three visit records of the shop, 3 Opal made up by the drop
   rule). Criterion 6 passed before joining, as expected (it guards against joining too much); it was checked by
   multiplying `JOIN` by 100, which turns it red.
4. **Joining in `Visits`.** `JOIN = 60.0`; `Visits.ended` keeps each shop's last ended visit by (seller, server); both
   ways a visit ends go through `_end`, which puts it there; when a shop is seen with no visit open, its ended visit is
   reopened if it was last seen less than `JOIN` seconds ago (and `written` reset so it is rewritten as open at once),
   and ended visits older than `JOIN` are dropped then.
5. **Records**: the parent item's spec has a dated amendment under "A sale"; the capability
   `plugins/market-analyzer` has the new Gaps (`tcw capabilities set`).
6. **Checks** (below).

## Test results (run just now)

- `.venv/bin/pytest -q tests/test_market_analyzer.py`: 26 passed.
- `.venv/bin/pytest -q` (whole suite): 1111 passed, 4 skipped in 251.80s.
- `.venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.

## What the plan or spec got wrong

- The plan named two existing tests to change; with joining, two more needed their first visit to end more than
  `JOIN` seconds before the next (`wait=JOIN + 1`): `test_sales_are_found_between_two_visits_of_the_same_shop` and
  `test_a_visit_left_open_by_a_crash_does_not_make_its_sales_count_twice`. Both made two visits of one shop a few
  seconds apart, which is now one visit; their expectations are unchanged.
- Not said in the spec: once a sold row must match a row seen for sale before that is now gone, the stock drop of that
  row is nearly always at least as large, so the sold-row part rarely adds anything; it counts more than the drop only
  when other rows of the item were not seen before. The sold-row part was kept, as the parent spec defines a sale with
  both parts.
- Not changed, and open: if a sold row shows the count it was listed with, a sold row counts that many bundles, more
  than were in stock at the previous visit when part of the stack had sold before it. The rule here bounds the rows,
  not their counts. Whether sold rows show a count is one of the reader's open questions.

## Records changed

- `docs/capabilities/plugins/market-analyzer/tcw-capability.yaml`: Gaps.
- The parent item `2026-12-06-the-market-analyzer-plugin-record-each-scan-keep-it-and-search-it-in-a-web-interface`,
  `spec/spec.md`: amendment line under "A sale".

## Rejections answered

None (first round).
