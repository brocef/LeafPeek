# Spec: close the Market Analyzer's database after a failed start, keep the first error of a move that cannot be undone, and say a damaged file could not be moved aside

Three small defects found by review round 1 of the wrong-kind values item. None loses data. All three are planned here.

## Capability changes

- `leafpeek.capabilities/plugins/market-analyzer` (changed): a database that cannot be read and also cannot be moved aside
  (for example on a disk that cannot give a file two names) is left as it is, nothing is recorded that run, and the panel
  says it is damaged and could not be moved aside. Today the panel says only that it "could not be opened".
- No taxonomy change. `docs/plugins.md:67` (the `set_aside` line) does not change: it says nothing about errors, and the
  text of the error raised is the only thing part B changes.

## Problem

Grounded in the code at `b41fdd8`.

**A. The database stays open after a failed start.** `Store.__init__` (`leafpeek/plugins/market_analyzer/store.py:65-91`)
opens the file at `:67` and closes it again only for errors inside the `try` at `:68-78` (the check and the schema). After
the `try`, two steps write to the file: adding a column an older database lacks (`:79-87`) and marking visits left open
by a crash as finished (`:88-89`). An error in either (a read-only file, another program holding a lock) leaves the
`sqlite3` connection to the file open, and `Store.opened` then uses `cls(":memory:")` (`:115-116`, `:123-125`), so the
open connection is never used or closed. Measured on `b41fdd8`: a read-only database with an unfinished visit raises
`OperationalError: attempt to write a readonly database` from `:89`, and the connection is still open afterwards.

**B. A move that cannot be undone loses its first error.** `_move` (`leafpeek/plugin.py:110-117`) makes the new name with
`os.link`, then removes the old one. If removing the old name fails, it removes the new name and re-raises. If that
removal fails too, the second error replaces the first: the file is left under both names, and the error raised names
only the second failure, not why the move failed. `set_aside` (`:120-160`) raises it as it is, or puts its text in its
"could not be moved back" message (`:155`).

**C. A damaged database that cannot be moved aside is reported as one that "could not be opened".** When `Store.opened`
finds the file damaged and `set_aside` raises OSError (`store.py:117-120`), the message is
`"{path.name} could not be opened ({error.strerror or error}); nothing is recorded until the Market Analyzer starts again"`
— the same text as a file that could not be opened at all (`:116`). On a disk without hard links (`os.link` raises
"Operation not supported"), every run says this, and the player is never told the file is damaged. The other two callers
of `set_aside` already say it: `leafpeek/tables/seen.py:81` ("is damaged and could not be moved aside") and
`leafpeek/plugins/progression_tracker/main.py:185` ("could not be read or moved aside").

**Sweep.** Done repository-wide:
- Other `sqlite3.connect` calls: only `store.py:49`, an in-memory database closed in a `finally`. No other connection is
  opened in a constructor.
- Other link-then-remove moves: `leafpeek/frames/cutting.py:22-27` links or copies and removes nothing, so it cannot leave
  two names with a lost error. `_move` is the only one.
- Other messages for a failed `set_aside`: `seen.py` and the Progression Tracker already say the file could not be read
  or is damaged, and could not be moved aside; only `store.py:120` does not.

## Goals

1. Every error raised by `Store.__init__` after the file is opened closes the connection before it reaches the caller.
2. When `_move` cannot remove either name, the error it raises keeps the first error's number (`errno`, so the same
   OSError subclass) and its text says both what failed first and that the file is now under both names, with the second
   error's text.
3. When `Store.opened` finds the file damaged and cannot move it aside, the message says it is damaged and could not be
   moved aside, with the reason.

## Non-goals

- Working on a disk without hard links (copying instead of linking). `set_aside` must never replace a file, and
  `os.link` is how it guarantees that; a copy fallback is a separate change.
- Treating an error during the column addition or the `finished` update as damage. They stay "could not be opened".
- Removing the second name that part B leaves behind. Nothing is deleted; the next run picks the next free name.
- Changing the Progression Tracker or `seen.json` (another agent is working in `leafpeek/plugins/progression_tracker/`).
- Changing `docs/plugins.md`.

