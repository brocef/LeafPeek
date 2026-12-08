# Spec: settings for the core and each plugin

Part of the epic "Overlay clean-up" (the parent folder). The epic's other parts (the settings window, the logs, the
screenshot limit, the Debugger's, Progression Tracker's and Market Analyzer's overlays) build on what this part makes:
one way to declare a setting, one file per owner made with the defaults, values checked by the host, and changes
noticed while LeafPeek runs. The design already planned this (design 12.3: the app protocol's `settings` message;
12.5: "show each app's settings, built from the settings the app declares in its manifest", each "with a name, type,
default and description"; 16.2: "settings screens generated from what each plugin declares"). This spec settles the
details. The decisions on its open questions and on its first review are at the end.

Words used here:

- **LeafPeek folder**: the folder named by `LEAFPEEK_DATA`, or else `~/LeafPeekData` (on Windows
  `C:\Users\<name>\LeafPeekData`). Today it is also the data folder (`leafpeek/frames/data.py:13-15`). It holds the
  settings, `overlay.json` and the player's own plugins.
- **Data folder**: where LeafPeek keeps what it collects (recordings, captures, debug pictures, learned items, each
  plugin's own files, and the logs). After this change it is the LeafPeek folder unless the core's `data_folder`
  setting names another.
- **Owner** of a setting: the core, or one plugin. `core` is the core's name and no plugin may have it.

## Capability changes

- **New** `host/settings`: as a player, I can change the core's and each plugin's settings in a file LeafPeek made
  for me, with a comment explaining each setting, and LeafPeek follows the change while it runs; a damaged file never
  stops it. As a plugin author, I declare my plugin's settings in `plugin.yaml` and read them, and am told when they
  change.
- **Changed** `host/manage-apps`: plugins now have settings, and whether each starts with LeafPeek is remembered when
  the player turns it on or off. Its gap "have no settings" goes.
- **Changed** `tools/overlay`: the text size and the Capture delay become core settings; a plugin can be hidden by
  its `shown` setting; recordings of level-ups, deaths and unreadable levels, and debug pictures, are saved only when
  their settings say so (both on by default, as today).
- **Changed** `apps/displays`: a display can read the core's settings and each plugin's `started` and `shown` in the
  view, and change a setting with a `setting` message.
- **Changed** `host/process`: the host process keeps each player's settings in that player's folder, and changes them
  when a `setting` message arrives.
- **Taxonomy, new**: `setting` (a value with a type, default and description that the core or a plugin declares and
  the player can change) and `data-folder` (where collected data is kept, and how it differs from the LeafPeek
  folder).

## Problem

What a player can change today is scattered and partly hidden:

- The overlay keeps the text size, the Capture delay and the places of the panels in `overlay.json`
  (`leafpeek/host/screen.py:64-82`; written to the data folder by `leafpeek/tools/run.py:30` and, for the overlay
  of a host elsewhere, by `leafpeek/tools/overlay.py:28`). Nothing else is a setting.
- Plugins have no settings at all. Values the owner wants to change are constants in the code, for example the
  Market Analyzer's week of prices (`leafpeek/plugins/market_analyzer/prices.py:19`, used at lines 52 and 59).
- The data folder can only be moved with an environment variable (`leafpeek/frames/data.py:14`).
- `leafpeek run` saves recordings of level-ups, deaths and unreadable levels, and debug pictures, without asking
  (`leafpeek/host/diagnostics.py:103-116`). They show other players' names and chat; the older item
  `2026-12-03-plugins-make-automatic-recordings-a-setting-...` asks for a setting before anyone else uses LeafPeek.
- Turning a plugin off with the overlay's button is forgotten when LeafPeek starts again
  (`leafpeek/host/plugins.py:249`, `262-270`: it starts from the manifest's `on` each time).
- **A defect found while checking this**: `plugin.yaml`'s `on: false` (documented in `docs/plugins.md:34`) is
  ignored. PyYAML reads the key `on` as the boolean `True` (YAML 1.1), so `entries.get("on", True)`
  (`leafpeek/host/plugins.py:57`) never finds it. Checked: `yaml.safe_load('on: false')` gives `{True: False}`.
  A repository-wide sweep of the other YAML LeafPeek reads (`leafpeek/frames/session.py:83`,
  `leafpeek/tools/collect.py:167`, and every `.yaml` file outside `docs/work`, `docs/taxonomy` and
  `docs/capabilities`) found no other key that YAML turns into a boolean.

## Goals

1. **One way to declare a setting**, for the core and for every plugin, including a player's own: a name, a type,
   a default, a one-line description and, where they apply, limits.
2. **A file per owner, made with the defaults when LeafPeek starts**, with a comment above each setting saying what
   it does, what values it takes, and its default, so that a player can change it in any text editor.
3. **The host checks every value**; plugins get only values that passed, and never read the file themselves.
4. **Changes are noticed while LeafPeek runs**, from the file or from a display, and passed on to the plugin.
5. **A missing, damaged or out-of-date file never stops LeafPeek**: it says what is wrong and uses the default (or,
   while running, the last good value) for whatever it cannot use.
6. **The same on a server**: each player's settings in that player's folder, changed through the same message. How
   the server's page learns what to draw is the server package's (see "On a server").
7. **Windows** works from the start, as the owner decided on 2026-12-08 (plugin architecture item, decision 2).
8. The first settings: the core's, and those that the other parts of the epic need (listed below, with which part
   brings each).

## Non-goals

- **The settings window** and its Configure, Start/Stop, Show/Hide and Open logs buttons: the settings window part.
  This part gives it what it needs (the files and their paths, the `setting` message, the `started` and `shown`
  settings in the view) and says what Configure must open.
- **The web app's settings page, and the description of the settings it draws a form from** (a `Host.settings()`
  listing each setting's declaration, value and problems, and a host-process request for it): the server package's
  settings page. This part makes the declarations and values that such a description would be built from, and
  reserves the page's address.
- **Settings that do something not yet built**: each is declared by the part that builds what it controls (the
  table below), so that no setting exists that does nothing.
- **Moving data** when the data folder setting changes. Changing `data_folder` sends future reading and writing to
  the new folder and moves no existing file; moving what was collected is the player's job, and the file's comment
  says so.
- **Keeping a player's own comments** in a settings file. LeafPeek writes the file again whenever it changes a value;
  the file's first lines say so.
- **Settings for readers or the engine** (design 12.4's helper settings, 6.7's choice of analyzer): not needed by
  this epic.
- **Settings that are lists, groups or choices from a list.** Four plain types are enough for every setting the owner
  listed.

## Design

### File format: YAML

Decided (decision 1): **YAML**.

- A file meant to be changed by hand needs a comment beside each setting. JSON has no comments.
- `plugin.yaml` is already YAML, and so is where a plugin declares its settings; PyYAML is already a dependency
  (`pyproject.toml`, `dependencies`), and already read with `yaml.safe_load` (`leafpeek/host/plugins.py:53`).
- YAML's surprises are contained: LeafPeek reads with `safe_load` (no code runs), the host checks each value's type,
  and setting names that YAML would turn into booleans are refused (below). A text value that YAML reads as something
  else (`no`, `1e3`) fails its type check, falls back to the default, and the message says to put it in quotes.
- As planned now, on a server the web app never reads the files (the host does), so it needs no YAML library; the
  server item decides.

### Where the files are

| | On the player's computer (`leafpeek run`) | On a server (`leafpeek host-process FOLDER`) |
|---|---|---|
| The core's | `<LeafPeek folder>/settings/core.yaml` | `<FOLDER>/settings/core.yaml` |
| A plugin's | `<LeafPeek folder>/settings/plugins/<plugin's folder name>.yaml` | `<FOLDER>/settings/plugins/<name>.yaml` |

- On a Mac: `~/LeafPeekData/settings/core.yaml`, `~/LeafPeekData/settings/plugins/market_analyzer.yaml`.
  On Windows: `C:\Users\<name>\LeafPeekData\settings\core.yaml` (from `Path.home()`, as the data folder is today).
  The LeafPeek folder, not the system's folder for program settings (`~/Library/Application Support`,
  `%APPDATA%`), so that a player finds them beside their recordings, and so that `LEAFPEEK_DATA` moves everything
  at once, as the tests need (`tests/conftest.py:22-25`). (Decision 6.)
- `plugins/` keeps a plugin's file apart from the core's whatever the plugin is called.
- A `Host` keeps its settings in `<its folder>/settings` unless told otherwise; `leafpeek run` tells it the LeafPeek
  folder's, since its own folder becomes the data folder. `leafpeek browser-app` keeps its own settings in its folder
  (`<data folder>/browser-app`, `leafpeek/tools/browser_app.py:28`), as a server's player would.

**The data folder setting, and what moves with it.** The settings folder cannot move with the data folder, since it
is where the data folder is named. So (decision 5):

- Stay in the LeafPeek folder: `settings/`, `overlay.json` (the places of the panels on this computer) and
  `plugins/` (the player's own plugins, which are installed programs, not collected data).
- Follow `data_folder`: everything `leafpeek.frames.data.data_folder()` names today, that is recordings (and the
  Capture button's pictures, which are recordings named `capture-…`, `leafpeek/frames/clips.py:84-90`), `debug/`,
  `items/`, `plugin-data/`, `logs/` (the logs part), `collection.yaml`, `overviews/`, and the folders of
  `browser-app` and `browser-check`.
- Changing `data_folder` redirects future reading and writing only; nothing already collected moves, and the setting's
  comment says so.
- `data_folder`'s default is empty, meaning "the LeafPeek folder". It must not default to a written-out path: a test
  that sets `LEAFPEEK_DATA` to a temporary folder would then be sent back to the player's real `~/LeafPeekData`.
- A value must be an absolute path, or start with `~`. Otherwise, or when the folder cannot be made, the LeafPeek
  folder is used and the problem is reported. The setting's comment warns Windows players to write a path with
  forward slashes or in single quotes: in double quotes YAML reads a backslash as the start of an escape, so
  `"C:\new"` holds a line break.
- It applies when LeafPeek next starts (a running `leafpeek run` keeps writing where it began).
- At start the core's log has one line saying where the settings and the data each are (for example
  `settings in ~/LeafPeekData/settings, data in ~/LeafPeekData`).

**Two functions in `leafpeek/frames/data.py`** (review 1, finding 1):

- `leafpeek_folder()` (new): `LEAFPEEK_DATA`, or else `~/LeafPeekData`, exactly what `data_folder()` returns today.
- `data_folder()`: reads `data_folder` from `<leafpeek_folder()>/settings/core.yaml` once per process and keeps the
  answer, keyed by the LeafPeek folder, so that a test that sets `LEAFPEEK_DATA` to a new folder gets a fresh answer.
  It reports nothing itself (it reads quietly, and falls back to the LeafPeek folder for anything it cannot use); the
  host reports the problems when it reads `core.yaml` at start, by calling the same check that `data_folder()` uses,
  so that the two never disagree on which values are refused (review 2). `recordings_folder()` and `recording_path()` keep
  calling it.

Call sites that change to `leafpeek_folder()`, because they name the settings, `overlay.json` or `plugins/`:

| Where | Today | After |
|---|---|---|
| `leafpeek/tools/run.py:28-30` | one `folder` for the host, `plugins`, `overlay.json` | the host's folder is `data_folder()`; `plugins`, `overlay.json` and the settings folder are `leafpeek_folder()`'s |
| `leafpeek/tools/overlay.py:28` | `data_folder() / "overlay.json"` | `leafpeek_folder() / "overlay.json"` |
| `leafpeek/tools/browser_app.py:28` and `:32` | `host_for(data_folder())` gives both `browser-app` and `plugins` | `host_for` takes both: `browser-app` under `data_folder()`, `plugins` under `leafpeek_folder()` |

Every other call (the listing above, checked with a search for `data_folder()`, `recordings_folder(` and
`recording_path(` in `leafpeek/`, `tests/` and `tools/`) names collected data and keeps `data_folder()`.

`tests/test_recording.py:18` asserts that, with `LEAFPEEK_DATA` unset, `data_folder()` is `~/LeafPeekData`. After
this change `data_folder()` would then read the owner's real `~/LeafPeekData/settings/core.yaml`, so the test changes
to assert the same of `leafpeek_folder()`, and a new test checks `data_folder()` against a `core.yaml` in a temporary
LeafPeek folder. Tests that use the owner's recordings (`data.recording_path(...)` at import time, for example
`tests/test_browser_recordings.py:13`, `tests/test_inventory.py:19`) follow `data_folder()`, so after the owner moves
the data folder they look in the new one; QA runs the whole suite after a move to see that they still find them
rather than being skipped.

### Start-up order

The same in the logs part. When a host starts:

1. `leafpeek run` and `leafpeek host-process` begin holding, before the `Host` is made, every settings problem and
   any line logged before the log file opens (`Host.__init__` already logs, for example `bridge.find`'s line about a
   plugin that cannot be used, `leafpeek/host/plugins.py:67`). Held lines are also printed at once on standard error.
2. The LeafPeek folder is found (`leafpeek_folder()`), and `data_folder()` gives the data folder.
3. The host reads `core.yaml` and each plugin's file (making any that is missing). Every problem found is held, as in
   step 1.
4. `Host.start` opens the core's log, `<the host's folder>/logs/core.log` (in `leafpeek run` that is
   `<data folder>/logs/core.log`), with the log sizes read in step 3. It writes the "started" line, the line saying
   where the settings and data are, then the held lines. Held lines already printed on standard error are not printed
   there a second time.
5. The engine and the plugins start, each plugin with its settings in `hello`.

### Declaring a setting

A plugin declares its settings in `plugin.yaml`; the core's are declared the same way in a file in the package
(`leafpeek/host/settings.yaml`, in the same form as a plugin's `settings:` block). For example:

```yaml
title: Market Analyzer
command: [python, main.py]
settings:
  lookback_days:
    type: integer
    default: 7
    minimum: 1
    maximum: 30
    description: Days of prices used to work out an item's market price.
  show_deals:
    type: boolean
    default: true
    description: Show beside each row of another player's shop how far its price is from the market's.
```

- **Types**: `boolean`; `integer` (a whole number written as one: `7`, not `7.0`; `true` and `false` are not
  numbers); `number` (finite; a whole number such as `2` is accepted and means `2.0`); `text`.
- **Required**: `type`, `default`, `description` (one line, at most 200 letters).
- **Limits**, optional: `minimum` and `maximum` for `integer` and `number`.
- **Marks**, optional: `restart: true`, a change applies when LeafPeek next starts, allowed for the core's settings
  only (a plugin is passed every change at once and decides itself what to do with it); `local: true`, the setting
  means something only on the player's own computer, and a server leaves it out (below).
- **Names**: lowercase letters, digits and `_`, starting with a letter, at most 40 letters; not one of the words YAML
  reads as a boolean or nothing (`y`, `n`, `yes`, `no`, `on`, `off`, `true`, `false`, `null`); and not `started` or
  `shown`, which the core adds to every plugin's file (below). Settings appear in the file in the order declared.
- A declaration that breaks these rules (or whose default breaks its own limits) is left out, and the log says which
  plugin, which setting and why. The plugin still starts, with its other settings.
- A plugin whose folder is named `core` is not started, and the log says why: `core` names the core's settings.
- **Two settings the core adds to every plugin's file**, so that the player sees everything about a plugin in one
  place:
  - `started` (boolean): whether LeafPeek starts the plugin. Its default is the manifest's `on` (true when not
    given). It is written only on a deliberate choice: turning a plugin on or off from a display (the `setting`
    message, or the older `turn` message) changes it, so the choice is remembered (decision 4). A crash, a failed
    start, or turning a plugin off after 5 crashes (`leafpeek/host/plugins.py:315-316`) never writes it; the view's
    `problem` and the settings window show that the last run failed instead.
  - `shown` (boolean, default true): whether the overlay draws the plugin's shapes and panel. The plugin keeps
    running either way. The settings window's Show/Hide will change it. Only the overlay follows it; the web page's
    panel (`leafpeek/host/web_page.py`) shows the plugin either way.
- **The manifest's `on`** is read correctly from now on, whether YAML gives the key as the text `on` or as `True`;
  this fixes the defect above.

### The file LeafPeek writes

```yaml
# Settings of the Market Analyzer. LeafPeek made this file with the defaults.
# Change a value and save; LeafPeek notices within 3 seconds. A value it cannot use is replaced by its default,
# and LeafPeek says so. LeafPeek writes this file again when a setting is changed from the overlay or the web
# page, so comments of your own are not kept. Delete the file to go back to the defaults.

# Whether LeafPeek starts this plugin. (true or false; default: true)
started: true
# Whether its drawings on the game are shown. It keeps running when they are not. (true or false; default: true)
shown: true

# Days of prices used to work out an item's market price. (a whole number from 1 to 30; default: 7)
lookback_days: 7
```

- The comment above each setting is its description, then what it takes and its default, worded from the
  declaration; for `restart: true`, "(applies when LeafPeek next starts)".
- Values are written with PyYAML, so text is quoted when it must be; numbers that are not whole are written with at
  most two decimals (the overlay's text size today is stored as `0.7934999999999999`).
- Written in UTF-8, through a temporary file in the same folder that then replaces the old one, so that a crash
  never leaves half a file. On Windows the replacement can fail while another program has the file open; LeafPeek
  tries again three times over a second, and then keeps the new value for this run and reports that it could not
  be saved.
- **Before any write** (a change from a display, or adding a missing setting at start) the host reads the file again
  and compares it with what it last read. If the player changed it meanwhile, their version is taken in first (with
  the usual checks), and then the display's value is applied on top, so that neither the player's edit nor the
  display's change is lost (review 1, finding 4).

### Reading, and what is wrong

At start, and whenever a file changes, for each owner:

| The file | What LeafPeek does |
|---|---|
| does not exist | writes it with the defaults (with `started` from the manifest) |
| cannot be read as YAML, or is not a list of names and values | leaves it as it is; at start uses every default, while running keeps the last good values; reports it with the line YAML names |
| holds a value of the wrong type or outside its limits | uses that setting's default, the other values from the file, and reports the file, the setting, the value and what is allowed |
| lacks a declared setting (a newer LeafPeek or plugin added one) | uses the default; at start, writes the file again with it, keeping every value that was valid |
| holds a name that is not declared (an older setting, or a misspelling) | ignores it; when writing the file again, keeps it at the end under a comment saying it is not a setting of this version |
| cannot be written (the folder is read-only, the disk is full) | runs with the values it has, and reports it |

- Read as UTF-8, also with the mark that Windows' Notepad may put at the start, and with either kind of line end.
- **Reporting**: a line in the core's log, and the view's `notice` for 10 seconds, for example
  `settings/plugins/market_analyzer.yaml: lookback_days must be a whole number from 1 to 30, not "seven"; using 7`.
  The host keeps this settings notice apart from its `_notice` (`leafpeek/host/host.py:37`), which the engine's
  `problem` and `capture_resumed` events overwrite at every step (`host.py:96-97`); the view's `notice` is both,
  joined, so neither hides the other. The overlay shows it beside its buttons as it shows `notice` today
  (`leafpeek/host/screen.py:140`, `164-166`). A problem that stays (a file still broken at the next change, a value
  still refused) is reported again only when the file changes again, not every second.
- **A damaged file is never thrown away.** When a value is changed from a display while the file cannot be read,
  LeafPeek first renames the file to `<name>.broken-<YYYYMMDD-HHMMSS>.yaml` beside it, then writes a good one.
- A file deleted while LeafPeek runs is written again with the current values, which are the defaults for a plugin's
  own settings and `shown`, and the remembered `started`.

### Noticing changes

- **From the file** (review 1, findings 3 and 5): once a second the host reads each settings file's bytes and
  compares them with what it read before (no new library, the same on Mac and Windows, and not fooled by a coarse
  or unchanged modification time). A file whose bytes changed is taken in only once it is the same at two checks in
  a row, so that an editor's half-written save is never read; a change therefore applies within about 3 seconds.
  The host's own writes are not taken for the player's (it remembers the bytes it wrote).
- **From a display**: a new display message, sent like `click` and `turn` (`leafpeek/host/host.py:61-71`):
  `{"type": "setting", "owner": "core" or a plugin's name, "name": "...", "value": ...}`. The host refuses it with
  `ValueError`, as it does other messages, when the owner or setting does not exist, the value breaks the setting's
  type or limits, or the setting is `local` and the host was not made by `leafpeek run` (`Host` is told which).
  Otherwise it applies the value and writes the file. The overlay's own buttons use it: the text size (− and +),
  the Capture delay (▾, ▴ and the button that sets it to 0), and each plugin's on/off button (which changes
  `started` as well as turning the plugin on or off). The `text_size` and `turn` messages stay, for displays that
  already send them; `text_size` also changes the `text_size` setting, and `turn` also writes `started` (review 1,
  finding 7).
- **What changes when**: a plugin's settings are passed on to it at once (below). The core's `text_size`,
  `capture_delay`, `record_moments`, `debug_pictures` and `screenshots_kept` apply at once; those marked `restart`
  (`data_folder` and the two log sizes) at the next start, which the notice says; `started` starts or stops the plugin
  at once; `shown` changes what the overlay draws at once.
- **Turning a plugin on is always acted on** (review 2): a `setting` message for `started: true`, or a `turn` message
  with `on: true`, turns on a plugin that is off for any reason, including one turned off after 5 crashes
  (`leafpeek/host/plugins.py:315-316`), even when `started` is already true in the file (it clears the count of
  crashes, as `turn` does today). A file saved again without a change to `started` does not: only a changed value
  turns a plugin on or off.

### What a plugin gets

- `hello` gains `settings`: an object with every one of the plugin's own declared settings (not `started` or
  `shown`), each a value that passed its checks.
- A new message from the host, `{"type": "settings", "settings": {...}}`, with all of them again, whenever one of
  them changed. Saving a file without changing a value sends nothing.
- In Python: `plugin.settings`, a read-only mapping, filled before the `on_start` functions run; and
  `@plugin.on_settings`, called with the new mapping after `plugin.settings` has changed. A plugin that reads
  `plugin.settings` where it uses a value needs no `on_settings` at all.
- The protocol stays version 1: the Python kit already ignores messages it does not know
  (`leafpeek/plugin.py:137-156` has no other branch), and `docs/plugins.md` will say that every plugin must.

### What displays get

- The view gains `settings`: the core's current values (so that a display shows the text size and the Capture delay
  without keeping them itself; `local` ones only in `leafpeek run`), and each plugin's entry gains `shown` and
  `started`. The view's `on` (running now) stays as it is.
- Each settings file's path, for Configure: `<settings folder>/core.yaml` and `<settings folder>/plugins/<name>.yaml`,
  on the computer the host runs on.
- `leafpeek host-process` needs nothing new: `setting` messages are display messages (`M`), which already go to
  `Host.send` (`leafpeek/host/process.py:94-98`). A refused one is answered with `E`, as any refused message is
  today; that answer does not say which message it refused (see "On a server").

### overlay.json

- `overlay.json` stays in the LeafPeek folder, since it describes this computer's screen.
- The text size and the Capture delay move to the core's settings. The first time `core.yaml` is made, if
  `overlay.json` holds a valid text size or delay (checked as `leafpeek/host/screen.py:64-73` checks them today),
  those become the values written instead of the defaults, so that the owner keeps theirs. `leafpeek run` reads
  those old values from `overlay.json` and passes them to `Host`, which uses them only when it makes `core.yaml`
  (review 2).
- After that the new code ignores `overlay.json`'s `text_size` and `capture_delay`, but keeps writing them (the
  current values from the view's `settings`) when it saves the places (`screen.py:75-82`), so that an older LeafPeek run on the same folder still finds them (review 1,
  finding 8).
