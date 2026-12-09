# Plan: settings files keep a number exactly as it was read when the file is written again

Spec: `spec/spec.md` beside this folder. Line numbers below are those of `leafpeek/host/settings.py` at commit 5b0a06e.

**Order with the other settings.py item.** This item goes first. The item "Rename one of the two functions called
shown" (`2026-12-08-rename-one-of-the-two-functions-called-shown-…`) is blocked by this one (recorded with
`tcw work edit … --blocked-by`), and its implementer starts from this item's finished change. This item does not touch
`shown` or its callers (lines 41-43, 92, 100, 119, 150).

Every step ends with `.venv/bin/pytest tests/test_settings.py tests/test_host_settings.py tests/test_host.py` passing.

## Step 1: write names that are not settings exactly, and let `render` say which numbers are shortened

Changes `leafpeek/host/settings.py` and `tests/test_settings.py`.

- `_line(name, value, setting=None, shorten=False)` (:194-196): calls `_short(value, setting)` only when `shorten` is
  true; otherwise dumps the value as it is.
- `render(title, settings, values, extras, shorten=())` (:199-213): `shorten` is a collection of setting names
  (type `Collection[str]`, imported from `collections.abc` beside the existing imports at :15). The setting line (:205)
  calls `_line(setting.name, values[setting.name], setting, setting.name in shorten)`. The extras' line (:210) is
  unchanged in its arguments, so it no longer shortens. The docstring says that only the settings named in `shorten`
  have their numbers shortened, and that names that are not declared are written exactly as read.
- `File._save` (:382), for this step only: `render(..., shorten={s.name for s in self.settings})`, so every declared
  setting is shortened exactly as today. Step 2 replaces this.
- Tests:
  - change `test_a_number_with_a_long_tail_is_written_short` (:348-350) to pass `shorten={"scale"}` and find
    `scale: 0.7935\n`, and add an assertion that the same call without `shorten` contains
    `scale: 0.7934999999999999\n` (spec criterion 5);
  - add a helper `ratio_file(folder, first=None)` beside `small_file` (:332-335): `settings.declarations({"ratio":
    {"type": "number", "default": 0.5, "minimum": 0, "maximum": 1, "description": "Ratio."}, "rows": {"type":
    "integer", "default": 3, "minimum": 1, "maximum": 30, "description": "Rows."}}, "tester")`, asserting no problems,
    and `settings.File(folder / "ratio.yaml", "ratio.yaml", "Ratio", found, first=first, sleep=lambda seconds: None)`;
  - add `test_a_setting_of_another_version_is_kept_exactly` (spec criterion 2): write `rows: 3\nold_ratio:
    0.123456789012349\n`; `open()` returns `[]`; in the file's lines, the one after `settings.NOT_DECLARED` is
    `old_ratio: 0.123456789012349`; after `set("rows", 4)` it still is, and `on_disk(file)["old_ratio"] ==
    0.123456789012349`.

Done when: the two tests above pass; before the change to `render`, the new test fails with `old_ratio:
0.123456789012` (the implementer runs it once against the unchanged code and says so in the implement round).

## Step 2: shorten only what LeafPeek worked out

Changes `leafpeek/host/settings.py` and `tests/test_settings.py`.

- `File.__init__` (:251-265): `self._worked_out: set[str] = set()`, with the comment "settings whose value came from a
  display or a first value, so is shortened when written".
- `File.open` (:272-276): in the loop over `self._first`, when a value fits, also `self._worked_out.add(name)`.
- `File.check`, the deleted-file branch (:300-303): `self._worked_out = set()` beside `self._extras, self._broken =
  {}, False`.
