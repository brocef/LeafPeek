## What and why

`.venv/bin/pytest -q`, the command CLAUDE.md and the README give, stops while collecting with `ModuleNotFoundError: No module named 'tests'` in tests/test_market_scroll_overlay.py (line 14: `from tests.test_market_analyzer import listed, row, shop`) and tests/test_price_command.py (line 16: `from tests.test_market_analyzer import folder_state, hot_journal`). tests/ has no __init__.py and pyproject.toml sets no pythonpath, so only `.venv/bin/python -m pytest` (which puts the repository folder on the import path) works: 3444 passed, 46 skipped on 2026-12-15. Both files arrived in commit 0ec6821 (scrolled-item price), so that item's review ran the suite in a way that hid this.

Fix so plain `.venv/bin/pytest` (and `.venv\Scripts\pytest` on Windows) collects and runs every test, choosing the least surprising way (for example moving the shared helpers into a module the tests import the way other shared test helpers already are, such as tests/system_help.py, or setting pythonpath in pyproject.toml), and check no other test relies on the repository folder being on the path.

## Product changes

None. Only how the tests import each other changes.

## Out of scope

Changing how the suite is laid out (making tests/ a package, moving helpers between files), and any change to leafpeek/.

## Constraints

Both `.venv/bin/pytest` and `.venv/bin/python -m pytest` must keep working, on macOS and Windows.

## References

- Commit 0ec6821: where the two failing imports arrived.
- tests/test_market_deals.py line 20: an existing test file that already imports helpers from test_market_analyzer, by bare module name.
