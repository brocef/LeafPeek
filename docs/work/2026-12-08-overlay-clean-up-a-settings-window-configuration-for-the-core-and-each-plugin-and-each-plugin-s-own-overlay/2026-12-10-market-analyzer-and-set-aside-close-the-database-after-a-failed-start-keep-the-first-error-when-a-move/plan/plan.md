# Plan: close the database after a failed start, keep the first error of a move, say a damaged file could not be moved aside

Follows the spec (`spec/spec.md`). Three independent parts, each a test first and then its change, so the suite passes
after every step. Files touched: `leafpeek/plugin.py`, `leafpeek/plugins/market_analyzer/store.py`,
`tests/test_plugins.py`, `tests/test_market_analyzer.py`, `docs/capabilities/plugins/market-analyzer/description.md`.
Nothing in `leafpeek/plugins/progression_tracker/`, `engine/glyphs.py`, `builtin/player_shop.py` or `gain_messages.py`.

## Step 1 — `_move` keeps the first error (spec part B, criterion 2)

Files: `tests/test_plugins.py`, `leafpeek/plugin.py`.

1. Add `test_set_aside_reports_both_errors_when_a_move_cannot_be_undone` after
   `test_set_aside_takes_the_next_name_when_another_program_made_it_meanwhile`. Write `one` to `tmp_path / "a.json"`.
   Replace `library.os.unlink` (with `from leafpeek import plugin as library`, as the neighbouring tests do) by a function
   that raises `PermissionError(errno.EACCES, "first refusal")` for a path ending in `a.json`,
   `OSError(errno.EBUSY, "second refusal")` for one ending in `a-damaged.json`, and calls the real `os.unlink` for any
   other path. `with pytest.raises(PermissionError) as raised: set_aside(path)`. Assert `raised.value.errno ==
   errno.EACCES`, `"first refusal" in str(raised.value)` and `"second refusal" in str(raised.value)`, and that both
   `a.json` and `a-damaged.json` read `one`. Import `errno` at the top if it is not there.
   Run it on the unchanged code: it must fail (the error is the EBUSY one).
2. Change `_move` (`plugin.py:110-117`):
   ```python
   os.link(source, target)
   try:
       os.unlink(source)
   except OSError as first:
       try:
           os.unlink(target)  # the file is still at `source`, so only the second name goes
       except OSError as second:
           raise OSError(first.errno, f"{first.strerror or first}; {target.name} could not be removed again "
                                      f"({second.strerror or second}), so the file is also there") from first
       raise
   ```
   Add to `_move`'s docstring: "If the old name cannot be removed, the new one is removed again; if that fails too, the
   error raised is the first one's kind, and its text says the file is under both names." Add to `set_aside`'s docstring,
   after "Raises OSError when a move fails": ", its text saying so when a file was left under two names".

Done when the new test passes and `.venv/bin/pytest tests/test_plugins.py` is clean.

## Step 2 — `Store.__init__` closes the file on every later error (spec part A, criterion 1)

Files: `tests/test_market_analyzer.py`, `leafpeek/plugins/market_analyzer/store.py`.

1. Add `test_a_store_that_fails_after_opening_closes_its_file`, parametrized over `"adding a column"` and
   `"read-only file"`, after `test_a_good_database_is_opened_as_it_is`. In both, wrap `sqlite3.connect` with
   `monkeypatch.setattr(stored.sqlite3, "connect", connect)`, where `connect` calls the real one, appends the connection
   to a list `made` and returns it (`stored` is `leafpeek.plugins.market_analyzer.store`). Install the wrapper only after
   preparing the file, so the first connection in `made` is the one `Store(path)` opens (`_required`'s in-memory one
   is made at import, before the wrapper). Select it as `made[0]`.
   - `"adding a column"`: make an older database by hand with `sqlite3.connect(path)` running `SCHEMA` with the `own`
     column removed (`stored.SCHEMA.replace(", own integer", "")`), commit and close. Replace `stored._columns` with a
     function that raises `sqlite3.OperationalError("database is locked")`.
   - `"read-only file"`: `Store(path)`, insert one visit with `finished = 0` (as `damaged` inserts visits), commit,
     `close()`, then `os.chmod(path, 0o444)`. Skip this case with `pytest.skip` when `os.geteuid() == 0`. Restore the mode
     to `0o644` in a `finally`, so `tmp_path` can be removed.
   Then `with pytest.raises(sqlite3.OperationalError): Store(path)`, and
   `with pytest.raises(sqlite3.ProgrammingError): made[0].execute("select 1")`.
   Run on the unchanged store: both cases must fail at the last check (the connection is still open).
