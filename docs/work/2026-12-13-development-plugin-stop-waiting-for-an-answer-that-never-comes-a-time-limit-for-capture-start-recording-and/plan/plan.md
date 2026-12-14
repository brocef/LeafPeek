# Plan: a time limit for the Development plugin's waiting states

Written 2026-12-14 with the spec. Four steps of code and tests, then the capability records, the documents and the checks.
`.venv/bin/pytest` passes after every step. All tests are in `tests/test_development.py`, drive the panel's clock by hand
(`panel.tick(now)`, `panel.rows(now)`, `panel.answered(message, now)`, as the countdown tests do), and write only in
`tmp_path`; none reads or writes `~/LeafPeekData`. No new Python file; nothing is specific to one system, so nothing goes in
`leafpeek/platform/`.

**Order with the other item.** This item is blocked by
leafpeek.work/2026-12-13-task-folders-and-discard-last-small-leftovers-from-the-code-review, which lands first. Implementation
starts from `main` after that merge, so the two never edit `tasks.py` at the same time. That item changes `tasks.py` only at
the import line and the leftover count in `Panel.__init__`, which this plan does not touch; if its line numbers have moved,
find the places below by name.

No child items.

## Step 1: answers end only their own waiting state (tasks.py, menu.py)

Spec decision 3. Done first, since the time limits rely on late answers changing nothing.

`leafpeek/devtools/development/menu.py`: `Menu.answered` does the same as now in this step; its docstring says it is called
only while saving. (Step 3 adds one field that it also clears, `saving_until`.)

`leafpeek/devtools/development/tasks.py`, `Panel.answered` (:310-336):

- `report`: call `self.menu.answered()` only when `self.menu.level == "saving"`; set `self.answer` either way.
- `discard`: `self.discarding = None` only when `status in ("discarded", "refused", "failed")` and `message.get("name") ==
  self.discarding`.
- `record` `started`: `self.since = now` only when `task == self.recording and self.since is None`.
- other `record`: `self.recording, self.since = None, None` only when `task == self.recording`.
- `capture`: unchanged in this step (step 2 changes it).

Tests: `test_a_report_answer_leaves_an_open_menu_as_it_is` (menu at "kinds", and at "counting" with its due time; the answer
is shown, level and due unchanged; criterion 8); `test_a_recording_answer_for_another_task_leaves_the_recording` and
`test_a_started_answer_while_nothing_records_sets_nothing` (criterion 9); `test_a_discard_answer_for_another_result_leaves_discarding`
(criterion 10). `test_a_late_discard_answer_changes_no_state` (:656) and every other existing test still pass.

## Step 2: captures waiting, per task (tasks.py)

Spec decision 4 (the moved leftover).

- `__init__` (:181): `self.capturing: dict[str, list[float]] = {}  # per task, when each capture not yet answered was asked
  for, oldest first`.
- A helper `_ask_capture(self) -> None` used by `capture()` (:295-296) and the counted-down capture in `tick()` (:305-308):
  `self.capturing.setdefault(self.task.id, []).append(self.now)` and the `send` as now.
- `answered`, `capture` with `status in ("saved", "failed", "refused")`: when `self.capturing.get(task)`, `pop(0)`, and
  delete the key when the list is empty.
- `_may_discard` (:247): `and not self.capturing.get(self.task.id)`.

