# Plan: a whole number too large for a float is refused as not fitting, instead of crashing

Follows the spec (`../spec/spec.md`); criteria are numbered as there. Every step changes only
`leafpeek/host/settings.py`, `tests/test_settings.py` and `tests/test_host_settings.py` (and the documents of step 4), so
this item can be built at the same time as the plugins item "end a plugin's program when the host fails to finish
starting it", which changes only `leafpeek/host/plugins.py` and `tests/test_plugins.py` in code. Both touch
`docs/plugins.md`, in different sections (this one lines 70-84, that one line 126); whoever commits second rebases over
the first. Neither blocks the other.

Every test lives in `tmp_path` or makes no file at all: the guard in `tests/conftest.py` refuses any write in the home
folder outside the repository. `make` in `tests/test_host_settings.py` already puts the LeafPeek folder in
`tmp_path / "player"`.

For each new test, the implementer runs it once before changing the code and records in the implement round that it
failed, and how (`OverflowError`, `ValueError`, or a failed assertion). A test that passes before the change is wrong.

`BIG = 10**400` is a module constant in each of the two test files.

## Step 1. A `number` setting refuses a whole number too large for a float (criteria 1, 4, 5, 6, 7)

`leafpeek/host/settings.py`:
- Add, next to `_number` (`:46`), `_float(value: int | float) -> float | None`: `float(value)` when it does not raise
  `OverflowError` and the result is finite; otherwise `None`. Docstring in plain words: a whole number may be too large
  for a float, and turning it into one then fails.
- `Setting.fit`, the `number` branch (`:70-73`): refuse when `type(value) not in (int, float)` (as now) or when
  `_float(value)` is `None`; otherwise `value = _float(value)` (compute it once). The `integer`, `boolean` and `text`
  branches and the limit comparison (`:74-75`) are unchanged.

`tests/test_settings.py` (new tests beside `test_values_that_do_not_fit`, `:77-79`, and the file tests):
- `test_a_number_too_large_for_a_float_does_not_fit` (criterion 1): `setting("scale").fit(BIG)` and `fit(-BIG)` are
  `(False, None)`; a `Setting("big", "number", 1.0, "Big.")` with no limits gives `fit(10**300) == (True, 1e300)` with a
  `float`. Fails today with `OverflowError`.
- `test_a_number_too_large_for_a_float_in_a_file_gives_the_default` (criterion 4): `plugin_file(tmp_path)`, `write(file,
  f"scale: {BIG}\n")`, `file.open()` equals `[f"settings/plugins/tester.yaml: scale must be a number of at least 0.5, not
  {BIG}; using 1.5"]` and `file.values["scale"] == 1.5`. Fails today with `OverflowError`.
- `test_a_number_too_large_for_a_float_while_running_keeps_the_host_going` (criterion 5): open the file, then write the
  file's own text with `scale: 1.5` replaced by `scale: {BIG}`; with `Clock`, `check` at `+1` returns `({}, [])` (first
  look) and at `+2` returns `({}, [<the problem of criterion 4>])`; `file.values["scale"] == 1.5`. Fails today with
  `OverflowError` at the second check.

`tests/test_host_settings.py` (beside `test_bad_values_give_their_defaults_and_are_reported`, `:161`):
- `test_a_number_too_large_for_a_float_in_the_core_s_file_does_not_stop_the_host` (criterion 6, the reproduction):
  `write(tmp_path, "core", f"text_size: {BIG}\n")`, `host = make(tmp_path, local=True)`; `host.view()["settings"]
  ["text_size"] == 1.0` and `f"settings/core.yaml: text_size must be a number from 0.6 to 2.5, not {BIG}; using 1.0"` is
  in `host.view()["notice"]`. The host is not started. Fails today: `make` raises `OverflowError`.
- `test_a_number_too_large_for_a_float_from_a_display_is_refused` (criterion 7): `host = make(tmp_path, "settings")`;
  `with pytest.raises(ValueError): host.send({"type": "setting", "owner": "settings", "name": "scale", "value": BIG})`.
  The host is not started (`send` checks before it queues). Fails today: `OverflowError` is not a `ValueError`.

Done when: these five tests pass, and `.venv/bin/pytest tests/test_settings.py tests/test_host_settings.py` passes.

## Step 2. A declaration's limits: no float for an `integer`, and a `number`'s must fit a float (criteria 2, 3)

