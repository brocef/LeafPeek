# Plan: a task file can say which computer it is for, and the panel shows only the tasks that fit

Four steps of code and tests, then the task files, then the documents, then the checks. `.venv/bin/pytest` passes after every
step. This is a Mac-only machine: no test needs Windows. Windows is faked by passing `"Windows"` to `here`, by patching
`leafpeek.platform._platform.system`, or by passing `pictures_from="windows"` directly. Every file a test writes is in
`tmp_path`; the repository's own `tasks/` is only read.

No child items and no blockers.

## Step 1: the task file's `platform` field

`leafpeek/devtools/development/tasks.py`:

- `FIELDS` (:20) gains `"platform"`; add `PLATFORMS = ("mac", "windows", "any")` beside `KINDS` (:21).
- `Task` (:24-37) gains a last field `platform: str = "any"`. `heading` (:35-37) becomes
  `(Recording x1, Mac only) Title` / `(Capture x5, Windows only) Title` when `platform` is `mac` / `windows`, and stays
  exactly as today for `any`. Use a small table `ONLY = {"mac": "Mac only", "windows": "Windows only"}`.
- `load` (:58-86): after the `kind` checks and before `amount`, `platform = entries.get("platform", "any")`; if
  `platform not in PLATFORMS`, `raise wrong("platform must be mac, windows or any")`. A plain `in` test is enough: `True`,
  `1`, `"Mac"` and `""` are none of the three strings. Pass `platform` as the last argument of `Task(...)`.

Tests, in `tests/test_development.py`:

- `test_a_task_s_platform_is_read_and_any_by_default`: parametrized over `mac`, `windows`, `any` and leaving it out (`any`)
  (spec criterion 1, first sentence).
- The existing parametrized `test_a_wrong_task_file_is_reported_with_its_file_and_field` (:79) gains cases
  `platform: linux`, `platform: Mac`, `platform: ''`, `platform: true`, `platform: 1`, each expecting
  `platform must be mac, windows or any` (criterion 1, second sentence).
- `test_the_heading_names_the_kind_and_amount` (:109) keeps its two lines and gains the `Mac only` and `Windows only`
  headings (criterion 2).

Done when: those pass, and `test_a_task_file_loads_with_its_defaults` (:51-53) passes unchanged (the new field has a default).

## Step 2: the panel shows only the tasks that fit

`leafpeek/devtools/development/tasks.py`, `Panel`:

- `__init__(self, folder, results, pictures_from: str | None = None)`. Keep every task loaded in `self.every`; `self.tasks`
  becomes the ones that fit: all of them when `pictures_from` is `None`, else those whose `platform` is `"any"` or equals
  `pictures_from`. `self.hidden` counts the others by platform, for example `{"mac": 2}`. `self.counts` and the starting
  `self.index` (:118-119) are worked out over `self.tasks` only, so the panel starts on the first unfinished task among those
  shown. `answered` (:226-) already updates `self.counts` only for tasks in it, so a hidden task is never counted there.
- A function `pictures_from(message: Mapping) -> str | None` at module level: `message.get("pictures_from")` when it is
  `"mac"` or `"windows"`, else `None`.
- A class method `Panel.from_hello(folder: Path, message: Mapping) -> Panel`: the panel main.py builds from each `hello`,
  with `results` from `tasks_folder` (a `Path` when it is text, else `None`, as main.py does today) and
  `pictures_from(message)`. Moving this out of main.py lets a test check the wiring without starting a process (plan
  review 1, edit 3).
