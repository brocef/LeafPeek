# Spec: values of the wrong kind, or that grow when written, in the files LeafPeek and its plugins read

The request has five parts: (1) repeated aliases in `plugin.yaml` hang LeafPeek at start, and the same can happen through
a settings value's problem text; (2) a huge `seconds` in the Progression Tracker's kept session; (3) values of the wrong
kind in that kept session and in `seen.json`; (4) a damaged Market Analyzer database; and the comment of 2026-12-10, (5)
`render` repeating an anchor so that LeafPeek's own write breaks the player's settings file. All five are planned here;
none needs a decision that has to wait for the project owner, and the decisions taken are listed under Design, each with
its reason.

"Doubling aliases" below means YAML of this form, where each list holds the one before it twice, so that `l{n-1}` is a
list of 2^(n-1) letters built from only n small lists:

```yaml
x0: &l0 [a]
x1: &l1 [*l0, *l0]
...
x19: &l19 [*l18, *l18]
```

## Capability changes

- `leafpeek.capabilities/plugins/market-analyzer` (changed): a database that cannot be read is moved aside, kept, and a new
  one begun, and the panel says so; one that cannot be opened at all leaves the file alone and records nothing that run,
  and the panel says so.
- `leafpeek.capabilities/plugins/progression-tracker` (changed): a kept session that cannot be used is moved aside and kept,
  and the panel says so, instead of being written over by the next session.
- No taxonomy change.

`docs/plugins.md` gains one line for the new plugin-library function `set_aside` (Design, part F); it is documented the way
`same_name` is (`docs/plugins.md:63`).

## Problem

Grounded in the code at `03ba7cc`.

1. **plugin.yaml** (`leafpeek/host/plugins.py:63-77`). `Manifest.read` writes the title with `str(entries["title"])`
   (`:76`), each part of `command` with `str(part)` (`:66`) and each event with `map(str, …)` (`:76`), before checking any of
   them is text. `str` writes out every copy of a shared list in full: with doubling aliases, 21 lists already give a
   9.4-million-letter title in 0.14 s (`rv/mf.py`, measured), and 30 lists give a billion letters, minutes and gigabytes.
   `find` (`:80-92`) catches exceptions, not a hang. The `on` check (`:70-72`) writes the wrong value with `{on!r}`, the same
   growth. `events: abc` (text, not a list) is taken today as the three events `a`, `b`, `c`.
2. **A setting's problem text** (`leafpeek/host/settings.py:196-202`). `problem` writes the wrong value with `written`
   (`json.dumps`, `:46-48`). `parse` refuses values nested more than 100 deep and values that hold themselves (`_shape`,
   `:99-142`), but a value made of doubling aliases is neither, so it is taken in and its problem is written in full:
   measured, 20 lists give a problem of 4,718,641 letters, shown in the notice and written to the log; 30 lists give about
   five gigabytes. `_declaration` does the same with a declaration's `type` and `default` (`:222`, `:255`): measured, a
   default of 20 doubling lists gives a problem of 4,718,652 letters. The huge-number item left the length of a problem
   out of its scope (its spec, Non-goals), not for a reason that still holds.
3. **render** (`settings.py:318-324`). Each name that is not a setting of this version is written with its own
   `yaml.safe_dump` (`_line`, `:302-306`). Each call numbers its anchors from `&id001` again, so two such names that each
   share a list within them both get `&id001`, and the file LeafPeek writes cannot be read back ("second occurrence").
   Measured with `a: &x [1]`, `b: [*x, *x]`, `c: [*x, *x]`. LeafPeek does not stop (the next look reports the file as
   unreadable and keeps the values it had, `:432-435`), but its own write breaks the player's file. The comment's other
   suggestion, writing with aliases turned off, would write every copy out in full, the growth of part 2; it is not used.
