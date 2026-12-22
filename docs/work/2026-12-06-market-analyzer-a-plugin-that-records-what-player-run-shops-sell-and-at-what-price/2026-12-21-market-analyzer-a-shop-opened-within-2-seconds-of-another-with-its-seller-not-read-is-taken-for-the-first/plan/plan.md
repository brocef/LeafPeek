# Plan

1. **`tests/test_market_second_shop.py`** (new, so that it cannot conflict with the waiting branches): the spec's eight criteria. Only percents are looked at beside
   the rows, since `row-values` adds other labels. Done when criteria 1 to 3 fail for the bug, and 4 to 8, which name what must stay, pass.
2. **`leafpeek/plugins/market_analyzer/main.py`**: the rule in `_seller`, its description and the module's. Done when every test passes, and each test of what
   must stay fails when its part of the rule is taken away.
3. Try merging with `identical-pages` and `row-values` using `git merge-tree`, which changes no branch. Done when neither has a new conflict and the Market
   Analyzer's tests pass on the merged files.

## Documentation Sync

- `docs/release-notes/upcoming/<item folder>.md`: a note under `## Fixed` [User-Visible].
- No other entry fires: no command, setting, message, interface, reader's limit or design decision changes.

## Verification

- The Market Analyzer's test files pass, `check-rules leafpeek/` exits 0 and `tcw validate` has no errors.
- Not tried in the game: the mistake needs two rare things at once.
