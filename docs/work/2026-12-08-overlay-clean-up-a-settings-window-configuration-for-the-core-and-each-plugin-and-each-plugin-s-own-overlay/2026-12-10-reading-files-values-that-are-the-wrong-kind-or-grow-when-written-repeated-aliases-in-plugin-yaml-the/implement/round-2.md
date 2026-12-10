# Implement round 2: a kept session that is not valid UTF-8

Answers review/round-1.md (verdict rejected), its one finding under "Belongs to this change": a `current.json` that is
not valid UTF-8 escaped `Tracker.open` and was later written over, breaking criterion 7. Nothing is committed.

## What was done, step by step

1. **The test first.** `test_a_kept_session_that_is_not_utf8_is_set_aside_and_not_written_over` in
   `tests/test_progression_tracker.py`, next to the other kept-session tests. It writes the bytes `{"started": "\xff"}`
   (0xff never appears in UTF-8) as `current.json`, then checks that:
   - opening does not raise, and no session is kept;
   - the notice says the session could not be read and names `current-damaged.json`;
   - `current-damaged.json` holds the same bytes, and `current.json` is gone;
   - after Start session, 20 s of play and Pause, the new `current.json` holds the new session and
     `current-damaged.json` still holds the original bytes.

   Before the fix it failed with `UnicodeDecodeError: 'utf-8' codec can't decode byte 0xff in position 13`, raised from
   `read_text` inside `Tracker.open`.
2. **The fix**, in `Tracker.open` (`leafpeek/plugins/progression_tracker/main.py`). The first `try` now reads the file's
   bytes with `read_bytes()`, and still treats `OSError` as "there is none" (the other item handles a file that exists
   but cannot be read). The second `try` decodes the bytes as UTF-8 and parses them, so a decoding error goes to the
   set-aside branch. That branch already catches `ValueError`, and `UnicodeDecodeError` is a `ValueError` (checked:
   `issubclass(UnicodeDecodeError, ValueError)` is True), so the `except` line only gained a comment.

   The bytes are decoded with `.decode("utf-8")` rather than passed straight to `json.loads`. `json.loads` on bytes
   guesses UTF-16 or UTF-32 as well, which would quietly widen what the tracker accepts. Decoding by hand keeps the same
   rule as before: the file must be UTF-8.

## Test results (run just now)

- `.venv/bin/pytest -q tests/test_progression_tracker.py`: 35 passed.
- `.venv/bin/pytest -q`: 1803 passed, 4 skipped, 2 failed in 318 s. Both failures are in `tests/test_gain_messages.py`
  (`test_an_item_line_cut_off_at_a_word_space_by_the_area_s_edge_is_not_read` and
  `test_an_item_line_is_read_only_with_8_empty_columns_before_it_in_the_area[7-False]`). They belong to another agent's
  work in progress on `gain_messages.py` and `player_shop.py`, which this round does not touch.
- `.venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.

## What the plan or spec got wrong

The plan treated reading `current.json` as one step that either finds the file or not. It did not say that reading the
text can fail for a reason other than the file being missing: bytes that are not UTF-8. Round 1 followed that and kept
the decoding in the "there is none" step. Reading bytes first and decoding with the parsing is the correct split.
Criterion 7 needs no change; it already says a refused file is kept and never written over.

## Records changed

None. The capability descriptions written in round 1 already say a damaged kept session is set aside; a file that is not
UTF-8 is one more kind of damage.