- `rows` (:136-160):
  - names for the rows: `COMPUTER = {"mac": "Mac", "windows": "Windows"}`; `FROM = {"mac": "a Mac", "windows": "Windows"}`.
  - `not_shown`: one row per platform in `self.hidden`, in the order mac, windows: `Not shown: 1 task for Mac` /
    `Not shown: 2 tasks for Windows` (singular for 1), in the usual colour.
  - `unknown`: when `self.pictures_from is None` and any task in `self.tasks` has `platform != "any"`, one row
    `Where the pictures come from is not known: check which computer each task is for.`; otherwise none, so a folder of
    `any` tasks gives exactly today's rows.
  - With no tasks shown but some hidden: `[Row(f"No collection tasks for pictures from {FROM[self.pictures_from]}."),
    *not_shown, *problems]`. With none at all: today's `[Row("No collection tasks."), *problems]` unchanged.
  - Otherwise today's rows, with `*not_shown, *unknown` placed after the first row ("Development: task N of M") and before
    `*problems`. "task N of M" counts `self.tasks`, as it already does.
- `previous` and `next` (:162-168) already move within `self.tasks`; no change.

Tests, in `tests/test_development.py` (a helper writes three task files `a.yaml` `platform: mac`, `b.yaml` `platform:
windows`, `c.yaml` with none, each a capture):

- `test_only_the_tasks_that_fit_are_shown_with_a_count_of_the_others`, parametrized over `"windows"` (shows `b`, `c`; row
  `Not shown: 1 task for Mac`) and `"mac"` (shows `a`, `c`; row `Not shown: 1 task for Windows`). Pressing Next twice returns
  to the first and never shows the hidden task's title; the first row is `Development: task 1 of 2 Previous Next`
  (criterion 3).
- `test_with_no_task_that_fits_the_panel_says_so_and_offers_no_button`: two `mac` tasks and a wrong file,
  `pictures_from="windows"`: rows are exactly `No collection tasks for pictures from Windows.`, `Not shown: 2 tasks for Mac`,
  then the wrong file's red row; `buttons(rows) == []` (criterion 4).
- `test_when_the_source_is_not_known_every_task_is_shown_with_a_warning`: the three files, `pictures_from=None`: "task 1 of 3"
  and the `Where the pictures come from is not known…` row. And with only `any` tasks (the existing `RECORDING` and
  `CAPTURE` texts), `pictures_from=None` gives exactly the rows the panel gives today (compare with the expected list
  written out) (criterion 5).
- `test_the_panel_starts_on_the_first_unfinished_task_that_fits`: `a` (`mac`, unfinished) and `c` (`any`, unfinished),
  `pictures_from="windows"`: the panel's task is `c` (criterion 6).
- `test_pictures_from_is_mac_or_windows_or_not_known`: `pictures_from({"pictures_from": "windows"}) == "windows"`, the same
  for `"mac"`; `"linux"`, `5`, `None` and a missing field give `None` (criterion 9).
- `test_the_panel_made_from_a_hello_shows_only_the_tasks_that_fit`: `Panel.from_hello(folder, {"type": "hello",
  "tasks_folder": str(results), "pictures_from": "windows"})` over the three files shows "task 1 of 2" and the `Not shown`
  row, and its `results` is that folder; with no `tasks_folder` its `results` is `None`; with no `pictures_from` it shows
  all three (criterion 9). It fails first, since `from_hello` does not exist yet.

The existing `test_no_button_text_is_used_twice_in_any_state_of_the_panel` (:282) and the other panel tests are unchanged:
their task files have no `platform`, so nothing is hidden and no new row appears.

Done when: those pass with every existing test in the file.

## Step 3: the host learns where the pictures come from and tells the plugin

This touches the core, so it comes after the panel exists and its tests are written.

- `leafpeek/platform/__init__.py`: `def here(system: str | None = None) -> str | None`: `{"Darwin": "mac", "Windows":
  "windows"}.get(system or _platform.system())`, with a docstring: the computer this is running on, as a task's `platform`
  names it, or None for any other.
- `leafpeek/engine/inputs.py`: `FrameInput` (:52) gains the class attribute `pictures_from: str | None = None` with the
  comment: the computer the pictures come from, `mac` or `windows`, or None when this input cannot tell (replay, pushed
  frames). `LocalCapture` (:64) gains a property `pictures_from` returning `here()` (import `here` from `leafpeek.platform`,
  which the module already imports from, :18).
