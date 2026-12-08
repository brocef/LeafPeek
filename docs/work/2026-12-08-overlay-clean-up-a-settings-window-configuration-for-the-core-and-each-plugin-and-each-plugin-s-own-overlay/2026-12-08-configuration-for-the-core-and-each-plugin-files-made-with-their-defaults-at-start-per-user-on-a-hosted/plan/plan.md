# Plan: settings for the core and each plugin

Follows the spec beside this folder (`spec/spec.md`, with its Decisions and both "Changes after spec review"
sections). Criterion numbers below are the spec's acceptance criteria.

## Before starting

- **Order with the logs item.** This item lands first. The logs item
  (`…-keep-the-core-s-and-each-plugin-s-logs-in-files-that-the-settings-window-can-open`) is blocked by this one: it
  declares `log_file_kb` and `log_files_kept` in the core's declarations made here (step 2), and it opens the core's
  log file through the start-up hook made here (step 9). Do not implement the two items at the same time.
- **Files shared with the logs item**, which therefore must not be changed by both at once: `leafpeek/host/host.py`
  (steps 6, 7, 9), `leafpeek/host/plugins.py` (steps 1, 6, 7), `leafpeek/tools/run.py` (steps 4, 9),
  `leafpeek/host/process.py` (step 10), `leafpeek/plugin.py` (step 5), `leafpeek/host/diagnostics.py` (step 9),
  `leafpeek/tools/overlay.py` (step 4), `leafpeek/host/settings.yaml` (step 2). `leafpeek/host/screen.py` (step 8)
  is changed only by this item.
- **Work going on elsewhere.** Another agent is changing `leafpeek/plugins/market_analyzer/` and
  `leafpeek/builtin/player_shop.py` now. This plan changes neither (the Market Analyzer's own settings come with the
  deals and market value parts). Leave those files and their tests (`tests/test_market_analyzer.py`,
  `tests/test_player_shop.py`) alone, and do not commit them with this item's work.
- After every step: `.venv/bin/pytest` passes, and `.venv/bin/leafpeek check-rules leafpeek/` exits 0.

## Decisions this plan makes (the spec left them open)

1. **Where the code goes.** `leafpeek/host/settings.py` (declarations, checking values, reading and writing a file,
   noticing changes; nothing in it knows about the host), `leafpeek/host/settings.yaml` (the core's declarations, in
   the form of a plugin's `settings:` block), `leafpeek/host/early.py` (holding log lines until the core's log
   opens). `pyproject.toml`'s package data gains `host/settings.yaml`, or an installed LeafPeek would have no core
   settings.
2. **Criterion 16 before the log file exists.** The core's log file is the logs item's. Here, `Host.start` writes the
   "started" line, the line saying where the settings and the data are, and then the held lines, to whatever handler
   `Host._open_log()` returns. In this item that method returns `None` (no file yet, so nothing is written twice), and
   the test for criterion 16 gives a `Host` subclass whose `_open_log()` returns an in-memory handler, and checks the
   order there. The logs item changes `_open_log()` to open `logs/core.log`, and its criterion 2 checks the file.
   Likewise the "core's log has the line saying where the settings and data are" in criterion 15 is checked here
   against that handler, and in the file by the logs item. **The orchestrator should confirm this split**: until the
   logs item lands, a player's "reported" settings problems reach standard error and the overlay's notice, not a file.
3. **`Host`'s new arguments**, all keyword-only so no current caller changes:
   `Host(frames, folder, plugins=(), browser=False, *, settings_folder=None, local=False, first_values=None)`.
   `settings_folder` defaults to `<folder>/settings`; `local=True` means "made by `leafpeek run`" (local settings
   exist and may be changed); `first_values` holds the text size and Capture delay taken over from `overlay.json`,
   used only when `core.yaml` is first made.
4. **How others read the core's settings.** `Host.core_settings` is a read-only copy of the core's current values
   (safe to read from any thread). The `Watcher` is given a function that returns it, and reads `record_moments` and
   `debug_pictures` at each step, so a change applies at once.
5. **The overlay's plugin button** sends `{"type": "setting", "owner": <plugin>, "name": "started", "value": not on}`
   rather than `turn`; `turn` stays for other displays and also writes `started`.