- **`Screen` stops keeping its own text size and delay** (today `self.text_size` and `self.delay`, read from
  `overlay.json` at `leafpeek/host/screen.py:58`, changed at `:100` and `:119`, and used in drawing, for example
  `:183`). In both `leafpeek run` and `leafpeek overlay` (the overlay for a host elsewhere), `Screen` reads
  `text_size` and `capture_delay` from the view's `settings` each time it draws, and works out what −, +, ▾ and ▴
  send from those values, as `setting` messages. So a change made in `core.yaml`, or from another display, shows on
  the overlay at its next drawing, and the overlay never writes back an old value (review 2). Where the view has no
  `capture_delay` (a `local` setting, left out on a server) the overlay has no Capture button anyway, since it has
  nothing to capture.
- The tests that check the text size and delay through `overlay.json` (`tests/test_host.py:202-261`, and the
  remembered delay at `:368`) change: they give `Screen` a view whose `settings` hold the values, and check the
  `setting` messages it sends; the places of the panels are still checked through `overlay.json`.

### "Configure"

What the settings window's Configure button opens (built in that part):

- **On the player's computer**: the owner's file, in the computer's text editor. On a Mac, `open -t <file>`
  (`.yaml` has no program of its own on a fresh Mac). On Windows, the program set for `.yaml` files, or Notepad when
  there is none.