## Design

**A.** In `Store.__init__`, put the two `with self._db:` blocks (`:79-89`) inside a `try` whose `except BaseException`
closes `self._db` and re-raises. `BaseException`, not `Exception`, so a KeyboardInterrupt during the update also closes
it. The existing `try` at `:68-78` is left as it is, so which errors count as damage does not change.

**B.** In `_move`, keep the first error, and if removing the new name fails, raise
`OSError(first.errno, text) from first`, where `text` is
`f"{first.strerror or first}; {target.name} could not be removed again ({second.strerror or second}), so the file is also there"`.
`OSError(errno, …)` gives back the same subclass as the first error (PermissionError for EACCES, and so on), so
`set_aside`'s `except FileExistsError` at `:139` still catches only a taken name. The docstrings of `_move` and
`set_aside` say so in one sentence.

**C.** In `Store.opened`, the message for a failed `set_aside` (`:120`) becomes
`f"{path.name} is damaged and could not be moved aside ({error.strerror or error}); it is left as it is, and nothing is recorded until the Market Analyzer starts again"`.
It applies to every failure of `set_aside`, not only a disk without hard links: in all of them the file was found damaged.
The panel shows the message in red as before (`test_the_panel_says_when_the_database_was_set_aside`).

## Acceptance criteria

1. `test_a_store_that_fails_after_opening_closes_its_file` (new, `tests/test_market_analyzer.py`), two cases:
   (a) `_columns` replaced to raise `sqlite3.OperationalError("database is locked")` on an older database without
   `visits.own`; (b) a real read-only database (`chmod 0o444`) holding an unfinished visit. In each, `Store(path)` raises
   `sqlite3.OperationalError`, and the connection it made (recorded by wrapping `sqlite3.connect`) raises
   `sqlite3.ProgrammingError` on `execute("select 1")`. Both cases fail on `b41fdd8`.
2. `test_set_aside_reports_both_errors_when_a_move_cannot_be_undone` (new, `tests/test_plugins.py`): `os.unlink` replaced
   to raise `PermissionError(errno.EACCES, "first refusal")` for `a.json` and `OSError(errno.EBUSY, "second refusal")`
   for `a-damaged.json`. `set_aside(path)` raises a `PermissionError` whose `errno` is `EACCES` and whose `str` contains
   both "first refusal" and "second refusal"; `a.json` and `a-damaged.json` both exist and hold the original text. Fails
   on `b41fdd8` (the error is the second one alone).
3. `test_a_damaged_database_that_cannot_be_moved_aside_is_said_to_be_damaged` (new, `tests/test_market_analyzer.py`):
   a "not a database" file, `os.link` in `leafpeek.plugin` raising `OSError(errno.ENOTSUP, "Operation not supported")`.
   `Store.opened` gives an empty in-memory store and a notice containing "is damaged and could not be moved aside" and
   "Operation not supported"; the file's bytes are unchanged and the folder holds only `scans.sqlite3`. Fails on
   `b41fdd8`.
4. `test_a_damaged_database_whose_journal_cannot_be_moved_is_left_alone` now checks for "could not be moved aside" in
   place of "could not be opened"; `test_a_database_that_cannot_be_opened_is_left_alone` is unchanged and still passes
   (a folder in the file's place is not damage).
5. The Market Analyzer capability description says a damaged database that cannot be moved aside is left as it is.
6. `.venv/bin/pytest`, `.venv/bin/leafpeek check-rules leafpeek/` and `tcw validate` are clean.

## Risks

- Case (b) of criterion 1 depends on the operating system refusing writes to a 0444 file. It does on macOS for a
  non-root user (measured). If the tests run as root, the write succeeds and the case would pass for the wrong reason, so
  the test skips that case when `os.geteuid() == 0`.
- Replacing `os.unlink` globally in criterion 2 also affects pytest's own clean-up if it ran during the test; it does not
  (monkeypatch is undone before `tmp_path` is removed), and the replacement passes every other path to the real
  function.
- The new message in part C is longer; the panel row already shows messages of this length (`:124-125`).