4. **The Progression Tracker's kept session** (`leafpeek/plugins/progression_tracker/main.py:111-120`, `:134-140`).
   `Session.of_json` takes every value as it is. Measured:
   - `seconds: 10**400` (a whole number JSON can hold): taken in; after Resume, `length` (`:66`) adds it to a float and
     raises `OverflowError`, so every drawing of the panel fails.
   - `seconds: Infinity` (Python's JSON reader accepts it): `rows` raises `ValueError` from `duration` (`:20`).
   - `mesos: "x"`: `rows` raises `ValueError` (`:236`, `{session.mesos:,}`).
   - an item's `count: "x"`: `rows` raises `TypeError` (`:238`, `items.total()`).
   A kept session that is refused (`:139`) is dropped silently, and the next session's `_keep` (`:201-211`) writes over
   `current.json`, so what the player had is lost.
5. **seen.json** (`leafpeek/tables/seen.py:44-51`). `dict(kept["names"])` and `dict(kept["pictures"])` take any entries.
   Measured: a name whose entry is `{}` makes `add` and `waiting` raise `KeyError` (`:60`, `:98`) while running. A
   picture's key is used as a file name (`folder / f"{fingerprint}.png"`, `:53`, `:103`), so a key such as `../x` reads a
   picture from outside the folder. A damaged file is moved to `seen-damaged.json` with `os.replace` (`:51`), which
   replaces an earlier `seen-damaged.json`: the second damaged file deletes the first.
6. **The Market Analyzer's database** (`leafpeek/plugins/market_analyzer/store.py:37-51`, `main.py:121-122`, `:248`). A file
   that is not a database makes `Store` raise `sqlite3.DatabaseError` ("file is not a database", `SQLITE_NOTADB`);
   one whose `visits` table lacks its columns raises `OperationalError` ("no such column: seller"); one with an overwritten
   page opens, and the first query that reaches the page raises `DatabaseError` (`SQLITE_CORRUPT`). All measured. The
   error in `on_start` is caught by the plugin library (`leafpeek/plugin.py:174-175`, `_safely`, `:252-256`) and written to
   the plugin's log, so the plugin keeps running with no store: `rows` and `data` return nothing (`main.py:164-165`,
   `:238`). The player sees an empty panel with no word of why, and nothing is recorded.

## Goals

1. No value in `plugin.yaml` makes `Manifest.read` write out a value that grows when written; `title`, `command` and
   `events` of the wrong kind are refused with a plain reason, before any `str`.
