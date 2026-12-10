# Plan: values of the wrong kind, or that grow when written, in the files LeafPeek and its plugins read

Follows the spec (`../spec/spec.md`); criteria are numbered as there, and parts A to F are its Design's.

Every test lives in `tmp_path` or in memory. For each new test the implementer runs it once before changing the code and
records in the implement round how it failed (an exception and its type, or a failed assertion). Guards (criteria 2's
accepted cases, 8's older `id`, 12's good database) are recorded as passing before and after.

**Doubling aliases in tests.** Tests build them with a helper, written once in each test file that needs it:

```python
def doubling(n: int, name: str) -> str:
    """YAML in which `name` is a list of 2**(n-1) letters made from n small lists."""
    return "x0: &l0 [a]\n" + "".join(f"x{i}: &l{i} [*l{i-1}, *l{i-1}]\n" for i in range(1, n)) + f"{name}: *l{n-1}\n"
```

Tests use n = 20 (about half a million letters when written in full, under a second before the change), never 30: a test
must fail before its change, not hang or exhaust memory.

Files this item changes: `leafpeek/plugin.py`, `leafpeek/host/settings.py`, `leafpeek/host/plugins.py`,
`leafpeek/plugins/progression_tracker/main.py`, `leafpeek/tables/seen.py`, `leafpeek/plugins/market_analyzer/store.py`,
`leafpeek/plugins/market_analyzer/main.py`; tests `tests/test_plugins.py`, `tests/test_settings.py`,
`tests/test_host_settings.py`, `tests/test_progression_tracker.py`, `tests/test_items.py`,
`tests/test_market_analyzer.py`; documents `docs/plugins.md`, `docs/capabilities/plugins/market-analyzer/description.md`,
`docs/capabilities/plugins/progression-tracker/description.md`. Nothing under `leafpeek/builtin/`.

Order: the two shared pieces first (`set_aside`, `excerpt`), then each file that uses them, simplest first; the database,
the only step with real new behaviour across two files, comes last, so a failure there points at it alone.

## Step 1. `set_aside` in the plugin library (criterion 14)

`leafpeek/plugin.py`, after `same_name` (`:100-106`): `set_aside(path: Path, companions: Iterable[str] = ()) -> Path`,
with the contract of spec part F and a plain-language docstring: tries `{stem}-damaged{suffix}`, then
`{stem}-damaged-{n}{suffix}` for n = 2, 3, …; a name is free when neither it nor `{name}{ending}` for any companion ending
exists; moves `path`, then each companion `{path}{ending}` that exists to `{new}{ending}`, each with `os.link(source,
target)` (which fails when the target exists, so nothing is ever replaced) then `os.unlink(source)`; a `FileExistsError`
on `path`'s own link tries the next number; if a companion's move fails, what was moved is moved back in the reverse
order and the `OSError` is raised again, its text saying where each file is when moving back failed too; returns the new
path. Added to `__all__`.

`tests/test_plugins.py` (it already imports `same_name` from `leafpeek.plugin`; add `set_aside`):
- `test_set_aside_moves_a_file_to_a_free_name_and_never_replaces_one(tmp_path)`: `a.json` with text "one" →
  `set_aside` gives `a-damaged.json` holding "one"; a new `a.json` with "two" → `a-damaged-2.json` holding "two", and
  `a-damaged.json` still "one".
- `test_set_aside_moves_companions_to_the_same_new_name(tmp_path)`: `s.db` and `s.db-journal` exist, and
  `s-damaged.db-journal` exists already (with "old") → `set_aside(path, ("-journal", "-wal"))` gives `s-damaged-2.db`
  and `s-damaged-2.db-journal` with the original texts; `s-damaged.db-journal` still "old"; no `-wal` file is made.
- `test_set_aside_moves_the_file_back_when_a_companion_cannot_be_moved(tmp_path, monkeypatch)`: `s.db` ("db") and
  `s.db-journal` ("journal"); `os.link` patched in `leafpeek.plugin` to raise `PermissionError` when its source ends in
  `-journal` → `OSError` is raised; `s.db` holds "db", `s.db-journal` holds "journal", and no `s-damaged*` file exists.
