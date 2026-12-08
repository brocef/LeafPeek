# Implement round 1

## What was done, by plan step

1. Reader: `leafpeek/builtin/player_shop.py` finds the window by exactly one coin; `BUY`, `MOST_COVERED`, `_buttons`,
   `_visiting` removed and the module description says why. Templates `player-shop-buy.png` and `own-shop-button.png`
   deleted from `leafpeek/builtin/templates/` (deleted in the working tree, not staged). `tests/test_player_shop.py`: the
   own-shop recording is now read (6 rows, none unread, seller equal to the `character_name` read from the same picture);
   `capture-20261208-132232` (BUY ITEM lit, coin at (300, 334)) is read with 6 rows and a seller; the pointer test kept.
   Measured: that capture is another player's shop (its seller differs from the character's name), not the owner's.
2. Mark: `visits.own(seller, player)`, `Visit.player`, property `Visit.own`; `Visits.see` keeps `context["character"]`
   on every picture; `Analyzer.step` passes `_known(state, "character_name")`. `store.py`: `own integer` last in `visits`,
   `ADDED` with an `alter table` step after the schema script, `own` written on insert and update and returned by
   `listings()`. `prices.py`: `own` in `item()` listings and `stream()`. Tests added in `tests/test_market_analyzer.py`;
   the positional insert in `test_the_data_stays_small_...` gained a null for the new column.
3. Upgrade on a copy of the owner's database (scratchpad copy): columns before lacked `own`; counts 10 visits,
   35 listings, 0 sales before and after; `own` added, null for all 10; opened twice without error; the original's
   SHA-1 was the same before and after.
4. Overlay row: `OWN = "#60c0ff"`; "Your shop: N cheaper than usual" in `OWN` for the own shop.
5. Debugger: `player_shop(area, value, player=None)`; "your shop:" and `OWN` for rows and outlines; `items` passes the
   visible `character_name`. Three-case test in `tests/test_debugger.py`.
6. Page: `.own` colour and a `seller(row, below)` helper used by both tables, still `textContent`. `node --check` passed;
   a stubbed run gave `["<seller> · your shop", "own"]` for `own: true`, the plain seller for false and null, and a seller
   holding `<b>` as text.
7. Records: `reading/player-shops` (name, description, gaps: own shop read, lit-button gap removed, coin-only risk
   added) and `plugins/market-analyzer` (description: own shop counted and shown as "your shop"; gaps: old visits
   unmarked, names spelt differently by the two readers).
8. Checks, below.

Tests were written after the code in this round; to make up for it, the new tests were run against a copy of commit
d06b86b's code (`git archive HEAD`, the new test files copied in): 11 failed there, every new test except the two
Debugger cases that describe unchanged behaviour (another's shop, no name), plus the changed positional insert.

## Test results (run just now)

- `.venv/bin/pytest -q`: 1148 passed, 4 skipped in 234.66s, exit 0 (with the font agent's uncommitted changes to
  `names.json` and `tests/test_gains.py` in the tree; no failures from them).
- `.venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.
- Spec criterion 2's searches print nothing.

## What the plan or spec got wrong

- The plan's step order put the tests with each step and red first; in practice the code came first and the red runs
  were done afterwards against the old code (above).
- Spec criterion 2 first searched `_buttons` across `leafpeek tests`, which matches unrelated overlay code; it was pinned
  to `player_shop.py` before the spec was finished.
- Otherwise none found.

## Rejections answered

None (first round).
