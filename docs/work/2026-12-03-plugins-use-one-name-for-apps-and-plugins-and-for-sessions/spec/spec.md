# Spec: one name for apps and plugins, and for sessions

Request: `request/request.md` beside this folder. Counts below were taken on 2026-12-10 at commit `cad4dfe`, with
`grep -o -i -w -E 'apps?'` and `grep -o -i -w -E 'sessions?'` (whole words, any case; `serve_apps`-style names
counted separately).

## Capability changes

No capability is added or removed, and nothing anyone can do changes. Names and descriptions of these records change
(listed in `capabilities.yaml`):

- capabilities `apps/connect`, `host/manage-apps`, `host/isolation` and `tools/test-kit`: "app" becomes "plugin" in
  their names and descriptions (`apps/displays`, `apps/embed`, `apps/frames` and `apps/overlay` already use neither
  word in their text) (`host/settings` and
  `plugins/market-analyzer` name `leafpeek.taxonomy/app...` identifiers only, which stay);
- `state/sessions` ("Follow sessions and characters") and `helpers/exp-progress`: the core's session becomes a stint;
- `tools/collect` ("Collect data with guided sessions"): a session file becomes a collection guide.

Their identifiers (folder paths) stay as they are, because completed work items name them (Design, decision 5).

Taxonomy terms keep their identifiers too, for now (Design, decision 5); only their names and descriptions change:
`app` is named "Plugin", `app/app-protocol` "Plugin protocol", `app/manifest` keeps "Manifest", `app-connection`
"Plugin connection", `app-and-extension-management` "Plugin and extension management", `game-state/session` "Stint",
`session-tracking` "Stint tracking", and `frame/recording/session-file` "Collection guide". The descriptions of
`event`, `game-state/gap`, `host` and `rules-check` change their words.

## Problem

Two words each mean two things.

**"App" and "plugin".** The design defines an **app** as "a program that runs as its own process and connects to an
engine through the app protocol ... Apps are what other tools call plugins" (`docs/design.md:59-60`), and a **plugin**
as "an app that the host starts" (`docs/design.md:221`). The code, `docs/plugins.md`, `docs/displays.md`, the settings
files and everything the player sees already say "plugin": no Python identifier, settings key, file name or log text
in `leafpeek/` uses "app" in this meaning. "App" in this meaning survives only in documents and records:

| Where | Uses of `app`/`apps` | In this meaning |
|---|---|---|
| `docs/design.md` | 106 | about 100; the rest are `browser-app` (:500), a "desktop app" of another project (:1582), and section 19, the review history |
| `docs/recordings.md` | 1 | :87 ("app records that moment by itself", meaning `leafpeek run`) |
| `README.md`, `docs/displays.md`, `docs/findings-m0-situations.md` | 1, 3, 3 | none: `browser-app`, and Nexon's Mac app |
| `docs/plugins.md`, `AGENTS.md`, `CLAUDE.md` | 0 | — |
| taxonomy (`docs/taxonomy/`) | 21 in 13 files | all; folders `app/`, `app/app-protocol/`, `app/manifest/`, `app-connection/`, `app-and-extension-management/` |
| capabilities (`docs/capabilities/`) | 18 in 12 files | all; folders `apps/` (5 capabilities) and `host/manage-apps/` |
| code (`leafpeek/`, `examples/`, `tools/`) | 14 in 5 files | none: the `browser-app` command (`leafpeek/tools/browser_app.py`), and the Mac's applications (`leafpeek/platform/mac/permissions.py:13-27`, `probe.py:78-79`, `overlay.py:165` `self._app`) |
| tests | 9 in 1 file | none: `tests/test_browser_share.py:220-255`, the `browser-app` command |
| work items (`docs/work/`) | 225 in 111 files | records; not changed |

**"Session".** Three meanings, plus two borrowed ones:

1. **The core's session**: one continuous stretch of one character in one game window, started and ended by the core
   (`docs/design.md:42`, section 7.4; `leafpeek/engine/state.py:186-196`). Plugin authors and embedding programs see
   it as the event kinds `session_started` and `session_ended`, the field `session` of every event
   (`leafpeek/plugin.py:54`, `leafpeek/engine/state.py:26`), and the key `session` of the `event` message a plugin
   receives (`leafpeek/host/plugins.py:528`, `docs/plugins.md:184`). The player sees it only in the Debugger's list of
   events and in `leafpeek events` (`leafpeek/tools/events.py:27-28`, "session 1 started").