- `test_set_aside_takes_the_next_name_when_another_program_made_it_meanwhile(tmp_path, monkeypatch)`: `os.link`
  patched to write `a-damaged.json` ("other") just before its first call goes on → the file goes to `a-damaged-2.json`
  and `a-damaged.json` still holds "other".

Fail before: `ImportError`. Done when: `.venv/bin/pytest tests/test_plugins.py -k set_aside` passes.

## Step 2. `excerpt`, and every message that quotes a value read from a file (criteria 3, 4, 5)

`leafpeek/host/settings.py`:
- Beside `LONGEST_NAME, LONGEST_DESCRIPTION` (`:27`): `LONGEST_EXCERPT = 100  # letters of a value quoted in a message`.
- After `written` (`:46-48`): `excerpt(value: Any) -> str` as spec part B: collect pieces from
  `json.JSONEncoder(ensure_ascii=False, default=str).iterencode(value)` until the text is longer than `LONGEST_EXCERPT`;
  on `ValueError`, `TypeError` or `RecursionError` stop with what was collected; if the walk stopped early or failed, return
  `text[:LONGEST_EXCERPT] + "…"`, otherwise the text. The docstring says why (`str` and `json.dumps` write every copy of a
  shared list in full, and YAML can share lists).
- `problem` (`:196-202`): `excerpt(value)` and `excerpt(setting.default)` in place of `written`.
- `_declaration`: `excerpt(kind)` (`:222`) and `excerpt(entry['default'])` (`:255`).
- `declarations` (`:270-273`): `except (ValueError, TypeError)`, so that a declaration whose parts Python cannot compare
  or write leaves that setting out rather than stopping the plugin's settings.

Tests in `tests/test_settings.py` (add the `doubling` helper above):
- `test_excerpt_cuts_a_long_value_and_never_fails()`: `excerpt("x" * 500) == '"' + "x" * 99 + "…"`; `excerpt(7) == "7"`;
  `excerpt("red") == '"red"'`; `a = []; a.append(a)`, `excerpt(a).endswith("…")`; `excerpt({date(2026, 1, 1): 1})`
  ends with "…". Fail before: `AttributeError`.
- `test_a_mapping_named_by_dates_gives_a_problem_not_an_error(tmp_path)`: `write(file, "shown_rows: {2026-01-01: 1}\n")`;
  `file.open()` gives one problem naming `shown_rows`; and `settings.declarations({"d": {"type": "integer", "default":
  {date(2026, 1, 1): 1}, "description": "d"}}, "tester")` gives no setting and one problem. Fail before: `TypeError`.
- `test_a_value_that_grows_when_written_gives_a_short_problem(tmp_path)`: `file = plugin_file(tmp_path)`,
  `write(file, doubling(20, "shown_rows"))`; `problems = file.open()`; `len(problems) == 1`, `len(problems[0]) < 300`,
  `"shown_rows must be a whole number" in problems[0]`, `file.values["shown_rows"] == 7`. Fail before: assertion
  (4.7 million letters).
- `test_a_declaration_whose_default_grows_when_written_gives_a_short_problem()`: `value = yaml.safe_load(doubling(20,
  "v"))["v"]`; `found, problems = settings.declarations({"big": {"type": "integer", "default": value, "description":
  "d"}}, "tester")`; `found == []`, `len(problems) == 1`, `len(problems[0]) < 300`. Fail before: assertion.
- `TOO_LARGE` (`:270`): `not {str(BIG)[:100]}…; using 1.5`. The two tests that use it
  (`test_a_number_too_large_for_a_float_in_a_file_gives_the_default`, `:273-276`, and the one at `:495-502`) then fail
  before the change, by assertion.

`tests/test_host_settings.py:176`: `not {str(BIG)[:100]}…; using 1.0`.

