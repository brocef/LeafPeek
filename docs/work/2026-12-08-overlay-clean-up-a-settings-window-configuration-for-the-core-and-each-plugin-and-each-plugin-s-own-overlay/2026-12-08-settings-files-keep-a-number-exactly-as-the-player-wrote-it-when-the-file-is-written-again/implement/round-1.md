# Implement round 1: keep a number exactly as it was read when a settings file is written again

The first implement round. There is no earlier rejection. It answers the plan review comment of 2026-12-09T16:44:48Z
(four additions, all made; see "Changes after plan review 1" in `plan/plan.md`). Nothing is committed.

## What was done, step by step

### Step 1: names that are not settings are written exactly; `render` says which numbers are shortened

- Tests first (`tests/test_settings.py`): `test_a_number_with_a_long_tail_is_written_short` now passes
  `shorten={"scale"}` and finds `scale: 0.7935`, and also checks that the same call without `shorten` writes
  `scale: 0.7934999999999999` (criterion 5). Added the helper `ratio_file` and
  `test_a_setting_of_another_version_is_kept_exactly` (criterion 2).
- Run against the unchanged code, both failed as the plan said: the new test with
  `'old_ratio: 0.123456789012' == 'old_ratio: 0.123456789012349'`, the changed one with
  `TypeError: render() got an unexpected keyword argument 'shorten'`.
- Code (`leafpeek/host/settings.py`): `Collection` imported; `_line` takes `shorten=False` and calls `_short` only
  when it is true; `render` takes `shorten: Collection[str] = ()` and passes `setting.name in shorten` for each setting,
  while the extras' call is unchanged, so they are no longer shortened; its docstring says so. `File._save` passed every
  declared name for this step.
- `tests/test_settings.py`, `tests/test_host_settings.py` and `tests/test_host.py`: 141 passed. Full suite: 1599
  passed, 4 skipped.

### Step 2: shorten only what LeafPeek worked out

- Tests first: `test_a_number_the_player_typed_is_written_back_exactly` (criterion 1),
  `test_a_number_leafpeek_worked_out_is_written_short` (criterion 3),
  `test_a_number_the_player_typed_over_a_display_s_change_is_kept_exactly` (criterion 4), the changed
  `test_a_written_number_always_passes_its_own_setting_s_checks` (criterion 6: default 0.5, minimum `0.1 + 0.2`, reached
  through `set`), and the two review additions: `test_a_number_is_written_with_its_meaning` with a fourth default,
  0.7934999999999999, and `test_a_deleted_file_is_written_again_with_the_defaults_in_full`.
- Against step 1's code, four failed: the player-typed test, the "over a display's change" test (both as the plan
  said), the new 0.7934999999999999 default and the deleted-file test. The worked-out test and the criterion 6 test
  passed, as they should, because step 1 still shortens every setting.
- Code (`leafpeek/host/settings.py`): `File._worked_out` (a set of names, with the plan's comment); `open` adds each first
  value that fits; `check`'s deleted-file branch empties it beside `_extras` and `_broken`; `set` adds `name` after
  `_refresh` (with a comment saying why the order matters); `_take` empties it in the statement that replaces `values`
  and `_extras`; `_save` passes `shorten=self._worked_out`; `_short`'s docstring starts "A number LeafPeek worked out".
- Each new branch was broken on purpose and its test went red, then the code was put back:
  - without the reset in the deleted-file branch, `test_a_deleted_file_is_written_again_with_the_defaults_in_full` fails;
  - without the `add` in `set`, the worked-out test and the "over a display's change" test fail;
  - without the `add` in `open`'s first values, the worked-out test fails at its second file (`ratio: 0.7934999999999999`
    written in full).
- The three files: 146 passed. Full suite: 1604 passed, 4 skipped.

### Step 3: Documentation Sync

- `docs/plugins.md`, the "Settings" paragraph (lines 66-73): the plan's sentence was added after
  "`<name>.broken-<time>.yaml`.", and nothing else in that file was changed.
- `tcw work docs`: the project declares no documentation entries, and `CLAUDE.md` has no Documentation Sync section.
  `docs/design.md`'s settings paragraph says nothing about how numbers are written, so it is unchanged. No capability or
  taxonomy record changes (`capabilities.yaml` stays empty, as the spec says).

### Plan review 1 additions

1. Goal 2 test: done (step 2, the fourth default of `test_a_number_is_written_with_its_meaning`).
2. Deleted-file test: done (step 2, `test_a_deleted_file_is_written_again_with_the_defaults_in_full`). It sets the
   setting to 0.5 from a display, so that it is in `_worked_out` when the file is deleted.
3. The plan's line range for `docs/plugins.md` corrected to 66-73.
4. The spec's non-goals gained the sentence about a whole number above 2^53. It was checked against the code: a file
   holding `big: 9007199254740993` in a `number` setting opens with no problems, the value becomes
   `9007199254740992.0`, and after a `set` of another setting the file holds `big: 9007199254740992.0`.

The OverflowError for a whole number too large for a float was not touched; it is a separate item.

## Departures from the plan

- Step 1's docstring for `_line` is new (the plan did not mention one); it says when the value is shortened.
- `_short`'s docstring was re-wrapped to fit the new first words; its body is unchanged.
- No other departures.

## What the plan or spec got wrong

- The plan's line range for `docs/plugins.md` (64-73; the paragraph is 66-73), already found by the plan review and
  corrected.
- Nothing else found. The plan's line numbers for `settings.py` matched commit 5b0a06e, and every place that sets
  `values` (`__init__`, `open`, `check`, `set`, `_take`) is covered, as the spec's first risk asks.

## Records changed

- `docs/plugins.md` (one sentence), `spec/spec.md` (one non-goal), `plan/plan.md` (line range and "Changes after plan
  review 1"). No capability or taxonomy records.

## Results (commands run just now)

- `.venv/bin/pytest -q`: 1610 passed, 4 skipped. An earlier full run in this step showed 5 failures while another agent
  was partway through changing `leafpeek/host/logs.py`, `leafpeek/host/plugins.py` and their tests (not this item's
  files); the rerun passed in full.
- `.venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
- `tcw validate`: "0 errors, 0 warnings, 0 unresolved", exit 0.
