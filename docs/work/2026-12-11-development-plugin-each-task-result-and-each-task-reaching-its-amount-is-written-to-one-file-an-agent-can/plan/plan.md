# Plan: each task result, and each task reaching its amount, is written to one file an agent can watch

Four steps of code and tests, then the documents, then the checks. `.venv/bin/pytest` passes after every step. Every test
uses `tmp_path`: the `clips` fixture of tests/test_collecting.py already sets `LEAFPEEK_DATA` to it and the `collector`
fixture's folder is `tmp_path / "tasks"`, so the events file is `tmp_path / "tasks" / "events.jsonl"`. No test reads or
writes the owner's data folder; LeafPeek running for the owner is not started, stopped or signalled.

No child items and no blockers: the change is small and in one line (counting, the amount, the file, the docs).

## Step 1: counting and the amount limit move to the core

`leafpeek/host/collecting.py`:

- Add `MOST_AMOUNT = 50` beside `LONGEST`, with a comment: the most results a task may ask for.
- Move `count(results, task)` from `leafpeek/devtools/development/tasks.py:102-121` here unchanged (with its docstring), and
  `from leafpeek.frames.recording import read_entries`.

`leafpeek/devtools/development/tasks.py`:

- Delete `count` and the `read_entries` import; change the import at :17 to
  `from leafpeek.host.collecting import LONGEST, MOST_AMOUNT, TASK, count`, so `tasks.count` and the panel (:142, :233) work
  as before.
- `load` (:85): `_whole(entries, "amount", 1, 1, MOST_AMOUNT, wrong)`.

Test, in `tests/test_development.py`:

- `test_the_panel_counts_and_limits_as_the_collector_does`: `tasks.count is collecting.count` and
  `tasks.MOST_AMOUNT is collecting.MOST_AMOUNT` (spec criterion 10, second half). Fails before the change: `collecting` has
  neither name.

Done when: that test and every existing test in tests/test_development.py (its counting and `amount` 51 cases included)
pass unchanged.

## Step 2: the collector requires the amount, and the plugin sends it

`leafpeek/host/collecting.py`, `ask`: after the task id check (:98-99) and before the `seconds` check (:100-102), for
`capture` and `record`: `amount = message.get("amount")`; refused with `"amount must be a whole number from 1 to
{MOST_AMOUNT}"` unless it is an `int`, not a `bool`, from 1 to `MOST_AMOUNT`. `stop` is not checked for it.

`leafpeek/devtools/development/tasks.py`, `Panel.start` (:197), `Panel.capture` (:209) and `Panel.tick` (:219): each
`collect` gains `"amount": self.task.amount`. `Panel.stop` (:201) and main.py:38 do not change.

`tests/plugins/collector/main.py`: both `collect` messages gain `"amount": 1`.
`tests/test_plugins.py`: `test_a_plugin_allowed_to_collect_is_answered_and_told_the_tasks_folder` compares those exact
messages, so its expectation gains `"amount": 1` (missed by the plan; added in implement round 1).

Tests:

- tests/test_collecting.py: the `ask` helper adds `amount=1` for `capture` and `record` when the test gives none
  (`message.setdefault("amount", 1)` when `message.get("kind") in ("capture", "record")`), so every existing test keeps
  asking a valid request. New `test_an_amount_that_is_not_one_to_fifty_is_refused`, parametrized over missing (calls
  `collector.ask` directly, without the helper), `0`, `51`, `True`, `"2"`, for both `capture` and `record`: answered
  `refused` with the text above, and `tmp_path / "tasks" / "t"` does not exist (spec criterion 6, second sentence). Fails
  before the change: the request is taken.
- tests/test_development.py:184, :193, :212: the expected messages gain `"amount": 5` / `"amount": 1` as the task files in
  those tests say; :218 (`stop`) stays without it. Together they are spec criterion 10, first half, and fail before the
  plugin change.

Done when: the tests pass.

## Step 3: the events file (the riskiest change)

`leafpeek/host/collecting.py`:

