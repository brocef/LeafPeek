# Plan: a Development plugin with a list of in-game data collection tasks

Seven steps of code and tests, then the documents, then the checks. `.venv/bin/pytest` passes after every step. Every
test uses `tmp_path` (with `LEAFPEEK_DATA` pointed into it, as the `clips` and `leafpeek` fixtures already do) and
generated pictures (the fake game in tests/fakes.py, or `PushInput`); none reads or writes the owner's data folder.

The two task files, `tasks/shop-scrolling.yaml` and `tasks/market-value-item.yaml`, were written with this plan (spec
goal 7). They are data that nothing reads until step 5.

No child items: the parts depend on each other in one line (Clips, collector, host, `leafpeek run`, plugin), and none
is useful alone. No blockers: the two items the first tasks serve wait on the owner's data, which the existing Capture
button and `--record` can already collect, so they are not made to wait on this item.

## Step 1: Clips records and captures for a task (the riskiest change, alone)

`leafpeek/frames/clips.py`, three new methods; `save`, `capture` and every existing behaviour stay as they are.

- `capture_to(path: Path, notes: str, told: Callable[[str, str], object]) -> str`: under the lock, takes the newest
  observation with pixels (as `capture` does, :86-89); none: returns `"there is no picture of the game to save"`.
  Makes the `RecordingWriter(path, notes=notes, start=seen.time)` at once, under the lock (so the folder exists when it
  returns and the next name chosen is different); on `FileExistsError` or `OSError` returns `"<name> could not be
  written: <error>"` (removing a half-made folder only for `OSError`, as :102-105). Writes the frame on a thread kept
  in `self._capturing`, then calls `told("saved", f"saved {name}")` or, on an exception, removes the folder and calls
  `told("failed", f"{name} could not be written: {error}")`. Never applies the screenshot limit; never changes
  `self.captured`. Returns `""` when it began.
- `record_to(path: Path, notes: str, longest: float, told: Callable[[str, str], object]) -> str`: under the lock.
  Refused (returns the text, writes nothing) when there is no picture yet (`"there is no picture of the game to
  save"`); when `self._queue is not None` and `self._until == math.inf` and no task recording runs (`"LeafPeek is
  recording everything (--record); cut the part you need from that recording"`); when `self._queue is not None`
  otherwise (`f"another recording is being saved ({self.saving}); try again when it ends"`). Otherwise sets
  `self._task = True`, `self.saving = path.name`, a new queue holding only `self._kept[-1]`,
  `self._until = self._kept[-1].time + longest`, and starts the writer thread with `told`; calls
  `told("started", f"recording {path.name}")` and returns `""`.
- `stop_recording() -> bool`: under the lock, when `self._task`, sets `self._until` to the newest picture's time, so
  `next` finishes it on the next picture; returns whether one was running.
- `save` returns at once while `self._task` is true (spec: a moment starts no recording and does not lengthen it).
  `_finish` sets `self._task = False`.
- `_write(path, what, waiting)` becomes `_write(path, notes, waiting, told=None)`; `save` passes
  `f"saved by itself: {what}"` (unchanged text). With `told`, success calls
  `told("saved", f"saved {name}: {writer.frame_count} pictures")`, and failure logs as now, clears the queue as now,
  and calls `told("failed", ...)` instead of setting `self.failed`.
- `__init__` adds `self._task = False`.

Tests, in `tests/test_clips.py` (the `clips` fixture; results go under `tmp_path`):

- `test_a_task_capture_is_saved_where_it_is_asked_with_its_notes`
- `test_a_task_capture_is_not_counted_by_the_screenshot_limit` (screenshots_kept 1: three task captures and two
  `capture-` recordings made with `make_capture` from tests/test_keeping.py; all task captures stay, and the limit
  keeps what it kept before; spec criterion 7)
- `test_a_task_capture_with_no_picture_is_refused_and_writes_nothing`
- `test_a_task_recording_starts_with_the_newest_picture_and_ends_when_stopped` (criterion 5)
- `test_a_task_recording_ends_by_itself_after_its_longest` (criterion 5)
- `test_a_task_recording_is_refused_while_a_moment_is_saved`, `..._while_everything_is_recorded`,
  `..._while_another_task_records` (criterion 6)
