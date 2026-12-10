# Plan: one name for apps and plugins, and for sessions

Spec: `spec/spec.md` beside this folder. Line numbers are those of commit `cad4dfe`; if they have moved, find the lines
with the `grep` given in each step.

Every step leaves `.venv/bin/pytest` passing, `.venv/bin/leafpeek check-rules leafpeek/` exiting 0 and `tcw validate`
clean, and changes nothing under `docs/work/` except this item's folder (`git status --short docs/work`). No step
reads or writes the player's data folder. The order is: documents and records (steps 1 and 2), then code (steps 3 to
5). No step moves stored data, because nothing stored is renamed (spec, "Stored data"), so there is no child item.

**Before starting**, check the plugin-architecture item
(`2026-12-05-a-server-package-.../2026-12-08-plugin-architecture-one-contract-...`). If it has changed
`docs/design.md` sections 12.3 or 12.5 since `cad4dfe`, work from its text; the words of steps 1 and 2 apply the same.

## Step 1: documents and records say "plugin" instead of "app"

Changes `docs/design.md`, `docs/recordings.md`, `docs/taxonomy/` and `docs/capabilities/`. No code.

- `docs/design.md`, every line before `## 19. Review history` that `grep -n -i -w -E 'apps?' docs/design.md` prints
  (3, 55-56, 70, 75, 80, 113, 123, 176-181, 198-203, 373, 841, 871-901, 1099-1238, 1314-1341, 1358-1361, 1391,
  1478-1482, 1531-1542, 1599-1617, 1678-1685, 1735-1745), except :500 (`browser-app`) and :1582 (another project's
  "desktop app"):
  - section 3: the term **App** (:176-177) is replaced by **Plugin**: "a program that runs as its own process and connects
    to the core through the plugin protocol (section 12.3). The host starts the plugins on its own computer
    (`docs/plugins.md`); a plugin on another computer will connect over the network." **Program** (:180) becomes "a
    plugin or an embedding application"; **Host** (:181) "manages plugins";
  - the renames of spec decision 1: "app protocol" to "plugin protocol", "app kit" to "plugin kit", `serve_apps` to
    `serve_plugins` (:1110, :1117), `/engines/<name>/apps` to `/engines/<name>/plugins` (:1138), `from leafpeek.app
    import connect` to `from leafpeek.plugin import connect` (:1150), the `apps` subcommand to `plugins` (:1358),
    "map-visit log app" to "map-visit log plugin" (:1682), section titles 12.3 "Plugins and the plugin protocol",
    16.2 "RuneLite as a model for the host and plugins", milestone 3 "Plugins and the host";
  - 12.5 (:1201): "A **plugin** is an app that the host starts" becomes "The host starts the plugins in its plugin
    folders"; the rest of 12.5 says "plugin" for "app";
  - 12.1's table row **App** becomes **Plugin**, and "Most tools should be apps" becomes "Most tools should be plugins";
  - the package layout (:1531) names `protocol.py` "the plugin protocol".
- `docs/recordings.md:87`: "app records that moment by itself" becomes "`leafpeek run` records that moment by itself".
- Taxonomy, identifiers unchanged (spec decision 5; no `tcw taxonomy rename`): by hand, the `name:` line of each
  `tcw-taxonomy.yaml` (`app` Plugin, `app/app-protocol` Plugin protocol, `app-connection` Plugin connection,
  `app-and-extension-management` Plugin and extension management; `app/manifest` keeps Manifest), and the
  `description.md` of `app`, `app/app-protocol`, `app/manifest`, `app-connection`, `app-and-extension-management`,
  `host` and `rules-check`: "app" becomes "plugin", and `app/description.md` drops "what other tools call a plugin".
  The `leafpeek.taxonomy/app...` identifier lines in other records stay.
