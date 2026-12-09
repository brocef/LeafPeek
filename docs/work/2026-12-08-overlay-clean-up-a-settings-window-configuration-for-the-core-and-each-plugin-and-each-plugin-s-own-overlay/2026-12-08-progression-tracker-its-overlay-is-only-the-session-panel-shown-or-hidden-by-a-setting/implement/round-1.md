# Implement round 1: the Progression Tracker's overlay is only its session panel, hidden by `shown`

The first implement round; there is no earlier rejection to answer. Not committed: the orchestrator commits.

## Names checked against the landed code (before step 1)

The plan took these names from the configuration part's plan. Each was checked in the code as it is after c52861a
(configuration), a282a75 (logs) and aa708e3 (Debugger), and every one is as the plan says:

- `leafpeek.Host(frames, folder, plugins, ..., settings_folder=None, local=False)`, writing `settings/plugins/<name>.yaml`
  under `<folder>/settings` at construction (`leafpeek/host/host.py:36-60`);
- `Host.send` accepting `{"type": "setting", "owner", "name", "value"}` and `{"type": "click", "plugin", "id"}`
  (`leafpeek/host/host.py:140-153`);
- each plugin's `shown` in the view (`host.py:138`), and `Screen.shapes` leaving out a plugin's shapes and panel when it is
  false (`leafpeek/host/screen.py:179-185`, `:217`);
- `hello` carrying `settings`, and the kit tolerating its absence (`leafpeek/plugin.py`, `receive`);
- `tests/test_host.py`'s `until` (15 seconds) and `Display`; `tests/test_host_settings.py`'s `make`, `entry`, `rows`,
  `running`.

The Tracker declares no settings in its `plugin.yaml`. At the orchestrator's request, `tests/test_host_settings.py`'s
Debugger-only `DEBUGGER` mapping was replaced by one helper, `declared(name)`, which reads any bundled plugin's declared
settings and their defaults from its own `plugin.yaml` (`{}` when it declares none). It is used in the check of every
bundled plugin's file in `test_files_are_made_with_the_defaults` and in the Debugger check of
`test_a_missing_setting_is_added_and_started_false_is_kept`. That check had started failing once the deal labels item
added four settings to the Market Analyzer's `plugin.yaml`; it now covers the Debugger, the Tracker and the Market
Analyzer whatever they declare.

## What was done, step by step

| Step | Where | What |
|---|---|---|
| 1 | `tests/test_progression_tracker.py`, `test_its_only_settings_are_started_and_shown` | The Tracker's `plugin.yaml` has no `settings`; a `Host` made (not started) in an empty `tmp_path` writes `settings/plugins/progression_tracker.yaml` as exactly `{"started": True, "shown": True}` (criterion 1). |
| 2 | `tests/plugins/counter/plugin.yaml`, `tests/plugins/counter/main.py` (new) | The stand-in of decision 1: counts distinct `state.time` values and clicks on its `Count` button, draws one `Text` ("counter on the game") and one row `states <n> clicks <m>` with the button; `data` is `{"states": n, "clicks": m}`; asks for no events. |
| 2 | `tests/test_plugins.py:221` | `counter` reads as a manifest with no events, beside the line that reads `off`. |
| 2 | `tests/test_host_settings.py`, `test_a_hidden_plugin_still_gets_states_and_clicks` | With `counter` copied in through the file's `make` and started: wait for a state; send `shown: false`; send a `click` on `Count` as the web page would; wait until `clicks` is 1 and `states` has grown by at least 3 since it was hidden. While hidden the view still holds its row (`… clicks 1`), its `Text` and its `data`; the overlay's shapes for the whole view (`Display` of `tests/test_host.py`) hold no row text, no `Count` button and no `Text` of it, but keep its `counter: on` toolbar button; the shapes for a view of `counter` alone hold one drag handle, the toolbar's. After `shown: true` the overlay's next shapes hold its button, its `Text`, its second handle and the row drawn while hidden (`clicks 1`, with the state count reached while hidden) (criterion 2). |
| 3 | `tests/test_progression_tracker.py`, `test_the_tracker_keeps_counting_and_saving_on_the_host_s_messages` | A fresh copy of the Tracker's module through `runpy.run_path(..., run_name="tracker_under_test")`, its `plugin._out` an `io.StringIO`, in `tmp_path`, given through `plugin.receive`: `hello`; `state` 1000; click `Start session`; `state` 1002 (`current.json` `exp` 0); `exp_progress` 100 and `mesos_gained` 50 at 1003; `state` 1006 (`current.json` still `exp` 0); `state` 1013 (`current.json` `exp` 100, `mesos` 50); click `End`; `state` 1016: one line in `sessions.jsonl` with `exp` 100 and `mesos` 50, `current.json` gone. All 7 drawings the kit wrote (five states, two clicks) have `shapes == []` and a non-empty `panel` (criterion 3, goal 1). |
| 4 | `docs/plugins.md:10` | The Progression Tracker's row: its panel is all it draws; its `shown` setting hides the panel, and it keeps tracking and saving the session while hidden. |
| 4 | `docs/capabilities/plugins/progression-tracker/description.md` | Adds: "I can hide the session panel with the Progression Tracker's `shown` setting; it keeps tracking and saving the session while hidden, and shows it as it stands when I show it again." Status and gaps unchanged, as `capabilities.yaml` declares (changed: `plugins/progression-tracker`; no taxonomy change). |

