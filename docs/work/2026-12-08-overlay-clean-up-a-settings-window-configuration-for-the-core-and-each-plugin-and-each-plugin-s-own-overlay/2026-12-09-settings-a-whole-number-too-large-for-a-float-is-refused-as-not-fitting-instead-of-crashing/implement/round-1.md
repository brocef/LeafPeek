# Implement round 1: a whole number too large for a float is refused as not fitting

## What was done

Each step's new tests were written and run before its code; how each failed is given with the step.

1. **Step 1, `fit`** (criteria 1, 4, 5, 6, 7). Added `BIG = 10**400` to `tests/test_settings.py` and
   `tests/test_host_settings.py`, and five tests:
   `test_a_number_too_large_for_a_float_does_not_fit`, `test_a_number_too_large_for_a_float_in_a_file_gives_the_default`,
   `test_a_number_too_large_for_a_float_while_running_keeps_the_host_going` (in `test_settings.py`), and
   `test_a_number_too_large_for_a_float_in_the_core_s_file_does_not_stop_the_host`,
   `test_a_number_too_large_for_a_float_from_a_display_is_refused` (in `test_host_settings.py`). Before the code all five
   failed with `OverflowError: int too large to convert to float` at `settings.py:70`; the while-running test failed at
   its second check, as the plan said. Then added `_float(value)` beside `_number` in `leafpeek/host/settings.py` (a
   finite float, or `None` when `float()` raises `OverflowError` or gives infinity or "not a number"), and the `number`
   branch of `Setting.fit` now refuses when `_float` gives `None` and otherwise uses its result (computed once). The five
   passed, with the rest of both files (100 passed).
2. **Step 2, `_declaration`'s limits** (criteria 2, 3). Added
   `test_a_number_s_default_or_limit_too_large_for_a_float_leaves_out_only_that_setting` (three cases) and
   `test_a_whole_number_setting_may_have_any_whole_number_as_a_limit`. After step 1, the minimum, maximum and
   integer-limit tests failed with `OverflowError`; the `default` case already passed, as plan review 1 said it would, so
   it was run once against the committed `settings.py` (step 1 taken out, then put back), where it failed with
   `OverflowError`. Then the one limit check became two: an `integer`'s limit is checked by its type alone (no float is
   made), a `number`'s must be an `int` or `float` for which `_float` is not `None`. Messages are unchanged; the limit is
   still kept as written. 104 passed in both files.
3. **Step 3, `parse`** (criterion 8). Added `test_a_value_yaml_cannot_build_makes_the_file_unreadable`, over
   `lookback_days: 2024-02-30` and `lookback_days: 1` followed by 4301 zeros. Before the code both failed with
   `ValueError` (`day 30 must be in range 1..29 for month 2 in year 2024`; `Exceeds the limit (4300 digits) for integer
   string conversion`). Then `parse` gained `except ValueError` after the `YAMLError` clause, returning `None` and
   `it has a value that cannot be read (…)`, with a comment saying why. 106 passed in both files.
4. **Step 4, documents.** `docs/plugins.md`: the settings paragraph now says a file it cannot read is "a YAML mistake,
   or a value YAML cannot build, such as the date `2024-02-30`"; the `minimum`, `maximum` row says a `number`'s must be
   within about ±1.8 × 10^308, the range of a float. Nothing else in that file was touched. The project declares no
   Documentation Sync entries (`tcw work docs`; neither `CLAUDE.md` nor `AGENTS.md` has the section), so there was
   nothing more to evaluate. `docs/design.md` needs no change.

## Test result

Run just now, after every step:

- `.venv/bin/pytest -q`: 1651 passed, 4 skipped in 335 s. The working tree also holds the plugins item's changes
  to `tests/test_plugins.py` (another agent, built at the same time); they pass too.
- `.venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.

## What the plan or spec got wrong

- Nothing the code disproved. Every test failed before its step in the way the plan predicted, and every caller
  handled the new results without change, as the spec's Design said (`host.py`, `web_page.py`, `process.py` untouched).
- One wording point, already raised by plan review 1: criterion 2's `default` case cannot fail before step 2, only
  before step 1, because it is refused through `fit`. The plan already said so in step 2; this round recorded that
  failure against the committed code.
- Small: the 4301-zero number in criterion 8 has 4302 digits (Python's message says so); it is over the 4300 limit
  either way, so the criterion holds.

## Records changed

- None. `capabilities.yaml` declares no capability or taxonomy change, and none was needed: `host/settings` already
  promises that a value it cannot use is reported and never stops LeafPeek.

## Rejections answered

- None; this is the first round.
