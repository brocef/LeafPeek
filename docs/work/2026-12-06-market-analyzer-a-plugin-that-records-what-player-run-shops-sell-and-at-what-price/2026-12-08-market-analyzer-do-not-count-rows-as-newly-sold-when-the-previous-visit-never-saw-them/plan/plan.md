# Plan: Market Analyzer, do not count rows as newly sold when the previous visit never saw them

The spec is `../spec/spec.md`. Tests run with `.venv/bin/pytest tests/test_market_analyzer.py` after each step.

## Steps

1. **Tests for the new sold-row rule, written first** (`tests/test_market_analyzer.py`). Add a test per spec criteria
   1-4, calling `compare` directly. Run them: criteria 2, 3 and 4 fail today (they record a Garnet or Opal sale); 1
   passes today and must keep passing. Done when the three fail for the reason named.

2. **The rule in `compare`** (`leafpeek/plugins/market_analyzer/visits.py`). For each item at each price each:
   compare only when the item had that price before and `_stacks(now) >= _stacks(previous)`; the newly sold rows are
   at most `sold_now - sold_before` and at most `unsold_before - unsold_now` (row counts, each kind as many times as
   kept); their items are those of the newly shown sold rows with the fewest items (`max(count, 1) * per_bundle` each);
   the sale is the larger of that and the stock drop. Rewrite the docstring to say so, and the case still left. Change
   the two existing tests that count a sale from a row never seen before (`test_sales_against_the_shop_s_previous_visit`:
   Ruby; `test_sales_are_found_between_two_visits_of_the_same_shop`: Garnet) so the previous visit shows that row for
   sale; their expected sales stay the same. Done when the file's tests all pass (criteria 1-4 and 7).

3. **Tests for split visits, written first** (`tests/test_market_analyzer.py`). Add criterion 5 (with and without
   another seller in between) and criterion 6, through the `Game` helper and the store. Criterion 5 fails today
   (records 3 Opal and 1 Garnet sold, and three or four visit records). Criterion 6 references `JOIN`, so import it
   once it exists; write the test with `JOIN` and see it fail on the import first.

4. **Joining in `Visits`** (`leafpeek/plugins/market_analyzer/visits.py`). Add `JOIN = 60.0` with a comment. `Visits`
   keeps `ended: dict[tuple[str, str | None], Visit]`, the last ended visit of each shop by (seller, server). When a
   visit ends (either way it can end), it goes in `ended`. When a shop is seen and no visit is open, the shop's ended
   visit is reopened if `now - visit.seen < JOIN` (removed from `ended`, its `written` reset so it is rewritten as open
   now); otherwise a new visit starts. Visits that ended `JOIN` or more ago are dropped from `ended` when a shop is seen,
   so the dictionary stays small. Done when criteria 5 and 6 and the whole file pass.

5. **Records** (Documentation Sync block, below).

6. **Checks**: `.venv/bin/pytest -q` in the background (about 4 minutes) and `.venv/bin/leafpeek check-rules
   leafpeek/` (criterion 8). Failures in `tests/test_player_shop.py` are reported, not fixed (other agents are working
   there).

## Documentation Sync

`CLAUDE.md` has no Documentation Sync section and the project declares no `work.documentation`. What this change makes
untrue, and the step for each:

- The parent item's spec, "Scans, listings and sales", "A sale" (rule for sold rows, and what a visit is): add a dated
  amendment line naming this item's rule and the 60-second join.
- The capability `leafpeek.capabilities/plugins/market-analyzer` Gaps: add that a sold row is counted only when the
  previous visit saw the item at that price for sale, that a shop seen again within a minute is one visit, and the case
  still left. With `tcw capabilities set ... --field Gaps=...`.
- `README.md` line 111 and `docs/design.md` describe the plugin only in general words; nothing there becomes untrue,
  so no change.

## Verification

Nothing here needs the game. The rule's behaviour on real shops depends on the reader's open questions (whether a
visitor sees sold rows); qa with the game, once the reader is finished, is the parent item's.
