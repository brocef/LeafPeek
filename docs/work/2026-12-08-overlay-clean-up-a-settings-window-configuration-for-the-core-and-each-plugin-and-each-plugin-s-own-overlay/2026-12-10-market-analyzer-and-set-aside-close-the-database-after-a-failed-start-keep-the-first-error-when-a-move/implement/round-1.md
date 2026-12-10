# Implement round 1

First round; it answers no rejection. The two comments (the QA plan, 2026-12-10T16:42:44Z, and plan review 1,
2026-12-10T16:43:43Z) ask for nothing beyond the plan. Every step is done. Nothing was advanced, committed or pushed.

## Step 1 — `_move` keeps the first error

- Added `test_set_aside_reports_both_errors_when_a_move_cannot_be_undone` to `tests/test_plugins.py` (and `import errno`).
  On the unchanged code it failed: the error raised was `OSError: [Errno 16] second refusal`, the second one alone.
- Changed `_move` in `leafpeek/plugin.py` as the plan gives it: when removing the new name fails too, it raises
  `OSError(first.errno, "<first>; <target> could not be removed again (<second>), so the file is also there") from first`,
  which Python builds as the first error's subclass (PermissionError here). Docstrings of `_move` and `set_aside` say so.
- `tests/test_plugins.py`: 73 passed.

## Step 2 — `Store.__init__` closes the file on every later error

- Added `test_a_store_that_fails_after_opening_closes_its_file` to `tests/test_market_analyzer.py`, with the two cases
  "adding a column" (`_columns` raising "database is locked" on a database made without `visits.own`) and "read-only file"
  (a real 0444 file holding an unfinished visit; skipped when run as root; the mode is restored to 0644 in a `finally`).
  On the unchanged store both failed at the last check: `DID NOT RAISE ProgrammingError` (the connection was still open).
- In `leafpeek/plugins/market_analyzer/store.py`, the two `with self._db:` blocks are now inside a `try` whose
  `except BaseException` closes the connection and raises again. The `try` before them is unchanged. Docstring: "The file
  is closed before any error leaves."
- `tests/test_market_analyzer.py`: 72 passed.

## Step 3 — a damaged file that cannot be moved aside

- Added `test_a_damaged_database_that_cannot_be_moved_aside_is_said_to_be_damaged` (`os.link` in `leafpeek.plugin` raising
  `OSError(errno.ENOTSUP, "Operation not supported")`), and changed the journal test to look for "could not be moved
  aside". On the unchanged store both failed on that assertion: the notice was "scans.sqlite3 could not be opened
  (Operation not supported); ..." and "... could not be opened (not allowed); ...".
- `Store.opened` now says "`scans.sqlite3` is damaged and could not be moved aside (<reason>); it is left as it is, and
  nothing is recorded until the Market Analyzer starts again". Docstring updated as the plan says.
  `test_a_database_that_cannot_be_opened_is_left_alone` is unchanged and passes.
- `tests/test_market_analyzer.py`: 73 passed.

## Step 4 — records

`docs/capabilities/plugins/market-analyzer/description.md` now says "if it cannot be opened at all, or is damaged but
cannot be moved aside, it is left as it is, ...", the change `capabilities.yaml` declares (market-analyzer, changed). No
taxonomy change. Checked against the standing records: nothing else describes this message. The project declares no
Documentation Sync entries; `docs/plugins.md` and `docs/design.md` need no change, as the plan found.

## Test results (run just now, after every step)

- `.venv/bin/pytest -q`: 1812 passed, 4 skipped in 331.86s.
- `.venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.

## What the plan or spec got wrong

Nothing that changed the design. Two small departures, both harmless:
- Step 2's test restores the mode to 0644 in a `finally` in both cases, not only the read-only one, so one block covers
  both; the "adding a column" file was never made read-only, so this changes nothing there.
- The plan says to install the `sqlite3.connect` wrapper after preparing the file; the `chmod` to 0444 is done after the
  wrapper is installed, inside the `try` whose `finally` restores it, so no path leaves the file read-only.

## Files changed

`leafpeek/plugin.py`, `leafpeek/plugins/market_analyzer/store.py`, `tests/test_plugins.py`,
`tests/test_market_analyzer.py`, `docs/capabilities/plugins/market-analyzer/description.md`, and this round.
`docs/capabilities/plugins/progression-tracker/description.md` also shows a change in the tree; it is the other agent's,
not this item's.