Test: `test_discard_last_stays_hidden_on_each_task_with_a_capture_being_written` (two capture tasks, no delay: capture A,
Next, capture B, Previous: no Discard Last on A or B; A's `saved` gives A Discard Last while B has none; criterion 1).

## Step 3: the time limits (tasks.py, menu.py)

Spec decisions 1, 2 and 5.

`leafpeek/devtools/development/tasks.py`, beside `SHOWN`:

```python
CAPTURE_WAIT = 30.0  # seconds a capture's answer is waited for
START_WAIT = 30.0  # seconds from Start Recording to the host's `started`
RECORDING_MARGIN = 120.0  # at least this many seconds after a recording's longest time its `saved` is waited for
DISCARD_WAIT = 60.0  # seconds a discard's answer is waited for
NO_ANSWER = "No answer from LeafPeek"  # how each red line of giving up begins
```

- `__init__`: `self.recording_until: float | None = None` and `self.discard_until: float | None = None`.
- `start()` (:280-283): `self.recording_until = self.now + START_WAIT`.
- `answered`, `record` `started` (as matched in step 1): `self.recording_until = now + seconds + max(RECORDING_MARGIN, seconds)`, where
  `seconds` is the `seconds` of the task whose id is `self.recording` (`next(t.seconds for t in self.tasks if t.id ==
  self.recording)`; the task is always listed, since Previous and Next are hidden while recording).
- Everywhere `recording` is cleared, `recording_until` is cleared too; everywhere `discarding` is cleared, `discard_until`.
- `discard()` (:261-265): `self.discard_until = self.now + DISCARD_WAIT`.
- `tick(now)` (:301-308), after the existing work, in this order, each setting `self.answer = (text, RED, now)`:
  1. for each task in `capturing`, drop each time `<= now - CAPTURE_WAIT`; per drop, the text
     `f"{NO_ANSWER} about the capture for {task} after 30 seconds; check the core's log"`; delete empty keys.
  2. when `self.recording is not None and self.recording_until is not None and now >= self.recording_until`: clear the
     three fields; the text is `f"{NO_ANSWER} after 30 seconds: the recording may not have started; check the core's log,
     then try again"` when `since` was None, otherwise `f"{NO_ANSWER} about the recording for {task} {m} minutes after its
     longest time; it may still be being saved, so check the core's log"`, with `m` the margin, `max(RECORDING_MARGIN,
     seconds)`, in minutes (`:g`).
  3. when `self.discarding is not None and self.discard_until is not None and now >= self.discard_until`: the text
     `f"{NO_ANSWER} about discarding {name} after 60 seconds; check the core's log and tasks/{task}/discarded/ in the data
     folder"`, with `task` the part of `name` before its last `-`; clear both fields.
  4. the existing `self.menu.tick(now)` call (:304) becomes `gave_up = self.menu.tick(now)`, kept where it is (before the
     counted-down capture); when it returns text, `self.answer = (gave_up, RED, now)` is set after items 1 to 3, so a
     report's line is the one shown if two give up in the same tick.
  The numbers in the texts are written from the constants (`f"{CAPTURE_WAIT:g}"` and so on), not typed twice.

`leafpeek/devtools/development/menu.py`:

- `REPORT_ANSWER_WAIT = 60.0  # seconds a report's answer is waited for (not collecting.py's REPORT_WAIT)` beside
  `REPORT_DELAY`.
- `self.saving_until: float | None = None` in `__init__`; set to `now + REPORT_ANSWER_WAIT` where `tick` sends the report
  (:85-87); cleared in `answered` and `cancel`.
- `tick(now) -> str | None`: as now, and then, when `self.level == "saving" and self.saving_until is not None and now >=
  self.saving_until`, closes (`level` `closed`, `chosen`, `due`, `saving_until` None) and returns `"No answer from LeafPeek
  about the report after 60 seconds; check the core's log and reports/ in the data folder, then try again"` (from the
  constant). Otherwise returns None. Its one caller is `Panel.tick`; `test_development.py`'s menu tests that call
  `menu.tick` directly ignore the value.

Tests (criteria 2 to 7): `test_a_capture_with_no_answer_gives_discard_last_back_after_30_seconds` (29.9 hidden, 30 shown,
red answer starting `No answer from LeafPeek about the capture for`); `test_a_recording_that_never_starts_is_given_up_after_30_seconds`;
`test_a_recording_is_waited_for_until_its_longest_time_and_2_minutes` (task `seconds: 60`, `started` at S: S + 179.9 still
recording with Stop Recording, S + 180 gives Start Recording back and the red line with `2 minutes`; and a task of
`seconds: 300`: S + 599.9 still recording, S + 600 given up, `5 minutes`); `test_a_report_with_no_answer_is_given_up_after_60_seconds`
(Report shown, Capture offered again); `test_a_discard_with_no_answer_is_given_up_after_60_seconds` (the task's buttons
and Previous and Next back); `test_a_late_answer_after_giving_up_is_shown_and_counted` (parametrized over the four kinds:
the text in the answer row, the count recounted for `saved` and `discarded`, and `capturing`, `recording`, `since`,
`discarding` and `menu.level` as they were before the answer). The red-line tests check the colour is `RED`.

`test_no_button_text_is_used_twice_in_any_state_of_the_panel` (:391) lists its states by hand: after its last state (Yes,
Discard pressed at 7.0), add `panel.tick(67.0)` and append `panel.rows(67.0)`, the given-up discard, so that state is
checked too.

## Step 4: capability records

Spec, "Capability changes" (`capabilities.yaml`: `changed` `development-tasks` and `development-reports`):

- `docs/capabilities/tools/development-tasks/description.md`: add "If LeafPeek does not answer a capture, a recording or a
  discard in time (30 seconds; a recording's longest time, then as long again and at least 2 minutes more; 60 seconds), the panel stops waiting, says
  so in red, and gives its buttons back; an answer that comes later is still shown and counted."
- `docs/capabilities/tools/development-reports/description.md`: add "If LeafPeek does not answer within 60 seconds, the
  panel stops waiting, says so in red, and its buttons come back."

## Step 5: the documents (Documentation Sync)

No `work.documentation` is declared and AGENTS.md and CLAUDE.md have no Documentation Sync section; the standing rules that
fire are "keep docs/design.md up to date when a decision changes" and "keep the taxonomy and capabilities up to date" (step
4; no taxonomy change).

- `docs/recordings.md`, "Collection tasks", the opening paragraph, after "shows `Discarding <name>…` until LeafPeek
  answers.": "If LeafPeek does not answer in time (30 seconds for a capture or for a recording to start, the task's longest
  time, then as long again and at least 2 minutes more, for a running recording, 60 seconds for a discard), the panel stops waiting, shows a red line
  beginning `No answer from LeafPeek` with what to check, and gives its buttons back; an answer that comes later is still
  shown and counted. An answer meant for an earlier run of the plugin changes nothing in the current one."
- `docs/recordings.md`, "Reports", "Filing one": after "or in red why it was refused or failed.": "With no answer within 60
  seconds, the panel stops waiting and says so in red."
- `docs/design.md` 12.5, the Development plugin paragraphs: one sentence after the Report menu's: the panel waits for each
  `collected` only for a time (the limits above) and then shows that no answer came; it matches an answer to its waiting
  state by kind, task and name, without a request id, since a mismatch is refused by the host anyway (decided 2026-12-14).

Done when `grep -n "No answer from LeafPeek" docs/recordings.md` finds the paragraph and `grep -n "no answer came\|No answer"
docs/design.md` finds 12.5's sentence (criterion 13).

## Step 6: checks

`.venv/bin/pytest`, `.venv/bin/leafpeek check-rules leafpeek/` (exit 0) and `tcw validate` (0 errors) (criteria 11, 12).

## Verification beyond the tests

- **QA plan scenarios 1 to 6** (the item's QA plan comment), by the owner at the Mac with the game open, at the end with the
  other QA: they confirm nothing gives up early when LeafPeek answers normally. A truly lost answer cannot be caused by hand;
  the tests cover it.
- **Windows** (spec decision 6), by the Windows session: `.venv\Scripts\pytest tests/test_development.py`. Scenarios 1 to 5
  there need the game on Windows and are optional; nothing in this item behaves differently on Windows.

## Traceability

| Criterion | Step |
|---|---|
| 1 captures per task | 2 |
| 2 to 6 the limits | 3 |
| 7 late answers | 3 (relies on 1) |
| 8 to 10 answers for another run | 1 |
| 11, 12 checks | 6 |
| 13 documents and records | 4, 5 |