- `EVENTS = "events.jsonl"`, `LONGEST_TEXT = 300`.
- `TaskCollector.__init__`: `self.events = folder / EVENTS`, `self._lock = threading.Lock()`, `self._counted: dict[str, int] =
  {}`, `self._unwritten = False` (a write has failed and none has worked since).
- `_line(fields: dict) -> None`: under no lock of its own (callers hold `self._lock`). In one `try`: makes `self.folder`
  (`mkdir(parents=True, exist_ok=True)`), builds the bytes `(json.dumps({"time": datetime.now().astimezone().isoformat(timespec="seconds"), **fields}, ensure_ascii=True) + "\n").encode("ascii")`,
  `fd = os.open(self.events, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)`, one `os.write`, `os.close` in a `finally`;
  a short write raises `OSError("only N of M bytes were written")`. On success sets `self._unwritten = False`. On any
  `Exception`: if not `self._unwritten`, `log.warning("the task events file %s could not be written: %s", self.events,
  error)`; sets `self._unwritten = True`; never raises.
- `_note(task, kind, status, name, text, amount) -> None`: never raises (`try`/`except Exception: log.exception(...)`); under
  `self._lock`: `after = count(self.folder, task)`; `folder = self.folder / task / name` if `name` and that folder is a
  directory, else `""`; writes the result line with the fields in the spec's order (`text` cut to `LONGEST_TEXT` letters with
  `…` when longer); then, when `status in ("saved", "failed")` and `amount` is a whole number and
  `self._counted.get(task, after) < amount <= after`, the complete line; then, for `saved` and `failed`,
  `self._counted[task] = after`.
- `ask`:
  - after the amount check passes, under `self._lock`: `self._counted.setdefault(task, count(self.folder, task))`, before
    `next_name` and `_keep`, so a result started for this request is not yet counted;
  - `tell` calls `self._note(...)` first, then `answer(...)` as today, when `kind in ("capture", "record")`, the task id
    passed its check, and `status in ("saved", "failed", "refused")`. The `amount` passed is the request's when it passed
    its check, else `None`. A boolean `valid` set once the task id passes decides whether a line is written, so a bad id or
    kind writes none.
  - Imports: `json`, `os`, `threading`, `from datetime import datetime`.

Tests, in tests/test_collecting.py (a helper `events(tmp_path)` returns the parsed lines of `tmp_path / "tasks" /
"events.jsonl"`, `[]` when there is none; captures are waited for with the existing `wait`):

- `test_a_saved_capture_writes_one_result_line` (criterion 1).
- `test_reaching_the_amount_writes_complete_once` (criterion 2: three captures with `amount` 2; lines are result, result,
  complete, result).
- `test_a_new_collector_writes_complete_only_if_the_count_had_not_reached_the_amount`, parametrized over 1 and 2 results
  already made by a first collector (criterion 3: a second `TaskCollector(clips, tmp_path / "tasks")` asked one more
  capture).
- `test_two_captures_in_flight_together_write_one_complete` (criterion 4: hold both writes with a `threading.Event` in a
  patched `RecordingWriter.frame`, as tests/test_clips.py:246-263 holds a write; ask twice; release; one `complete`).
- `test_a_recording_writes_its_result_line_and_none_for_started` and `test_a_stop_with_nothing_recording_writes_no_line`
  (criterion 5).
- `test_a_refused_capture_writes_a_refused_line_with_no_name_or_folder` (no picture yet: a `Clips` that has not run;
  criterion 6), `test_a_request_refused_for_its_amount_writes_amount_null` and
  `test_a_request_with_a_bad_task_id_writes_no_line` (criterion 6).
- `test_a_recording_that_fails_part_way_names_its_kept_folder` (patch `RecordingWriter.frame` to call the real one the
  first time and raise `OSError` from the second call on, as tests/test_clips.py:109-113 raises on every call; `status`
  `failed`, `folder` set, `count` 1, since one picture was written) and
  `test_a_failed_capture_writes_failed_with_no_folder` (criterion 7).
