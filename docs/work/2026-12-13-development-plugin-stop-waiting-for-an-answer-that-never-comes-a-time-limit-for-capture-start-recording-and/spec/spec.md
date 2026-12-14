# Spec: a time limit for the Development plugin's waiting states

Written 2026-12-14 with the owner away; decisions were made here and are marked as such. Line numbers are of `origin/main`
at 7f0ed00.

**Order with the other item.** leafpeek.work/2026-12-13-task-folders-and-discard-last-small-leftovers-from-the-code-review
(the leftovers item) lands first; this item is blocked by it and starts its implementation from `main` after it is merged.
The two share one code file, `leafpeek/devtools/development/tasks.py`: the leftovers item changes only the import line (:18)
and the leftover count in `Panel.__init__` (:168-173); this item changes the waiting states (:176-185, `capture`, `start`,
`discard`, `tick`, `answered`, `_may_discard`) and `menu.py`, and does not touch those lines. In `docs/recordings.md` the
leftovers item changes "Watching for results" and step 3; this item changes the opening paragraph of "Collection tasks" and
"Filing one" in "Reports". Both also edit `docs/design.md` 12.5, in different paragraphs: the leftovers item the Discard
Last paragraph, this item one sentence after the Report menu's paragraph. In `tests/test_development.py` each adds its own
tests. The leftovers item's sixth entry
(`capturing` holding one task) moved here (request, 2026-12-14).

## Capability changes

- **Changed**: `leafpeek.capabilities/tools/development-tasks`: the panel stops waiting for an answer LeafPeek never gives,
  says so in red, and gives its buttons back.
- **Changed**: `leafpeek.capabilities/tools/development-reports`: the same for a report being saved.
- No taxonomy change: the terms used (Development plugin, collection task, report) are covered by
  `leafpeek.taxonomy/recording-and-replay` and `leafpeek.taxonomy/frame/recording/report` as they are.

## Problem

The panel's waiting states, each ended only by the host's `collected` (`Panel.answered`, tasks.py:310-336):

| Waiting state | Set | Ended | What it holds back |
|---|---|---|---|
| a capture being written | `capturing = task.id` (:295, :307) | `capture` answer for that task (:325-326) | Discard Last on that task (:247) |
| a recording starting or running | `recording = task.id`, `since = None` (:280-283) | `record` answer other than `started` (:327-330) | Previous, Next (`busy`, :197-199); the row shows `starting the recording` or `recording …` with Stop (:226-228) |
| a report being saved | `Menu.level = "saving"` (menu.py:82-87) | any `report` answer (tasks.py:313-316 → menu.py:89-91) | Capture and Start Recording (`Menu.busy`, menu.py:43-45; tasks.py:229-230) |
| a discard being done | `discarding = name` (:261-265) | `discard` answer `discarded`, `refused` or `failed` (:320-323) | every button of the task, Previous and Next (`busy`; :231-232) |

None has a time limit, so a lost answer keeps it until the plugin is turned off and on, which builds a new `Panel` at `hello`
(main.py:31-33). The host drops an answer only when no run of the plugin is there to take it (plugins.py:558-561), so
within one run no case of a lost answer is known **(assumption: the limit is a safety net)**.

Answers that belong to another run reach the current one: the host sends each answer to the run that is current when it is
given (plugins.py:549-561). Then:

- a `report` answer always closes the menu (`Menu.answered`, menu.py:89-91), even when the current run's menu is open or
  counting down, not saving;
- a `record` answer other than `started` ends the current recording state whatever task it names (:329-330), and `started`
  sets `since` even when nothing is recording (:327-328);
- a `discard` answer already changes nothing when the panel is not discarding, but ends a discard of another name (:319-323).

`capturing` holds one task: capture A with no countdown, then B, and A's Discard Last is offered while A is still being
written (:247). The collector refuses that discard (`TaskCollector._discard`; once the leftovers item has landed, while any
result of the task is still being written), so nothing is lost. No test checks that Discard
Last is hidden during a capture with no countdown (tests/test_development.py:557-600 covers a countdown, a recording, a
report and a confirmation).

How long each answer can take, from the code:

- **capture**: the picture is written on its own thread (clips.py:164-179): one picture, well under a second.
- **record `started`**: the writer thread says `started` before it writes anything (clips.py:234).
- **record `saved`**: the recording ends at the first picture after its longest time (`_until`, clips.py:200, and :205-211 for Stop), or at
  Stop; then the writer finishes the pictures still queued, which on a slow disk can lag (about 300 MB a minute,
  collecting.py:31). The queue has no limit (`queue.SimpleQueue`, clips.py:196-202): a disk that keeps up with only half of
  the pictures leaves, at the longest time, as many pictures again still to write, so the time left grows with the
  recording's length.
