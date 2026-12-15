## Capability changes

None. Only test files change.

## Problem

pytest's default import mode ("prepend") puts the folder of each test file on the import path. tests/ has no
`__init__.py`, and pyproject.toml (lines 52-58) sets no `pythonpath`, so under plain `.venv/bin/pytest` the folder `tests/` is
on the path but the repository folder is not. Four imports name the module `tests.…`, which only exists when the repository
folder is on the path (as `python -m pytest` arranges):

- tests/test_market_scroll_overlay.py:14 `from tests.test_market_analyzer import listed, row, shop` (fails collection)
- tests/test_price_command.py:16 `from tests.test_market_analyzer import folder_state, hot_journal` (fails collection)
- tests/test_market_scroll_overlay.py:297 `from tests import test_scroll_price_hover as crops` and
  tests/test_game_tables.py:189 `from tests.test_descriptions import SEEN`, both inside a test function, so they would fail
  when that test runs rather than at collection.

The rest of the suite shares helpers by bare module name: `from system_help import alive` (tests/test_processes.py:20),
`from fakes import ...`, `from conftest import make_window`, and test module to test module, for example
`from test_market_analyzer import Game, listed, row, shop, sold` (tests/test_market_deals.py:20).

## Goals

1. Plain `.venv/bin/pytest` collects and runs the whole suite.
2. `.venv/bin/python -m pytest` still does.
3. No test file imports through the name `tests`.

## Non-goals

Making tests/ a package, setting `pythonpath` in pyproject.toml, or moving helpers out of test_market_analyzer.py into a new
module. The existing convention (bare module names) already works under both commands; adding a second way would be the
surprising choice.

## Design

Change the four imports to the bare form the suite already uses:
`from test_market_analyzer import ...`, `import test_scroll_price_hover as crops`, `from test_descriptions import SEEN`.

Sweep: every `from tests` or `import tests` under tests/ (searched with `grep -rnE "^\s*(from|import) tests\b" tests`) is one
of the four above. tests/test_investigate.py adds tools/investigate to the path itself, so it does not depend on the
repository folder. The helper modules tests/system_help.py, fakes.py, kept_pictures.py, browser_like.py and the new
untracked_pictures.py are all imported by bare name.

## Acceptance criteria

1. `grep -rnE "^\s*(from|import) tests\b" tests` prints nothing.
2. `.venv/bin/pytest -q` ends with no errors and no failures, and with the same passed and skipped counts as
   `.venv/bin/python -m pytest -q`.
3. `.venv/bin/pytest -q tests/test_market_scroll_overlay.py tests/test_price_command.py tests/test_game_tables.py` passes when
   run alone, so these files' imports do not depend on another file having been imported first.
4. `tcw validate` and `.venv/bin/leafpeek check-rules leafpeek/` exit 0.

## Risks

A bare import of a test module gives the same module object pytest collected, so no test is collected twice. Under
`python -m pytest` the old `tests.` form loaded test_market_analyzer twice (as `tests.test_market_analyzer` and
`test_market_analyzer`); the change removes that. Windows uses the same import mode, so nothing differs there.
