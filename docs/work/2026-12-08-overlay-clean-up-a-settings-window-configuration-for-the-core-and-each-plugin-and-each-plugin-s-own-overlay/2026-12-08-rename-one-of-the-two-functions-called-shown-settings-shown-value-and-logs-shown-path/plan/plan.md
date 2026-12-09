# Plan: rename `settings.shown(value)` to `settings.written(value)`

Spec: `spec/spec.md` beside this folder.

**Order with the other settings.py item.** The item "Settings files: keep a number exactly as the player wrote it"
(`2026-12-08-settings-files-keep-a-number-exactly-…`) goes first, and this item is blocked by it (recorded in this
item's `blocked-by`). Start this item only once that one has passed review and is committed, and work from that commit.
That item changes `settings.py` lines 184-213 and the `File` class, and `tests/test_settings.py` from line 332 on; this
one changes lines 41-43, 92, 100, 119 and 150, and adds one test near the top of `tests/test_settings.py`. If the line
numbers have moved, find the lines with `grep -nE "\bshown\(" leafpeek/host/settings.py`.

## Step 1: rename the function and its four calls, and pin the name with a test

Changes `leafpeek/host/settings.py` and `tests/test_settings.py`.

- `leafpeek/host/settings.py`: `def shown(value: Any) -> str:` becomes `def written(value: Any) -> str:`; body and
  docstring ("A value as the player would write it, with text in double quotes.") unchanged. In `Setting.comment`
  (:92), `problem` (:100, two calls) and `_declaration` (:119, :150), `shown(` becomes `written(`. Nothing else in the
  file changes: the setting called `shown` (`ADDED` at :29, `for_plugin` at :181) is a setting's name, not a call.
- `tests/test_settings.py`: add, after `test_a_problem_names_the_file_the_setting_the_value_and_what_is_allowed`
  (:82), the test `test_a_value_is_written_as_the_player_would_write_it`:
  `settings.written("red") == '"red"'`, `settings.written(7) == "7"`, `settings.written(None) == "null"`, and
  `not hasattr(settings, "shown")` (spec criterion 3).

Done when:

- `grep -rnE "def shown\(" leafpeek` prints only `leafpeek/host/logs.py:45` (criterion 1);
- `grep -nE "\bshown\(" leafpeek/host/settings.py` prints nothing, and `grep -n "def written"
  leafpeek/host/settings.py` prints one line (criterion 2);
- `grep -rnE "(declared|settings)\.shown\b" leafpeek tests examples` prints nothing (no caller outside the module was
  missed);
- `.venv/bin/pytest tests/test_settings.py tests/test_host_settings.py tests/test_host.py tests/test_market_deals.py`
  passes, including the unchanged message tests named in criterion 4.

## Step 2: Documentation Sync

The project's agent guide (`CLAUDE.md`, `AGENTS.md`) has no Documentation Sync entries, and `tcw work docs` reports
none declared. Checked by hand: `grep -rn "shown(" docs --include=*.md` outside `docs/work/` finds nothing, so no
document names the function; `docs/design.md`, the capabilities ledger and the taxonomy do not change. The records of
other items (their plans and implement rounds name `logs.shown`, which keeps its name) are not edited. No step is
needed beyond this check.

## Step 3: checks

- `.venv/bin/pytest` (the whole suite) passes (criterion 5).
- `.venv/bin/leafpeek check-rules leafpeek/` exits 0.
- `tcw validate` is clean.

## Verification beyond the tests

None needed: no message changes wording, which the existing message tests check. The QA plan asks the owner only to
confirm that a bad value's message and a file's comments read as before.

## Traceability

| Spec criterion | Step |
|---|---|
| 1, 2, 3, 4 | 1 |
| 5 | 3 |