`leafpeek/host/settings.py`, `_declaration` (`:130-137`): replace the one test at `:135` by two:
- `integer`: refuse when `type(value) is not int` (message unchanged: `its {limit} must be a whole number`).
- `number`: refuse when `type(value) not in (int, float)` or `_float(value)` is `None` (message unchanged:
  `its {limit} must be a number`).
The limit is still stored as written (`limits[limit] = value`). Nothing else in `_declaration` changes; a `number` default
that is too large is already refused through `fit` at `:148`, now that step 1 makes `fit` return `(False, None)`.

`tests/test_settings.py`:
- `test_a_number_s_default_or_limit_too_large_for_a_float_leaves_out_only_that_setting` (criterion 2), parametrized over
  `({"default": BIG}, "its default")`, `({"minimum": -BIG}, "its minimum must be a number")` and
  `({"maximum": BIG}, "its maximum must be a number")`: `declared({**GOOD, "scale": {**GOOD["scale"], **change}})` gives
  names `["shown_rows", "enabled", "greeting"]` and one problem containing `tester`, `scale` and the text. The `default`
  case already passes after step 1 (it is refused through `fit`); before step 1 it fails with `OverflowError`. The two
  limit cases fail today with `OverflowError`.
- `test_a_whole_number_setting_may_have_any_whole_number_as_a_limit` (criterion 3): `declared({"many": {"type":
  "integer", "default": 1, "minimum": 1, "maximum": BIG, "description": "Many."}})` is `(["many"], [])`; the setting's
  `allowed()` is `f"a whole number from 1 to {BIG}"` and its `fit(BIG)` is `(True, BIG)`. Fails today with
  `OverflowError`.

Done when: both pass, with every earlier test in the two files.

## Step 3. A value YAML cannot build makes the file one that cannot be read (criterion 8; spec open question 2)

`leafpeek/host/settings.py`, `parse` (`:226-231`): after the `except yaml.YAMLError` clause, add `except ValueError as
error: return None, f"it has a value that cannot be read ({error})"`. A comment says why: PyYAML builds dates and whole
numbers with Python calls that raise `ValueError` (an impossible date such as 2024-02-30; more than 4300 digits), which is
not a `YAMLError`.

`tests/test_settings.py`, `test_a_value_yaml_cannot_build_makes_the_file_unreadable`, parametrized over
`"lookback_days: 2024-02-30\n"` and `"lookback_days: 1" + "0" * 4301 + "\n"`:
- `settings.parse(text.encode())` gives `None` and a reason starting with `it has a value that cannot be read (`;
- a `plugin_file(tmp_path)` holding that text: `open()` gives one problem that starts with
  `settings/plugins/tester.yaml cannot be read: it has a value that cannot be read (` and ends with `; using the
  defaults`; `file.values` equals the defaults (the dict of `test_a_missing_file_is_written_with_the_defaults`, `:179`);
- `settings.read_values(file.path) == {}`.
Fails today: `parse` raises `ValueError`.

If the owner or the orchestrator answers no to the spec's open question 2, skip this step and file the `parse` defect as
its own item with the `tcw:work-create` skill.

Done when: it passes, with every earlier test.

## Step 4. Documentation Sync

The project declares no Documentation Sync entries (`tcw work docs` says none; neither `CLAUDE.md` nor `AGENTS.md` has the
section). No capability record changes (`capabilities.yaml` declares none). Two sentences of `docs/plugins.md` describe
what this item makes true, and are brought up to date in one block:
- In the "Declaring" table (`docs/plugins.md:84`), the `minimum`, `maximum` row: add "a `number`'s must be within about
  ±1.8 × 10^308, the range of a float".
- In the paragraph above it (`:70-71`), after "a file it cannot read keeps the values it had": add "(a YAML mistake, or a
  value YAML cannot build, such as the date `2024-02-30`)".
- `docs/design.md:1197` already says "a damaged file or a value it cannot use is reported and never stops it": no change.

Then `.venv/bin/pytest` passes, `.venv/bin/leafpeek check-rules leafpeek/` exits 0, and `tcw validate` is clean
(criterion 9).

## Verification (what the tests cannot check)

- The QA plan's scenarios 1 to 3 start the real overlay with a throwaway `LEAFPEEK_DATA` folder; the tests reach the
  same code through `Host` without a game window. Nothing here needs the game.
- The web page's 400 answer and a remote display's `E` message for criterion 7 are not tested end to end; they follow
  from `send` raising `ValueError`, which both callers already catch (`web_page.py:101-103`, `process.py:98-99`).