- Capabilities, identifiers unchanged (spec decision 5): the `name:` line of `apps/connect/tcw-capability.yaml`
  ("Write a plugin in any language"), `host/manage-apps/tcw-capability.yaml` ("Install and run plugins while
  LeafPeek runs"), `host/isolation` ("Keep plugins from breaking each other") and `tools/test-kit` ("Test my readers
  and plugins"), and "app" to "plugin" in the text of `apps/connect`, `host/manage-apps`, `host/isolation` and
  `tools/test-kit` (`grep -r -i -w -E 'apps?' docs/capabilities | grep -v leafpeek.taxonomy/` lists them).

Done when: spec criterion 1 holds; `grep -r -i -w -E 'apps?' docs/taxonomy docs/capabilities | grep -v
'leafpeek\.taxonomy/app'` prints nothing; `tcw taxonomy list --json` shows the names Plugin, Plugin protocol, Plugin
connection and Plugin and extension management; `tcw validate` is clean; `git status --short docs/work`
shows only this item; `.venv/bin/pytest` passes (nothing it runs changed).

## Step 2: documents and records give the three meanings of "session" their words

Changes `docs/design.md`, `docs/taxonomy/` and `docs/capabilities/`. No code; `docs/plugins.md` and `README.md` change
with the code they describe (steps 3 and 4).

- `docs/design.md`, before section 19:
  - section 3: **Session** (:159) becomes "a stretch of play the player starts and ends, such as the Progression
    Tracker's". New **Stint**: "one continuous stretch of one character in one game window (section 7.4)". **Gap**
    (:160) says "inside a stint"; **Event** (:162) gives `stint_started` as its example. New **Collection guide**: "a
    YAML file that guides `leafpeek collect` through the steps of a recording (section 13)";
  - the core's meaning becomes "stint" in 7.3, 7.4 (title "Characters and stints"; :779-822), 7.5 (:827, the table at
    :834: `stint_started`, `stint_ended`), 8 (:935, :949, :957), 12.4 (:1196-1197), 12.6 (:1310, :1316, :1334), 14
    (:1458-1473), 15 (`state.py`'s comment :1516, `sessions.py` :1528 becomes `stints.py`), 17 (:1670, :1682) and 18
    (:1756);
  - in 12.5, at the end of its "What exists now" paragraph (12.5 has no list of plugin messages), one sentence: "A `plugin.yaml` that still names `session_started` or
    `session_ended` gets a warning in the core's log naming the new kind (decided 2026-12-10; removed at the 1.0
    freeze)"; and in milestone 5's list (section 17) "remove that warning";
  - the collect tool's meaning becomes "collection guide" in 13 (:1372-1376: "`leafpeek collect <guide>`", "kept in
    `guides/`") and 15 (:1511 `guide.py`, :1545 `guides/`, :1550);
  - :10 ("a session log") keeps the word: it is the player's meaning.