- `File.set` (:314-319): after `problems = self._refresh()` and `self.values[name] = value`, `self._worked_out.add(name)`.
  (`_refresh` runs first, because taking in the player's edit empties the set.)
- `File._take` (:335): `self._worked_out = set()` in the same place that `values` and `_extras` are replaced.
- `File._save` (:382): `shorten=self._worked_out` in place of step 1's set of every name.
- `_short` (:184-191): its docstring starts "A number LeafPeek worked out, as the player would write it"; body
  unchanged.
- Tests, all with `ratio_file` from step 1:
  - `test_a_number_the_player_typed_is_written_back_exactly` (criterion 1): write `ratio: 0.123456789012349\nrows: 3\n`;
    `open() == []`; `set("rows", 4)`; the file's text contains `ratio: 0.123456789012349\n` and
    `on_disk(file)["ratio"] == 0.123456789012349`;
  - `test_a_number_leafpeek_worked_out_is_written_short` (criterion 3): `open()` with no file; `set("ratio",
    0.7934999999999999)`; the text contains `ratio: 0.7935\n` and `file.values["ratio"] == 0.7934999999999999`; then,
    in a second temporary folder (`tmp_path / "first"`), `ratio_file(folder, first={"ratio": 0.7934999999999999})
    .open()` writes a file whose text contains `ratio: 0.7935\n`;
  - `test_a_number_the_player_typed_over_a_display_s_change_is_kept_exactly` (criterion 4): `open()`; `set("ratio",
    0.7934999999999999)`; `write(file, file.path.read_text().replace("ratio: 0.7935", "ratio: 0.123456789012349"))`;
    `set("rows", 5)`; the text contains `ratio: 0.123456789012349\n` and `file.values["ratio"] == 0.123456789012349`;
  - change `test_a_written_number_always_passes_its_own_setting_s_checks` (:353-359, criterion 6): declaration
    `{"type": "number", "default": 0.5, "minimum": lowest, "description": "Small."}`; `open() == []`;
    `set("small", lowest)`; `on_disk(file) == {"small": lowest}`; a second `small_file` with the same declaration opens
    with `[]` and `values == {"small": lowest}`. Its docstring says it goes through a display's change, because a
    default is no longer shortened.

Done when: the four tests pass, `test_a_number_the_player_typed_is_written_back_exactly` and the "over a display's
change" test fail against step 1's code (the implementer checks once and says so), and every other test in the three
files passes unchanged.

## Step 3: Documentation Sync

The project's agent guide (`CLAUDE.md`, `AGENTS.md`) has no Documentation Sync entries, and `tcw work docs` reports
none declared. Its standing rules were checked:

- `docs/design.md` ("keep it up to date when a decision changes"): its settings paragraph (around line 1193) does not
  describe how numbers are written. No change.
- Capabilities ledger: no change (spec, "Capability changes"); `capabilities.yaml` is empty.
- Taxonomy: no change.
- `docs/plugins.md`, "Settings" (lines 66-73): after the paragraph's last sentence, which ends "is first kept beside it
  as `<name>.broken-<time>.yaml`." (line 73), add: "The values are kept as they were read, numbers included, and so are names that are not
  settings of this version; only a number LeafPeek worked out itself, such as the text size after a click, is written
  with at most 12 significant digits." (spec criterion 8). Done when the sentence is there and reads in the paragraph's
  plain style.

## Step 4: checks

- `.venv/bin/pytest` (the whole suite) passes.
- `.venv/bin/leafpeek check-rules leafpeek/` exits 0.
- `tcw validate` is clean.

## Verification beyond the tests

- The real overlay writing `settings/core.yaml` after a click (the QA plan's scenarios 1-3) needs the game and the
  owner; the tests check the same paths through `File` but not the overlay's buttons. Per the project's practice, that
  is left to the owner's QA at the end of the epic.

## Changes after plan review 1

The plan review (comment 2026-12-09T16:44:48Z) found no blocking defect; the orchestrator decided its open questions
("exactly" means the same number; declared defaults are written as declared; a value from a display counts as worked
out) and asked for four additions, all made in implement round 1:

1. A test of goal 2: `test_a_number_is_written_with_its_meaning` (`tests/test_settings.py`) also runs with a default of
   0.7934999999999999 (minimum 0), and expects it in full in the file.
2. A test that the deleted-file branch of `check` empties `_worked_out`:
   `test_a_deleted_file_is_written_again_with_the_defaults_in_full` sets a setting with default 0.7934999999999999 from a
   display (to 0.5), deletes the file, runs `check` twice, and expects the default in full in the file.
3. The line range of `docs/plugins.md`'s "Settings" paragraph in step 3 is corrected to 66-73 (it said 64-73).
4. The spec's non-goals gain one sentence: a whole number above 2^53 typed into a `number` setting is kept as the float
   it becomes (9007199254740993 becomes 9007199254740992.0), the same number in the accepted meaning.

A crash on a whole number too large for a float (OverflowError in `Setting.fit` and `_declaration`) is older than this
item and is filed separately; it is not fixed here.

## Traceability

| Spec criterion | Step |
|---|---|
| 1 | 2 |
| 2 | 1 |
| 3 | 2 |
| 4 | 2 |
| 5 | 1 |
| 6 | 2 |
| 7 | 4 |
| 8 | 3 |
