# Implement round 1

Worked on top of commit 9b108ce ("Settings files keep a number exactly as it was read"), the item this one waited for.
That commit did not move the lines this item changes: `grep -nE "\bshown\(" leafpeek/host/settings.py` printed lines
41, 92, 100 (twice), 119 and 150, as the plan says.

## What was done

### Step 1: rename the function and its calls, and pin the name with a test

- `tests/test_settings.py`: added `test_a_value_is_written_as_the_player_would_write_it` after
  `test_a_problem_names_the_file_the_setting_the_value_and_what_is_allowed`. It asserts `settings.written("red") ==
  '"red"'`, `settings.written(7) == "7"`, `settings.written(None) == "null"` and `not hasattr(settings, "shown")`.
  Run before the rename, it failed with `AttributeError` (module has no attribute `written`), as expected.
- `leafpeek/host/settings.py`: `def shown(value: Any) -> str` became `def written(value: Any) -> str` (body and
  docstring unchanged), and the five calls at :92, :100 (two), :119 and :150 now call `written`. The setting named
  `shown` (:29, :181) is unchanged.

Done-when checks, run after the change:

- `grep -rnE "def shown\(" leafpeek` printed only `leafpeek/host/logs.py:45:def shown(path: str | Path) -> str:`.
- `grep -nE "\bshown\(" leafpeek/host/settings.py` printed nothing; `grep -n "def written" leafpeek/host/settings.py`
  printed `41:def written(value: Any) -> str:`.
- `grep -rnE "(declared|settings)\.shown\b" leafpeek tests examples` printed nothing.

### Step 2: Documentation Sync

No Documentation Sync entries exist in `CLAUDE.md`. `grep -rn "shown(" docs --include=*.md`, leaving out `docs/work/`,
printed nothing, so no document names the function. No document, taxonomy or capability record changes.

### Step 3: checks (run just now, after all changes)

- `.venv/bin/pytest -q`: `1615 passed, 4 skipped in 308.13s`. This includes the unchanged message tests named in spec
  criterion 4 and the new test.
- `.venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
- `tcw validate`: `0 errors, 0 warnings, 0 unresolved`.

The full run was made while another agent had uncommitted changes in `leafpeek/host/logs.py`,
`leafpeek/host/plugins.py`, `tests/test_logs.py`, `tests/test_plugins.py` and `docs/plugins.md`; those files are not
part of this item and were not touched.

## What the plan or spec got wrong

- The spec said `settings.shown` "has 5 uses"; it has six (the definition and five calls). Corrected in
  `spec/spec.md` as plan review 1 (comment 20261209T164448Z) asked.
- The plan's step 1 heading says "its four calls"; there are five calls on four lines. The plan's text below the heading
  lists them correctly, so only the heading is loose; left as it is.

Nothing else: the line numbers, the grep checks and the test all held as planned.

## Records changed

- `spec/spec.md`: the use count wording above.
- No taxonomy or capabilities changes (`capabilities.yaml` declares none).

## Rejections answered

None; this is the first round.