6. **Quick clicks on + or ▴.** `Screen` works the next value out from the view's `settings`, but the view changes only
   at the host's next step (up to 0.1 s later). So that two quick clicks add up, `Screen` remembers the value it last
   sent for each setting and uses it instead of the view's for at most one second, or until the view shows it. This
   is never written anywhere, so the overlay still never writes back an old value.
7. **The `data_folder` check** lives in `leafpeek/frames/data.py` as `chosen_data_folder(value, leafpeek_folder)`,
   returning the folder to use and the problem (empty when none). Both `data_folder()` and the host's report call it
   (review 2, note 3). `data_folder()` reads `core.yaml` with the reading function of `leafpeek/host/settings.py`,
   imported inside the function so that `leafpeek.frames` does not import the host when loaded.
8. **Test plugins**, in `tests/plugins/`: `off` (`on: false` in its manifest), `settings` (declares one setting of each
   type plus `lookback_days`, writes into its panel the settings it got in `hello` and in each `settings` message,
   and the number of times `on_settings` ran), and `wrong_settings` (declarations that break each rule in criterion 1,
   and one good one).

## Steps

### 1. The manifest's `on`, and the reserved name `core`

- `leafpeek/host/plugins.py`: `Manifest.read` takes `on` whether YAML gives the key as `"on"` or as `True`, and
  refuses a value that is not true or false (the plugin is left out with the usual log line). `find` leaves out a
  plugin whose folder is named `core`, logging "the plugin in … is not started: `core` names the core's settings".
