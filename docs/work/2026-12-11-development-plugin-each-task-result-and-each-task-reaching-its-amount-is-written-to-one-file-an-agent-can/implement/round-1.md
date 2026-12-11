# Implement round 1

Answers no rejection: this is the first round. The plan review (comment 2026-12-11T14:19:07Z) accepted the plan with no edits.

## What was done, step by step

1. **Counting and the amount limit move to the core.** `count` moved unchanged from
   `leafpeek/devtools/development/tasks.py` to `leafpeek/host/collecting.py`, with `MOST_AMOUNT = 50`; tasks.py imports
   `LONGEST, MOST_AMOUNT, TASK, count` from there, uses `MOST_AMOUNT` for `amount`, and lost its now unused `re` and
   `read_entries` imports. New test `test_the_panel_counts_and_limits_as_the_collector_does` failed first
   (`AttributeError`), then passed.
2. **The amount is required and sent.** The collector refuses a `capture` or `record` whose `amount` is missing, a bool, not a
   whole number, or outside 1 to 50 ("amount must be a whole number from 1 to 50"), checked after the task id and before
   `seconds`; `stop` is not checked. The panel's `start`, `capture` and `tick` send `"amount": self.task.amount`. The test
   plugin `tests/plugins/collector/main.py` sends `"amount": 1`. The `ask` helper in tests/test_collecting.py adds `amount`
   1 when a test gives none. Failing first: the three panel tests in tests/test_development.py and the ten cases of
   `test_an_amount_that_is_not_one_to_fifty_is_refused` (13 failed), then passed.
3. **The events file.** In `TaskCollector`: `EVENTS`, `LONGEST_TEXT`, a lock, `_counted`, `_unwritten`; `_line` (makes the
   folder, one `os.open(..., O_WRONLY | O_APPEND | O_CREAT)`, one `os.write`, close; a short write is an error; any error is
   warned about once until a line is written again, never raised); `_note` (under the lock: reads the count, writes the
   result line with the spec's fields in order, the `text` cut to 300 letters with `…`, then `complete` when
   `_counted[task] < amount <= after` for `saved`/`failed`, then records the count); `ask` sets `_counted` for a task the
   first time it is asked for, before the result's name and folder are made, and `tell` writes the line before answering,
   only once the kind and task id passed their checks and never for `stop` or `started`. 16 new tests in
   tests/test_collecting.py (spec criteria 1-9 and the text limit): 14 failed first; the two "writes no line" guards
   (stop, bad id or kind) passed before the change, as they check that nothing is written, so I broke the guard (`if True:`
   in `tell`) and watched all three of their cases fail, then restored it.
4. **Capability record.** `docs/capabilities/tools/development-tasks/description.md` gained the spec's sentence.
5. **Documentation Sync.** AGENTS.md declares no Documentation Sync entries and the project no `work.documentation`; the
   standing rules (keep design.md and the records current) fired: docs/recordings.md gained step 5 "Watching for results"
   (the `tail -n 0 -F` watch, the loop, reading missed lines, the fields of both lines, what to do on each) and `amount` and
   the events file in "How it works inside"; design.md 12.5 names `amount` and the events file (decided 2026-12-11), 14.2
   says `events.jsonl` sits beside the task folders and is only appended to; AGENTS.md's collection task rule names
   `tasks/events.jsonl` and "Watching for results". `grep` finds each (criterion 11).
6. **Watch commands checked** against a file in the scratch folder (never `~/LeafPeekData`): `tail -n 0 -F` started before
   the file existed and printed both lines appended with `echo >>`; the loop (with `sleep 1`) ended after the first new line
   and printed only it.

## Test result (run just now)

- `.venv/bin/pytest -q`: 1966 passed, 4 skipped in 313.59s.
- `.venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.

## What the plan or spec got wrong

- **A test the plan missed.** The spec said the test plugin's tests "pass either way" after it gains `amount`; but
  `tests/test_plugins.py::test_a_plugin_allowed_to_collect_is_answered_and_told_the_tasks_folder` compares the exact messages
  and failed. Its expectation gained `"amount": 1`. Spec (Sweep) and plan (step 2) corrected.
- **Two existing tests contradicted the design.** `test_a_refused_request_makes_no_folder` and
  `test_seconds_outside_one_to_six_hundred_are_refused` asserted that a refusal leaves no `tasks/` folder at all. The spec makes
  that folder for the refusal's line, so they now assert that `tasks/` holds only `events.jsonl` (the task's own folder is
  still never made). Plan (step 3) corrected.
- **Not a plan error, but a small effect to know of:** when a refused request was the first ever, `_keep`'s undo removes the
  `tasks/` folder it made, and the refusal's line then makes it again. If another thread wrote a line between the two, the
  undo's `rmdir` fails and logs its existing warning ("could not be put back"); the folder simply stays. Harmless, not changed.

## Records changed

- Capabilities: `leafpeek.capabilities/tools/development-tasks` (description), as capabilities.yaml declares.
- Taxonomy: none, as declared.
- This item's spec.md and plan.md (the two corrections above).

## Files

leafpeek/host/collecting.py, leafpeek/devtools/development/tasks.py, tests/test_collecting.py, tests/test_development.py,
tests/test_plugins.py, tests/plugins/collector/main.py, docs/recordings.md, docs/design.md, AGENTS.md,
docs/capabilities/tools/development-tasks/description.md.