- `leafpeek/frames/clips.py`: `Clips` (:32) gains a property `pictures_from` returning `self._source.pictures_from`.
- `leafpeek/host/collecting.py`: `TaskCollector` (:56) gains a property `pictures_from` returning
  `getattr(self._clips, "pictures_from", None)`, so a `Clips`-like object without the attribute reads as not known.
- `leafpeek/host/plugins.py`:
  - `_Process.__init__` (:222-224) gains `pictures_from: str | None = None` as its last argument (after `on_collect`, which
    `Running` passes by position, so nothing shifts), documented with `tasks_folder`; in the
    `hello` (:247-249), `if pictures_from in ("mac", "windows"): hello["pictures_from"] = pictures_from`, inside the same
    `if tasks_folder is not None:` block, so only a plugin allowed to collect is told.
  - `Running` (:539-541): pass `getattr(self._collector, "pictures_from", None) if allowed else None` as that argument, by
    name. `getattr` keeps any collector without the attribute working (plan review 1, edit 5).
- `tests/test_plugins.py` `FakeCollector` (:821-823) gains `pictures_from=None` as a constructor argument kept on the object,
  for the new test. `tests/test_development.py` `FakeCollector` (:314-316) and `tests/test_host.py` `_Collector` (:557-559)
  need no change, since `Running` reads the value with `getattr`; they are listed here because `Running` now reads it.

Tests:

- a new `tests/test_platform_here.py` (tests/test_platform_base.py is about the shared types only):
  `test_here_names_mac_and_windows_and_nothing_else` (`here("Darwin")`, `here("Windows")`, `here("Linux")`), criterion 7.
- `tests/test_clips.py`: `test_the_pictures_come_from_the_computer_of_the_input`: `Clips(PushInput()).pictures_from is None`;
  a `Clips` over a `PushInput` subclass with `pictures_from = "windows"` gives `"windows"`; `LocalCapture().pictures_from ==
  "windows"` with `monkeypatch.setattr(leafpeek.platform._platform, "system", lambda: "Windows")` (no capture is opened);
  `TaskCollector(that_clips, tmp_path / "tasks").pictures_from == "windows"` (criterion 7).
- `tests/test_plugins.py`: `test_a_plugin_allowed_to_collect_is_told_where_the_pictures_come_from`:
  `FakeCollector(tmp_path / "tasks", pictures_from="windows")`, `collects={"collector"}`: the `hello.json` the test plugin
  writes has `"pictures_from": "windows"`. The two existing tests that check `tasks_folder` is absent (:862, :868) also
  assert `"pictures_from" not in` the hello, and a new case with `pictures_from=None` and leave to collect asserts it absent
  (criterion 8).

Done when: those pass with every test in tests/test_plugins.py, tests/test_collecting.py, tests/test_clips.py,
tests/test_run.py, tests/test_engine.py, tests/test_host.py and tests/test_development.py.

## Step 4: the plugin passes it to the panel

`leafpeek/devtools/development/main.py:33`: `Panel.from_hello(REPOSITORY / "tasks", message)`. The panel made in `__init__`
(:23), before any `hello`, stays without it (`None`).

Test: criterion 9 is covered by step 2's test of `Panel.from_hello`, which is the whole of what main.py does with the hello;
`test_the_development_plugin_runs_draws_its_panel_and_ends_a_leftover_recording` (:322) keeps running the real plugin
process against the repository's task files, with its `FakeCollector` giving `None`, and still finds "Development" or
"No collection tasks" in the panel. A test that the real process hides a task would depend on what is in the repository's
`tasks/` at the time, so it is not written.

Done when: tests/test_development.py passes.

## Step 5: the two existing tasks