2. No message that quotes a value read from a file (a setting's problem, a declaration's problem, the manifest's `on`)
   is longer than a fixed number of letters for the value, and building it takes time in proportion to that number, not
   to the value's written size.
3. A settings file that LeafPeek writes always reads back with the same names and values, whatever lists the names it
   keeps share.
4. The tracker's kept session is refused when read if any value is of the wrong kind, and a refused one is kept beside
   the folder's other files, never written over.
5. `seen.json` is refused when read if any entry is of the wrong kind or a picture's key is not a fingerprint, and no
   damaged copy ever replaces an earlier one.
6. A Market Analyzer database that cannot be read is moved aside and kept, a new one is begun, and the panel says so; one
   that cannot be opened for another reason is left alone, the run records nothing, and the panel says so.

## Non-goals

- The readers (`leafpeek/builtin/*`): another item is being planned there now.
- Corruption found in the Market Analyzer's database while it runs (after a good open). The query that meets it raises
  inside `_safely` and is logged; the next start finds it (Design, part F) and moves it aside. Handling it mid-run is a
  separate change if anyone wants it.
- Repairing a damaged database or kept session (`sqlite3`'s `.recover`, say). They are kept for a person to look at.
- The length of a plugin's title (text up to the file's own size). It is not a hang; a limit is a separate decision.
- `sessions.jsonl`, which the tracker only appends to and never reads.
- `overlay.json` and other files the reading-files item covered (`8725880`).

## Design

### A. plugin.yaml (`Manifest.read`)

Checked with `isinstance` before anything is written, in this order, each failure a `ValueError` that `find` already logs
and turns into "left out":

- `entries` must be a mapping: "its plugin.yaml is not a list of names and values".
- `title` must be text or a number (`isinstance(title, (str, int, float))`; `bool` passes, as an `int`, because the test
  plugin `tests/plugins/off/plugin.yaml` has `title: off`, which YAML reads as `False` and which is used today): otherwise
  "its title must be text".
- `command` must be a `list` whose parts are each text or a number: otherwise "its command must be a list of words". An
  empty list keeps today's "its command is empty".
- `events`, when present, must be a `list` whose parts are each text or a number: otherwise "its events must be a list of
  names". (`events: abc` is now refused, where today it gives three one-letter events.)
- `on`: the message writes the value with `settings.excerpt` (part B) in place of `!r`.

### B. A short, quick writing of a value: `settings.excerpt`

New in `settings.py`, beside `written`:

- `LONGEST_EXCERPT = 100` letters.
- `excerpt(value) -> str`: the value as `written` writes it, cut to `LONGEST_EXCERPT` letters with "…" added when it was
  longer. It writes through `json.JSONEncoder(ensure_ascii=False, default=str).iterencode(value)`, which hands out the
  text a piece at a time, and stops taking pieces once it has more than `LONGEST_EXCERPT` letters, so a list of a billion
  letters made from 30 lists costs no more than one of 100. If the writer raises `ValueError` (a value that holds itself:
  "Circular reference detected"), `TypeError` (a mapping whose names are not text, numbers, true, false or null, such as
  dates: `shown_rows: {2026-01-01: 1}`, which today stops `File.open`) or `RecursionError`, what was written so far is
  used, with "…" added. `declarations` also turns a `TypeError` from `_declaration` into a left-out setting, as it does a
  `ValueError`.
- Used by `problem` (the wrong value, and the default), and by `_declaration` for `type` and `default` (`:222`, `:255`),
  and by `Manifest.read` for `on`. `Setting.comment` keeps `written`: a default there has passed `fit`, so it is text, a
  number or true or false, written in the file as it is.

Decision: **limit the length**, at 100 letters. A problem is read in the notice and the log, where 100 letters of a value
is plenty to recognise it, and a limit is the only way to bound the time. This changes two tests of the huge-number item
that expect all 401 digits of `10**400` in a problem (`tests/test_settings.py:270`, `tests/test_host_settings.py:176`):
they expect the first 100 digits and "…" instead.

### C. render writes the names it keeps with one safe_dump

`render` (`settings.py:318-324`) writes every name that is not declared with one `yaml.safe_dump` of all of them (in the
order read, the same options as `_line`), so anchors are numbered once for the whole block and cannot repeat. A name that
writes alone as before writes the same text (a mapping's block form is each name's block form, one after another). If that
one call raises `yaml.YAMLError` ("nothing that safe_load gave can fail", `:323`), the block is written name by name as
today, so that a file is still written. Aliases are kept, not turned off: turning them off would write every copy in full.

### D. The tracker's kept session

`Session.of_json` raises `ValueError` naming the first wrong value, before any value is used, unless:

- `saved` is a mapping; `started` is text;
- `seconds` is an `int` or `float` that is not `bool`, and finite as a float (turning it into one raises no
  `OverflowError` and gives no infinity or "not a number"). A negative number is read as 0: a healthy session can be
  saved with one (below);
- `exp`, `exp_lost` and `mesos` are each an `int` that is not `bool`;
- `items` is a list; each item is a mapping with `name` text and `count` an `int` that is not `bool`, and `game_id`
  missing, `None` or an `int` that is not `bool`. An older item's `id` stays allowed and is left out, as today (`:118`).

`Tracker.open` (`:134-140`): when `current.json` is there but refused (`ValueError`, `KeyError`, `TypeError`,
`RecursionError`; an `OSError` on reading still means "there is none"), it is moved aside with `set_aside` (part F) and the
notice says "the kept session could not be read; it is kept as current-damaged.json" (the name actually used). If moving
it fails (`OSError`), the notice says "the kept session could not be read or moved aside ({reason}); it is not written over
this run", and the tracker writes and deletes no `current.json` for the rest of the run (`_keep` and the `unlink` in
`_write` are skipped; ended sessions are still added to `sessions.jsonl`).

A healthy session can be saved with a small negative `seconds` (checked after plan review 1): the time away from the game
is taken off with the event's own time, while Pause uses the time of the last drawing, which can be earlier. Resumed at
100, the game lost at 100.1 and found at 103, then paused with the last drawing at 102: `length` is -0.9 and `to_json`
writes `"seconds": -1`. So `to_json` now writes `max(0, round(length))`, and `of_json` reads a negative number as 0 rather
than refuse a session saved before this change.

### E. seen.json

`SeenItems.__init__` (`:44-51`) refuses, inside the same `try`, with `ValueError`, unless `kept` is a mapping whose
`names` and `pictures` are mappings, and:

- each name is text, with a mapping holding `category` (text or `None`), `seen_in` (text) and `first_seen` (text);
- each picture's key is a fingerprint, `[0-9a-f]+` (`leafpeek/builtin/slots.py:115` makes 16 such letters; the pattern
  does not fix the length, so a change of length there does not refuse old files), with a mapping holding `name` (text or
  `None`), `shared` (`bool`) and `first_seen` (text).