No change to `leafpeek/plugins/progression_tracker/main.py`, its `plugin.yaml`, `leafpeek/plugin.py` or `leafpeek/host/*`,
as the plan says.

## Each test seen red

The counter plugin was written just before its tests rather than after; to make up for that, each new test was made to
fail against broken behaviour, without changing any file of the repository (the breakages are pytest plugins loaded with
`-p` from the scratch folder):

- host test, the host dropping clicks (`Running.click` doing nothing): fails waiting for `clicks` 1;
- host test, the host no longer sending states to `counter` once it has drawn: fails waiting for the state count to grow;
- host test, the overlay drawing every plugin whatever its `shown`: fails on "no row of it in the overlay's shapes";
- step 1, a copy of the Tracker whose `plugin.yaml` declares a setting: fails on "no `settings`";
- step 3, a copy whose `rows` also returns a `Text`: fails on "every drawing has `shapes == []`";
- step 3, a copy with `SAVE_EVERY` 1000: fails at the state at 1013 (`(0, 0) != (100, 50)`).

The first run of step 3 also failed on its own count of drawings (8 expected); the kit draws once per state and once per
click, 7 in all, and the test was corrected.

## What the plan got wrong

- **Step 3's first save is at 1000, not 1002.** The kit draws again after every click, with the last state it was given
  (`leafpeek/plugin.py`, `receive`, the `click` branch), so the click on `Start session` makes the Tracker draw at time
  1000 with `_saved_at` still 0, and it saves there. At 1002 nothing is saved (2 seconds since); `current.json` still
  holds `exp` 0, so the plan's check passes, and the checks at 1006 and 1013 hold as the plan says (1013 is 13 seconds
  after the save at 1000). The test's comment says where the first save is.
- **"Every drawing the kit writes" includes the two clicks' drawings**, which the plan did not mention; the test counts 7.
- **Step 2's "no row, no text and no drag handle of it"** needed a choice the plan left open: the overlay keeps the hidden
  plugin's `counter: on` button in its toolbar (the configuration part's criterion 13, `tests/test_host.py`
  `test_a_plugin_that_is_not_shown_draws_nothing_but_keeps_its_button`), and the host also runs the three bundled plugins,
  whose own handles are in the overlay. So the test checks the counter's texts against the whole view and counts handles
  in a view of `counter` alone (one handle, the toolbar's, while hidden; two when shown).

No change to the spec. The plan was not edited, since none of these changes what it asks for; they are recorded here.

## Documentation Sync

The project declares no Documentation Sync entries (`CLAUDE.md` has no such section). The documents the spec's
criterion 4 names were updated (step 4). `docs/design.md` describes no Tracker overlay detail that changed.

## Results (commands run at the end of this round)

- `.venv/bin/pytest -q tests/test_host_settings.py` after the `declared` change: 16 passed.
- Full suite, `.venv/bin/pytest -q`: 1448 passed, 4 skipped, no failures. (Earlier runs this round, while the deal labels
  item was part-way through its own files, failed only in that item's files and in the `BUNDLED` check that `declared` now
  fixes; none involved the Tracker or `counter`.)
- `.venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved, exit 0.

Criterion 6 (QA by hand, with the game open) is for the qa stage, following the QA plan comment of 20261208T204728Z.
