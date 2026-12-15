# Implement round 1

## What was done

Before any edit, `.venv/bin/pytest -q` stopped during collection with `ModuleNotFoundError: No module named 'tests'`
("2 errors in 0.54s": tests/test_market_scroll_overlay.py and tests/test_price_command.py). That failing run was the red state.

Plan step 1: the four `tests.` imports now use bare module names, which is how the rest of the suite already imports:
- tests/test_market_scroll_overlay.py:14 `from test_market_analyzer import listed, row, shop`
- tests/test_market_scroll_overlay.py:297 `import test_scroll_price_hover as crops`
- tests/test_price_command.py:16 `from test_market_analyzer import folder_state, hot_journal`
- tests/test_game_tables.py:189 `from test_descriptions import SEEN`

Plan step 2: I ran the full suite with both commands.

## Test results (run just now)

- Criterion 1: `grep -rnE "^\s*(from|import) tests\b" tests` prints nothing (exit 1).
- Criterion 3: `.venv/bin/pytest -q tests/test_market_scroll_overlay.py tests/test_price_command.py tests/test_game_tables.py`
  gives 175 passed.
- Criterion 2: `.venv/bin/pytest -q -p no:cacheprovider` gives 3452 passed, 46 skipped (730 s).
  `.venv/bin/python -m pytest -q -p no:cacheprovider` gives 3452 passed, 46 skipped (686 s). The counts are the same. They
  are higher than the request's 3444 because other uncommitted work in the tree adds tests (tests/test_untracked_pictures.py).
- Criterion 4: `tcw validate` reports 0 errors, 0 warnings, 0 unresolved. `.venv/bin/leafpeek check-rules leafpeek/`
  exits 0.

## What the plan or spec got wrong

Nothing. The request named two imports, and the spec's sweep found two more (the ones at lines 297 and 189). The spec and
plan already include them.

## Records changed

None. capabilities.yaml declares no changes, and none were needed: only test files changed.

## Rejections answered

None. This is the first round.
