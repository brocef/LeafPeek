## Steps

1. **Use bare module names in the four imports.** Change:
   - tests/test_market_scroll_overlay.py:14 to `from test_market_analyzer import listed, row, shop`
   - tests/test_market_scroll_overlay.py:297 to `import test_scroll_price_hover as crops`
   - tests/test_price_command.py:16 to `from test_market_analyzer import folder_state, hot_journal`
   - tests/test_game_tables.py:189 to `from test_descriptions import SEEN`

   Done when spec criterion 1 (the grep prints nothing) and criterion 3 (the three files pass run alone under plain
   `.venv/bin/pytest`) hold.

2. **Run the whole suite both ways.** `.venv/bin/pytest -q` and `.venv/bin/python -m pytest -q`; both end with no errors or
   failures and the same counts (criterion 2). Then `tcw validate` and `.venv/bin/leafpeek check-rules leafpeek/` (criterion 4).

## Documentation Sync

The project declares no documentation entries (`tcw work docs`), and its agent guide has no Documentation Sync section. The
README and CLAUDE.md already give `.venv/bin/pytest` as the command; this change makes that true again, so no document changes.

## Verification

Windows (`.venv\Scripts\pytest`) is not run here. pytest's import mode is the same there, so the bare names resolve the same
way; the Windows session can confirm on its next full run.