- `tests/plugins/off/` (new: `plugin.yaml` with `on: false`, `main.py` like `good`'s).
- `tests/test_plugins.py`: `Manifest.read(FOLDER / "off").on is False`; a plugin in a temporary folder named `core`
  is left out with that log line (criterion 1, last sentence; criterion 12, the manifest half).
- Done when: those tests pass. Nothing else changes yet: a plugin with `on: false` is now off, which is the fix.

### 2. Declarations and values, on their own

- `leafpeek/host/settings.py` (new), the parts that need no file:
  - reading a `settings:` block into declarations: the four types; `type`, `default`, `description` required
    (one line, at most 200 letters); `minimum` and `maximum` for numbers; `restart` (core only) and `local`; the
    name rules (pattern, at most 40 letters, not one of the nine words YAML turns into true, false or nothing, not
    `started` or `shown`); a default that breaks its own type or limits. A broken declaration is left out with a
    problem naming the owner, the setting and the rule; the others are kept, in the order declared.
  - checking one value against a declaration: `integer` refuses `7.0` and `true`; `number` takes `2` as `2.0` and
    refuses infinities; the problem text in the spec's form (`lookback_days must be a whole number from 1 to 30, not
    "seven"; using 7`), with the hint to put text in quotes when YAML read it as something else.
  - the two settings every plugin gets, `started` (default: the manifest's `on`) and `shown` (default true), put
    first.
  - writing a file's text: the header lines of "The file LeafPeek writes", a comment above each setting (description,
    then what it takes and its default, and "(applies when LeafPeek next starts)" for `restart`), values written by
    PyYAML, numbers that are not whole rounded to two decimals, and names not declared kept at the end under a
    comment saying they are not settings of this version.
  - reading a file's text: UTF-8 with or without the mark Notepad puts at the start, either line end; `safe_load`;
    "cannot be read" with the line YAML names; "not a list of names and values" for anything but a mapping.
- `leafpeek/host/settings.yaml` (new): the core's declarations that this item brings: `data_folder` (text, empty,
  restart, local, with the Windows-paths warning in its description or in a second comment line), `text_size`
  (number, 1, 0.6 to 2.5), `capture_delay` (integer, 0, 0 to 30, local), `record_moments` and `debug_pictures`
  (boolean, true, local). Not `screenshots_kept`, `debug_pictures_kept` or the two log sizes: their parts declare them.
- `pyproject.toml`: add `host/settings.yaml` to `[tool.setuptools.package-data]`.
- `tests/test_settings.py` (new): every rule of criterion 1 at the level of declarations (no `default`; no
  `description`; default outside its limits; unknown type including `choice`; `restart` on a plugin's setting; the
  names `on`, `no`, `started`, `Shown`, `2x`); criterion 6's two values and their problem texts; criterion 9's value
  rules (`0`, `true`, `7.0` refused for an integer from 1; `2` accepted for a number); criterion 20's mark and CRLF
  line ends; the written text of a file has a comment above each setting with its default, and `data_folder`'s
  includes the warning; a written file read back with `yaml.safe_load` gives exactly the values; the core's
  `settings.yaml` itself reads with no problems.
- Done when: the new tests pass; nothing uses the module yet.

### 3. One owner's file: made, read, written, watched

- `leafpeek/host/settings.py`: a class for one owner's file (path, declarations, current values, problems), with an
  injectable clock and file-replacing function so that tests need no waiting:
  - **at start**: missing → written with the defaults (or given first values); damaged → every default, the file left
    as it is, the problem kept; a bad value → that setting's default; a missing setting → the file written again with
    the default and every valid value; names not declared kept. Problems are returned to the caller (the host reports
    them) and also logged through `logging.getLogger("leafpeek")`.
  - **writing**: re-read first and take in a change the player made since the last read (review 1, finding 4); a file
    that cannot be read is first renamed to `<name>.broken-<YYYYMMDD-HHMMSS>.yaml`; written through a temporary file
    in the same folder and `os.replace`, tried again 3 times over a second when replacing fails; a write that fails
    keeps the value for the run and reports "not saved". It remembers the bytes it wrote, so its own write is not
    taken for the player's.
  - **noticing**: `check(now)` reads the bytes at most once a second; changed bytes are taken in only when the same
    at two checks in a row; while running, a file that cannot be read keeps the last good values and is reported once
    until its bytes change again; a deleted file is written again with the current values. It answers which values
    changed (so the caller acts only on changed values).
- `tests/test_settings.py`: criteria 3, 4, 5 (start and running halves), 10, 18 at the level of one file (a
  read-only folder: values kept, "could not be written" reported), the two-checks rule of criterion 7 (bytes changed
  at every check are never taken in), the `.broken-` copy holding the same bytes, a deleted file written again, a
  replacement that fails three times reported as not saved.
- Done when: the new tests pass; still not used by the host.

### 4. The LeafPeek folder and the data folder

- `leafpeek/frames/data.py`: `leafpeek_folder()` (what `data_folder()` returns today); `chosen_data_folder(value,
  leafpeek_folder)` (decision 7: empty → the LeafPeek folder; not absolute and not starting with `~` → the LeafPeek
  folder and a problem; a folder that cannot be made → the same); `data_folder()` reads `data_folder` from
  `<leafpeek_folder()>/settings/core.yaml` once per process, kept in a dictionary keyed by the LeafPeek folder,
  quietly. `recordings_folder()` and `recording_path()` are unchanged.
- Call sites that move to `leafpeek_folder()` (spec table): `leafpeek/tools/run.py:28-30` (the host's folder stays
  `data_folder()`; `plugins` and `overlay.json` come from `leafpeek_folder()`), `leafpeek/tools/overlay.py:28`,
  `leafpeek/tools/browser_app.py:26-32` (`host_for(data_folder, leafpeek_folder, share)`: `browser-app` under the
  first, `plugins` under the second). Every other call keeps `data_folder()` (the spec's search; re-run
  `grep -rn "data_folder()\|recordings_folder(\|recording_path(" leafpeek tools tests` to confirm nothing new has
  appeared since).
- `tests/test_recording.py:15-18`: the assertion with `LEAFPEEK_DATA` unset moves to `leafpeek_folder()`.
  New tests (in `tests/test_recording.py`, beside it): with a `core.yaml` naming another absolute folder,
  `data_folder()` gives it; a second temporary `LEAFPEEK_DATA` gives its own answer, not the cached one; a relative
  path and a folder that cannot be made give the LeafPeek folder; with no `data_folder`, everything is in
  `LEAFPEEK_DATA` as today (criterion 15, the function half). `tests/test_engine.py` and any test calling
  `browser_app.host_for` change to the new arguments.
- Done when: the tests pass, and the rest of the suite (which uses the `data_folder` fixture) is unchanged in result.

### 5. The plugin kit reads settings

- `leafpeek/plugin.py`: `Plugin.settings`, a read-only mapping (`types.MappingProxyType`), filled from `hello`'s
  `settings` before the `on_start` functions run (empty when `hello` has none, so an older host still works);
  `@plugin.on_settings`, called with the new mapping after `plugin.settings` changed, on a `settings` message.
  Messages of any other unknown type stay ignored. The module's opening example gains one line showing
  `plugin.settings`.
- `tests/test_plugins.py`: `Plugin.receive` of `hello` with settings, then `settings` → `plugin.settings` changed and
  `on_settings` called once, the mapping cannot be changed by the plugin, an unknown message type is ignored.
- Done when: those tests pass; the host does not send settings yet.

### 6. The host makes and reads the files, and passes the settings on

- `leafpeek/host/host.py`: the arguments of decision 3. At construction: read the core's declarations from
  `settings.yaml`, and each plugin's from its `plugin.yaml` (via the manifest), leaving out `local` ones when not
  `local`; make or read `<settings folder>/core.yaml` and `<settings folder>/plugins/<name>.yaml` (step 3's class);
  hold their problems for the notice. The view gains `settings` (the core's values, `local` ones only when `local`)
  and each plugin's `shown` and `started`. The settings notice (10 seconds, kept apart from `_notice`, joined with it
  in the view's `notice`). The plugins' state's `text_size` starts from the `text_size` setting (the `text_size`
  message keeps working as today until step 7 ties the two together). `Host.core_settings`
  (decision 4). Report `data_folder` problems by calling `chosen_data_folder` on the value read.
- `leafpeek/host/plugins.py`: `Manifest` carries the plugin's raw `settings:` block; `Running` starts on the file's
  `started` instead of the manifest's `on`, and sends the plugin's current settings (not `started`, `shown`) in
  `hello`; `Plugins` takes a function giving each plugin's current settings.
- `tests/plugins/settings/` and `tests/plugins/wrong_settings/` (new, decision 8).
- `tests/test_host.py` or a new `tests/test_host_settings.py` (preferred, to keep `test_host.py` from growing):
  criterion 2 (an empty LeafPeek folder and the three bundled plugins give the four files, each read back holding
  exactly the defaults with `started` and `shown`); criterion 1 (the `settings` test plugin's panel shows its four
  settings in order from `hello`; `wrong_settings` starts with only its good setting, and the log names each refused
  one); criterion 3 at the host level; criterion 12 (`off` with no file → `started: false`, not started); criterion 19's
  first half with a `Host(local=False)` (no `local` setting in `core.yaml` or the view).
- `tests/test_plugins.py`: the `start` fixture passes the new argument.
- Done when: those tests pass. The overlay still uses its own text size and delay (step 8 changes that).

### 7. Changes while running, and the `setting` message

- `leafpeek/host/host.py`: `send` accepts `{"type": "setting", "owner", "name", "value"}` and raises `ValueError` for
  an unknown owner or name, a value that breaks the declaration, or a `local` setting when not `local`; `_step`
  applies it and writes the file. `turn` also writes `started`; `text_size` also sets the `text_size` setting (after
  clamping as today). `_step` calls each file's `check(now)` (at most once a second) and acts only on changed values:
  a plugin's own settings → a `settings` message to it; `started` → turn on or off; `shown` → the view; a core
  setting → the view and the state; a `restart` setting → the notice says it applies at the next start. A `setting`
  for `started: true` or a `turn` with `on: true` turns on a plugin that is off for any reason, clearing its count of
  crashes, even when `started` is already true.
- `leafpeek/host/plugins.py`: `Running` sends `{"type": "settings", "settings": …}` to a running process; a crash, a
  failed start and the turn-off after 5 crashes write nothing (they never call the host's writing).
- Tests (`tests/test_host_settings.py`): criterion 7 (rewriting the `settings` plugin's file delivers one `settings`
  message within 3 seconds and `on_settings` ran once; the same bytes again send nothing), criterion 8's host half
  (`text_size: 1.5` in `core.yaml` reaches the view and the plugins' state; `data_folder` changed is reported as
  applying at the next start), criterion 9, criterion 10 through the host, criterion 11's host half (a plugin crashed
  5 times, and one whose command cannot start, leave their files unchanged; a `setting` for `started: true` starts
  them again; a file saved unchanged does not), criterion 5's `setting` message on a damaged file (the `.broken-`
  copy), criterion 18 through the host (a read-only settings folder: plugins run with defaults; a `setting` is applied
  and reported as not saved). Use a fake clock where the step allows it, so the tests do not sleep for seconds.
- `tests/test_host.py:139-143` (what a display cannot send): add the refused `setting` messages.
- Done when: those tests pass.

### 8. The overlay follows the settings

- `leafpeek/host/screen.py`: `Screen` no longer keeps `text_size` or `delay`, and no longer sends `text_size` when
  made. It reads `text_size` and `capture_delay` from `view["settings"]` each time it draws (1 and 0 when missing,
  as for an older host), and −, +, ▾, ▴ and the "N s" button send `setting` messages worked out from them (decision
  6). The plugin buttons send `setting` for `started` (decision 5). Plugins with `shown` false contribute no shapes
  and no panel rows (they keep their toolbar button). `_save` keeps writing `text_size` and `capture_delay` (the
  current values from the last view) beside `places`. A function `old_values(file)` reads a valid text size and delay
  from `overlay.json` with today's checks (`screen.py:64-73`), for `run` to pass as `first_values`.
- `leafpeek/tools/overlay.py` needs no change beyond step 4 (its `Screen` gets views with `settings` from the host).
- `tests/test_host.py`: the `Display` helper's view gains `settings`; `test_hide_text_size_and_turning_plugins_off`
  (around line 61), `test_the_text_size_is_remembered_…` (228-241), the damaged-file test (258-261, still checking
  places), the delayed-capture test (348-370; the "remembered" line now gives the view `capture_delay: 3`) change to
  check `setting` messages and to give values through the view. New: criterion 8's overlay half (a view with
  `text_size: 1.5` draws at 1.5 and + sends a size worked out from 1.5; the same for `capture_delay` and ▴);
  criterion 13 (`shown: false` hides that plugin's shapes and rows, its button stays); criterion 14's last sentence
  (after a drag, `overlay.json` holds `text_size`, `capture_delay` and `places`); two quick + clicks add up.
- Done when: those tests pass.

### 9. `leafpeek run`: folders, first values, recordings by setting, and the start-up order

- `leafpeek/host/early.py` (new): `hold()` puts a handler on `logging.getLogger("leafpeek")` that keeps each record
  (at most 1,000) and prints it on standard error at once; `release(handler)` takes it off and passes the kept
  records to `handler` (or drops them when `handler` is None), without printing them again.
- `leafpeek/host/host.py`: `Host.start` calls `self._open_log()` (returns None here; decision 2), and if it gets a
  handler, writes the "started" line, the line saying where the settings and the data are (home folder shown as `~`),
  then `early.release(handler)`; with None it still calls `early.release(None)` so holding ends.
- `leafpeek/tools/run.py`: `early.hold()` first; then the LeafPeek folder, the data folder, and `first_values` from
  `screen.old_values(<LeafPeek folder>/overlay.json)`; `Host(clips, data_folder, [leafpeek_folder / "plugins"],
  settings_folder=leafpeek_folder / "settings", local=True, first_values=…)`; `Screen` with
  `leafpeek_folder / "overlay.json"`. Make the part that builds the host and screen a function of its own, so a test
  can build them with a fake picture source.
- `leafpeek/host/diagnostics.py`: `Watcher(engine, clips, record=False, settings=lambda: {})`: moments are saved
  only when `record_moments` is true; debug pictures (both kinds) only when `debug_pictures` is true; `record`
  (`--record`) records the whole session whatever `record_moments` says. Missing keys count as true, as today.
- Tests: criterion 14 (an `overlay.json` with 0.79 and 2 and no `core.yaml` → the first start writes them; with a
  `core.yaml` there they are ignored), criterion 15's start half (a `core.yaml` naming another folder: a capture, a
  debug picture, a plugin's data folder and learned items are written there; `settings/`, `overlay.json` and
  `plugins/` are read from the LeafPeek folder; nothing in the old folder moves), criterion 16 (decision 2: a bad
  value in `core.yaml` is on standard error before the `Host` exists, and after `start` the test handler holds
  started, then the settings-and-data line, then the problem, and standard error does not show the problem twice),
  criterion 17 (with fakes in `tests/test_host.py`'s style or `tests/test_record_and_doctor.py`'s: by default a
  `level_up` saves a recording, a 5-second reading failure and an `item_not_in_table` save pictures; with both
  settings false none is saved; `record=True` records whatever the setting says).
- Done when: those tests pass.

### 10. `leafpeek host-process`

- `leafpeek/host/process.py`: `early.hold()` before the `Host` is made; the `Host` is made with `local=False` (the
  default), so its settings are in `FOLDER/settings` without any `local` setting.
- `tests/test_host_process.py`: criterion 19 (the files appear in `player/settings/` without `data_folder`,
  `capture_delay`, `record_moments`, `debug_pictures`; an `M` message with a `setting` for `text_size` changes
  `core.yaml`; one for `capture_delay` is answered with `E` and changes nothing).
- Done when: those tests pass.

### 11. Documents, records, and the older item (one block, at the end)

The project declares no Documentation Sync entries (`tcw work docs` says none; neither `AGENTS.md` nor `CLAUDE.md`
has the section). The documents below are the ones the spec's criterion 21 names.

- `docs/plugins.md`: declaring settings (types, limits, marks, name rules), `plugin.settings` and `on_settings`, the
  `hello` field and the `settings` message, `started` and `shown`, the `on` key now honoured, the reserved name
  `core`, "a plugin must ignore messages it does not know", where the files are.
- `docs/displays.md`: the `setting` message (and that it is refused for `local` settings on a server), the view's
  `settings`, `shown` and `started`, `turn` and `text_size` kept and what they now also write.
- `docs/design.md`: 12.3 and 12.5 say settings exist as built (files, declarations, the message); a line in section
  18 that `record_moments` and `debug_pictures` default to on and must be reviewed before LeafPeek is first shared
  with other players.
- `README.md` and `docs/recordings.md`: what `leafpeek run` saves by itself and the two settings that control it; the
  LeafPeek folder and the data folder, and what stays in each.
- Capabilities: `tcw capabilities add host/settings` (the spec's wording), and `tcw capabilities set` on
  `host/manage-apps` (drop the gap "have no settings"), `tools/overlay`, `apps/displays`, `host/process`, each
  saying what was built.
- Taxonomy: `tcw taxonomy add setting` and `tcw taxonomy add data-folder`, worded as in the spec's capability
  changes.
- `tcw validate`.
- **For the orchestrator, not the implementing agent** (only the orchestrator edits other items): once this item
  lands, narrow `2026-12-03-plugins-make-automatic-recordings-a-setting-and-use-one-name-for-apps-and-plugins` to its
  naming half (one name for apps and plugins): its request loses the recordings setting, which `record_moments`
  and `debug_pictures` now are, and its `blocked-by` on this item can be removed (spec review 1, finding 12).

## Verification (what the tests cannot check)

- The QA plan comment (20261208T203206Z) on the owner's Mac with the game open: files made with the owner's own text
  size and delay; text size changed in the file shows within about 3 seconds; a plugin turned off is still off after
  a restart; `shown: false` hides the Progression Tracker's panel while it keeps its session; a broken file keeps
  LeafPeek running; a deleted file comes back; recordings follow their settings; moving the data folder.
- Criterion 22's QA half: after the owner moves the data folder and the recordings with it, `.venv/bin/pytest` skips
  no more tests than before. Only the owner can do this, since it uses their recordings.
- Criterion 20: Windows itself waits for the Windows overlay (milestone 6). Here, read the code once at review for
  paths made only with `Path.home()` and `pathlib`, and for no `/` joined into paths by hand.
- Until the logs item lands, "reported" means standard error and the overlay's notice; the file half is checked by
  the logs item (decision 2).

## Self-review against the spec

Every criterion has a step: 1 (steps 1, 2, 6), 2 (2, 6), 3 (3, 6), 4 (3), 5 (3, 7), 6 (2), 7 (3, 7), 8 (7, 8),
9 (2, 7), 10 (3, 7), 11 (7, 8), 12 (1, 6), 13 (8), 14 (8, 9), 15 (4, 9; the log line through decision 2), 16 (9),
17 (9), 18 (3, 7), 19 (6, 10), 20 (2; reading the code at review), 21 (11), 22 (every step; QA). Settings the spec
gives to other parts (`screenshots_kept`, `debug_pictures_kept`, the two log sizes, the plugins' own) are not
declared here.

## Risks

- **Steps 6 and 7 are the largest** and both change `host.py` and `plugins.py`. They come after the settings module
  has its own tests (steps 2 and 3), so a fault there shows in those tests first.
- **The tests for noticing changes are about timing.** Step 3 gives the file class an injectable clock so its tests do
  not wait; the host-level tests of step 7 wait for real (criterion 7's 3 seconds) and must allow some slack on a
  busy machine.
- **Many tests make a `Host` in a temporary folder.** After step 6 each such host writes a `settings` folder there.
  That is harmless, but a test that lists a folder's contents may need to expect it.
- **`data_folder()` caches its answer per LeafPeek folder**; a test that writes a `core.yaml` after asking must use a
  fresh folder (spec Risks).