- **Connected to a server**: the web app's page for that owner, at `<server's address>/settings/<owner>`
  (`core`, or the plugin's name), in the default browser. The page is the server package's.

Neither touches the game (design section 2).

### On a server, per player

Available after this part, with what exists today:

- Each player's host process keeps that player's files in that player's folder (`leafpeek host-process FOLDER`,
  `leafpeek/host/process.py:166`), so every player has their own settings.
- `local` settings (every one marked so, today `data_folder`, `capture_delay`, `record_moments`, `debug_pictures`,
  `screenshots_kept`, `debug_pictures_kept`, `log_file_kb` and `log_files_kept`) are left out of the files and the view there, and refused if sent. The host
  process saves no recordings anyway (it runs no `Watcher`; compare `leafpeek/tools/run.py:30` with
  `leafpeek/host/process.py:178`). Its log sizes are the defaults, or what the operator passes to
  `leafpeek host-process` (the logs part). There is no kind of setting that only the operator may change.
- The `setting` message is how the web app changes a player's setting.

Waits for the server package, and noted on its items:

- The web page at `/settings/<owner>`, and how it learns what to draw: a description of every owner's settings
  (declaration, value, problems; what this spec earlier called `Host.settings()`) and a host-process request for it
  (earlier the `S` request).
- The route from the signed-in player's browser to their host process.
- A refused `setting` answered so that the page can tie it to the setting it was about (today's `E` answer names only
  the problem).
- The overlay paired with a server (the plugin architecture item): its token allows `setting` messages for
  `text_size`, `started` and `shown` only (noted on that item).
- If the server ever keeps players' folders in a database instead of on disk, where the files live (the declarations
  and messages would not change).

### The first settings

"Owner" means the project owner asked for it; "added" means this spec adds it as plainly needed. "Brought by" is the
part that declares it and makes it work. Names are proposals for those parts; they may refine limits.

**Core** (`settings/core.yaml`)

| Setting | Type, default, limits | Asked by | Brought by |
|---|---|---|---|
| `data_folder` | text, empty (the LeafPeek folder); restart; local | owner | this part |
| `text_size` | number, 1, from 0.6 to 2.5 (`leafpeek/host/host.py:21`) | added (from overlay.json) | this part |
| `capture_delay` | integer seconds, 0, from 0 to 30 (`leafpeek/host/screen.py:27`); local | added (from overlay.json) | this part |
| `record_moments` | boolean, **true**: recordings of level-ups, deaths and unreadable levels; local | owner (the 2026-12-03 item) | this part |
| `debug_pictures` | boolean, **true**: pictures when reading fails, and of the message area; local | added (they show the same names and chat) | this part |
| `screenshots_kept` | integer, 1000, from 1 to 100000; local | owner | the screenshot limit part |
| `debug_pictures_kept` (a proposal) | integer; how many debug pictures to keep; local; limits set by that part | added (the logs part's sweep: `debug/` grows without end) | the screenshot limit part |
| `log_file_kb` | integer, 1024, from 10 to 102400: the largest a log file grows before an older part is begun; restart; local | added | the logs part |
| `log_files_kept` | integer, 3, from 0 to 20: older parts kept for each log; restart; local | added | the logs part |

`record_moments` and `debug_pictures` are on by default, as LeafPeek behaves today (decision 2): the owner is the
only player, and said other players' names in these pictures do not matter to them. Because those pictures show
other players' names and chat, **these two defaults must be reviewed before LeafPeek is first shared with other
players**; this part adds that as a line in design section 18 (Open questions), so that it is not forgotten.

`leafpeek run --record` still records everything for that run, whatever `record_moments` says.

The older item `2026-12-03-plugins-make-automatic-recordings-a-setting-and-use-one-name-for-apps-and-plugins` asked
for the recordings setting and for one name for apps and plugins. This part brings the first half; the plan narrows
that item to its naming half when this part lands (review 1, finding 12).

**Every plugin**: `started` and `shown` (above), brought by this part.

**Debugger** (all booleans, default true, as it draws today; brought by the Debugger part, which may group them
differently). From what it draws (`leafpeek/plugins/debugger/main.py:103-147`):

| Setting | What it shows | Asked by |
|---|---|---|
| `show_inventory` | outlines and readout of inventory items | owner |
| `show_shops` | outlines and readout of NPC shop items | owner |
| `show_player_shops` | outlines and readout of player shop rows | owner ("shop analysis") |
| `show_gain_messages` | what was read in the gain messages | owner |
| `show_descriptions` | the item description under the mouse | added |
| `show_read_areas` | a box around every other area read, and its value or why it was not read | added |
| `show_recent_events` | the last events noticed, in its panel | added |

**Progression Tracker**: its overlay is only its session panel, so the owner's "overlay visible" is its `shown`
setting, which every plugin has; it needs none of its own. Hiding it keeps it tracking (decision 3).

**Market Analyzer** (brought by its two overlay parts):

| Setting | Type, default, limits | Asked by | Brought by |
|---|---|---|---|
| `show_deals` | boolean, true | owner | the deals part |
| `good_deal_percent` | integer, -10, from -100 to 0 | owner | the deals part |
| `bad_deal_percent` | integer, 10, from 0 to 1000 | owner | the deals part |
| `lookback_days` | integer, 7, from 1 to 30 (replaces `WEEK`, `prices.py:19`) | owner | the deals part |
| `show_market_value` | boolean, true | owner | the market value part |

`good_deal_percent` must be below `bad_deal_percent`; when it is not, the deals part uses both defaults and reports
it (a check across two settings belongs to the plugin, not to the declarations).

## Acceptance criteria

Each is checked by an automatic test unless it says otherwise. "Reported" means a line in the core's log and the
view's `notice`, both naming the file and the setting.

1. **Declarations.** A `plugin.yaml` with one valid setting of each of the four types gives those settings, in that
   order, in the plugin's written file and in `hello`. Each of these is left out with a log line naming the plugin,
   the setting and the rule, while the plugin's other settings remain and the plugin starts: no `default`; no
   `description`; a default outside its limits; an unknown type (including `choice`); `restart: true` on a plugin's
   setting; the names `on`, `no`, `started`, `Shown`, `2x`. A plugin in a folder named `core` is not started, with a
   log line saying why.
2. **Files made.** Starting a host with an empty LeafPeek folder and the three plugins that come with LeafPeek makes
   `settings/core.yaml` and `settings/plugins/{debugger,progression_tracker,market_analyzer}.yaml`. Read back with
   `yaml.safe_load`, each holds exactly the defaults (with `started` and `shown`). Above each setting there is a
   comment line with its description and its default; `data_folder`'s comment includes the warning about Windows
   paths in double quotes.
3. **Missing setting added.** A plugin file without `shown` and with `started: false` is, after a start, written
   again with `shown: true` and still `started: false`.
4. **Unknown name kept.** A file with `colour: red` (not declared) is used without error; after a value is changed
   from a display, the file still holds `colour: red` after a comment saying it is not a setting of this version.
5. **Damaged file.** A plugin file holding `started: [` (not YAML) at start leaves the host running with every
   default, is reported with its line number, and is unchanged on disk. A `setting` message for that plugin then
   renames it to `<name>.broken-<time>.yaml` (same content) and writes a good file holding the new value. While
   running, a good file rewritten as `lookback_days: [` keeps the plugin's last good values (it gets no `settings`
   message), is reported once, and is not reported again while it stays the same.
6. **Bad value.** `capture_delay: 99` and `text_size: "big"` each give the default for that setting only, are
   reported with the value and what is allowed, and the other settings in the file are used.
7. **Live change, plugin.** With a test plugin running that declares `lookback_days`, rewriting its file with
   `lookback_days: 3` delivers `{"type": "settings", "settings": {"lookback_days": 3, ...}}` within 3 seconds, after
   which its `plugin.settings["lookback_days"]` is 3 and its `on_settings` function has been called once. Saving the
   file again with the same values sends nothing. A file whose bytes change at every check (a test that rewrites it
   each half second) is not taken in until it stays the same for two checks.
8. **Live change, core.** Rewriting `core.yaml` with `text_size: 1.5` changes the view's `settings.text_size` and the
   `text_size` in the plugins' state within 3 seconds, and the overlay's next drawing uses it: a `Screen` given that
   view draws its text at 1.5, and its + then sends a `setting` message for a size worked out from 1.5, not from the
   size it was made with. The same holds for `capture_delay` and ▴. Changing `data_folder` is reported as applying
   at the next start, and the running host goes on writing in the old folder.
9. **Display messages.** `Host.send({"type": "setting", "owner": "market_analyzer", "name": "lookback_days",
   "value": 3})` changes the file and the plugin's value; `"value": 0`, `"value": true`, `"value": 7.0`, an unknown
   owner and an unknown name each raise `ValueError` and change nothing. A `number` setting accepts `2`. On a host
   that is not `leafpeek run`, a `setting` message for `data_folder` raises `ValueError`. A `turn` message turning a
   plugin off writes `started: false`.
10. **Edit and display change together.** After the host has read a plugin's file, the test rewrites it with
    `lookback_days: 5` and at once sends a `setting` message for `show_deals: false`, before the next check: the file
    afterwards holds both `lookback_days: 5` and `show_deals: false`.
11. **The overlay's buttons.** Clicking + changes `text_size` in `core.yaml`; ▴ changes `capture_delay`; a plugin's
    on/off button turns it off and writes `started: false`; after starting again, that plugin is off. A plugin that
    crashes 5 times and is turned off, and a plugin whose command cannot start, leave their files unchanged, and
    clicking its button starts it again. A `setting` message for `started: true`, or a `turn` message with
    `on: true`, turns on a plugin that is off for any reason (including after 5 crashes,
    `leafpeek/host/plugins.py:315-316`), even when `started` is already true; saving the file again unchanged does
    not.
12. **`started` and the manifest.** A plugin whose `plugin.yaml` says `on: false` and that has no settings file gets
    `started: false` and is not started (the defect above, fixed).
13. **`shown`.** With `shown: false`, the overlay's shapes for the view hold none of that plugin's shapes or panel
    rows, while the plugin keeps getting states (it is running) and the view still holds its drawing for the web
    page.
14. **overlay.json.** With an `overlay.json` holding `text_size` 0.79 and `capture_delay` 2 and no `core.yaml`, the
    first start writes `text_size: 0.79` and `capture_delay: 2`. With a `core.yaml` already there, `overlay.json`'s
    values are ignored. When the places are next saved, `overlay.json` still holds `text_size`, `capture_delay` and
    `places`.
15. **Data folder.** `leafpeek_folder()` is `~/LeafPeekData` with `LEAFPEEK_DATA` unset and that folder with it set
    (`tests/test_recording.py:18` moved to it). With `data_folder` set to another absolute folder in a temporary
    LeafPeek folder's `core.yaml`, `data_folder()` gives it, and at the next start a capture, a debug picture, a
    plugin's data folder, learned items and the logs are written there, while `settings/`, `overlay.json` and
    `plugins/` are still read from the LeafPeek folder and nothing already in the old folder moves. Changing
    `LEAFPEEK_DATA` to a second temporary folder gives that folder's answer, not the cached one. A relative path, or a
    folder that cannot be made, is reported and the LeafPeek folder is used. With `LEAFPEEK_DATA` set and no
    `data_folder`, everything is in `LEAFPEEK_DATA`, as today. The core's log has the line saying where the settings
    and the data are.
16. **Start-up order.** A `core.yaml` with a bad value: the problem is printed on standard error before the host
    starts, and after `Host.start` the core's log holds the "started" line, then the settings-and-data line, then the
    problem.
17. **Automatic recordings.** By default (`record_moments: true`, `debug_pictures: true`) a `level_up` event saves a
    recording, a reading failure of 5 seconds saves a debug picture, and an `item_not_in_table` saves a picture of
    the message area, as today. With `record_moments: false` and `debug_pictures: false`, none of them is saved.
    `--record` records whatever `record_moments` says.
18. **Never stopped.** With the settings folder read-only, a host starts, runs every plugin with its defaults, and
    reports that the files could not be written; a `setting` message is applied for the run and reported as not
    saved.
19. **Host process.** A `leafpeek host-process` started with a folder writes the files in `<folder>/settings/`,
    without any `local` setting (every core setting marked `local`, whichever parts have landed); an `M` message with a `setting` changes the file; one for a `local` setting is answered with
    `E` and changes nothing.
20. **Windows forms of a file.** A settings file starting with the UTF-8 mark and using CRLF line ends is read like
    any other. Paths are made from `Path.home()` and `pathlib` only (checked by reading the code). Checking on a
    Windows computer waits for the Windows overlay (milestone 6); see Risks.
21. **Documents.** `docs/plugins.md` (declaring, reading, the two messages, `started` and `shown`, the `on` key, the
    reserved name `core`, "ignore messages you do not know"), `docs/displays.md` (the `setting` message, the view's
    `settings`, `shown` and `started`), design 12.3 and 12.5 (settings now exist, as built), a line in design section
    18 that `record_moments` and `debug_pictures` must be reviewed before LeafPeek is first shared, the README's and
    `docs/recordings.md`'s account of what `leafpeek run` saves by itself and of the LeafPeek and data folders, and the
    capability and taxonomy records listed in `capabilities.yaml` say what was built.
22. `.venv/bin/pytest`, `.venv/bin/leafpeek check-rules leafpeek/` and `tcw validate` pass. QA: after moving the
    data folder (and the recordings with it), the whole suite still finds the owner's recordings (no more tests
    skipped than before).

## Risks

- **Automatic recordings and debug pictures stay on by default**, and they show other players' names and chat. This
  is the owner's choice while they are the only player; the line in design section 18 keeps it from being shipped to
  other players unreviewed.
- **Rewritten files lose the player's comments**, and anything they typed that LeafPeek cannot read is kept only as
  a `.broken` copy. Said in each file's first lines.
- **Windows is checked by tests on the Mac only**, until the overlay runs on Windows (milestone 6): Notepad's mark
  at the start of a file and its line ends are tested; replacing a file that another program holds open is not.
- **Reading every settings file once a second** costs a few small reads a second; a change takes up to about 3
  seconds to apply, because it must be the same at two checks.
- **YAML reads some text as other types** (`no`, `1e3`, `2026-12-08`). Each such value fails its type check, falls
  back to its default and is reported with a hint to put it in quotes; nothing is guessed. A Windows path in double
  quotes is the likeliest case, and the comment warns of it.
- **Two LeafPeek programs writing one file** (two `leafpeek run` at once): each re-reads before writing, so a value
  is lost only when both write within the same instant. Not guarded against further.
- **`data_folder()` now reads a file**, once per process and LeafPeek folder. A test that writes a `core.yaml` into a
  LeafPeek folder after `data_folder()` has already answered for it gets the old answer; such tests use a fresh
  folder.
- **Settings declared but not yet used** would mislead a player; avoided by having each part declare its own, which
  means the files grow over the epic, and players see new settings appear in them (the "lacks a declared setting"
  row).

## Decisions (2026-12-08)

The owner asked for these to be decided without them. Decided by the orchestrator, with Codex and bllm (asked the same
questions separately) agreeing on all six.

1. **Format: YAML or JSON?** YAML, keeping the type checks and the messages that say to put text in quotes.
2. **Automatic recordings off by default?** No: `record_moments` and `debug_pictures` default to on, as today. The
   owner is the only player and said other players' names in these pictures do not matter to them. The defaults are to
   be reviewed before LeafPeek is first shared with other players (a line in design section 18).
3. **Progression Tracker's "overlay visible": `shown`, or a setting of its own?** `shown`, which every plugin has.
   Hiding keeps it tracking.
4. **Start/Stop remembered, or for this run only?** Remembered, by writing `started`, but only on a deliberate choice:
   a crash or a failed start never writes `started: false`, and the settings window shows when a plugin's last run
   failed.
5. **The data folder's split** (recordings, captures, debug pictures, learned items, plugins' data and logs move; the
   settings, `overlay.json` and the player's own plugins do not): as written. Changing `data_folder` redirects future
   reading and writing and moves no existing file, and one line at start logs where the settings and the data each
   are.
6. **Where the files are: the LeafPeek folder, or the system's folder for program settings?** The LeafPeek folder.

## Changes after spec review 1

The first review (adversarial-spec-reviewer) said NOT DONE. The orchestrator's decisions on it, applied above:

- Two functions: `leafpeek_folder()` (new) and `data_folder()`, which reads `data_folder` once per process, keyed by
  the LeafPeek folder; the call sites that change are listed, and `tests/test_recording.py:18` moves to the new
  function. QA runs the suite after a move (finding 1).
- The log settings are `local` core settings named here (`log_file_kb`, `log_files_kept`); there is no kind of
  setting only an operator may change; the logs folder is not a setting (logs live in `<data folder>/logs`); the
  start-up order is written out, the same as in the logs part (finding 2).
- Changes are noticed by comparing the file's bytes once a second, taken in only when the same at two checks; while
  running, a file that cannot be read keeps the last good values (findings 3 and 5).
- Before any write the file is read again and a player's edit taken in first (finding 4).
- The paired overlay's token allows `setting` messages for `text_size`, `started` and `shown` only (finding 6,
  noted on the plugin architecture item).
- `turn` writes `started` too (finding 7).
- `overlay.json` keeps `text_size` and `capture_delay` written, ignored by the new code; `run` passes the starting
  values (finding 8).
- `shown` is followed by the overlay only (finding 9); `restart` is for the core's settings only (finding 10);
  `screenshots_kept` is `local` (finding 11); the plan narrows the 2026-12-03 item to its naming half (finding 12).
- Made smaller: the `choice` type and the `longest` limit are gone; `Host.settings()` and the host-process `S`
  request moved to the server package's settings page.
- Filled in: `integer` refuses `7.0` and `number` accepts `2`; the warning about Windows paths in double quotes; the
  name `core` reserved; how the settings notice and `Host._notice` share the view's `notice`; a refused `setting`
  tied to its setting on a server is noted for the server item.

## Changes after spec review 2

The second review said DONE apart from these, applied above:

- `Screen` no longer keeps its own text size and delay: in `leafpeek run` and `leafpeek overlay` it reads
  `text_size` and `capture_delay` from the view's `settings` each time it draws, and works out −, +, ▾ and ▴ from
  them; criterion 8 checks this on the overlay, and the `overlay.json` tests (`tests/test_host.py:202-261`, `:368`)
  change (finding B1).
- A `setting` message for `started: true`, or a `turn` with `on: true`, turns on a plugin that is off for any reason,
  even when `started` is already true; saving the file unchanged does not. Criterion 11 adds that clicking the button
  of a plugin turned off after crashes starts it again (finding S1).
- The start-up order matches the logs part: holding begins in `run` and `host-process` before the `Host` is made
  (`bridge.find` logs during `Host.__init__`, `leafpeek/host/plugins.py:67`), every problem and every line logged
  before the log opens is held, and held lines already on standard error are not printed there twice (note 1).
- `run` reads `overlay.json`'s old values and passes them to `Host`, used only when `core.yaml` is first made (note 2).
- The host reports `data_folder` problems by calling the same check that `data_folder()` uses (note 3).
- Criterion 19 and the server section name "every `local` setting" instead of a fixed list; the table adds the
  screenshot part's `local` setting for how many debug pictures to keep; the web app not reading the files is "as
  planned now; the server item decides".