Done when: `.venv/bin/pytest tests/test_settings.py tests/test_host_settings.py` passes.

## Step 3. render writes the names it keeps with one safe_dump (criterion 6)

`leafpeek/host/settings.py`, `render` (`:318-324`): replace the loop with
`lines.append(yaml.safe_dump(dict(extras), allow_unicode=True, default_flow_style=False, sort_keys=False,
width=1_000_000).rstrip("\n"))` inside `try`; on `yaml.YAMLError`, the loop as it is today (each name with `_line`, a
failing one left out). A comment says why one call: each call numbers its anchors from `&id001`, so two calls can give
two names the same anchor, and the file cannot be read back.

`tests/test_settings.py`: `test_names_that_share_a_list_are_written_so_the_file_reads_back(tmp_path)`:
`file = plugin_file(tmp_path)`; `write(file, "a: &x [1]\nb: [*x, *x]\nc: [*x, *x]\n")`; `file.open()` (every setting is
missing, so it writes the file); `found, why = settings.parse(file.path.read_bytes())`; `why == ""` and
`{k: found[k] for k in "abc"} == {"a": [1], "b": [[1], [1]], "c": [[1], [1]]}`. Fail before: assertion (`why` is "it is
not YAML on line … (second occurrence)"). The existing tests of names kept as they were (`:252`, `:580-590`) must still
pass unchanged: they are the guard that one name writes the same text as before.

Done when: `.venv/bin/pytest tests/test_settings.py` passes.

## Step 4. plugin.yaml (criteria 1, 2)

`leafpeek/host/plugins.py`, `Manifest.read` (`:63-77`), with spec part A's checks and messages, in that order, before any
`str`; `from leafpeek.host.settings import ADDED, excerpt` (`:29`); the `on` message uses `excerpt(on)`. A short helper
`_words(value) -> bool` (a `list` whose parts are each `str`, `int` or `float`) serves `command` and `events`.

`tests/test_plugins.py` (add the `doubling` helper):
- `test_a_manifest_value_that_grows_when_written_is_refused_quickly(tmp_path, key)`, parametrized over `"title"`,
  `"command"`, `"events"`: the folder's `plugin.yaml` is `doubling(20, key)` plus the other two of `title: T`,
  `command: [python, main.py]`, `events: [x]` that are not `key`; `start = time.monotonic()`;
  `pytest.raises(ValueError)` around `host.Manifest.read(folder)`; `time.monotonic() - start < 1`. Fail before: no
  `ValueError` is raised (today the title, the command's parts and the events are each written out in full, two
  parts of about 2.4 million letters for `command` and `events`).
- `test_a_manifest_s_on_that_grows_when_written_gives_a_short_reason(tmp_path)`: `doubling(20, "on")` plus a good title
  and command; `ValueError` whose `len(str(error)) < 300`. Fail before: assertion.
- `test_a_manifest_value_of_the_wrong_kind_is_refused(tmp_path, text)`, parametrized over `"title: T\ncommand: [python,
  main.py]\nevents: abc"`, `"title: [a]\ncommand: [python, main.py]"`, `"title: T\ncommand: python"`, `"- title"`:
  `pytest.raises(ValueError)`. Fail before: no exception for the first and third; `TypeError` for the last (a list
  indexed by a name), so `pytest.raises(ValueError)` fails; the second fails by no exception.
- `test_a_manifest_with_a_number_or_true_or_false_for_text_is_read(tmp_path)` (guard): `title: 5` gives title `"5"`;
  `command: [python, 5]` gives `(sys.executable, "5")`; `host.Manifest.read(FOLDER / "off").title == "False"`.

Done when: `.venv/bin/pytest tests/test_plugins.py` passes.

## Step 5. The tracker's kept session (criteria 7, 8)

`leafpeek/plugins/progression_tracker/main.py`:
- `import math`, and `from leafpeek.plugin import Button, Event, Plugin, Row, State, set_aside`.
- `Session.of_json` (`:111-120`): the checks of spec part D, at its start, each a `ValueError` naming the value
  (`"its seconds must be a number"`, and so on); `seconds` is checked with `type(x) in (int, float)` and a
  `try: float(x)` that turns `OverflowError` into the `ValueError`, then `math.isfinite`; a negative one is read as 0.
- `Session.to_json` (`:108`): `"seconds": max(0, round(self.length(now)))` (a healthy session can measure -0.9 s; spec
  part D).
- `Tracker.__init__`: `self._keeps = True  # False when a damaged current.json could not be moved aside`.
- `Tracker.open` (`:134-140`): split the `except`: `OSError` → nothing (there is none); `ValueError, KeyError, TypeError,
  RecursionError` → `set_aside(folder / "current.json")`, notice `f"the kept session could not be read; it is kept as
  {moved.name}"`; an `OSError` from `set_aside` → notice `f"the kept session could not be read or moved aside
  ({error.strerror or error}); it is not written over this run"` and `self._keeps = False`.
- `_keep` (`:201`) returns at once when not `self._keeps`; in `_write` (`:188`), the `unlink` only when `self._keeps`.

`tests/test_progression_tracker.py`:
- `test_a_kept_session_with_a_wrong_value_is_set_aside(tmp_path, change)`, parametrized over criterion 7's eleven
  changes, each a dict merged into `{"started": "2026-12-10T10:00:00+00:00", "seconds": 60, "exp": 5, "exp_lost": 0,
  "mesos": 0, "items": [{"name": "Snail Shell", "game_id": 4000019, "count": 2}]}` (the item change replaces `items`),
  written with `json.dumps` (which writes `float("inf")` as `Infinity` and `10**400` in full); `player = Player(tmp_path)`;
  `player.tracker.session is None`, `"current-damaged.json" in player.tracker.notice`,
  `(tmp_path / "current-damaged.json").read_text() == text`, `not (tmp_path / "current.json").exists()`. Fail before: the
  session is kept.
- `test_a_second_damaged_kept_session_does_not_replace_the_first(tmp_path)`: `current-damaged.json` holds "first";
  `current.json` holds `{"mesos": "x"}` → after `Player(tmp_path)`, `current-damaged-2.json` holds it and
  `current-damaged.json` is still "first". Fail before: assertion.
- `test_a_kept_session_that_cannot_be_moved_aside_is_not_written_over(tmp_path, monkeypatch)`: patch
  `main.set_aside` to raise `OSError("no")`; a damaged `current.json`; `player = Player(tmp_path)`; `"not written over"
  in player.tracker.notice`; `player.press("Start session")`, `player.after(20, exp=10)`, `player.press("Pause")`;
  `current.json` still holds the damaged text. Fail before: `AttributeError` (monkeypatch finds no `set_aside` in the
  module).
- `test_a_negative_length_is_saved_as_0_and_read_as_0(tmp_path)`: a `Session` resumed at 100, the game lost at 100.1
  and found at 103, `to_json(102.0)["seconds"] == 0` (fail before: -1); and a `current.json` with `"seconds": -1` gives
  a kept session of 0 seconds (a guard: today it is read as -1, so the assertion on 0 fails before).
- `test_a_kept_session_from_before_game_ids_is_still_read(tmp_path)` (guard): items `[{"name": "Snail Shell", "id": 7,
  "count": 2}]`; the session is kept and `ids == {}`.
- The existing `test_a_kept_session_nested_too_deep_is_ignored` (`:139`) now also finds `current-damaged.json`; its
  assertions (no session, no "kept from before") still hold, so it is not changed.

Done when: `.venv/bin/pytest tests/test_progression_tracker.py` passes.

## Step 6. seen.json (criteria 9, 10)

`leafpeek/tables/seen.py`:
- `import re`; `FINGERPRINT = re.compile("[0-9a-f]+")  # leafpeek/builtin/slots.py:fingerprint makes 16 of these`.
- A function `_check(kept: Any) -> None` raising `ValueError` per spec part E, called inside the `try` before the two
  `dict(...)`s (`:45-46`).
- `__init__`: `self._writes = True`. The damaged branch (`:49-51`): `log.exception(...)` as now, then
  `moved = set_aside(folder / "seen.json")` (from `leafpeek.plugin`) in place of `os.replace`, and the log line names
  `moved.name`; on `OSError`, `log.error("%s is damaged and could not be moved aside (%s); it is not written over",
  ...)` and `self._writes = False`.
- `save` (`:105-117`): returns at once when not `self._writes`.

`tests/test_items.py`:
- `test_a_list_with_a_value_of_the_wrong_kind_is_kept_and_a_new_one_begun(tmp_path, kept)`, parametrized over the five
  cases of criterion 9, each a whole `seen.json` written with `json.dumps` (for example `{"names": {"Odd Thing": {}},
  "pictures": {}}`; the picture cases use a good name list `{}` and a picture entry `{"name": None, "shared": False,
  "first_seen": "x"}` with key `"../x"`, or key `"00ff00ff00ff00ff"` and `"shared": "no"`; the list case is `"names":
  [["Odd Thing", {"category": None, "seen_in": "shop", "first_seen": "x"}]]`, a list of pairs, which `dict(...)` accepts
  today): `seen = SeenItems(tmp_path)`; `seen.waiting() == []`; `(tmp_path / "seen-damaged.json").read_text() == text`.
  Fail before: `KeyError` (the `{}` entry) or assertion (the others are taken in, so nothing is moved).
- `test_an_earlier_damaged_list_is_never_replaced(tmp_path)`: `seen-damaged.json` holds "old"; `seen.json` holds
  `'{"names": {"Half'` → `seen-damaged.json` still "old", `seen-damaged-2.json` holds the damaged text. Fail before:
  assertion.
- `test_a_damaged_list_that_cannot_be_moved_aside_is_not_written_over(tmp_path, monkeypatch)`: patch `seen.set_aside`
  to raise `OSError`; damaged `seen.json`; `s = SeenItems(tmp_path)`, `s.add("Other Thing", "Etc", "shop")`, `s.save()`;
  `seen.json` still holds the damaged text. Fail before: `ImportError`/`AttributeError` on the patch target (recorded).
- The existing `:73-86` tests keep passing unchanged (the first damaged file is still `seen-damaged.json`).

Done when: `.venv/bin/pytest tests/test_items.py tests/test_game_tables.py` passes.

## Step 7. The Market Analyzer's database (criteria 11, 12, 13)

`leafpeek/plugins/market_analyzer/store.py`:
- `class Damaged(Exception)` with a docstring ("the file is not a database LeafPeek can use; it is moved aside, never
  deleted").
- `REQUIRED`: each table's columns, worked out once from `SCHEMA` by opening it in `sqlite3.connect(":memory:")` and
  reading `_columns` for each of `visits`, `listings`, `sales` (so the list cannot drift from the schema).
- `Store.__init__` (`:37-51`): after `connect`, in a `try`: `pragma quick_check`; then, for each of the three tables
  that already exists (`select name from sqlite_master where type = 'table'`), the column check against `REQUIRED`
  less that table's `ADDED` columns, read by a helper of its own, `_present(db, table)` (not `_columns`, which
  `test_two_programs_upgrading_one_older_database_at_once_both_open_it`, `tests/test_market_analyzer.py:424`, replaces
  to pretend the `own` column is missing), **before** the schema (measured: with a hand-made `visits (id)`, the schema's
  `create index … on visits(seller, …)` itself raises `OperationalError: no such column: seller`, an `SQLITE_ERROR` that
  would otherwise count as "could not be opened"); then the schema and added columns as now. `quick_check` not
  answering `[("ok",)]`, a missing column, or a
  `sqlite3.DatabaseError` whose `sqlite_errorname` is `SQLITE_NOTADB` or `SQLITE_CORRUPT` → `self._db.close()` and
  `raise Damaged(reason) from error`. Any other exception: close and re-raise.
- `Store.opened(cls, path) -> tuple[Store, str]` per spec part F, using `set_aside(Path(path), ("-journal", "-wal",
  "-shm"))` from `leafpeek.plugin`. The notice names files by `name` only, never a full path. When `set_aside` raises,
  no `Store(path)` is made (a new database beside an old journal would have the journal played back into it): the store is
  `Store(":memory:")`. When `Store(path)` fails after a good move, the same, with a notice naming the kept file.

`leafpeek/plugins/market_analyzer/main.py`:
- `Analyzer.__init__`: `self.notice = ""`. `open(self, store, notice="")`: keeps both; when `notice`, `print(notice)`
  (the plugin's log, as at `:158`).
- `rows` (`:169-172`): after the first row, `if self.notice: yield Row(self.notice, colour=RED)`.
- `:248`: `plugin.on_start(lambda: analyzer.open(*Store.opened(plugin.data_folder / "scans.sqlite3")))`.

`tests/test_market_analyzer.py`:
- A helper `damaged(path, how)` making each of criterion 11's three files: `"not a database"` writes 100 bytes of text;
  `"page overwritten"` makes a `Store(path)`, writes 5000 visits with a 50-letter seller in one transaction, closes it,
  and overwrites bytes `4096 * 3` to `4096 * 6` with `A` (measured: `quick_check` then raises `SQLITE_CORRUPT`);
  `"columns missing"` makes the file with `sqlite3` holding only `create table visits (id integer primary key)`.
- `test_a_damaged_database_is_set_aside_and_a_new_one_begun(tmp_path, how)`, parametrized over the three:
  `before = path.read_bytes()`; `store, notice = Store.opened(path)`; `store.counts() == (0, 0)`;
  `"scans-damaged.sqlite3" in notice`; `(tmp_path / "scans-damaged.sqlite3").read_bytes() == before`;
  `Game(store).visit([row("Opal", 800, 5)])` then `store.counts() == (1, 1)`. Fail before: `AttributeError` (no
  `opened`); also record that `Store(path)` raised `DatabaseError`, `OperationalError`, or, for the overwritten page,
  nothing at open (the first query fails).
- `test_a_database_that_cannot_be_opened_is_left_alone(tmp_path)`: `path` is a folder with a file inside;
  `store, notice = Store.opened(path)`; `"could not be opened" in notice`; `store.counts() == (0, 0)`; the folder and its
  file are unchanged; no `scans-damaged*` exists. Fail before: `AttributeError`.
- `test_a_damaged_database_whose_journal_cannot_be_moved_is_left_alone(tmp_path, monkeypatch)`: a file that is not a
  database, and beside it `scans.sqlite3-journal` holding "journal"; `os.link` in `leafpeek.plugin` patched to fail for a
  source ending in `-journal`; `Store.opened(path)` gives an empty store and "could not be opened" in the notice; the
  file and the journal hold what they held, and no `scans-damaged*` exists. Fail before: `AttributeError`.
- `test_a_good_database_is_opened_as_it_is(tmp_path)` (guard, once `opened` exists): a store with one visit, closed;
  `Store.opened(path)` gives counts `(1, 1)` and `""`.
- `test_the_panel_says_when_the_database_was_set_aside()`: `game = Game()`, then
  `game.analyzer.open(Store(":memory:"), "scans.sqlite3 could not be read")`; the panel's second row is that text in
  `RED`. Use the file's existing way of reading rows (`Game.rows` or the analyzer's `rows` with `game.state(...)`). Fail
  before: `TypeError` (`open` takes one argument).

Done when: `.venv/bin/pytest tests/test_market_analyzer.py tests/test_market_deals.py` passes.

## Step 8. Documentation Sync

`tcw work docs` reports no `work.documentation` entries, and neither `CLAUDE.md` nor `AGENTS.md` has a Documentation Sync
section, so no entry fires. The documents that describe what changes are updated in this block:

- `docs/plugins.md`, after the `plugin.yaml` example (`:30-37`), before "`main.py`:": "`title` is text, and `command`
  and `events` are lists of words; a `plugin.yaml` that breaks this, or cannot be read, leaves its plugin out, with a
  line in the log saying why."
- `docs/plugins.md:63`, a new line after `same_name`: "- `set_aside(path, companions=())` moves a damaged file of the
  plugin's own to `<name>-damaged<ending>` beside it (or `-damaged-2`, and so on), never replacing a file, and returns
  where it went; `companions` are endings of files that belong with it, such as `-journal` for an SQLite database. The
  built-in plugins keep their damaged files this way."
- `docs/plugins.md:69-70`: "A value it cannot use is replaced by its default for this run" gains "(the message quotes
  at most 100 letters of it)".