- `test_no_moment_is_recorded_while_a_task_recording_runs` (criterion 6: `save("level-up")` during it makes no `auto-`
  folder and the task recording's end does not move)
- `test_a_task_recording_that_cannot_be_written_tells_the_task_and_not_the_overlay` (`clips.failed` stays empty)

Done when: those tests pass and every existing test in `tests/test_clips.py`, `tests/test_keeping.py` and
`tests/test_run.py` passes unchanged.

## Step 2: the collector

New `leafpeek/host/collecting.py`:

- `TASK = re.compile(r"[a-z0-9][a-z0-9-]{0,59}")`, `LONGEST = 600`.
- `class TaskCollector`, `__init__(self, clips: Clips, folder: Path)`; `folder` is `<data folder>/tasks`, kept as
  given (worked out once, so a change of data folder while running cannot move results).
- `next_name(task) -> str`: `f"{task}-{n}"`, `n` one more than the highest `<task>-<number>` directly in
  `folder / task` (`1` when none or no folder); names starting with `.` are not counted.
- `ask(message: Mapping, answer: Callable[[dict], object]) -> None`: checks `task` with `TASK.fullmatch`, `kind` in
  `capture`, `record`, `stop`, and for `record` an `int` or `float` `seconds` (not `bool`) from 1 to `LONGEST`; a
  failed check answers `refused` with the reason. Makes `folder / task` (`mkdir(parents=True, exist_ok=True)`), then
  calls `clips.capture_to`, `clips.record_to` or `clips.stop_recording` with the path `folder / task / next_name(task)`
  and the notes `f"task {task}"`. A refusal text from Clips answers `refused`; `told` answers with its status.
  `stop` with nothing running answers `refused`, `"nothing is being recorded"`. Every answer is
  `{"type": "collected", "task", "kind", "status", "name", "text"}` (`name` empty when there is none). Exceptions from
  Clips are logged and answered `failed`; nothing raised reaches the caller.

Tests, new `tests/test_collecting.py` (a `Clips` over the fake game, as `tests/test_clips.py`'s fixture; answers
collected in a list):

- `test_a_capture_for_a_task_is_saved_in_its_folder_and_answered` (criterion 4's saving half: `tasks/t/t-1`, one
  frame, notes `task t`)
- `test_results_are_numbered_after_the_highest_already_there` (criterion 8: `t-1`, `t-4` give `t-5`)
- `test_a_task_id_that_is_not_a_plain_name_is_refused`, parametrized over `../x`, `a/b`, `.x`, `X`, `""`, 61 letters,
  and `7` (a number); afterwards `tmp_path` holds nothing outside `tasks/` that was not there before (criterion 8)
- `test_a_recording_for_a_task_is_started_stopped_and_answered_twice` (`started`, then `saved`)
- `test_seconds_outside_one_to_six_hundred_are_refused` (0, 601, `True`, `"60"`)
- `test_stop_with_nothing_recording_is_refused`

Done when: the tests pass.

## Step 3: the host takes `collect` from the Development plugin only

`leafpeek/host/plugins.py`:

- `Manifest` gains `collects: bool = field(default=False, compare=False)`. `Manifest.read` never sets it.
- `_Process.__init__` gains `tasks_folder: Path | None = None` and `on_collect: Callable[[dict], object] = lambda m: None`;
  `hello` gains `"tasks_folder": str(tasks_folder)` only when it is given. `_read` (:313-316): a message whose `type`
  is `collect` and which is a JSON object is passed to `on_collect` (inside the existing `try`, so an error is told
  once as now); `draw` as now.
- `Running.__init__` gains `collector=None`. When starting a run (:520) it passes
  `tasks_folder=collector.folder if manifest.collects and collector else None` and `on_collect=self._collect`.
  `_collect(message)`: if `self.manifest.collects and self._collector`, calls `self._collector.ask(message, self._answer)`;
  otherwise, the first time in this `Running`, `log.warning("the plugin %s asked to collect pictures, which only the
  Development plugin may do", name)`, and drops it. `_answer(reply)` sends `reply` to `self._process` if there is one.
- `Plugins.__init__` gains `collector=None`, passed to each `Running`.

`leafpeek/host/host.py`:

- `Host.__init__` gains keyword arguments `development: Path | None = None` and `collector=None`. The search list
  (:48) gets `development` added last when given. After `find`, each manifest whose `folder.parent` is `development`
  is replaced with `dataclasses.replace(m, collects=True)` when `collector` is given. When `development` is given and
  no manifest came from it: `log.warning("development mode is on, but this copy of LeafPeek has no Development
  plugin")`. `collector` is passed to `bridge.Plugins`.

New test plugin `tests/plugins/collector/` (`plugin.yaml`: `title: collector`, `command: [python, main.py]`; `main.py`
in plain JSON lines, without the kit): on `hello` writes the message to `<data_folder>/hello.json`; on its first
`state` sends `{"type": "collect", "task": "t", "kind": "capture"}`; appends every `collected` to
`<data_folder>/collected.jsonl`; on `goodbye` ends.

Tests, in `tests/test_plugins.py` (the `start` fixture extended with `collector=None` and a `collects` flag that
applies `dataclasses.replace(..., collects=True)`; a fake collector that records requests, has `folder`, and answers
`saved` with name `t-1`):

- `test_only_the_development_plugin_may_ask_to_collect` (criterion 3: an ordinary manifest's `collect` reaches no
  collector, no `collected.jsonl`, exactly one warning in `caplog`, also after two requests)
- `test_a_plugin_allowed_to_collect_is_answered_and_told_the_tasks_folder` (criterion 4: the request reaches the fake
  collector, the answer is in `collected.jsonl`, `hello.json` has `tasks_folder`)
- `test_a_plugin_not_allowed_to_collect_is_not_told_the_tasks_folder` (criterion 4, the other half)
- `test_a_yaml_cannot_give_a_plugin_leave_to_collect` (a `plugin.yaml` with `collects: true` reads as
  `collects` false)

In `tests/test_host.py`:

- `test_only_plugins_in_the_development_folder_may_collect` (a `Host` over `PushInput` with `development` a
  `tmp_path` folder holding a copy of `tests/plugins/collector`, and a fake collector: that manifest has `collects`,
  the built-in ones do not)
- `test_a_development_folder_without_a_plugin_says_so_in_the_log`

Done when: the tests pass, and `leafpeek host-process` is unchanged (its `Host(...)` call, process.py:200, passes
neither new argument; `tests/test_host_process.py` passes).

## Step 4: `leafpeek run` reads `LEAFPEEK_DEVELOPMENT`

`leafpeek/tools/run.py`:

- `DEVELOPMENT = Path(__file__).resolve().parents[1] / "devtools"` (the folder `leafpeek/devtools`).
- `build` reads `os.environ.get("LEAFPEEK_DEVELOPMENT", "")` once. `"1"`: passes `development=DEVELOPMENT` and
  `collector=TaskCollector(clips, folder / "tasks")` to `Host`, and logs `"development mode is on: the Development
  plugin can record and capture for the tasks in %s"` with the repository's `tasks` folder (`DEVELOPMENT.parents[1] /
  "tasks"`, written with `logs.shown`). `""`: nothing. Anything else: `log.warning("LEAFPEEK_DEVELOPMENT is %r; only 1
  turns development mode on", value)`, and nothing else.

Tests, in `tests/test_run.py` (the `leafpeek` fixture; `monkeypatch.setenv` / `delenv`):

- `test_the_development_plugin_is_there_only_with_leafpeek_development_1`, parametrized over unset, `""`, `yes`, `1`
  (criterion 1; with `1` the host's `view()["plugins"]` names `development` once step 5 has added the plugin; until
  then this test asserts only that `build` gives the host `development=DEVELOPMENT` and a collector, through a spy on
  `Host`, and step 5 changes its last assertion to the plugin's name)
- `test_another_value_of_leafpeek_development_is_warned_about` (`caplog`, criterion 1)
- `test_development_results_go_to_the_tasks_folder_of_the_data_folder` (the collector's `folder` is
  `data.data_folder() / "tasks"`, also with the core's `data_folder` set elsewhere, as
  `test_with_another_data_folder_collected_data_goes_there_and_the_rest_stays` does)

Done when: the tests pass; with the variable unset, every existing test in `tests/test_run.py` passes unchanged.

## Step 5: the Development plugin

New files:

- `leafpeek/devtools/__init__.py`: a docstring only ("LeafPeek's development aids, left out of a packaged release").
- `leafpeek/devtools/development/__init__.py`: a docstring only.
- `leafpeek/devtools/development/plugin.yaml`: `title: Development`, `command: [python, main.py]`, `events: []`,
  `on: true`, no settings.
- `leafpeek/devtools/development/tasks.py` (it imports `leafpeek.frames.recording`, `leafpeek.plugin` and
  `TASK` from `leafpeek.host.collecting`; nothing in `leafpeek/` outside `devtools/` may import from `devtools/`, which a
  release leaves out):
  - `@dataclass(frozen=True) class Task`: `id`, `title`, `work`, `kind`, `amount`, `seconds`, `delay`,
    `instructions`; property `heading` gives `f"({'Recording' if kind == 'recording' else 'Capture'} x{amount}) {title}"`.
  - `class TaskError(ValueError)`; `load(path) -> Task` with the field rules of spec "Task files" (YAML read with
    `yaml.safe_load`; unknown fields, wrong kinds, ranges, `seconds` on a capture, `delay` on a recording; messages
    `f"tasks/{path.name}: <field> must be ..."`); the id is `path.stem` and must fully match the collector's `TASK`,
    imported, so the two can never differ.
  - `load_all(folder) -> tuple[list[Task], list[str]]`: every `*.yaml` in name order; problems as text.
  - `count(tasks_folder, task_id) -> int`: spec "Progress" (folders `<id>-<n>`, not starting with `.`, header notes
    exactly `task <id>`, at least one `frame` entry; a folder that cannot be read is not counted).
  - `wrap(text, width=70, most=15) -> list[str]`: rows broken between words.
  - `class Panel`: holds the tasks, problems, counts, the current task, a countdown's due time, a recording's start
    time, and the last answer with its time. `rows(now) -> list[Row]` (spec "The panel"), and the button actions,
    each returning the `collect` message to send or None: `previous()`, `next()`, `start()`, `stop()`, `capture(now)`,
    `cancel()`, `tick(now)` (sends the delayed capture when due), `answered(message, now, tasks_folder)` (keeps the
    text; on `saved` counts that task again; on `started` keeps the start time; on `saved`, `failed` or `refused` of a
    recording, clears it).
- `leafpeek/devtools/development/main.py`: `REPOSITORY = Path(__file__).resolve().parents[3]`; `class
  DevelopmentPlugin(Plugin)` adds `collect(message)` (prints `json.dumps(message)` to `self._out`, flushed) and
  overrides `receive`: `hello` keeps `message.get("tasks_folder")` then calls the kit's; `collected` calls
  `panel.answered(...)` and sends a new drawing; every other type goes to the kit's. `@plugin.on_start` loads the tasks
  from `REPOSITORY / "tasks"` (`No tasks folder at <path>` when missing) and counts them; `@plugin.draw` calls
  `panel.tick(state.time)` (sending what it returns) and returns `panel.rows(state.time)`; each `Button` calls the
  matching `Panel` method and sends what it returns.

Tests, new `tests/test_development.py` (functions imported from `leafpeek.devtools.development.tasks`; task files and
result folders written in `tmp_path`, results made with `RecordingWriter` and a generated picture):

- `test_a_task_file_loads_with_its_defaults`
- `test_a_wrong_task_file_is_reported_with_its_file_and_field`, parametrized over the cases of criterion 9
- `test_a_wrong_task_file_leaves_the_others_loaded` (criterion 9)
- `test_the_heading_names_the_kind_and_amount` (criterion 10's titles)
- `test_progress_counts_only_finished_results_of_that_task` (criterion 10: other notes, no frames, a `.` folder and
  another task's folder are not counted)
- `test_the_panel_starts_on_the_first_unfinished_task_and_moves_between_tasks`
- `test_previous_and_next_are_shown_only_with_more_than_one_task`
- `test_a_collected_task_is_green_and_keeps_its_button`
- `test_capture_with_a_delay_counts_down_and_then_asks_once` (criterion 11)
- `test_cancel_during_the_countdown_asks_nothing` (criterion 11)
- `test_start_recording_asks_and_the_panel_shows_the_time_and_stop` (`recording 0:42 of 4:00`)
- `test_an_answer_is_shown_for_ten_seconds_and_a_refusal_in_red`
- `test_instructions_are_wrapped_into_rows_of_at_most_seventy_letters`
- `test_no_button_text_is_used_twice_in_any_state_of_the_panel`
- `test_a_missing_tasks_folder_is_said_in_the_panel`
- `test_a_task_file_whose_name_is_not_a_plain_id_is_refused` (`Shop.yaml`, `a.b.yaml`)
- `test_the_development_plugin_runs_and_draws_its_panel` (end to end: `host.Plugins` with
  `Manifest.read(leafpeek/devtools/development)` and `collects=True`, a fake collector whose `folder` is in
  `tmp_path`; the panel's first row starts with `Development` or `No collection tasks` depending on the repository's
  `tasks/`, so the test asserts only that a panel is drawn and that pressing `Next` when shown changes it; the plugin
  reads the repository's `tasks/` read-only)

In `tests/test_run.py`, the last assertion of step 4's first test becomes: with `1`, `development` is among
`host.view()["plugins"]`' names; otherwise it is not.

Done when: the tests pass, and `.venv/bin/leafpeek check-rules leafpeek/` exits 0 (the plugin is under `leafpeek/`).

## Step 6: the repository's task files are checked

New `tests/test_tasks.py`:

- `test_each_task_in_the_repository_loads_and_names_a_work_item_that_exists`, parametrized over `tasks/*.yaml`
  (criterion 12: `load` succeeds, and `Path("docs/work") / work.removeprefix("leafpeek.work/")` has a
  `tcw-work-item.yaml`). With no task files the parametrization is empty, which is allowed (all tasks can be finished).

The two files already written are the first cases. Done when: the test passes for both.

## Step 7: left out of a packaged release

`pyproject.toml`: under `[tool.setuptools.packages.find]` add `exclude = ["leafpeek.devtools*"]`; `package-data`
(:32) is not changed (no pattern names `devtools/`).

Test, in `tests/test_development.py`:

- `test_the_development_plugin_is_left_out_of_the_package` (reads `pyproject.toml` with `tomllib`: `exclude` holds
  `leafpeek.devtools*`, and no `package-data` pattern starts with `devtools`)

Done when: the test passes, and the Verification checks below show a wheel without `leafpeek/devtools/` and the
plugin still found in development.

## Step 8: Documentation Sync

The agent guide (AGENTS.md, which CLAUDE.md links to) has no Documentation Sync entries and the project declares no
`work.documentation`; the standing rules are "keep docs/design.md up to date when a decision changes" and "keep the
taxonomy and capabilities up to date as part of each change". These fire:

- `docs/design.md` section 12.5, after the paragraph on the plugins that come with LeafPeek: the Development plugin
  (decided 2026-12-10): found only by `leafpeek run` with `LEAFPEEK_DEVELOPMENT=1`, in `leafpeek/devtools/`, left out
  of a packaged release; the `collect` and `collected` messages and `hello`'s `tasks_folder`, honoured only for it,
  and why (whole frames, disk, frames for plugins come later).
- `docs/design.md` section 14.2: task results are recordings in `tasks/<task>/` in the data folder, named
  `<task>-<n>`, with the notes `task <task>`, never counted by the screenshot limit.
- `docs/design.md` section 15: `devtools/` in the package layout ("development aids, left out of a release") and
  `tasks/` beside `guides/` ("collection tasks for the Development plugin").
- `docs/plugins.md`: one sentence after the protocol table: "The host ignores a `collect` message from any plugin but
  LeafPeek's own Development plugin (docs/recordings.md, "Collection tasks")."
- `docs/recordings.md`: new section "Collection tasks", after "Debug pictures": the four parts of spec "What an agent
  does with the results", the task file's fields (spec table), and when to use a task rather than a guide. Add the
  sentence to the opening paragraph that task results are in `tasks/` in the data folder.
- `README.md`, under "Where recordings go": one bullet, `tasks/` in the data folder holds what the Development plugin
  collected; and in the development section (beside `LEAFPEEK_LIVE`, :138) one sentence on `LEAFPEEK_DEVELOPMENT=1`.
- `AGENTS.md`, under "Working here": "When a change needs the owner to record or capture something in the game, add a
  collection task in `tasks/` (docs/recordings.md, "Collection tasks") rather than asking in chat."
- Capabilities and taxonomy, as `capabilities.yaml` declares: new record `docs/capabilities/tools/development-tasks/`
  (`tcw-capability.yaml`: name "Collect data for work items from a list of tasks", Status Supported, Gaps "Mac only.",
  Subject `leafpeek.taxonomy/recording-and-replay`; `description.md`: the spec's sentence), made with `tcw capabilities`;
  new term `docs/taxonomy/frame/recording/collection-task/` (Vocabulary, the spec's sentence), made with
  `tcw taxonomy`, and added to `vocabulary:` of `docs/taxonomy/recording-and-replay/tcw-taxonomy.yaml`.

Done when: criterion 14 holds (`grep -n "LEAFPEEK_DEVELOPMENT" docs/design.md README.md docs/recordings.md` and
`grep -n "Collection tasks" docs/recordings.md docs/plugins.md AGENTS.md` each find their lines), and `tcw validate`
is clean.

## Step 9: checks

`.venv/bin/pytest`, `.venv/bin/leafpeek check-rules leafpeek/` (exit 0) and `tcw validate` (clean). Done when all three
pass (criterion 13).

## Verification beyond the tests

- **The package** (criterion 2): `.venv` has no setuptools (checked 2026-12-10), so the wheel is built with the
  system Python, which has setuptools 84 and needs no download: `python3 -m pip wheel /Users/brian/Projects/LeafPeek
  --no-deps --no-build-isolation -w <scratchpad>/wheel`; then `unzip -l` on the wheel shows no `leafpeek/devtools/`.
  Do not install setuptools into `.venv` for this. If the system Python cannot build it, say so in the implement round
  and rely on the step 7 test. Then
  `.venv/bin/python -c "import leafpeek.devtools.development.tasks"` succeeds, and
  `LEAFPEEK_DATA=<scratch> LEAFPEEK_DEVELOPMENT=1` with step 4's `build` lists the plugin. The existing editable
  install is not reinstalled; its finder maps the whole `leafpeek` folder, which the exclusion does not change.
- **The game** (QA plan scenarios 2 to 5, done by the owner at the end, as the project batches QA): the panel on the
  real overlay, a real recording and real captures in `~/LeafPeekData/tasks/`, and that the Development panel is not
  in the pictures.
- **Not checkable by tests**: that the instructions in the two task files are clear enough to follow without asking;
  QA confirms this when the owner collects them.

## Traceability

| Spec criterion | Step |
|---|---|
| 1 | 4, 5 |
| 2 | 7, Verification |
| 3 | 3 |
| 4 | 2 (saving), 3 (messages) |
| 5, 6, 7 | 1 |
| 8 | 2 |
| 9, 10, 11 | 5 |
| 12 | 6 |
| 13 | 9 |
| 14 | 8 |

## Changes after plan review 1

Plan review 1 (comment 2026-12-10T21:56) asked for seven edits; all are built, and the spec has the same list. Where the steps
above say otherwise, this section is what was built:

1. **Step 1, the task flag.** `_finish` and the failure path of `_write` both clear `self._task` with the queue. Test
   `test_after_a_task_recording_fails_moments_are_recorded_again`.
2. **Step 5, `stop` at start.** `DevelopmentPlugin.receive` sends `{"type": "collect", "task": "", "kind": "stop"}` after `hello`
   when it has a tasks folder. Step 2 changes with it: the collector checks `kind` first, and `stop` needs no task id. A `stop`
   that was taken has no answer of its own (the recording's `saved` follows); a refused one is not shown on the panel. Tests
   `test_stop_needs_no_task_and_ends_any_task_recording`, `test_the_stop_sent_at_start_is_answered_quietly`, and the end-to-end
   test, which checks the first request is that `stop`.
3. **Step 1, `started` first.** Instead of the caller telling `started` before starting the thread, the writer thread tells it
   as its first act, before it writes anything. That gives the same order without calling out of Clips while holding its lock or
   starting the thread after the lock is released (where `close` could try to join a thread not yet started). `record_to` also
   makes the `RecordingWriter` at once, under the lock, as `capture_to` does, so the folder exists when it returns, a name
   already taken is refused at once, and a capture to the same task cannot pick the same name meanwhile. Every call of `told`
   goes through `_tell`, which logs an error from it rather than letting it stop a writer thread half-way.
4. **Step 5, Previous and Next** are hidden while `Panel.busy` (a countdown or a recording). Tests
   `test_start_recording_asks_and_the_panel_shows_the_time_and_stop`, `test_previous_and_next_are_hidden_during_a_countdown`.
5. **Step 4 and Verification, packaging.** `run.TASKS = DEVELOPMENT.parents[1] / "tasks"`; with the variable `1` and no such
   folder the core's log says "LEAFPEEK_DEVELOPMENT is 1, but there is no tasks folder at ..., so development mode is off" and
   nothing else changes (test `test_development_mode_needs_the_repository_s_tasks_folder`). The wheel check was run. It was
   built from a copy of the tracked and new files in the scratch folder, not from the repository, because building in place
   rewrites the ignored `leafpeek.egg-info` and makes `build/`.
6. **Step 1, tests.** `test_a_task_recording_ends_by_itself_after_its_longest_with_no_further_requests` (13 pictures, the last at
   3 seconds, with no stop and no other request); `test_a_task_capture_is_not_counted_by_the_screenshot_limit` asserts that both
   `capture-` recordings stay (the limit runs only after a Capture-button capture).
7. **Small fixes.** The collector does not make `tasks/<id>/`; `RecordingWriter`, made by Clips only once it takes the request,
   does (test `test_a_refused_request_makes_no_folder`). docs/recordings.md says a number is never used again. `Host` names a
   same-named plugin found first (test `test_a_plugin_of_the_same_name_found_first_is_named_in_the_log`). `DevelopmentPlugin`'s
   docstring says its use of `_out` and `_send_drawing` is accepted because it is part of LeafPeek.

Also changed while building, beyond the review:

- **Step 5, the `Panel`'s shape.** `Panel(folder, results)` loads and counts by itself; the buttons call its methods, which send
  through `panel.send` and read the time from `panel.now` (set by `tick` with each state), rather than returning the message to
  send, since a kit `Button`'s action takes no arguments. `answered(message, now)` needs no tasks folder: the panel has it.
- **Step 3, a host without a collector** gives no plugin leave and sends no `tasks_folder`, even to one marked `collects`
  (test `test_a_plugin_allowed_to_collect_on_a_host_without_a_collector_is_not_told_the_tasks_folder`).

## Changes in implement round 2 (review round 1)

- Step 2: `next_name` takes one more than the larger of `tasks/<task>/.last` (the highest number given) and the highest
  present; `ask` writes `.last` before asking Clips, and puts it back on a refusal (`_keep`). `TaskCollector.end` stops a task
  recording.
- Step 1: `capture` and `capture_to` note their thread in `_capturing` under the lock, and `close` copies the list under it. A
  task recording that fails part way logs a warning naming its kept folder.
- Step 3: `Running._forget` calls the collector's `end` for a plugin allowed to collect.
- Step 5: the panel recounts on `failed` as well as `saved`.
- Tests: `tests/conftest.py` removes LEAFPEEK_DEVELOPMENT for every test (`_without_development_mode`; its name must sort after
  `_nothing_refused`, since pytest orders these fixtures by name and `monkeypatch` must be set up after that check).
