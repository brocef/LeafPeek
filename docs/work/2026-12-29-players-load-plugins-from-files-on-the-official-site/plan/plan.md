# Plan: players load plugins from files on the official site

The tests pass after each step. Steps 1 to 5 change the library and the site, 6 to 8 the command line, and the two parts do not need each other. Before the site's steps run `npm run library` in `official-web-app/`. After a change in `web/` run `npm run build:app` and commit what it writes.

Each step's files are in the worktree of the one who builds it. Nothing here turns the site's switch on.

## Steps

### 1. The library: a browser that does not keep plugins apart, and readers without strangers' plugins

- `web/library/src/reader/plugins/from-files.ts`: new `tries(): Promise<Answered<null>>`, which finds it out without a file. After a "no" it can be asked anew.
- `web/library/src/reader/plugins/loading.ts`: the message `apart`, which does what `look` does before it reads a file. With `files: false` every ask is answered with "Plugins from files are turned off here.", and the core is asked nothing about them.
- `web/library/src/reader/reader.ts`: the option `files?: false`, sent with `load`. The worker's entry hands it to `loading.ts`.
- `rust/web/src/page.rs:147-153`, `rust/host/src/in_browser.rs`: with that option `loaded` is None. The room that kept plugins take still counts, and nothing of theirs is deleted. Tests beside both: a stand-in and a plain one are kept, the core is made without them, LeafPeek's own is in its place, and every file in `loaded/` is as it was; made with them again, both are there.
- `rust/host/src/plugins/names_of_others.rs`, `docs/design.md:3632`, `docs/browser-reader.md:262`: what was decided, in place of "until the owner has decided". The switch stays.
- `web/library/src/pages/ManagePlugins.tsx`: asks when it opens and nothing waits; while `list().apart` is null the button waits; at `false` the sentence of the spec's section 3 and "Try again" in the button's place.
- Tests: `web/library/test/reader/from-files.test.ts`, `web/library/test/pages/load-plugin.test.tsx`; `tests/browser/load-plugin.test.mjs`: one visit loads a stand-in and a plain plugin, the next is made with `files: false`, and neither is in the view while LeafPeek's own runs with its own data; the third visit has both again. `tests/browser/plugin-apart.test.mjs`: the page offers no button in WebKit, where that is on the computer.
- **Proves it:** `npm test`; `cargo test` for the two packages; these browser tests, with the built files made anew. Criteria 7 and 8, the library's part.

### 2. The site's switch

- `official-web-app/shared/settings.ts`: `LEAFPEEK_PLUGINS_FROM_FILES`: nothing or `yes`, and an error for anything else. `official-web-app/.env.example` and `official-web-app/docs/official-site.md` name it, and `official-web-app/compose.app.yaml` passes it on as it does `LEAFPEEK_DISCORD_WEBHOOK`, with `test/container/compose.test.ts`.
- `official-web-app/app/(player)/page.tsx` hands it to `Shell.tsx`, and that to `Sharing`.
- `official-web-app/app/(player)/sharing.ts`, `#make`: `files: false` in both kinds of reader while the switch is off, and in the one that only looks always.
- Tests: `official-web-app/test/settings.ts` (a wrong value), `test/plain/settings-files.test.ts`, and the plain tests of `sharing.ts`: all three ways to a reader have the option.
- **Proves it:** `npm test` in `official-web-app/`. Criterion 7.

### 3. What goes to the site's server, before anything can be loaded there

- `official-web-app/shared/feedback.ts`: `detailsOf` takes only entries with `from: "leafpeek"`, and their settings. New `from_files: { count, instead_of }`; `readDetails` takes a number up to 200 and names out of the list of LeafPeek's own plugins.
- `official-web-app/app/(player)/party.ts`, `ownIn`: one that is not from `"leafpeek"` counts as not running, and `PartyState` says so, for the sentence in the party's part of the page.
- The feedback form: the sentence about writing to the plugin's maker. Where the details are shown: the new line.
- `web/library/src/pages/LoadPlugin.tsx`: `TO_THE_PARTY` goes. The sentence about help comes from the app, as a new optional prop `aboutHelp` of `App`, since the library does not know whose site it is on.
- Tests: the plain tests of `feedback.ts` and `party.ts`, each with an entry of `from: "file"`, one of another word and one without `from`, and with lines in the log that a plugin has made to look like LeafPeek's own; `web/library/test/pages/load-plugin.test.tsx`.
- **Proves it:** both `npm test`. Criterion 5, apart from the real page.

### 4. "Manage plugins" on the site