- **report**: written on its own thread (collecting.py `_write_report`); LeafPeek's own stop waits 5 seconds for it
  (`REPORT_WAIT`, collecting.py:48).
- **discard**: on its own thread; about 1.5 seconds of retries at most on a Windows lock, then counting the task's results
  (this item's comment of 2026-12-13).

## Goals

- Every waiting state ends by itself after a fixed time with no answer, with a red line that starts `No answer from
  LeafPeek`, and the buttons come back.
- An answer ends only the waiting state it belongs to; an answer that fits none is shown and recounts its task. A late
  `capture` answer is the one exception: it cannot be told from the answer to a newer capture of the same task, so it may
  end that newer wait early (criterion 7).
- Discard Last is hidden on every task with a capture not yet answered.

## Non-goals

- Changing the protocol (`collect`, `collected`) or the host: no request id is added (decision 3 says why).
- Ending a recording or a save that seems stuck: the panel only stops waiting.
- Re-adopting a recording whose late `started` arrives after the panel gave up (risk below).
- The task-folders and discard leftovers that stay in the other item.

## Design

### Decision 1: the limits (decided 2026-12-14)

On the panel's clock (`Panel.now`, the time of the newest state, as the countdowns use; tasks.py:301-308):

| Waiting state | Limit | Why |
|---|---|---|
| a capture | `CAPTURE_WAIT = 30` seconds from the request | one picture on its own thread; 30 s covers a very slow disk |
| a recording starting | `START_WAIT = 30` seconds from Start Recording to `started` | `started` is said first, at once |
| a recording running | the task's `seconds` plus `max(RECORDING_MARGIN, seconds)`, with `RECORDING_MARGIN = 120`, from `started` | the host ends it at its longest time; the queued pictures still to write can grow with the length (no limit on the queue), so the margin is at least 2 minutes and at least the recording's own length (decided 2026-12-14 after the spec review) |
| a report | `REPORT_ANSWER_WAIT = 60` seconds from the request (in menu.py) | LeafPeek's own stop allows it 5 s; 60 s covers a slow disk |
| a discard | `DISCARD_WAIT = 60` seconds from Yes, Discard | at most about 1.5 s of retries plus a count; "some tens of seconds" (comment of 2026-12-13) |

The constants are in `leafpeek/devtools/development/tasks.py`, beside `SHOWN`, except the report's, which is in `menu.py`
beside `REPORT_DELAY`. `REPORT_ANSWER_WAIT` is named so as not to be confused with collecting.py's `REPORT_WAIT`.

### Decision 2: what giving up does

Checked in `Panel.tick` (and `Menu.tick` for the report), which runs with every new state. When a limit passes:

- **capture**: that capture's entry is dropped (decision 4); Discard Last comes back once the task has no capture waiting.
  Red line: `No answer from LeafPeek about the capture for <task> after 30 seconds; check the core's log`.
- **recording starting**: `recording` and `since` are cleared; Start Recording comes back. Red line: `No answer from
  LeafPeek after 30 seconds: the recording may not have started; check the core's log, then try again`.
- **recording running**: the same clearing. Red line: `No answer from LeafPeek about the recording for <task> <m> minutes
  after its longest time; it may still be being saved, so check the core's log`, with `<m>` the margin in minutes (2 for a
  task of up to 120 seconds).
- **report**: the menu closes (`level` `closed`, `chosen` and `due` None); Capture and Start Recording come back. Red line:
  `No answer from LeafPeek about the report after 60 seconds; check the core's log and reports/ in the data folder, then try
  again`. `Menu.tick` returns that text and `Panel.tick` shows it, so the menu keeps no answer row of its own.
- **discard**: `discarding` is cleared; the task's buttons and Previous and Next come back. Red line: `No answer from
  LeafPeek about discarding <name> after 60 seconds; check the core's log and tasks/<task>/discarded/ in the data folder`.

Each red line is the panel's `answer` (tasks.py:180), in `RED`, shown for `SHOWN` (10) seconds like every other answer, and
replaced by any answer that comes later. Trying again is safe: the host refuses a second recording while one is running
(`Clips.record_to`; only until the first one ends, by Stop or at its longest time: `Clips._finish` then lets a new one start
while the first one's pictures are still being written, and the first one's late `saved` is matched by its name, decision 3),
a second report while one is saved (`TaskCollector._save_miss`), a second discard while one runs
(`TaskCollector._start_discard`), a discard while any result of its task is still being written, and, after giving up on a
discard that is stuck, a capture or recording of that task while its discard runs (`a discard of <task> is being done`;
the last two are the leftovers item's spec decision 5, `TaskCollector.ask` and `_discard`). Each refusal is shown.

### Decision 3: an answer ends only the waiting state it belongs to

Without changing the protocol, matched by what each answer already carries (decided 2026-12-14; a request id in `collect` and
`collected` was considered and left out: it changes the host and the protocol for a case that is already safe, below):

- `report`: `Menu.answered` is called only when `Menu.level == "saving"`; otherwise the menu is left as it is. The answer's
  text is shown either way.
- `record`: `started` sets `since`, and keeps the answer's `name` as `recording_name`, only when its `task` is `recording`
  and `since` is None. After `started`, `saved`, `failed` and `refused` clear `recording`, `since` and `recording_name` only
  when the `task` is `recording` and the `name` is `recording_name`; before `started`, a `refused` or a `failed` for that
  task does, unless its `name` is one the panel gave up on. The panel keeps, for the whole run, the set of names of the
  recordings it gave up on after their `started` (`given_up`); an answer with one of those names never ends the current wait.
  (Decided 2026-12-14 after the code review: a recording given up on can still be saved after the next recording of the same
  task has started, since Clips starts a new one while the earlier one is written, and its late `saved` must not end the new
  one's wait. The host's `record` answers carry the result's `name`. Decided again after review round 2: the host answers
  `failed` with no `started` before it when keeping the result's number raises (`TaskCollector.ask`, `_keep`), so a
  `failed` before `started` ends the wait at once; one carrying the name of a recording given up on is a late answer of that
  recording and is shown only.) (The quiet refused `stop`, :317-318, stays as it is.)
- `discard`: `discarding` is cleared only when the answer's `name` is `discarding`.
- `capture`: one waiting capture of that `task` is removed, if it has any (decision 4).

Every answer is still shown, and `saved`, `failed` and `discarded` still recount their task (`_recount`, :267-270).

What remains: an earlier run's answer for **the same** task or kind can still end the current run's wait a little early (an
old run's `capture` answer for task A while the new run captures A; an old report's answer arriving while the new run's report
is being saved). Each is harmless: the host still refuses a discard of a result being written and a second report or
recording while one runs, and both answers are shown. Such answers need a crash or a restart of the plugin while a request is
under way.

Also accepted with no change (decided 2026-12-14 after the code review): capture answers cannot be matched to their own
request without a request id, so when a later capture C2 is answered before an earlier one C1 of the same task, the oldest
waiting time is removed and the remaining deadline is C2's, not C1's; Discard Last can then come back early, and the host
still refuses a discard of a result being written. And an earlier run's report answer can close the current run's menu while
it is saving its own report; the later answer is still shown. And (accepted after review round 2) a delayed `started` from
an earlier run of the plugin can claim a new run's wait for the same task, since answers carry no request or run id: the new
run then waits for the earlier recording's name. `started` is the host's writer thread's first statement, so this needs the
plugin to be restarted, and Start Recording pressed again for the same task, within that moment; the wait still ends at its
limit, and the host refuses a second recording while one runs.

### Decision 4: captures waiting, per task

`capturing` becomes `dict[str, list[float]]`: for each task, the times (panel clock) at which each capture not yet answered
was asked for, oldest first. `capture()` and the counted-down capture in `tick()` append `now`; a `capture` answer with status
`saved`, `failed` or `refused` removes the oldest time of its task, and the task's key when none is left; `tick()` drops each
time older than `CAPTURE_WAIT`, with one red line per drop (the newest message wins the one answer row). `_may_discard` asks
`not self.capturing.get(self.task.id)`.

### Decision 5: deadlines

`Panel` gains `recording_until: float | None` (set to `now + START_WAIT` at Start Recording, and to `now + task.seconds +
max(RECORDING_MARGIN, task.seconds)` at its `started`, using the seconds of the task named by `recording`) and `discard_until: float | None`
(`now + DISCARD_WAIT` at Yes, Discard). `Menu` gains `saving_until: float | None` (`now + REPORT_ANSWER_WAIT` when it sends
the report). Each is cleared with the state it belongs to. A limit has passed when `now >= until`.

### Decision 6: Windows and the clock

Nothing here depends on the system: the panel's clock is the time in the host's states, the same on the Mac and Windows, and
the tests drive it by hand as the countdown tests do. **Checks that wait for a Windows session**: `.venv\Scripts\pytest
tests/test_development.py` there; nothing else. **(Assumption: the host sends states several times a second while it runs,
also when the game's window is not found, host.py:267; so the limits pass on time. If states stopped, nothing would be drawn
either.)**

### Sweep

Repository-wide for the same kind of wait: `grep -rn "def answered\|collected" leafpeek/` finds only the Development plugin
waiting on the host's answers (tasks.py, menu.py, main.py); no other plugin sends `collect`. The host side waits with limits
already (`TaskCollector.join`, `REPORT_WAIT`).

### A smaller alternative, not taken

The spec reviewer's premise challenge (2026-12-14): the evidence asks only that a lost answer does not hold the panel, so
one shared time limit for every waiting state, with no change to how answers are matched and `capturing` left as one task,
would do. Decided 2026-12-14 to keep this design, with the one red `No answer from LeafPeek` message form: matching answers
to their waiting state (decision 3) and the captures per task (decision 4) are the real fixes, for cases that can happen
today (an answer reaching a later run of the plugin; two captures of different tasks), while the time limits are a safety
net whose per-kind values differ only in their numbers, so keeping them separate costs little.

## Acceptance criteria

All in `tests/test_development.py`, with the panel's clock driven by `tick(now)`:

1. Capture with no countdown on task A, then on task B, then back to A: Discard Last is not offered on A or on B until each
   one's capture is answered; after A's `saved`, A offers it while B still does not.
2. A capture with no answer: at `tick(asked + 29.9)` Discard Last is still hidden; at `tick(asked + 30)` it is offered, and
   the answer row is red and starts `No answer from LeafPeek about the capture for <task>`.
3. Start Recording with no answer: at 30 seconds the row shows Start Recording again (not `starting the recording`), and the
   red line starts `No answer from LeafPeek after 30 seconds`.
4. Start Recording, `started` at time S for a task with `seconds: 60`: at `S + 179.9` the row still shows `recording` with
   Stop Recording; at `S + 180` it shows Start Recording and a red line starting `No answer from LeafPeek about the recording`
   and containing `2 minutes`. For a task with `seconds: 300`, the same at `S + 599.9` and `S + 600` (`5 minutes`).
5. A report with no answer: 60 seconds after the countdown ends, the menu shows `Report` again, Capture is offered again,
   and the red line starts `No answer from LeafPeek about the report`.
6. Yes, Discard with no answer: at 60 seconds the row shows the task's buttons again and Previous and Next are offered, and
   the red line starts `No answer from LeafPeek about discarding <name>`.
7. Each late answer after giving up (capture `saved`, record `saved`, report `saved`, discard `discarded`) is shown in the
   answer row, recounts its task where it did before, and leaves the panel's waiting fields and the menu's level as they were
   when nothing newer is waiting. The one exception is accepted (decided 2026-12-14 after the spec review): a late `capture`
   answer for a task with a newer capture waiting removes that task's oldest waiting time, which is the newer capture's, so
   Discard Last can come back while that capture is still being written. A discard asked for then is refused by the collector
   (`a result of <task> is still being written`, the leftovers item's spec decision 5), so nothing is lost; matching each answer
   to its own request would need a request id in the protocol (decision 3).
8. A `report` answer while the menu is open at "kinds", or counting down, leaves that level and its countdown unchanged and
   shows the answer's text.
9. While recording task A, a `record` `saved` for task B leaves the recording state of A (row, Stop Recording, `since`) as it
   was; a `record` `started` while nothing records sets no `since`. After a recording `a-1` is given up and a new recording of
   the same task has its `started` (`a-2`), a late `saved` for `a-1` leaves the new recording's state and Stop Recording as
   they were; before `started`, a late `saved` leaves `starting the recording` and a `refused` or a `failed` ends it, except
   that a late `failed` or `saved` carrying the name of a recording given up on ends neither wait, before or after the new
   recording's `started`.
10. While discarding `a-2`, a `discard` answer for `a-1` leaves the `Discarding a-2…` row.
11. Every existing test in `tests/test_development.py` passes unchanged (none reads `capturing`, `since`, `recording` or
    `discarding` directly: `grep -n "capturing\|\.since\|discarding =" tests/test_development.py` finds none on 2026-12-14).
12. `.venv/bin/pytest`, `.venv/bin/leafpeek check-rules leafpeek/` and `tcw validate` pass.
13. docs/recordings.md ("Collection tasks" opening paragraph, and "Filing one" under "Reports") and design 12.5 say that the
    panel stops waiting after these limits with a red line; the capability records `development-tasks` and
    `development-reports` say so in one sentence each.

## Risks

- **A late `started` after giving up** leaves a recording running with no Stop Recording on the panel. It ends at its longest
  time, as any task recording does, and the panel shows its `saved` when it comes. Needs `started` to take more than 30
  seconds, which the code does not allow short of a stalled host.
- **A recording still being saved after the margin** is shown as given up while it is still writing; its `saved` is shown
  when it comes. Start Recording meanwhile starts a new recording once the given-up one has ended (Clips refuses only while
one is running), and the given-up one's late `saved` does not end the new one's wait (decision 3). 120 s was chosen without a measurement
  of the slowest disk **(assumption)**.
- **A late capture answer ends a newer capture's wait** (criterion 7): Discard Last is offered too early; the collector
  refuses the discard while the capture is written, and the refusal is shown.
- **Limits that are too short** would give up on a slow but working save and invite a second request, which the host refuses
  (decision 2), so the cost is a confusing red line, not lost data.