Other names in an entry are allowed and kept. The project owner's own `seen.json` (89 names, 73 pictures) passes these
checks (counted by kind only, 2026-12-10). A refused file is moved with `set_aside` (part F) in place of `os.replace`, so
the first stays `seen-damaged.json` (the name the existing tests check, `tests/test_items.py:78`, `:86`) and later ones
`seen-damaged-2.json`, and so on. If moving it fails (`OSError`), the error is logged, and this `SeenItems` writes no
`seen.json` (its `save` returns at once) for the rest of its life, so the damaged file is not written over.

### F. The Market Analyzer's database, and `set_aside`

`set_aside(path: Path, companions: Iterable[str] = ()) -> Path`, new in `leafpeek/plugin.py` (the plugin library, so that
both built-in plugins and the core's `seen.py` use one rule): moves the file to the first free name of
`{stem}-damaged{suffix}`, `{stem}-damaged-2{suffix}`, `{stem}-damaged-3{suffix}`, … beside it, a name being free when
neither it nor it with any companion ending exists. Then each companion that exists (`path` with the ending added, such
as `scans.sqlite3-journal`) is moved to the new name with the same ending. Each move is `os.link(source, target)`,
which fails when the target exists, then `os.unlink(source)`; a `FileExistsError` on the file itself (another program
made the name meanwhile) tries the next number. If a companion's move fails, what was already moved is moved back, and
the `OSError` raised says where each file is when moving back also fails. It returns the new path and raises `OSError`
when a move fails. It never deletes or replaces a file. It is listed in `leafpeek/plugin.py`'s `__all__`. (A file system
without hard links, such as FAT, makes `os.link` fail: the file is then treated as one that could not be moved.)

`Store`:

- `Store(path)` keeps its meaning (the tests and `":memory:"` use it) and gains two checks, raising the new
  `store.Damaged(Exception)` after closing its connection (so the file can be moved on Windows):
  - before the schema, `pragma quick_check` must answer one row, `ok`; a `sqlite3.DatabaseError` whose
    `sqlite_errorname` is `SQLITE_NOTADB` or `SQLITE_CORRUPT`, from the check or from the schema, is also `Damaged`;
  - before the schema, each of the three tables that already exists has every column `SCHEMA` gives it, less the
    `ADDED` ones, read with a helper of its own (not `_columns`, which a test of two programs upgrading one database
    at once replaces) (a table made by hand without them: `create table if not exists` leaves it as it is, and the schema's
    index on `visits(seller, …)` then fails with an ordinary `SQLITE_ERROR`, so the check must come first).