2. **The Progression Tracker's session**: what the player starts, pauses and ends with buttons on the game
   (`leafpeek/plugins/progression_tracker/main.py:272-293`: "Start session", "session running ..."). The button's text
   is also its id in the display protocol (`docs/displays.md:21`, `tests/test_host.py:157`). Ended ones are kept in
   `sessions.jsonl` (`main.py:233`) and the current one in `current.json` (`main.py:174`), in the plugin's data folder.
3. **The session file of `leafpeek collect`**: a YAML plan of the steps of a guided recording, kept in `sessions/` in
   the repository (`sessions/example.yaml`, `leafpeek/frames/session.py`, `leafpeek/tools/collect.py:231`).
4. Borrowed: the whole-run recording of `leafpeek run --record` is saved under the name `session`
   (`leafpeek/host/diagnostics.py:130`), giving folders `auto-session-<time>` (`leafpeek/frames/clips.py:72`).
   Local variables named `session` in the label window (`leafpeek/tools/label.py:68-273`, `tests/test_labels.py`,
   `tests/test_label_window.py`) hold a `Labelling`.
5. Not ours: pytest's session (`tests/conftest.py:193`), an operating-system process session
   (`start_new_session`, `leafpeek/host/plugins.py:231-234`, `tests/plugins/escapes/main.py`), and a web sign-in
   session (a browser's signed-in visit to a server), which the plugin-architecture item uses.

| Where | Uses of `session`/`sessions` | Split |
|---|---|---|
| `docs/design.md` | 76 | about 60 the core's; 5 the session file (:1372-1376, :1511, :1545, :1550); 1 a tool idea (:10); the rest in section 19 |
| `docs/plugins.md`, `docs/displays.md`, `README.md`, findings | 4, 1, 3, 5 | the tracker's (plugins.md:10, displays.md:21, README:123); the event field (plugins.md:184); session files (README:63-64) |
| taxonomy | 9 in 8 files | the core's (`game-state/session`, `session-tracking`, `event`, `game-state/gap`); the session file (`frame/recording/session-file`) |
| capabilities | 14 in 7 files | the core's (`state/sessions`, `helpers/exp-progress`); the tracker's (`plugins/progression-tracker`); session files (`tools/collect`) |
| code | 152 in 20 files | the tracker's 69 (`progression_tracker/main.py`); the session file 56 (`tools/collect.py` 32, `frames/session.py` 21, `sessions/example.yaml` 2, `frames/__init__.py` 1); the core's about 37 in 12 files (`engine/state.py` 15, `tools/events.py` 6, `debugger/` 4, helpers 4, `engine/subscriptions.py` 2, `examples/exp_tracker.py` 2, `plugin.py` 1, `host/plugins.py` 1 of 3, two docstrings); the label window 20 (`tools/label.py`); the recording name 1, and 6 docstrings naming the recording `auto-session-20261204-105026` |
| tests | 164 in 23 files | the tracker's 78 (`test_progression_tracker.py`) plus 13 "Start session" clicks (`test_host.py`, `test_host_process.py`); the core's about 40 (`test_state.py` 24, `test_engine.py` 5, `test_events_command.py` 3, `test_subscriptions.py` 2, `test_debugger.py` 2, `test_helpers.py` 1); the session file about 25 (`test_session_and_sampling.py`, `test_sessions.py`, `test_collect.py`); the label window 32; the recording name 5 (`test_clips.py`); pytest's and the operating system's the rest |
| work items | 612 in 200 files | records; not changed |

**Names stored in the player's data.** Listed (names only) in `~/LeafPeekData` on 2026-12-10:
`plugin-data/progression_tracker/sessions.jsonl` (and `current.json` while a session is kept), the same under
`browser-app/plugin-data/`, the folder `browser-app/` itself, recordings named `auto-session-20261204-105026`, and
`overviews/auto-session-20261204-105026.png`. No settings key (`leafpeek/host/settings.yaml`, each `plugin.yaml`), no
database column (the Market Analyzer's `scans.sqlite3`) and no JSON key the core or a plugin stores contains "app" or
"session"; the tracker's JSON has keys `started`, `seconds`, `exp`, ... (`main.py:115-124`). Nothing reads a recording's
name to find its kind: `clips.py:72` only writes it. A recording's free-text notes say "session <file>: <purpose>"
(`tools/collect.py:190`); they are only shown, never parsed. No player's own plugins exist on this machine (there is no
`plugins/` folder in `~/LeafPeekData`).

**Names plugins use.** `leafpeek/plugin.py` exports no name with "app". It has the field `Event.session`
(`plugin.py:54`), filled from the host's `event` message with `Event(**message["event"])` (`plugin.py:237`), so the
host and the kit must change together; both ship in the same package. A plugin names event kinds in its
`plugin.yaml` `events:` list (`leafpeek/host/plugins.py:78-80`), which accepts any name; a kind that no longer exists
is never delivered, without any message (`leafpeek/engine/subscriptions.py:33`).

## Goals

1. "Plugin" is the only word for a program that connects to the core, in every current document, taxonomy term and
   capability record.
2. "Session" keeps one meaning: what the player starts and ends. The core's meaning is called a **stint**, everywhere
   including the names plugins use. The collect tool's file is a **collection guide**, and the whole-run recording is
   named `run`.
3. Nothing the player has kept becomes unreadable, and nothing in the player's data folder is moved or renamed.
4. A plugin whose `plugin.yaml` still asks for `session_started` or `session_ended` is told the new name in the core's
   log, instead of silently receiving nothing.

## Non-goals

- Changing work item records in `docs/work`, including the titles of open items (such as "Milestone 3: apps and the
  host") and the identifier lines in completed items' `capabilities.yaml`.
- Section 19 of the design (the review history), which records past reviews in their own words.
- The `browser-app` command and its data folder `<data>/browser-app`: there "app" means an application (LeafPeek
  itself, fed from a browser), not a plugin; renaming it would move a folder that holds the player's tracker and market
  data (open question 3).
- The Mac's applications, "web application", "embedding application", pytest's and the operating system's sessions,
  and web sign-in sessions (used by the plugin-architecture item).
- The label window's local variables named `session` (`leafpeek/tools/label.py`, `tests/test_labels.py`,
  `tests/test_label_window.py`). They hold a `Labelling`, not one of the meanings this item names, and renaming
  `LabelWindow.__init__`'s parameter to `labelling` would hide the `labelling` module that `label.py` uses.
- Keeping `Event.session` or the old event kinds working as aliases (decision 3).
- Anything the plugin-architecture item (`2026-12-08-plugin-architecture-one-contract-...`, at spec) decides about
  where plugins run; this item only renames.

## Design

**Decision 1: the word is "plugin".** The owner's choice. The design's "app" and "plugin" merge into one term:
**Plugin**: a program that runs as its own process and connects to the core through the plugin protocol. The host
starts the plugins on its own computer (`docs/plugins.md`); a plugin on another computer connects over the network
(planned, 12.3). The planned names in the design follow: "app protocol" becomes "plugin protocol", "Python app kit"
becomes "Python plugin kit" (it is `leafpeek.plugin`), `serve_apps` becomes `serve_plugins`, `/engines/<name>/apps`
becomes `/engines/<name>/plugins`, `from leafpeek.app import connect` becomes `from leafpeek.plugin import connect`,
`leafpeek run`'s planned `apps` subcommand becomes `plugins`, "map-visit log app" becomes "map-visit log plugin".
"Program" stays: a plugin or an embedding application.

**Decision 2: the player's meaning keeps "session"; the core's becomes "stint".** Reasons:

- the player sees the tracker's: "Start session" on the game, and the word is what players already call a stretch of
  play they choose to measure. The core's is seen only by plugin authors, and by the player only in the Debugger's
  list of events and `leafpeek events`;
- the tracker's word is also stored and used as an id: the file `sessions.jsonl`, and "Start session" as the button's
  id in the display protocol (`docs/displays.md:21`). Keeping it means no stored name moves and no display changes;
- the core's names are interface names, labelled unstable 0.x (design 1.3), and every plugin that uses them is in this
  repository.

"Stint" is plain English for a spell of one activity, and is not yet used anywhere in the repository. "Run" is taken
(the engine's run identifier, design 7.6, and `leafpeek run`); "visit" is taken (the map-visit log). Definition: **a
stint is one continuous stretch of one character in one game window.** What changes: `session_started` becomes
`stint_started`, `session_ended` becomes `stint_ended` (same data), `Event.session` becomes `Event.stint` (in
`leafpeek/engine/state.py` and `leafpeek/plugin.py`), the `event` message's key `session` becomes `stint`, and
`leafpeek events` prints "stint 1 started". The Debugger's text follows the kind's name.

**Decision 3: no aliases, but a log line.** The interfaces may change without notice in 0.x (design 1.3), no
plugin outside this repository exists, and an alias would keep the old word alive, which is what this item removes.
What would go wrong silently is a player's own `plugin.yaml` naming an old kind: it would receive nothing. So when the
host reads a `plugin.yaml` whose `events:` names `session_started` or `session_ended`, the core's log gets one warning
naming the plugin and the new name (in `find`, `leafpeek/host/plugins.py:96-107`, where wrong manifests are already
reported). The plugin still starts. A program embedding the engine can make the same mistake with `engine.subscribe`
or `engine.on`, so `Subscription.__init__` (`leafpeek/engine/subscriptions.py`) gives the same warning, naming the
subscription's kinds and the new name. The table of old and new names (`RENAMED`) is kept once, in
`leafpeek/engine/subscriptions.py`, and the host imports it. These warnings are removed at the 1.0 freeze (milestone
5), which is noted in the design.

**Decision 4: the other two meanings get their own words.** The collect tool's session file becomes a **collection
guide**: the folder `sessions/` becomes `guides/`, `leafpeek/frames/session.py` becomes `leafpeek/frames/guide.py`
(classes `Session` and `SessionError` become `Guide` and `GuideError`), and `leafpeek collect GUIDE`. Only the
repository holds these files. The whole-run recording of `leafpeek run --record` is saved as `run`
(`auto-run-<time>`); existing `auto-session-*` recordings keep their names and stay readable, since nothing parses a
recording's name. Docstrings that name the recording `auto-session-20261204-105026` keep that name, which is the real
folder's. The label window's local variables named `session` keep their name (non-goals).

**Decision 5: records keep their identifiers, for now.** Every taxonomy and capability identifier (folder path and
id) stays: `app/...`, `app-connection`, `app-and-extension-management`, `game-state/session`, `session-tracking`,
`frame/recording/session-file`, `apps/*`, `host/manage-apps`, `state/sessions` and the rest. Only their names and
descriptions change. Renaming them with `tcw taxonomy rename` or `tcw capabilities move` would rewrite the
`capabilities.yaml` of other work items (completed milestone-0 items name `frame/recording/session-file`, and 22 lines
name the capabilities), which this item does not do; and renaming some but not all would leave folders mixing "app"
and "plugin". The identifiers are names for the records, not text a reader meets; renaming them can be its own item
later. (Changed after plan review 1, which withdrew the earlier allowance for TCW's rename tool.)

**Stored data.** With decision 2, nothing in the player's data folder changes name: `sessions.jsonl`, `current.json`,
`plugin-data/`, `browser-app/`, settings files and keys, and recordings. So no step moves stored data and no child item
is needed.

## Acceptance criteria

1. `grep -n -i -w -E 'apps?' docs/design.md`, for lines before the heading `## 19. Review history`, prints only lines
   that also contain `browser-app` or `desktop app`. `grep -i -w -E 'apps?' docs/recordings.md` prints nothing.
2. `grep -r -i -w -E 'apps?' docs/taxonomy docs/capabilities | grep -v 'leafpeek\.taxonomy/app'` prints nothing (the
   identifier lines that name `leafpeek.taxonomy/app...` stay, decision 5); `grep -r -i -E 'session' docs/taxonomy
   docs/capabilities/state docs/capabilities/helpers docs/capabilities/tools | grep -v -E
   'leafpeek\.taxonomy/(game-state/session|session-tracking|frame/recording/session-file)'` prints nothing; and
   `tcw taxonomy list --json` shows the names Plugin, Plugin protocol, Plugin connection, Plugin and extension management,
   Stint, Stint tracking and Collection guide, with their identifiers unchanged.
3. Design section 3 defines **Plugin**, **Session** (what the player starts and ends, with the Progression Tracker as
   the example), **Stint** and **Collection guide**, and no longer defines **App**. `grep -n -E
   'session_(started|ended)|session identifier|session file|sessions/' docs/design.md`, before section 19, prints
   nothing.
4. `grep -r -n -E 'session_(started|ended)' leafpeek examples tests --include=*.py --include=*.yaml` prints only the
   warnings' table `RENAMED` in `leafpeek/engine/subscriptions.py` and the tests of criterion 7.
5. `docs/plugins.md` defines a stint in one line beside the `event` message's keys. An event a plugin receives
   carries its stint: `test_a_plugin_is_told_the_stint_of_each_event` in
   `tests/test_plugins.py`, with a new test plugin `tests/plugins/stints/` that draws `event.stint` of the last event
   it got, publishes an event with stint 3 and sees "3" drawn. It fails before the change (the kit's `Event` has no
   `stint`). The `event` message's keys are `kind`, `stint`, `time`, `sequence`, `data` (`leafpeek/host/plugins.py`,
   `docs/plugins.md`).
6. `tests/test_state.py`'s `test_a_lost_or_different_window_ends_the_session`, renamed
   `test_a_lost_or_different_window_ends_the_stint`, sees `stint_ended` and `stint_started`; and
   `tests/test_events_command.py` sees `leafpeek events` print "stint 1 started" and "stint 1 ended: window_gone".
7. `test_a_plugin_asking_for_an_old_event_name_is_told_the_new_one` in `tests/test_plugins.py`: a `plugin.yaml` with
   `events: [session_started]` is still found, and the core's log has one warning naming the plugin and
   `stint_started`. It fails before the change (no warning). And
   `test_a_subscription_to_an_old_event_name_is_told_the_new_one` in `tests/test_subscriptions.py`: `Subscription(["session_ended"])`
   logs one warning naming `session_ended` and `stint_ended`; it also fails before the change.
8. The Progression Tracker is unchanged: its button reads "Start session", it writes `sessions.jsonl` and
   `current.json` with the same keys, and `tests/test_progression_tracker.py`, `tests/test_host.py` and
   `tests/test_host_process.py` pass with no "session" line changed except `test_progression_tracker.py:268`, which
   builds an `event` message and so takes the key `stint`.
9. `leafpeek collect guides/example.yaml` loads the guide (`tests/test_guides.py`, renamed from `test_sessions.py`, and
   `tests/test_session_and_sampling.py` renamed `tests/test_guide_and_sampling.py`); `sessions/` and
   `leafpeek/frames/session.py` no longer exist.
10. `leafpeek run --record` saves `auto-run-<time>`: in `tests/test_clips.py` the parameter at :339 that runs the
    diagnostics with `--record` expects `{"run"}` and fails before the change (the tests at :76-81 and :114 call
    `clips.save` with the name themselves, so they only change their words).
11. `.venv/bin/pytest` passes, `.venv/bin/leafpeek check-rules leafpeek/` exits 0 and `tcw validate` is clean after
    every step; `git status --short docs/work` shows only this item's folder.

## Changes after plan review 1

Plan review 1 (comment 2026-12-10T18:35) asked for nine edits; all are made here and in the plan:

1. The label window's rename is dropped (non-goals, decision 4; plan step 5).
2. Taxonomy and capability identifiers are all kept; only names and descriptions change (capability changes, decision
   5, criterion 2; `capabilities.yaml` lists the taxonomy terms as changed, none new or removed).
3. Criterion 10 names the test that fails before the change: `tests/test_clips.py:339`, not :81.
4. The plan's "done when" searches drop `-w`, use `-i`, cover `tools/events.py`, `host/plugins.py` and
   `builtin/status_bar.py`, and leave out known exceptions by file.
5. `tests/test_subscriptions.py:23` is among the lines plan step 3 changes.
6. `Subscription.__init__` gives the old-name warning too (decision 3, criterion 7), with its own test.
7. `docs/plugins.md` defines "stint" in one line beside the `event` message's keys (criterion 5).
8. The plan's design line numbers are corrected.
9. Web sign-in sessions are listed among the borrowed meanings that are out of scope (problem, non-goals).

## Changes during implement

Found while building (implement round 1):

1. Criterion 2 says `tcw taxonomy list --json`: without `--json` the command prints only identifiers, not names.

## Risks

- **Collision with the plugin-architecture item** (at spec), which will rewrite design 12.3 and 12.5. Whichever lands
  second has to merge the words; this item's design step is small enough to redo.
- **A missed caller of `event.session`.** The kit builds `Event(**message["event"])`, so a host sending `stint` to a
  kit expecting `session` fails at once with a `TypeError`, and the tests of every bundled plugin (Debugger, Progression
  Tracker, Market Analyzer, `tests/plugins/*`) catch it.
- **"Stint" not being the owner's choice.** It is one word in a few dozen places; the steps are the same for another
  word (open question 2).
- **Docs ahead of code.** The documents step describes `stint_started` before the code step renames it. The two are
  reviewed apart but land in the same item, before qa.