- New `official-web-app/app/(player)/plugins.ts`: one object of the kind `PluginsFromFiles` over `Sharing`. It hands each ask to the running reader and tells its listeners when that is another one. An ask whose reader goes is answered with its "LeafPeek is not running.". Without a reader, or with one that only looks, `waits` has the sentence of the spec's section 3.
- `sharing.ts`: gives that object the current reader. `Shell.tsx`: gives `App` `plugins` and `aboutHelp` when the switch is on.
- `deleting-words.ts`: the three questions (`questionWords` for both, and `DELETE_ALL_ASKS`, `:45`, on `/privacy`) say "settings, shop visits, sessions and plugins that you loaded" when the switch is on. When it is off they say "settings, shop visits, sessions and everything else that it keeps", since the page cannot know then whether a plugin is kept.
- `ManagePlugins.tsx` closes a half answered question when it is told that the reader is another one. The sentence on a plugin that spoils every visit comes from the site, as `aboutHelp` does.
- Tests: a plain test `official-web-app/test/plain/plugins.test.ts` with made-up readers (no reader, one that looks, before "Start", a reader that is replaced during an ask); the words of deleting.
- **Proves it:** `npm test` in `official-web-app/`. Criterion 8.

### 5. The test on the site itself

- New `official-web-app/test/browser/load-plugin.test.ts`, with the real reader (`test/real-reader.ts`) and a signed-in player, as `reader.test.ts` has it. The plugins are small files written by the test:
  - **a whole life:** choose the file, no code of it has run, "Load", it draws; a new visit, and it runs without a question; off and on; a newer one that asks for more; removed with its data, loaded again, and it begins at nothing;
  - **the rest of the spec's table:** a file with another title under the same name warns; removed without its data and loaded again; one with Party Quester's name takes its place, the party gets no counts, and "Go back" brings LeafPeek's own with everything as it was;
  - **one that goes wrong:** it never answers, is off at the first time, pictures are read on; the page is loaded anew, a window is shared, and before "Start" it is removed without having run;
  - **prices without the game,** with a stand-in for the Market Analyzer kept: LeafPeek's own gives them;
  - **the server:** `Front` notes every request and its body. From the choice of the file to its removal, a sent report, a shared party and three errors whose text holds the marked word (at the start, in `draw`, at an event) among them, none holds the marked word that stands in the plugin's title, settings, log, drawings and code, nor its name; the stand-in's name is LeafPeek's own, so there only the word counts;
  - **a file that names a source map** (`sourceMappingURL` with an address on a server of the test), loaded while the browser's developer tools are open over the DevTools protocol, with the debugger on and scripts reported: nothing arrives at that server. A script of the page that names one is the control. If the control brings no request either, the test proves nothing and says so, and the case goes to the QA plan;
  - **"Delete my data" and "Delete my account":** nothing is left in the browser's private files;
  - **the switch at "off"** after a plugin was kept: no page, and the plugin does not run.
- `official-web-app/test/browser/delete.test.ts` and `party.test.ts` stay as they are.
- **Proves it:** `npm run test:full` there, on a computer with cargo: without it these tests are left out, and that proves nothing. Criteria 1 to 7. Of section 5's table, the copy of LeafPeek's own data and the limits of room stay with the library's `tests/browser/load-plugin.test.mjs` and `room.test.mjs`.

### 6. `leafpeek run --plugins`

