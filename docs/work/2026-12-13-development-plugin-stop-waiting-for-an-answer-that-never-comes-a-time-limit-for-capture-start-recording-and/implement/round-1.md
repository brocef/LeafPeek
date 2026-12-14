# Implement round 1: a time limit for the Development plugin's waiting states

Built 2026-12-14 on branch `build-dev`, on top of the leftovers item
(leafpeek.work/2026-12-13-task-folders-and-discard-last-small-leftovers-from-the-code-review, implement round 1, commit
39ad723), from the plan as revised after the spec review (comment of 2026-12-14T17:29:59Z). That item is at review, not yet
merged to `main`: this one is built on its branch instead of on `main`, as the orchestrator asked. Every new test was run red
before the code that makes it pass.

## What was done, step by step

1. **Answers end only their own waiting state** (plan step 1, spec decision 3). `Panel.answered`
   (leafpeek/devtools/development/tasks.py): a `report` answer closes the menu only while it is saving; a `discard` answer
   ends `Discarding…` only for the name being discarded; `started` sets `since` only for the task being recorded and only
   once; other `record` answers end the recording only for that task. Every answer is still shown, and recounts as before.
   `Menu.answered`'s docstring says it is called only while saving. Tests: `test_a_report_answer_leaves_an_open_menu_as_it_is`,
   `test_a_recording_answer_for_another_task_leaves_the_recording`, `test_a_started_answer_while_nothing_records_sets_nothing`,
   `test_a_discard_answer_for_another_result_leaves_discarding` (criteria 8 to 10).
2. **Captures waiting, per task** (plan step 2, spec decision 4). `capturing` is `dict[str, list[float]]`; `_ask_capture`
   is used by Capture and by the counted-down capture; an answer removes its task's oldest time; `_may_discard` asks
   `not self.capturing.get(self.task.id)`. Test: `test_discard_last_stays_hidden_on_each_task_with_a_capture_being_written`
   (criterion 1).
3. **The time limits** (plan step 3, spec decisions 1, 2 and 5). Constants `CAPTURE_WAIT`, `START_WAIT`,
   `RECORDING_MARGIN`, `DISCARD_WAIT`, `NO_ANSWER` beside `SHOWN`; `REPORT_ANSWER_WAIT` in menu.py beside `REPORT_DELAY`.
   `Panel.recording_until` (Start Recording + 30 s; at `started`, + the task's seconds + `max(120, seconds)`, decision B3),
   `Panel.discard_until`, `Menu.saving_until`. `Panel.tick` gives up each expired wait with its red line, the report's last
   so it is the one shown when two give up at once; `Menu.tick` returns the report's red line. The numbers in the texts come
   from the constants. Tests: `test_a_capture_with_no_answer_gives_discard_last_back_after_30_seconds`,
   `test_a_recording_that_never_starts_is_given_up_after_30_seconds`,
   `test_a_recording_is_waited_for_until_its_longest_time_and_as_long_again` (60 s: given up at 180 s, `2 minutes`; 300 s:
   at 600 s, `5 minutes`), `test_a_report_with_no_answer_is_given_up_after_60_seconds`,
   `test_a_discard_with_no_answer_is_given_up_after_60_seconds`, `test_a_late_answer_after_giving_up_is_shown_and_counted`
   (the four kinds), and the given-up discard added to `test_no_button_text_is_used_twice_in_any_state_of_the_panel`
   (criteria 2 to 7).
4. **Capability records** (plan step 4): one sentence each in
   docs/capabilities/tools/development-tasks/description.md and docs/capabilities/tools/development-reports/description.md.
5. **Documents** (plan step 5): docs/recordings.md, "Collection tasks" (the Discard Last paragraph that ends "until
   LeafPeek answers") and "Reports", "Filing one"; docs/design.md 12.5, a passage after the Report menu's paragraph.
6. **Checks**: below.

## Autonomous decisions

- **The recording-running text names the margin in minutes** (`2 minutes`, `5 minutes`), computed as `max(120, seconds) / 60`
  with `:g`, so a task whose length is not a whole number of minutes reads, say, `2.5 minutes`.
- **`_seconds` falls back to `LONGEST`** (600) for a task that is not listed. It cannot happen today (Previous and Next are
  hidden while recording, and the task list is read once per run), but a missing task must not raise inside `tick`.
- **The capture given up drops the oldest times first**, one red line per drop, the newest of them being the one shown, as
  the plan says; a task's key is removed when it has none left.
- **docs/recordings.md says an earlier run's answer "ends a wait of the current run only when it is for the same task and
  result"** rather than the plan's "changes nothing in the current one": spec decision 3 ("What remains") and criterion 7
  (accepted after the review) say a same-task answer can still end a wait early, so "changes nothing" would not be true.
  The design passage says the same and names the one case accepted.
- **The plan's `test_a_recording_is_waited_for_until_its_longest_time_and_2_minutes` is named
  `..._and_as_long_again`** and parametrized over 60 and 300 seconds, to match decision B3.
- **The menu's red line is written in menu.py** (not taken from tasks.py's `NO_ANSWER`), since tasks.py imports menu.py and
  the reverse import would be circular; both begin with the same words, and the tests check the panel's row.

## What the plan or spec got wrong

- The plan's text for docs/recordings.md ("An answer meant for an earlier run of the plugin changes nothing in the current
  one") contradicts the spec's own decision 3 and criterion 7, as above; the text was corrected rather than copied.
- The plan names the Collection tasks "opening paragraph" for the new sentence; the sentence about `Discarding <name>…` is
  in the Discard Last paragraph below it, where the new text went.
- Nothing else: the code matched the plan's names and steps.

## Records changed

`leafpeek.capabilities/tools/development-tasks` and `leafpeek.capabilities/tools/development-reports` (description.md, one
sentence each), as `capabilities.yaml` declares. No taxonomy change. docs/design.md and docs/recordings.md as in step 5.

## Rejections answered

None: this is the first round. Codex's spec review was delayed by a usage limit; no findings from it had arrived when this
round was written.

## Test results (run just now, 2026-12-14)

Full suite (`PYTHONPATH=$PWD .venv/bin/python -m pytest -q -p no:cacheprovider tests`, from the worktree): 2924 passed,
46 skipped. `leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0. `tcw validate`: 0 errors, 0 warnings.

## Waiting for a Windows session

`.venv\Scripts\pytest tests/test_development.py` on Windows (spec decision 6). Not run here; nothing in this change is
specific to one system.
