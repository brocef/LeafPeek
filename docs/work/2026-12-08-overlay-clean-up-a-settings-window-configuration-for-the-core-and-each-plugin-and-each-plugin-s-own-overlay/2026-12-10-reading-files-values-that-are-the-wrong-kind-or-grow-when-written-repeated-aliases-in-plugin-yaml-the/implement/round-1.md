# Implement round 1: values of the wrong kind, or that grow when written

The first implement round. There is no rejection to answer. It answers plan review 1 (comment 2026-12-10T15:47), whose six
edits were made in the spec and plan first, and recorded under "Changes after plan review 1" in both. Nothing is committed.

## Plan review 1's six edits

1. `shown` is now `excerpt` (and `LONGEST_SHOWN` is `LONGEST_EXCERPT`) throughout the spec and plan.
2. `set_aside` moves back what it moved when a companion's move fails, and says where each file is if moving back fails
   too. `Store.opened` never opens a new database unless every file of the old one moved. Two new tests cover this.
3. `excerpt` stops on `TypeError` too, and `declarations` catches `TypeError`. There is a new test with
   `shown_rows: {2026-01-01: 1}`.
4. The column check reads columns with its own helper, `_present`. `test_two_programs_upgrading_...` passes unchanged.
5. `set_aside` moves each file with `os.link` then `os.unlink`. It tries the next number on `FileExistsError` (tested) and
   is in `__all__`.
6. Checked first. A healthy session can be saved with a negative `seconds`. I ran this against `03ba7cc`'s `Session`: it
   resumed at 100, the game was lost at 100.1 and found at 103, and Pause used the last drawing's time of 102. `length`
   was -0.9 and `to_json` wrote `-1`. So `to_json` now writes at least 0, and `of_json` reads a negative number as 0.
   `-1` left criterion 7's refused list and became a guard in criterion 8.

## What was done, step by step

Each new test was run before its code change. How it failed:

1. **`set_aside`** (`leafpeek/plugin.py`). Four tests. Before the change: `ImportError`.
2. **`excerpt`**, used by `problem` and `_declaration`; `declarations` also catches `TypeError`. Before the change:
   - `test_excerpt_cuts_...` gave `AttributeError`.
   - Both "grows" tests failed by assertion, with problems of 4,718,679 and 4,718,659 letters.
   - The dates test gave `TypeError: keys must be str, ... not datetime.date`.
   - The three huge-number tests (now expecting 100 digits and "…") failed by assertion.
3. **`render`** now writes every kept name with one `safe_dump`. Before the change: assertion failed, with "it is not YAML
   on line 32 (second occurrence)".
4. **`Manifest.read`** now checks each value's kind, and the `on` message uses `excerpt`. Before the change:
   - title, command and events: "DID NOT RAISE".
   - `on`: assertion failed, with a reason of 4,718,624 letters.
   - Wrong kinds: three "DID NOT RAISE" and one `TypeError` (`- title`).
   - The guard passed before and after. Every `plugin.yaml` in the repository still reads.
5. **Tracker**: the `_check` function, `of_json`, `to_json` (at least 0), `open` (moves a damaged file aside), and
   `_keeps`. Before the change:
   - The eleven wrong values were kept as sessions (assertion).
   - The second damaged file gave `FileNotFoundError`.
   - The "cannot move aside" test gave `AttributeError` on its patch target.
   - The negative-length test failed with `-1 == 0`.
   - The older-`id` guard passed before and after.
6. **seen.json**: `_check`, `set_aside`, and `_writes`. Before the change:
   - The `{}` entry gave `KeyError: 'category'`. The other four were taken in (assertion).
   - The earlier damaged file was replaced (assertion).
   - The "cannot move aside" test gave `AttributeError`.
   - The good-file guard passed before and after.
7. **Market Analyzer**: `Damaged`, `REQUIRED`, `_present`, `Store._check` (`quick_check` and the columns, before the
   schema), `Store.opened`, `Analyzer.open(store, notice)` and the red row. Before the change: six tests gave
   `AttributeError` (no `opened`), and the panel test gave `TypeError`. When opened directly with `Store(path)`:
   - "not a database" raised `DatabaseError`.
   - "columns missing" raised `OperationalError: no such column: seller`.
   - "page overwritten" opened, and both `counts()` and a full scan of the table worked. Only `quick_check` finds it
     (`SQLITE_CORRUPT`).

   I also broke the journal rule on purpose (opened `Store(path)` after `set_aside` failed). The journal test then
   failed, and it passed again once the code was put back.
8. **Documents**: `docs/plugins.md` (the plugin.yaml kinds sentence, `set_aside`, "at most 100 letters") and both
   capability descriptions. No Documentation Sync entry exists (`tcw work docs`; CLAUDE.md has none).

## Verification the tests cannot do

- I ran the 30-list doubling aliases (the request's case) as `title`, `command`, `events` and `on` through
  `Manifest.read`. Each raised `ValueError` in 0.001 s. The `on` reason is 137 letters.
- A settings file with `shown_rows` set to the 30-list aliases goes through `File.open` in 0.002 s, with one problem of
  157 letters.
- `pragma quick_check` on copies of the owner's two `scans.sqlite3` files (28,672 bytes each, copied into the scratchpad)
  took 0.26 ms and 0.13 ms and answered `ok`. `Store.opened` on a copy gave (11, 49) and no notice.
- The owner's two `seen.json` files and the kept `current.json` pass the new checks. I only read these; nothing was
  written in `~/LeafPeekData`.

## Test results (run just now)

- `.venv/bin/pytest -q`: 1787 passed, 4 skipped in 315 s.
- `.venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.

## What the plan or spec got wrong

- **The journal test.** The plan's test put a text "journal" beside the damaged file before calling `Store.opened`. But
  SQLite deletes a journal that is not a real one as soon as it opens the database file. That happens during the first
  `Store(path)`, which is today's open, so the journal was already gone when the move came. The test now creates the
  journal just before the move, standing in for a real hot journal (an unfinished change that SQLite would play back).
  For a healthy database, playing back a hot journal on open is SQLite's normal recovery, so opening first is still
  right.
- **An existing test used a number for `started`.** `test_a_session_saved_with_meowdbs_numbers_...` wrote
  `"started": 1.0`. The plan said the existing tests would pass unchanged. No version of the tracker ever wrote a number
  there (checked in git history), so I changed the test's value to text and kept the spec's rule.
- **Criterion 7 now has eleven cases, not twelve** (edit 6 moved `-1` out). The plan text is corrected.
- **Disks without hard links.** `set_aside` uses `os.link`, so on a disk that cannot give a file two names (FAT, say), a
  damaged file counts as one that could not be moved: the tracker and `seen.json` do not write over it, and the Market
  Analyzer records nothing that run. The spec's part F now says so.

## Records changed

- Capability descriptions: `docs/capabilities/plugins/market-analyzer/description.md` and `.../progression-tracker/description.md`,
  as `capabilities.yaml` declares.
- No taxonomy change.
- `docs/plugins.md`.
- The item's spec and plan.

## Left alone

`leafpeek/builtin/player_shop.py`, `tests/test_player_shop.py` and another item's spec and plan show changes in the
working tree from another agent. I did not touch them. The full run above passed with them in place.
