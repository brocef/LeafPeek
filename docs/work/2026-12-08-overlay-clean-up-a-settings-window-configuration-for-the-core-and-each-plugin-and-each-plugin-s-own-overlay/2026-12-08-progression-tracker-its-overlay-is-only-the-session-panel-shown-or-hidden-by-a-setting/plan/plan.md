# Plan: the Progression Tracker's overlay is only its session panel, hidden by `shown`

Follows the spec beside this folder (`spec/spec.md`, with its "Changes after spec review 1"). Criterion numbers below
are the spec's acceptance criteria. This part changes no code of LeafPeek: it adds one stand-in test plugin, three
tests and two documents.

## Before starting

- **This starts only after the configuration part has landed** (it is this item's blocker:
  `…/2026-12-08-configuration-for-the-core-and-each-plugin-files-made-with-their-defaults-at-start-per-user-on-a-hosted`).
  This plan uses what that part brings, by the names its plan gives them:
  - `settings/plugins/<name>.yaml`, written by the host at construction with `started` and `shown` (and the plugin's
    own settings, of which the Tracker has none), under `<folder>/settings` when `Host` is given no
    `settings_folder` (its step 6);
  - the `setting` message, `{"type": "setting", "owner": ..., "name": ..., "value": ...}`, accepted by `Host.send`
    (its step 7);
  - each plugin's `shown` in the view, and the overlay's `Screen` leaving out the shapes and panel rows of a plugin
    whose `shown` is false (its step 8, the configuration spec's criterion 13);
  - `hello` carrying `settings`, and the kit tolerating its absence (its step 5);
  - `tests/test_host_settings.py`, the file that part makes for its host tests (its step 6).
  Before step 1, check these names in the landed code (`leafpeek/host/host.py`, `leafpeek/host/screen.py`,
  `leafpeek/plugin.py`). If one differs, use the landed name; the steps do not otherwise change.
- **No change to `leafpeek/plugins/progression_tracker/main.py` or its `plugin.yaml`** (spec, Design).
- **Work going on elsewhere.** Another agent may be changing `leafpeek/plugins/market_analyzer/` and
  `leafpeek/builtin/player_shop.py`. This plan changes neither; do not commit them with this item's work.
- After every step: `.venv/bin/pytest` passes, and `.venv/bin/leafpeek check-rules leafpeek/` exits 0.

## Decisions this plan makes (the spec left them open)

1. **The stand-in plugin is a new one, `tests/plugins/counter/`.** `good` cannot show that it got a click or how many
   states it got. `counter` counts the states it is given (by the distinct `state.time` values its drawing sees) and
   the clicks on its one button, `Count`; it draws one `Text` on the game and one panel row,
   `states <n> clicks <m>` with the button; its `data` is `{"states": n, "clicks": m}`. Its `plugin.yaml` asks for
   no events. Tests copy it into a temporary folder of plugins (`shutil.copytree`) and give that folder to `Host`,
   because `tests/plugins/` also holds plugins that crash or flood on purpose.
2. **The Tracker under test is a fresh copy of its module.** `main.py` keeps its `plugin` and `tracker` at module
   level, and `tests/test_progression_tracker.py` imports that module. The test of criterion 3 loads a second copy
   with `runpy.run_path(main.__file__, run_name="tracker_under_test")` (so `plugin.run()` under `__main__` is not
   called) and uses that copy's `plugin`, so nothing is shared with the other tests. The copy's `plugin._out` is set
   to an `io.StringIO`, so every drawing the kit writes can be read back, one JSON object per line.

## Steps

### 1. No settings of its own (criterion 1)

- `tests/test_progression_tracker.py`: `test_its_only_settings_are_started_and_shown`: `yaml.safe_load` of
  `leafpeek/plugins/progression_tracker/plugin.yaml` has no `settings` key; `leafpeek.Host(PushInput(), tmp_path)`
  made (not started) with an empty folder; `yaml.safe_load` of `tmp_path/settings/plugins/progression_tracker.yaml`
  is exactly `{"started": True, "shown": True}`.
- Done when: the test passes.

### 2. A hidden plugin still gets states and clicks (criterion 2)

- `tests/plugins/counter/plugin.yaml` and `tests/plugins/counter/main.py` (new, decision 1).
- `tests/test_plugins.py`: `counter` reads as a manifest with no events (beside the line that reads `off`, around
  `tests/test_plugins.py:207`), so a broken stand-in fails there first.
- `tests/test_host_settings.py`: `test_a_hidden_plugin_still_gets_states_and_clicks`:
  - a `Host(PushInput(), tmp_path / "data", [plugins])` with `counter` copied into `plugins`, started;
  - wait (the `until` of `tests/test_host.py`, 15 seconds) until `counter`'s view entry shows at least one state;
  - send `{"type": "setting", "owner": "counter", "name": "shown", "value": False}`; wait until its view entry has
    `shown` false;
  - send `{"type": "click", "plugin": "counter", "id": "Count"}` (as the web page would); wait until its `data` has
    `clicks` 1, and until its `states` has grown by at least 3 since it was hidden;
  - while hidden: its view entry still has its panel (`states … clicks 1`), its `Text` shape and its `data`; the
    overlay's shapes for the view (the `Display` helper of `tests/test_host.py`, given the view) hold no row, no text
    and no drag handle of it;
  - send `shown` `true`: the overlay's next shapes for the view hold its panel again, with the row it drew while
    hidden (`clicks 1`, and the state count it had reached).
- Done when: the test passes. It waits for real time, like the host tests beside it.

### 3. The Tracker keeps tracking and saving on those messages (criterion 3)

- `tests/test_progression_tracker.py`: `test_the_tracker_keeps_counting_and_saving_on_the_host_s_messages`, with
  the fresh copy of decision 2, in `tmp_path`. A `state` message here is `{"type": "state", "time": t, "values":
  {"exp": {"value": 20000, "read_at": t, "visible": True}, "exp_percent": {"value": 20.0, "read_at": t, "visible":
  True}}, "areas": {}, "scale": 1, "text_size": 1.0}`; an event is `{"type": "event", "event": {"kind": ...,
  "session": 1, "time": ..., "sequence": ..., "data": ...}}`. In this order:
  1. `hello` with `data_folder` `tmp_path` and `settings` `{}`;
  2. `state` at 1000 (the kit learns the buttons only from a drawing: `leafpeek/plugin.py:97`, `:158-160`, `:184`);
  3. `click` `Start session`;
  4. `state` at 1002: the first save of the running session (`current.json` with `exp` 0);
  5. events at 1003: `exp_progress` `{"amount": 100, "across_gap": False}` and `mesos_gained` `{"amount": 50}` (later
     than the click's 1000, since the Tracker drops earlier ones, `main.py:82`);
  6. `state` at 1006: less than 10 seconds since the last save, so `current.json` still holds `exp` 0;
  7. `state` at 1013: `current.json` now holds `exp` 100 and `mesos` 50 (the save every 10 seconds);
  8. `click` `End`, then `state` at 1016 (more than 2 seconds later): `sessions.jsonl` has one line, with `exp` 100
     and `mesos` 50, and `current.json` is gone.
  Every line the kit wrote to the copy's `_out` parses as a drawing with `shapes == []` and a non-empty `panel`
  (goal 1).
- Done when: the test passes. Step 6's check is what shows the saving comes from the 10-second rule and not from
  every state; if the times in the Tracker change, adjust the times here, not the Tracker.

### 4. Documents and records (one block, at the end)

The project declares no Documentation Sync entries (`tcw work docs` says none, and neither `AGENTS.md` nor
`CLAUDE.md` has the section). The documents below are those the spec's criterion 4 names.

- `docs/plugins.md`: the Progression Tracker's row in the table of plugins (line 10) adds that its panel can be
  hidden with its `shown` setting, and that it keeps tracking and saving while hidden.
- `docs/capabilities/plugins/progression-tracker/description.md`: add that I can hide the session panel with the
  Progression Tracker's `shown` setting, and that it keeps tracking and saving the session while hidden and shows it
  as it stands when shown again. No change to its status or gaps.
- `tcw validate` passes.

## Verification (what the tests cannot check)

- The QA plan comment (20261208T204728Z) on the owner's Mac with the game open: start a session, set `shown: false`
  in `~/LeafPeekData/settings/plugins/progression_tracker.yaml`, gain some EXP and mesos, set it back to `true`: the
  panel comes back with what was gained while hidden; `current.json` in
  `~/LeafPeekData/plugin-data/progression_tracker/` keeps changing while hidden; everything else on the overlay stays
  visible.
- A notice shown only while hidden ("could not save the session") is seen when the panel is shown again; not tested
  (spec, Risks), since nothing is lost and saving is retried every 10 seconds.

## Self-review against the spec

Every criterion has a step: 1 (step 1), 2 (step 2), 3 (step 3, which also checks goal 1), 4 (step 4), 5 (every
step), 6 (Verification). Every step traces back to one of them. Goal 2's second half (showing again shows the session
as it stands) has no new test, as the spec says; step 2 checks that the panel comes back with what was drawn while
hidden. Non-goals stay out: no change to the Tracker's code, no settings of its own, nothing for the Debugger or the
Market Analyzer.

## Risks

- **Step 2 depends on the configuration part sending states to a hidden plugin**; if that part stopped doing so, this
  test fails, which is its purpose (spec, Risks).
- **Step 3 depends on the Tracker's timing constants** (`SAVE_EVERY` 10 seconds, `LATE` 2 seconds in `main.py`); the
  test's times are chosen around them and name them in comments.
- **Step 2 waits for real time** and allows the same slack as the host tests beside it.