- `docs/capabilities/plugins/market-analyzer/description.md`: add at the end "If its database cannot be read, it is kept
  beside it as `scans-damaged.sqlite3` and a new one is begun, and the panel says so; if it cannot be opened at all, it is
  left as it is, nothing is recorded until the plugin starts again, and the panel says so."
- `docs/capabilities/plugins/progression-tracker/description.md`: add "A kept session that cannot be read is kept as
  `current-damaged.json` (never written over), and the panel says so."
- `docs/design.md`: no change (it says damaged files are reported and never stop LeafPeek).

Done when: the sentences read as above and `tcw validate` is clean.

## Step 9. Checks (criterion 15)

`.venv/bin/pytest` (whole suite), `.venv/bin/leafpeek check-rules leafpeek/` (exit 0), `tcw validate` (clean).

## Verification (what the tests cannot check)

- That 30 doubling lists, the request's case, no longer hang: the tests use 20 so that they fail rather than hang before
  the change. The implementer runs `/private/tmp/claude-501/s/838861347434/scratchpad/rv/mf.py` with `n` = 30 once after
  step 4 (expected: `ValueError` at once) and a settings file with `doubling(30, "shown_rows")` through `File.open` after
  step 2 (expected: well under a second), and records both times in the implement round.
- How long `pragma quick_check` takes on the project owner's own `scans.sqlite3` (read-only: `sqlite3.connect` on a copy
  in the scratchpad, never the file itself), recorded in the implement round.