- `Store.opened(path) -> tuple[Store, str]`, the store to use and what to tell the player ("" when all is well):
  - `Damaged`: `set_aside(path, ("-journal", "-wal", "-shm"))`, then `Store(path)`; the notice is "scans.sqlite3 could
    not be read, so a new one was begun; the old one is kept as scans-damaged.sqlite3" (the names actually used).
  - any other `sqlite3.Error` or `OSError` (the file locked or not allowed, a folder in its place), or an `OSError` from
    `set_aside`: `Store(":memory:")`, the file untouched (or, when moving back failed, where `set_aside`'s reason says),
    and the notice "scans.sqlite3 could not be opened ({reason}); nothing is recorded until the Market Analyzer starts
    again". A new database is never opened at `path` unless every file of the old one has moved, so it is never opened
    beside an old journal that SQLite would take for its own and play back into it. If `Store(path)` fails after the move,
    the store is `Store(":memory:")` and the notice names where the old one is kept and why no new one was begun.

`main.py`: `on_start` uses `analyzer.open(*Store.opened(...))`; `Analyzer.open(store, notice="")` keeps the notice and
prints it once to the plugin's log, as the wrong thresholds are (`main.py:156-158`); `rows` shows it as a red row right
after the first row while it is set.

Decision: **set a damaged database aside and begin a new one**, rather than run without recording. It matches what
LeafPeek does with a damaged settings file (`settings.py:492-503`) and `seen.json`, keeps every byte of the player's
records for a person or a repair tool, and lets the plugin go on recording at once. A file that only could not be opened
is never moved, since nothing says it is damaged.

## Acceptance criteria

Each is a test named in the plan, in `tmp_path` or in memory, failing before its change unless marked as a guard.

1. `Manifest.read` on a folder whose `plugin.yaml` gives `title`, `command` or `events` as doubling aliases of 20 lists
   raises `ValueError` and takes under 1 s; `on` given so raises `ValueError` whose text is under 300 letters.
2. `Manifest.read` refuses `events: abc`, `title: [a]`, `command: python` and a plugin.yaml that is a list; it accepts
   `title: 5` (title `"5"`), `title: off` (title `"False"`) and `command: [python, 5]` (guard).
3. `settings.excerpt("x" * 500)` is `'"' + "x" * 99 + "…"`; `excerpt(7)` is `"7"`; a list that holds itself and a mapping
   whose name is a date each give text ending in "…" without raising; a settings file with `shown_rows: {2026-01-01: 1}`
   opens with one problem, and a declaration whose default is that mapping is left out.
4. A plugin settings file whose integer setting is given doubling aliases of 20 lists opens with one problem under 300
   letters; a declaration whose default is such a value is left out with a problem under 300 letters.
5. The two huge-number tests expect `str(10**400)[:100] + "…"` in place of the whole number.
6. A plugin settings file holding only `a: &x [1]`, `b: [*x, *x]`, `c: [*x, *x]` is written by `open()` (its settings are
   missing), and what is written parses without a reason, with `a`, `b`, `c` equal to what was read.
7. A `current.json` with any one of these is refused: `seconds` `10**400`, `Infinity` or `"5"`; `exp` `"5"` or
   `true`; `mesos` `1.5`; `started` `5`; `items` `"x"`; an item with `name` `5`, `count` `"2"` or `game_id` `"7"`. The
   tracker then has no session, its notice names `current-damaged.json`, that file holds the original text, and
   `current.json` is gone.
8. A second refused `current.json` becomes `current-damaged-2.json` and the first is unchanged; a kept session whose
   items use the older `id` is still read (guard); one with `seconds` `-1` is read with 0 seconds, and a session whose
   length is -0.9 is saved with `"seconds": 0`.
9. A `seen.json` with a name entry `{}`, a `category` of `5`, a picture key `../x`, a `shared` of `"no"`, or `names` a list
   of pairs (which `dict` accepts today) gives a `SeenItems` with nothing waiting, and `seen-damaged.json` holds the original text.
10. With `seen-damaged.json` already there, a damaged `seen.json` becomes `seen-damaged-2.json` and the first is unchanged.
11. `Store.opened` on a file that is not a database, on one with an overwritten page, and on one whose `visits` table has
    only `id`, gives an empty store that records a visit, a notice naming `scans-damaged.sqlite3`, and a
    `scans-damaged.sqlite3` with the original bytes.
12. `Store.opened` on a path that is a folder gives an empty store, a notice saying it could not be opened, and leaves the
    folder as it was; on a good database it gives that database and no notice (guard).
13. An `Analyzer` opened with a notice shows it as a red row after the first row.
14. `set_aside` with `companions` moves the file and an existing companion to the same new name, skips a name whose
    companion name is taken, and never replaces a file; when a companion's move fails, the file is moved back and the
    companion is where it was. `Store.opened` on a damaged database whose journal cannot be moved opens no file and leaves
    the database and journal as they were.
15. `.venv/bin/pytest`, `.venv/bin/leafpeek check-rules leafpeek/` (exit 0) and `tcw validate` pass.

## Risks

- `pragma quick_check` reads the whole database at each start of the Market Analyzer. Measured fast at 0.8 MB; a database
  of a few hundred megabytes would add about a second. If that matters later, it can move to a background thread.
- A `seen.json` or `current.json` written by hand in a form these checks refuse is moved aside, where today parts of it
  were used. It is kept, and the message names where.
- The market analyzer's `main.py` is often changed by other items; this item's change there is three lines.
- The sweep for other places that write a value read from a file: `settings.py` (`problem`, `_declaration`, `render`) and
  `plugins.py` (`Manifest.read`) are the places a YAML value with aliases reaches a writer; JSON has no aliases, so the
  JSON files (`current.json`, `seen.json`, `overlay.json`) cannot grow when written. The other YAML readers are the
  recording tools' own files (`leafpeek/frames/session.py:83`, `leafpeek/tools/collect.py:167`, which writes with one
  `safe_dump`), left out as the huge-number item left them out, and the core's `settings.yaml`, which ships with
  LeafPeek. `leafpeek/builtin/*` was left out of the sweep (Non-goals).

## Changes after plan review 1

The six edits plan review 1 asked for (comment of 2026-12-10T15:47) are made in Design parts B, D and F and in criteria 3, 7, 8
and 14; the plan lists each, with what was found for the sixth (a healthy session can be saved with a negative
`seconds`).