- Taxonomy, identifiers unchanged: by hand, the `name:` lines of `game-state/session` (Stint) and `session-tracking`
  (Stint tracking) and their descriptions, and the descriptions of `event` ("with a stint identifier") and `game-state/gap` ("in a
  stint"). `frame/recording/session-file` keeps its folder: `name: Collection guide`, and its description says "a
  guide for a collection recording".
- Capabilities, identifiers unchanged: `state/sessions` `name: Follow stints and characters` and its description
  ("stint start and end events"); `helpers/exp-progress`'s description ("stint totals"); `tools/collect`
  `name: Collect data with collection guides` and its description ("a collection guide").

Done when: spec criteria 2 and 3 hold; `tcw validate` is clean; `git status --short docs/work` shows only this item;
`.venv/bin/pytest` passes.

## Step 3: code: the core's session becomes a stint, with a warning for old event names

The riskiest step, since it changes names plugins use; it comes after the documents that state the decision.

- `leafpeek/engine/state.py`: docstring (:1) "stints"; `Event.session` (:26) becomes `stint`; `_Events.session`
  (:100) becomes `stint`; `self._session` (:122, :180, :189, :299) becomes `self._stint`; the comment `# Sessions`
  (:185) `# Stints`; kinds `session_started` (:193) and `session_ended` (:196) become `stint_started` and
  `stint_ended`; `out.session` (:193, :196, :304) becomes `out.stint`.
- `leafpeek/engine/subscriptions.py:46,61`: `event.session` and `last.session` become `.stint`. Add the table
  `RENAMED = {"session_started": "stint_started", "session_ended": "stint_ended"}  # old event names, warned about
  until the 1.0 freeze (design 12.5)`, and in `Subscription.__init__` (:20), for each of its kinds in `RENAMED`:
  `log.warning("a subscription asks for %s, which is now called %s", old, new)` (plan review 1, edit 6).
- `leafpeek/plugin.py:54`: `session: int` becomes `stint: int`.
- `leafpeek/host/plugins.py`: the key tuple at :528 names `stint`. Import `RENAMED` from
  `leafpeek.engine.subscriptions`, and in `find` (:96-107), after a manifest is read, for each of its `events` in `RENAMED`: `log.warning("the plugin
  in %s asks for %s, which is now called %s", path, old, new)`. The plugin is still found.
- `leafpeek/helpers/exp.py:32`, `gains.py:34`, `deaths.py:29,32`: the kind and the comment.
- `leafpeek/plugins/debugger/plugin.yaml:3` and `main.py:175`: the two kinds.
- `leafpeek/tools/events.py:27-28`: keys `stint_started`, `stint_ended`; text `f"stint {event.stint} started"` and
  `f"stint {event.stint} ended: {d['reason']}"`.
- `examples/exp_tracker.py:8,22`: the kind.
- Docstrings: `leafpeek/plugins/market_analyzer/main.py:50` ("a new stint begins"), `leafpeek/builtin/status_bar.py:228`
  ("characters and stints").
- `docs/plugins.md:184`: the `event` message's fields are `kind`, `stint`, `time`, `sequence`, `data`, with one line
  beside them defining a stint: one continuous stretch of one character in one game window, started and ended by
  the core (plan review 1, edit 7).
- Tests changed: `tests/test_state.py` (kinds at :58, :190-194, :232, :259; `e.session` at :184, :218, :243, :258,
  :279, :318, :424, :456 becomes `e.stint`; the tests at :176, :187, :227, :262, :269, :416, :449 say "stint" for
  "session" in their names), `tests/test_engine.py:26,127,131,162,168`, `tests/test_subscriptions.py:23,24`,
  `tests/test_events_command.py:34,38,48` ("stint 1 started", "stint 1 ended: window_gone"),
  `tests/test_debugger.py:112,181` and `tests/test_progression_tracker.py:268` (`"session": 1` becomes `"stint": 1`),
  `tests/test_helpers.py:61` (`test_totals_start_again_with_a_new_stint`).
- Tests added, each failing before this step:
  - `tests/plugins/stints/plugin.yaml` (`title: Stints`, `command: [python, main.py]`, `events: [level_up]`) and
    `main.py`, which with `leafpeek.plugin.Plugin` keeps the last event and draws `Text(1, 2, str(event.stint))`;
    and in `tests/test_plugins.py`, `test_a_plugin_is_told_the_stint_of_each_event`: start `stints` with the `start`
    fixture, wait until it draws `(Text(1, 2, "none"),)` (it draws that until its first event, so the test knows it has
    subscribed), publish `Event("level_up", 3, 1.0, 1, {"old": 41, "new": 42, "across_gap": False})`, and `until` its
    drawing is `(Text(1, 2, "3"),)` (spec criterion 5; before the change the kit's `Event` has no `stint` and the
    plugin draws nothing);
  - `test_a_plugin_asking_for_an_old_event_name_is_told_the_new_one` in `tests/test_plugins.py`, written like
    `test_a_plugin_in_a_folder_named_core_is_not_started` (:264): `tmp_path / "old" / "plugin.yaml"` with a
    title, a command and `events: [session_started]`; `host.find([tmp_path])` returns its manifest, and `caplog` has exactly one warning that names
    its folder and `stint_started` (spec criterion 7);
  - `test_a_subscription_to_an_old_event_name_is_told_the_new_one` in `tests/test_subscriptions.py`:
    `Subscription(["session_ended", "level_up"])` logs exactly one warning, naming `session_ended` and `stint_ended`
    (spec criterion 7).

Done when: spec criteria 4 to 8 hold; `grep -r -n -i 'session' leafpeek/engine leafpeek/helpers leafpeek/plugin.py
leafpeek/plugins/debugger leafpeek/tools/events.py leafpeek/builtin/status_bar.py examples | grep -v
'leafpeek/engine/subscriptions.py:.*RENAMED = '` prints nothing; `grep -n -i 'session' leafpeek/host/plugins.py` prints
only the operating system's `start_new_session` lines; `.venv/bin/pytest` passes.

## Step 4: code: the collect tool's session file becomes a collection guide

- `git mv sessions guides`; in `guides/example.yaml` the header says "An example collection guide for `leafpeek
  collect` ... Run it with: leafpeek collect guides/example.yaml".
- `git mv leafpeek/frames/session.py leafpeek/frames/guide.py`: docstring "Collection guides for `leafpeek collect`",
  kept under `guides/`; `SessionError` becomes `GuideError`, `Session` becomes `Guide`.
- `leafpeek/frames/__init__.py:1`: "guided collection".
- `leafpeek/tools/collect.py`: the import (:32), docstring (:1-11), the parameter `session_path` becomes `guide_path`
  and the local `session` becomes `guide` (:100-218), the recording's notes `f"guide {...}: {guide.purpose}"` (:190),
  the printed `guide: ...` (:197), the argument `guide` with help "a collection guide, such as guides/example.yaml"
  (:231), `--name` and `--set` help (:232, :234), `args.guide` (:252), and the command's description (:257).
- `README.md:63-64`: "`leafpeek collect GUIDE`: guided data collection from a collection guide such as
  `guides/example.yaml`".
- Tests: `git mv tests/test_sessions.py tests/test_guides.py` (docstring, `from leafpeek.frames import guide`, the
  folder `guides`, the test `test_each_guide_loads_and_lasts_at_most_ten_minutes`); `git mv
  tests/test_session_and_sampling.py tests/test_guide_and_sampling.py` (the import and `guides/example.yaml`);
  `tests/test_collect.py` (its uses of `Session`, `session` and `sessions/`, found with `grep -n -i session`).

Done when: spec criterion 9 holds; `grep -r -n -i 'session' leafpeek/tools/collect.py leafpeek/frames guides
tests/test_guides.py tests/test_guide_and_sampling.py tests/test_collect.py` prints nothing (this also catches
`session_path` and `SessionError`); `ls sessions
leafpeek/frames/session.py` fails; `.venv/bin/pytest` passes.

## Step 5: code: the whole-run recording's name

- `leafpeek/host/diagnostics.py:130`: `self._clips.save("run", until_closed=True)`.
- `tests/test_clips.py:339`: the expected names for `--record` become `{"run"}`; this fails before the change (plan
  review 1, edit 3). `tests/test_clips.py:76,81,114` call `clips.save` with the name themselves, and take `"run"` and
  `"auto-run"` only for their words.
- The label window's variables named `session` stay (spec non-goals; plan review 1, edit 1).
- Docstrings that name the recording `auto-session-20261204-105026` (`leafpeek/builtin/slots.py:1`, `inventory.py:1`,
  `descriptions.py:1`, `shop.py:4`, `leafpeek/tools/build_templates.py:99`) keep that name: it is the real folder's.

Done when: spec criterion 10 holds; `grep -n -i session leafpeek/host/diagnostics.py tests/test_clips.py` prints
nothing; `.venv/bin/pytest` passes.

## Step 6: Documentation Sync

The agent guide (`AGENTS.md`, `CLAUDE.md`) has no Documentation Sync entries, and `tcw work docs` reports none
declared. The documents this change touches are named in the steps that change them: `docs/design.md`,
`docs/recordings.md` and the records (steps 1 and 2), `docs/plugins.md` (step 3) and `README.md` (step 4). Checked by
hand: `docs/displays.md` keeps "Start session" (the tracker's, :21) and `browser-app` (:122-132); the findings documents
keep their words (Nexon's Mac app; recordings of their day). `AGENTS.md` and `CLAUDE.md` use neither word. No further
step.

## Step 7: checks

- `.venv/bin/pytest` passes; `.venv/bin/leafpeek check-rules leafpeek/` exits 0; `tcw validate` is clean (spec
  criterion 11).
- `git status --short docs/work` shows only this item's folder.
- Spec criteria 1 to 4 and 9 re-run as written, on the final tree.

## Changes after plan review 1

Plan review 1 (comment 2026-12-10T18:35) asked for nine edits, made before any code:

1. Step 5 no longer renames the label window's variables; it keeps the `auto-run-*` recording name.
2. Steps 1 and 2 keep every taxonomy and capability identifier and change only names and descriptions, with no
   `tcw taxonomy rename`; the "done when" of step 1 and spec criterion 2 leave out the identifier lines.
3. Step 5 names `tests/test_clips.py:339` as the test that fails before the change.
4. The "done when" searches of steps 3 to 5 drop `-w`, use `-i`, cover `tools/events.py`, `host/plugins.py` and
   `builtin/status_bar.py`, and leave out known exceptions by file.
5. Step 3 changes `tests/test_subscriptions.py:23` as well as :24.
6. Step 3 adds the old-name warning to `Subscription.__init__`, with `RENAMED` kept there and imported by the host,
   and a test that fails without it.
7. Step 3 adds a one-line definition of "stint" to `docs/plugins.md`.
8. The design line numbers of steps 1 and 2 are corrected (section 3 is at :159-181, 12.5's plugin line at :1201).
9. The spec lists web sign-in sessions among the borrowed meanings that are out of scope.

## Changes during implement

Found while building (implement round 1):

1. Step 1's "done when" and spec criterion 2 use `tcw taxonomy list --json`; plain `tcw taxonomy list` prints only
   identifiers.
2. Step 2's warning sentence went at the end of 12.5's "What exists now" paragraph, because 12.5 has no list of plugin
   messages. It names the old kinds as "`session_` in place of `stint_`" rather than writing them out, so that
   criterion 3's search stays clean.
3. Step 3's stint test first waits for the plugin's first drawing ("none"). A plugin subscribes only after it has
   started, so an event published straight after `start` could be lost; the test raced without the wait.
4. Step 4 adds `test_there_is_at_least_one_guide` to `tests/test_guides.py`, so that an empty or misnamed `guides/`
   folder fails instead of leaving the parametrized test with nothing to run, and `tests/test_collect.py` checks the
   printed `guide: test` line, which is the test that failed before the code changed.

## Verification beyond the tests

- That the design reads well with the new words is for the reviewer and the owner: criteria 1 and 3 only prove the old
  words are gone.
- The QA plan (comment of 2026-12-10) has the owner confirm the tracker is unchanged with a session kept from before,
  and that the Debugger lists `stint_started` and `stint_ended`, which needs the game.

## Traceability

| Spec criterion | Step |
|---|---|
| 1 | 1 |
| 2 | 1, 2 |
| 3 | 2 |
| 4, 5, 6, 7, 8 | 3 |
| 9 | 4 |
| 10 | 5 |
| 11 | every step, 7 |
