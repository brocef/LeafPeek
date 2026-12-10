# Implement round 1: a huge number in overlay.json, or lists nested too deep in a file LeafPeek reads

The first implement round; there is no earlier rejection. It answers plan review 1 (comment `20261210T145708Z`): both of
its edits are made, and recorded in the plan under "Changes after plan review 1".

## What was done, step by step

Each new test was run before the code it covers, and failed as shown; the only exception is criterion 3's guard, as the
plan says.

**Step 1, overlay.json (criteria 8, 9).** `leafpeek/host/screen.py`: `old_values` also catches `RecursionError`;
`Screen._read` also catches `OverflowError` and `RecursionError`, with the comment saying why. Tests: two texts added to
`test_a_damaged_file_of_places_is_ignored` in `tests/test_host.py`, with an `ids=` list of 8 entries (plan review edit 2);
`test_a_damaged_overlay_json_gives_no_first_values` in `tests/test_run.py`. Before: `OverflowError` (huge place),
`RecursionError` (too deep), `RecursionError` (`old_values`).

**Step 2, settings files and declarations (criteria 1-7).** `leafpeek/host/settings.py`:
- `DEEPEST = 100`, with the reason.
- `_shape(value)`, after `_too_long`. It walks without calling itself, with a stack of `[container, iterator over what it
  holds, deepest so far]`. `finished` maps the id of each container already walked to `(container, depth)`, so it keeps
  a reference and the id cannot be given to another object during the walk. `walking` holds the ids of the containers on
  the way down, and each of those is held by a stack frame. A dictionary's children come from `[*keys, *values]`, a
  temporary list that is only iterated and never remembered; no `.items()` pair is ever made. A finished container is
  never walked again: its depth is added to the stack's length and checked against `DEEPEST`. A container met while
  still on the way down holds itself.
- `parse` catches `RecursionError`, giving the too-deep reason, and then refuses a file for which `_shape` gives a
  reason, after `_too_long`. `_declaration` raises `ValueError(f"it holds {reason}")` after its `_too_long` check.

Tests in `tests/test_settings.py` (criteria 1-5, 7) and `tests/test_host_settings.py` (criterion 6). Before:
- criterion 1: assertion (101 deep, mappings, alias chain), `RecursionError` (5,000 deep);
- criterion 2: assertion;
- criterion 3: passed (the guard);
- criterion 4: assertion (all three, see below);
- criterion 5: assertion (`({}, [])`);
- criterion 7: assertion (quoting the list), `RecursionError` (60,000 deep), assertion ("Circular reference detected");
- criterion 6: `RecursionError` (too deep), `ValueError: Circular reference detected` (holds itself).

Also checked by hand (not kept as tests): a 98-step alias chain (100 deep) reads and a 99-step chain is refused. A list
98 deep is accepted when shared one or two levels further down and refused at three. 10,000 short dictionaries in a list
are walked without a false "holds itself".

**Step 3, the items seen (criterion 10).** `leafpeek/tables/seen.py` also catches `RecursionError`.
`test_a_list_nested_too_deep_is_kept_and_a_new_one_begun`. Before: `RecursionError`.

**Step 4, the Progression Tracker (criterion 11).** `Tracker.open` also catches `RecursionError`.
`test_a_kept_session_nested_too_deep_is_ignored`. Before: `RecursionError`.

**Step 5, documentation.** The two sentences of `docs/plugins.md` read as the plan gives them. The project declares no
Documentation Sync entries (`tcw work docs`: none), so there was nothing else to check.

**Plan verification (stack depth when the host writes).** A script in the scratchpad (`rdimpl/deep_write.py`, writing
only under the scratchpad) started a host with `local=True` and `settings/core.yaml` holding `extra:` nested 99 lists
deep (100 with the top mapping), then sent a core `setting` change. The host's thread wrote the file: `text_size: 1.5`
was there, `extra` was read back unchanged, and there was no notice.

## Test results, run just now

- `.venv/bin/pytest -q`: 1739 passed, 4 skipped in 356 s.
- `.venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.

## What the plan or spec got wrong

1. (Plan review 1.) The spec's depth figures for the JSON reader are for Python 3.14; 3.11 stops at about 1,000. The
   spec now names the version (Problem item 2, Risks). The tests are unchanged, because 200,000 brackets fail with
   either version.
2. (Plan review 1.) Step 1's `ids=` list needs 8 entries; the plan now says so.
3. Criterion 2 written as `parse(...) == (None, TOO_DEEP)` never finished before the change. The plain comparison is
   quick, but when the pair differs pytest tries to describe the whole repeated-alias mapping. The run was stopped after
   two minutes. The test now compares `found`, `why` and the time one at a time, and fails before the change at once.
4. The plan expected criterion 4's third text to fail with `ValueError` before the change. It fails at the test's first
   assertion instead, because `parse` reads it. The `ValueError` it names shows in criterion 6's second case.

Both new findings are recorded in the plan under "Changes after plan review 1".

## Records changed

No capability or taxonomy records (`capabilities.yaml` declares none, as the spec says). Changed: `docs/plugins.md` (two
sentences), and the spec and plan of this item as above.

## Not touched

The player-shop files that another agent is changing. No test failed in them.