`tasks/market-value-item.yaml` and `tasks/shop-scrolling.yaml`: after the `kind:` line, add
`platform: mac           # mac, windows or any` (aligned with the other comments).

Test: tests/test_tasks.py (unchanged) loads both. No test checks their `platform`: the task files are data that is deleted
when each task is finished, and a test on them would only repeat the files (plan review 1, edit 7). Criterion 10 is checked
by reading the two files in review.

Done when: tests/test_tasks.py passes.

## Step 6: the capability record

`docs/capabilities/tools/development-tasks/description.md`: add, before its last sentence, "A task can say which computer's
pictures it is for (`mac`, `windows` or `any`); the panel shows only the tasks that fit where the game's pictures come from,
and says how many others there are." Done when `tcw validate` is clean.

## Step 7: Documentation Sync

The project declares no `work.documentation` (`tcw work docs`) and AGENTS.md and CLAUDE.md have no Documentation Sync
section. The standing rules that fire are "keep docs/design.md up to date when a decision changes" and "keep the taxonomy and
capabilities up to date" (step 6; the taxonomy does not change). So:

- `docs/recordings.md`, "Collection tasks":
  - the opening paragraph (:59-67): the panel shows the tasks that fit where the game's pictures come from (a task for the
    other computer is not shown; a row counts those), and a task for one computer has "Mac only" or "Windows only" in its
    title.
  - the opening paragraph's example heading gains a task for one computer, such as `(Capture x5, Mac only) Market-value item`
    (plan review 1, edit 4).
  - the field table (:77-85) gains, after `kind`, the `platform` row exactly as in the spec (Decision 3), and its `title`
    row says the panel adds ", Mac only" or ", Windows only" inside the brackets for a task for one computer (edit 4).
  - the paragraph under it (:87-89) names "a `platform` other than `mac`, `windows` or `any`" among what makes a file wrong.
  - step 1, "Adding a task": one sentence: set `platform` when the task's pictures must come from one computer, such as
    anything that reads system-drawn text (design section 9).
  - "How it works inside" (:141-146): the `hello` holds `tasks_folder` and, when the host can tell, `pictures_from` (`mac` or
    `windows`).
- `docs/design.md` 12.5: the sentence that the Development plugin "shows the collection tasks" gains "that fit where the
  game's pictures come from" (edit 4).
- `docs/design.md` 12.5 (:1233): "its `hello` gains `tasks_folder`, …" gains "and, when its frame input can tell,
  `pictures_from` (`mac` or `windows`: the computer the game's pictures come from, so the plugin shows only the tasks for it;
  decided 2026-12-12)". Section 5.5: one sentence after the list of frame inputs: each input says, when it can, which
  computer its pictures come from (local capture: this computer; a frame stream: what its capture agent reports; replay and
  pushed frames: not known).

Done when: `grep -n "pictures_from" docs/recordings.md docs/design.md` finds each place and `grep -n "| \`platform\`"
docs/recordings.md` finds the row (criterion 11).

## Step 8: checks

`.venv/bin/pytest`, `.venv/bin/leafpeek check-rules leafpeek/` (exit 0) and `tcw validate` (clean) (criterion 12).

## Verification beyond the tests

- **The panel on the game** (QA plan scenarios 1 to 3), by the owner at the Mac at the end, with the other QA.
- **The panel on Windows** cannot be checked until `leafpeek run` captures on Windows (`platform.current` refuses Windows
  today, leafpeek/platform/__init__.py:35); the tests fake it. The Windows session checks it once capture works there.
- **The "not known" row** with a real non-local source cannot be seen through `leafpeek run`, which only uses local capture;
  it is covered by step 2's test.

## Traceability

| Spec criterion | Step |
|---|---|
| 1, 2 | 1 |
| 3, 4, 5, 6 | 2 |
| 7, 8 | 3 |
| 9 | 2, 4 |
| 10 | 5 |
| 11 | 6, 7 |
| 12 | 8 |
