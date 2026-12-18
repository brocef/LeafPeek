# Plan: a reader that the share refuses says so, and stops asking

1. **Tests first**, seen failing: `tests/test_browser_check.py` (criterion 1, with a real share asked by a name it refuses) and
   `tests/test_browser_share.py` (criteria 2 and 3).
2. **`leafpeek/tools/browser_share.py`**: the status as `REFUSED`; `SharedInput._follow` tells the refusal and ends. Done when the
   second test passes.
3. **`leafpeek/tools/browser_check.py`**: `_from_share` raises `Answered` before any picture; `_run` prints `why`. Done when the
   first test passes.

## Documentation Sync

- `docs/displays.md`: the list of reasons (criterion 4).
- `docs/release-notes/upcoming/`: a note, since a player sees the new line.

## Verification

The tests cover every criterion but 4, which is read.