- `rust/leafpeek/src/words.rs`: `--plugins PATH`, more than once, with "a plugin there runs with all your rights" in its help.
- New `rust/leafpeek/src/named_plugins.rs`: what a path is (the four kinds of the spec's section 9), made whole first, with the errors that name the path. For a project's folder it reads `name` out of `plugin.yaml` and takes `built/<name>.js`.
- `rust/host/src/plugins/manifest.rs`: `find` takes folders and single plugins (`enum Place { Folder, One }`), says which ones it left out and why, so that `run.rs` prints that for the named ones, and `package::of` and `Manifest::of` stay the two ways to a manifest. Its callers in `making.rs` and the host's tests are changed with it.
- `rust/leafpeek/src/run.rs:215`: the named ones come before the data folder's.
- Tests: in `named_plugins.rs` for each kind and each error; in `rust/leafpeek/tests/run.rs` a real run with one file, one folder with a `command`, two of one name, and a folder of projects.
- **Proves it:** `cargo test -p leafpeek -p host`. Criterion 9.

### 7. `--alone`, and the log on the terminal

- `words.rs`: `--alone`, which is refused without `--plugins`.
- `rust/leafpeek/src/own_plugins.rs`, `with`: takes whether LeafPeek's own are left out. Then their names are free, and without `--alone` they are refused as today, with the new sentence.
- `run.rs`: with `--alone` the host's folder, its settings and the plugins' logs are in `alone/` of the data folder; the core's settings are copied there first. The recorder, the learned pictures and the lock on the settings keep their places, and `alone/` is held by a lock of its own.
- New `rust/leafpeek/src/log_on_terminal.rs`: a `PluginLog` that writes to the file's log and to `around.out`, as `<name>: <line>`, without control characters. `making.rs:179` puts it around the log of the named ones alone. What the core says of a named plugin at the start goes to the terminal too.
- Tests: in `log_on_terminal.rs` (control characters, a cut line, a closed log); in `tests/run.rs`: only the named plugin is there, and its line is on the output; a file with the name `party_quester` runs with `--alone` and is refused without; after a run with `--alone` every file of the usual settings and data is as it was, byte for byte.
- **Proves it:** the same command. Criterion 10.

### 8. Loaded anew when its file changes

The riskiest step of the command line, so it is the last there.

- New `rust/leafpeek/src/watched_plugins.rs`: the named `.js` files with their time and size, looked at once a second; after a change, the same twice in a row; then `package::of`, and `Host::put(manifest, None)`. At most once in two seconds for each. A refused file is named on the terminal once, and the old one goes on as long as it runs. `web/plugin-kit/src/node.ts:115` gets its other words for a watched file. A file that is gone for a moment is no change. A new file with another `name` is refused: "start LeafPeek anew for that".
- `run.rs`: one call in the loop beside `watching`, for both ways of running, with the overlay and without.
- Tests: in `watched_plugins.rs` with made-up files and a made-up clock; in `rust/leafpeek/tests/with_node.rs` a real plugin under Node whose file is changed: the new drawing comes, what it kept is there, and after a broken file the old drawing stays.
- **Proves it:** the same command. Criterion 11. To be shown first in this step: that `put` starts a plugin anew under Node as it does in a browser. If it does not, `WithNode` is mended here, and nothing else waits for it.

### 9. Documentation Sync

Written with the steps, checked here as one block.

| Entry | |
|---|---|
| `README.md` [Public-API] | No change while the site's switch is off. The step of going online changes it |
| `README.md` [Public-CLI-API] | Does not fire: `leafpeek-overlay` stays |
| `docs/for-developers.md` [Developer-CLI] | `leafpeek run --plugins` and `--alone`, in the table of commands |
| `docs/for-developers.md` [Building-On-LeafPeek] | `files: false`, `aboutHelp` and `apart`, where `BrowserReader` and `App` are shown |
| `docs/plugins.md` [Public-Plugin-API] | "Trying it": the new way with `--plugins`, `--alone` and the log; what a player sees on the site. In `docs/build-a-plugin.md`, if the item on the projects is in main by then, the best way to work on a project; else that item writes it |
| `docs/displays.md` [Public-Display-API] | `reader.plugins.tries`, the option `files`, the prop `aboutHelp` |
| `docs/privacy.md` [Privacy] | `--plugins` in "One in the developers' program"; what a report says of plugins from files. "LeafPeek's own site does not have it yet" stays until it is on |
| `docs/bundled-plugins.md` [Bundled-Plugins] | Party Quester: one from a file does not share its counts |
| `docs/screenshots/` [Screenshots] | Does not fire: no picture shows "Manage plugins" |
| `docs/design.md` [Design-Decision] | The switch and why; the rule about `from`; what `--plugins` takes |
| `CONTRIBUTING.md` [Development-Workflow] | Does not fire |
| `AGENTS.md` [Agent-Rules] | Does not fire |
| `docs/recordings.md`, `docs/game-data.md`, `docs/items.md` | Do not fire |
| `docs/compatibility.md` [Compatibility] | The row on ways out of a plugin, with the run on Windows (below) |
| `docs/release-notes/upcoming/2026-12-29-players-load-plugins-from-files-on-the-official-site.md` [User-Visible] | `--plugins` and `--alone`, for plugin authors; the sentence where a browser cannot keep plugins apart |
| `official-web-app/docs/design.md`, `official-site.md` | The switch, the rule about `from`, and how to turn all such plugins off |

The records in `capabilities.yaml` are changed in the same commit. `official-web-app/plugin-pages` says that the site has it once it is switched on.

### 10. Going online: not a step of this plan

It is a new item, "Players' own plugins go online on the official site", with these blockers: the new interface's types, the site's texts from the specialist, this item, and the owner's yes. The item is on main. Its work is the setting, the texts, README.md, docs/privacy.md, and the names of other players: the switch in `names_of_others.rs`, and one of its own at "no" for what a page hands over, each with its tests in both positions.

## Verification

- **All tests:** `python tools/test.py`; `npm test` and `npm run check:next` at the root; `npm test` and `npm run test:full` in `official-web-app/`; `cargo test` for the packages changed; `leafpeek check-rules leafpeek/` and `tcw validate`.
- **On Windows,** `tests/browser/plugin-ways-out.test.mjs` and the site's `plugin-ways-out.test.ts` are run once in Chromium, and the result goes into `docs/compatibility.md`. They have run on the Mac only.
- **By hand:** the QA plan in the item's comments. The tests cannot show whether the words before "Load" are understood, so the owner reads them there.

## Which step meets which criterion

| Criterion | Steps |
|---|---|
| 1, 2, 3, 4, 6 | 5, on 1 and 4 |
| 5 | 3, 5 |
| 7 | 1, 2, 5 |
| 8 | 1, 4 |
| 9 | 6 |
| 10 | 7 |
| 11 | 8 |
| 12 | 2, 5 |
| 13 | 9, Verification |
