# Implement round 1: an overlay.json that cannot be opened or is damaged is set aside or left alone

The first implement round; there is no earlier rejection to answer. Not yet committed (the orchestrator commits).

## What was done, step by step

1. **Tests first** (`tests/test_host.py`). Added the `shown` helper after `handle`. Replaced
   `test_a_damaged_file_of_places_is_ignored` with `test_a_damaged_file_of_places_is_set_aside_and_a_new_one_begun`
   (same eight texts and ids, plus whether each is damaged), and added
   `test_a_second_damaged_file_of_places_does_not_replace_the_first`,
   `test_a_file_of_places_that_cannot_be_opened_is_not_written_over` (mode 200, `chmod 600` restored in `finally`) and
   `test_a_damaged_file_of_places_that_cannot_be_moved_aside_is_not_written_over`, exactly as the plan wrote them.
   Run before any code change, `.venv/bin/pytest -q tests/test_host.py -k "file_of_places"` gave `9 failed, 2 passed`:
   the six damaged cases and the second-copy test failed with `FileNotFoundError` on the `-damaged` file, the write-only
   test failed on `shown(screen, "could not be opened")`, and the cannot-be-moved test failed because
   `leafpeek.host.screen` had no `set_aside`. The two that passed are "not a number" and "size of text", the guards the
   plan names (readable places are never moved).
2. **Code** (`leafpeek/host/screen.py`). Imported `leafpeek.plugin.set_aside`; added `self._writes = True` just before
   `self._saved = self._read()`; replaced `_read` with the plan's version (read the bytes in one `try`, where only
   `FileNotFoundError` means none and any other `OSError` stops saving; parse in a second; set a damaged file aside, and
   stop saving if that fails) and added `_tell`, which logs a warning and puts the sentence on `self._reports`; `_save`
   now returns at once while `self._writes` is `False`. Then
   `.venv/bin/pytest -q tests/test_host.py tests/test_run.py tests/test_settings_window.py`: `102 passed`.
3. **Capability description** (`docs/capabilities/tools/overlay/description.md`): the plan's sentences added after
   "…a Hide button that hides every drawing at once."

## Test results (run just now)

- `.venv/bin/pytest -q`: `1816 passed, 4 skipped in 328.20s`.
- `.venv/bin/leafpeek check-rules leafpeek/`: `No forbidden names found.`, exit 0.
- `tcw validate`: `0 errors, 0 warnings, 0 unresolved`.

## What the plan or spec got wrong

Nothing found. The plan's code and tests were used as written; its line numbers matched d73b861, and its note that
`tests/test_run.py:49-53` still passes (its `overlay.json` with no `"places"` is now moved aside inside its own
`tmp_path`) held. One thing the plan leaves implicit: `_tell` uses `self._file.parent`, which is safe only because
`_read` returns before any `_tell` call when there is no file.

## Records changed

- Capabilities: `tools/overlay` description, as `capabilities.yaml` declares.
- Taxonomy: none. `docs/design.md`: no change (it only names `overlay.json`), as the plan's Documentation Sync says.

## Documentation Sync

`tcw work docs` has no entries; `CLAUDE.md`'s three (capabilities ledger, `docs/design.md` when a decision changes,
taxonomy) were checked against the finished change, with the results above.

## Not checked here

How the report looks on the real overlay, and a real `leafpeek run` with a damaged or write-only `overlay.json`: QA
plan scenarios 1 and 2, for the project owner at the end.