- The QA plan (comment `20261210T154122Z`) has the owner try each part in the running app.

## Changes after plan review 1

Plan review 1 (comment of 2026-12-10T15:47) asked for six edits; each is made above, in the spec and in this plan.

1. The new function of step 2 is `excerpt` (with `LONGEST_EXCERPT`), not `shown`: `settings.shown` was renamed to
   `written` because `logs.shown` exists, and `cut` and `quoted` are taken.
2. `set_aside` moves back what it moved when a companion's move fails, and its error says where each file is when moving
   back fails too; `Store.opened` never opens a new database unless every file of the old one moved, so a new database is
   never opened beside an old journal. New tests: step 1's moving back, step 7's journal that cannot be moved.
3. `excerpt` stops on `TypeError` too (a mapping whose names are dates), and `declarations` turns a `TypeError` into a
   left-out setting. New test in step 2; criterion 3 gains the case.
4. The column check reads columns with its own helper, `_present`, so the test that replaces `_columns` keeps checking
   what it checks (step 7).
5. `set_aside` moves with `os.link` then `os.unlink`, and tries the next number on `FileExistsError`; it is in
   `leafpeek/plugin.py`'s `__all__` (step 1, with a test of the next number).
6. Checked first, as asked: `round(length)` can be negative in a healthy session. The time away from the game is taken
   off with the event's own time, while Pause uses the time of the last drawing, which can be earlier: resumed at 100,
   the game lost at 100.1 and found at 103, paused with the last drawing at 102, `length` is -0.9 and `to_json` writes
   `"seconds": -1` (run on `03ba7cc`'s `Session`). So `to_json` writes at least 0, and `of_json` reads a negative number
   as 0 rather than refuse it; `-1` leaves criterion 7's refused list and becomes a guard in criterion 8 (step 5).