- `test_a_capture_is_saved_when_the_events_file_cannot_be_written` (criterion 8: `events.jsonl` made as a folder first; two
  captures answer `saved` and exist; `caplog` has the warning exactly once).
- `test_the_events_file_is_only_appended_to` (criterion 9: a line written first stays first) and
  `test_lines_written_from_two_threads_are_all_whole` (criterion 9: two threads each call `_note` 50 times for a
  `refused` result under the real lock; 100 lines, each `json.loads` cleanly).
- `test_a_text_longer_than_three_hundred_letters_is_cut` (`_note` with a 1,000-letter text: the line's `text` is 300
  letters ending in `…`).

Two existing tests asserted that a refusal leaves no `tasks/` folder at all (`test_a_refused_request_makes_no_folder`,
`test_seconds_outside_one_to_six_hundred_are_refused`); since the refusal's line now makes `tasks/events.jsonl`, they assert
instead that `tasks/` holds only that file (missed by the plan; changed in implement round 1).

Each fails before the change, since no file is written. Done when: they pass, with every existing test in
tests/test_collecting.py, tests/test_plugins.py, tests/test_host.py, tests/test_run.py and tests/test_development.py.

## Step 4: the capability record

`docs/capabilities/tools/development-tasks/description.md`: add the spec's sentence ("Each result saved, failed or refused,
and each task reaching its amount, is added as one line to `tasks/events.jsonl` in the data folder, which an agent can watch
to process results as they arrive."). Done when `tcw validate` is clean.

## Step 5: Documentation Sync

AGENTS.md has no Documentation Sync entries and the project declares no `work.documentation`; the standing rules are "keep
docs/design.md up to date when a decision changes" and "keep the taxonomy and capabilities up to date" (step 4). These fire:

- `docs/recordings.md`, "Collection tasks": a new part 5, "Watching for results", after "What may enter the repository",
  with the spec's "What an agent does" text: the `tail -n 0 -F` watch, the loop for tools that wake only when a command ends,
  reading missed lines, the table of the line's fields, and what to do on `saved`, `failed`, `refused` and `complete`. In
  "How it works inside" (:110-112), `collect` gains `amount` (1 to 50, for `capture` and `record`), and one sentence: the
  collector also adds each result, and each task reaching its amount, to `tasks/events.jsonl`.
- `docs/design.md` 12.5 (:1230-1232): `collect` names `amount`; one sentence on `tasks/events.jsonl` (appended by the
  collector, one line per result and one per task reaching its amount, so agents can watch it). 14.2, in the paragraph on task
  results (:1472-1474): `events.jsonl` sits in `tasks/` beside the task folders and is only appended to.
- `AGENTS.md` (:29-30): the sentence gains "and watch `tasks/events.jsonl` in the data folder to process each result as it
  arrives (docs/recordings.md, "Watching for results")".

Done when: `grep -n "events.jsonl" docs/recordings.md docs/design.md AGENTS.md` finds each, and `grep -n "Watching for
results" docs/recordings.md AGENTS.md` finds both (criterion 11).

## Step 6: checks

`.venv/bin/pytest`, `.venv/bin/leafpeek check-rules leafpeek/` (exit 0) and `tcw validate` (clean). Done when all three pass
(criterion 12).

## Verification beyond the tests

- **Two copies of LeafPeek appending at once** is covered only by threads in one process (step 3); that `O_APPEND` keeps
  separate processes' lines whole is the operating system's promise, not tested here.
- **The watch commands** in docs/recordings.md: run the `tail -n 0 -F` command and the loop against a file in the scratch
  folder, appending lines with `echo >>`, and confirm the first prints each new line and the loop ends after the first new
  line and prints it. Not against `~/LeafPeekData`.
- **The game** (QA plan scenarios 1 to 6), by the owner at the end, with the other QA.

## Traceability

| Spec criterion | Step |
|---|---|
| 1-9 | 3 (6, second sentence, in 2) |
| 10 | 1, 2 |
| 11 | 5 |
| 12 | 6 |