2. Change `Store.__init__` (`store.py:79-89`): wrap the two `with self._db:` blocks in
   ```python
   try:
       ...the two blocks, unchanged...
   except BaseException:
       self._db.close()  # Store.opened then uses memory, and nothing else would close it
       raise
   ```
   Leave the `try` at `:68-78` and `self.changes = 0` as they are. Add to the docstring: "The file is closed before any
   error leaves."

Done when both cases pass and `.venv/bin/pytest tests/test_market_analyzer.py` is clean.

## Step 3 — the message for a damaged file that cannot be moved aside (spec part C, criteria 3 and 4)

Files: `tests/test_market_analyzer.py`, `leafpeek/plugins/market_analyzer/store.py`.

1. Add `test_a_damaged_database_that_cannot_be_moved_aside_is_said_to_be_damaged` after
   `test_a_damaged_database_whose_journal_cannot_be_moved_is_left_alone`: `damaged(path, "not a database")`, keep its
   bytes, replace `library.os.link` with a function raising `OSError(errno.ENOTSUP, "Operation not supported")`, call
   `Store.opened(path)`. Assert `"is damaged and could not be moved aside" in notice`,
   `"Operation not supported" in notice`, `store.counts() == (0, 0)`, the bytes unchanged, and
   `sorted(p.name for p in tmp_path.iterdir()) == ["scans.sqlite3"]`. Close the store at the end.
   Run on the unchanged store: it must fail on the first assertion.
2. In `test_a_damaged_database_whose_journal_cannot_be_moved_is_left_alone`, change `"could not be opened" in notice` to
   `"could not be moved aside" in notice`. (On the unchanged store this now fails too; it passes after the next item.)
3. In `Store.opened` (`store.py:119-120`), change the message to
   `f"{path.name} is damaged and could not be moved aside ({error.strerror or error}); it is left as it is, and nothing is recorded until the Market Analyzer starts again"`.
   In the docstring, after "and a new one is begun", add: "; if it cannot be moved, it is left as it is and nothing is
   recorded this run".

Done when both tests pass, `test_a_database_that_cannot_be_opened_is_left_alone` still passes unchanged, and
`.venv/bin/pytest tests/test_market_analyzer.py` is clean.

## Step 4 — records (criterion 5)

File: `docs/capabilities/plugins/market-analyzer/description.md`. Change the last sentence's second half from "if it
cannot be opened at all, it is left as it is, nothing is recorded until the plugin starts again, and the panel says so" to
"if it cannot be opened at all, or is damaged but cannot be moved aside, it is left as it is, nothing is recorded until
the plugin starts again, and the panel says so". This is the record change `capabilities.yaml` declares.

Done when `tcw validate` is clean.

## Documentation Sync

`tcw work docs` reports that the project declares no `work.documentation`, and neither `AGENTS.md` nor `CLAUDE.md` has a
Documentation Sync section, so no entry fires. Checked by hand:
- `docs/plugins.md:67` (`set_aside`) says nothing about errors: unchanged.
- `docs/design.md` does not describe the Market Analyzer's messages for its database: unchanged.
- The capability description: step 4.

## Verification

Run after step 4, from the repository root:
- `.venv/bin/pytest` — all pass.
- `.venv/bin/leafpeek check-rules leafpeek/` — exits 0.
- `tcw validate` — clean.

Not checked by the tests: the panel's text on a real disk without hard links (a FAT USB stick). The test replaces
`os.link` with the error macOS gives there; the QA plan's scenario 1 checks it on a real stick.
