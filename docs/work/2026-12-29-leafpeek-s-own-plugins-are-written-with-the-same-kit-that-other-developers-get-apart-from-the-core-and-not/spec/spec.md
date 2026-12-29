# Spec: one kit for every plugin

The lines named here are those of commit 2771acca5. File names of Rust code begin at `rust/`. "The overlay's spec" is that of the item `2026-12-29-the-overlay-only-draws-what-a-fixed-checked-description-says-and-tells-the-plugin-what-was-clicked`, and "the browser-only item" is `2026-12-29-players-run-leafpeek-only-in-the-browser-the-overlay-is-the-one-program-on-their-computer`.

"Measured" is what was tried on 29 December 2026 for this spec ("What was measured", at the end). "Assumed" is marked as such.

## Capability changes

**New:** `plugins/load-from-file` (as a player, I can load a plugin from a file, also in the place of one of LeafPeek's) and `plugins/write-one` (as a developer, I can write a plugin in JavaScript or TypeScript with the kit that LeafPeek's own plugins use).

**Changed:** `host/isolation`, `host/manage-apps`, `apps/reader-in-browser`, `apps/displays`, `official-web-app/plugin-pages`, and the three records of our plugins.

**Taxonomy:** new are `plugin-kit`, `plugin-package` and `shut-in-plugin`. Changed are `app` (a plugin is no longer always "a program in its own process"), its `manifest` and its `app-protocol`.

## Problem

### The plugins are a part of the core's program

In the browser the four plugins are compiled into the reader (`web/src/plugins.rs`). Nothing else can run there: line 16 says that nothing else is ever looked for in a page. The host calls them directly (`host/src/driven/direct.rs`), so:

- a plugin that never returns holds up everything, and the host cannot tell (line 160);
- a panic in one ends the whole reader (`plugin/src/lib.rs:82`).

### They use more than others get

| Special access today | Where |
|---|---|
| Only LeafPeek's own may ask for every picture | `host/src/plugins/manifest.rs:73`, `running.rs:417` |
| Only their shapes may follow a row or a description | `types/src/ui/check/shapes.rs:68` |
| Only their `report` is asked for in development mode | `host/src/plugins/running.rs`, `reports` |
| Three are told directly that they run in a web page, or what time it is | `web/src/plugins.rs`, `Clocks` |
| They use the packages of the core: tables, helpers, formats, SQLite | "What the kit offers", below |

### Every plugin gets every value

`reads` in `plugin.yaml` says which panels are read because of a plugin. It does not limit what the plugin gets: all plugins are sent the same `state` (`running.rs`, `OfLooks`). So a plugin that asks for nothing still learns the sellers' names as long as the Market Analyzer is on. For plugins from strangers that is not right.

## Goals

1. The Progression Tracker, the Market Analyzer, Party Quester and the Debugger are written in TypeScript and use only the kit.
2. Another developer can write a plugin in one plain JavaScript file, without a build step.
3. A player can load such a file into the official site, also in the place of one of LeafPeek's own.
4. A loaded plugin cannot reach the sign-in, the page, other plugins' data, the pictures or the internet.
5. A plugin that fails, hangs or floods harms only itself.
6. What players kept with 0.4.0 opens in the new plugins.
7. The new plugins give the same answers as the old ones.

## Non-goals

- **A shop or list of plugins,** loading from an address, and updates by themselves. A plugin is a file that the player has.
- **Internet access for plugins,** also with the player's leave. It would undo most of what the design protects. It needs a decision and a spec of its own.
- **Pictures for plugins.** They get none today either.
- **The Development plugin.** It stays in local development, as it is.
- **Extensions** (readers and helpers of others). They are part of the core.
- **A page of a plugin's own** (`web/index.html`). `docs/plugins.md` already says that these go. The kit has none.
- **Which programs players still run.** The browser-only item decides that.

## Design

### 1. How a loaded plugin is shut in

**Each plugin runs in a worker, inside a hidden frame that belongs to no site.** All plugins run so, ours too.

```
the site's page ── hidden frame, sandbox="allow-scripts" ── worker: the kit and the plugin
       │                                                        │
       └── LeafPeek's reader, a worker ─────── a direct channel ┘
```

1. The page makes a frame with `sandbox="allow-scripts"` and nothing more. The browser then gives it an origin of its own that equals no other, not even that of the next plugin's frame.
2. The frame loads one small file, `plugin-frame.html`, which lies beside the reader's files and has a policy of its own.
3. The page hands it the kit's and the plugin's code as text, and one end of a channel. The reader's worker gets the other end.
4. The frame makes a worker from the text. From then on the plugin and the reader talk directly, and the page has no part in it.

**What stops what:**

| The plugin must not reach | What stops it | Measured |
|---|---|---|
| The sign-in | It lies in cookies and storage of the site's origin, which is not the plugin's | IndexedDB and the site's files are refused; no request arrived |
| The page | A worker has no `document`, `window` or `parent`; the frame is of another origin | none of them exists there |
| Other plugins' data | Each frame has an origin of its own; the data come only through the channel | a message to a channel of the same name was not heard |
| The pictures | They are never sent to it | |
| The internet | The policy of the frame, which the worker inherits | all 10 ways that were tried were refused, also from a further worker, and nothing arrived |
| The overlay's port on the computer | The same policy, and the browser's permission is the site's alone | refused |

**The policy of `plugin-frame.html`:**

```
default-src 'none'; script-src 'sha256-…' blob: 'wasm-unsafe-eval'; worker-src blob:;
frame-ancestors 'self'; sandbox allow-scripts
```

The checksum is that of the one script in the file (in the measurement `'unsafe-inline'` stood in its place). `blob:` is code that the frame was handed. `'wasm-unsafe-eval'` is for the kit's database. There is no `connect-src`, so `default-src 'none'` holds for every connection. `sandbox` stands there a second time so that the file is also shut in when somebody opens its address directly.

**The site's own policy** (`official-web-app/shared/policy.ts`) gets one entry: `frame-src <host>/reader/<version>/plugin-frame.html`. Today no frame is allowed at all. `'self'` would be too wide: a frame could then lead itself to any address of the site, with data in it. That was tried, and the request arrived, in WebKit with the site's cookie. With the narrow entry the frame loaded and that request did not arrive, in Chromium and in WebKit. The rules for the reader's files are made in `shared/reader-files.ts` and a second time in the Caddyfile. Both have to give this one file its own policy.

**Why a worker inside the frame, and not the frame alone.** Four reasons:

- **WebRTC,** a way for browsers to talk directly, gets out of the frame's document in spite of the policy. Measured in Chromium and in WebKit: packets arrived. In the worker it does not exist.
- **A document can lead itself to another address.** Measured: to a stranger's server it was stopped, to the site it was not. A worker cannot do this. So the frame's fixed script never does anything because of what the worker says, but to pass on that it failed.
- An endless loop in a frame can hold up the page where both share a process. A worker has a thread of its own.
- A worker can be ended at once, from outside.

**A detail that has to be known:** Chromium refuses a worker of the kind `module` made from such text inside the frame. An ordinary worker that then loads the plugin with `import()` works. This was measured.

**Further precautions,** which the design does not rest on: the kit takes away `Worker` before the plugin's code runs, so that it cannot start more threads. Measured: it cannot be got back.

### 2. What this does not stop

- **Using the processor.** A plugin can keep one core busy. LeafPeek ends one that does not answer (section 6). One that answers and wastes time in between is only shown: the plugin's page says how much time it takes.
- **Using memory.** Chrome and Edge on a computer give such a frame a process of its own since version 127. When a plugin used up its memory, that process ended and the page went on (measured). On Android, and in a browser that does not separate them, the whole tab can end. What was saved is kept.
- **A drawing that deceives.** A plugin can show wrong numbers, or draw something that looks like LeafPeek. The overlay's spec, section 6, says how a player finds out whose a drawing is.
- **Telling somebody who looks at the screen.** What a plugin draws can be seen in a stream or a picture.
- **A fault in the browser itself.**
- **Party Quester's numbers.** The site passes three counts on to the player's party, also from a plugin that stands in for it. The site takes only whole numbers within limits (`official-web-app/shared/party.ts`, `readCounts`). A dishonest plugin can tell the party wrong numbers, and by them a few bits of something else.

**Rejected:**

| Another way | Why not |
|---|---|
| A plain worker of the site | It has the site's origin: its storage, and requests with the sign-in |
| A second domain for plugins | Works well, but every copy of the site would need two. The frame gives an origin of its own without it. It stays the way out if a browser weakens the sandbox |
| A JavaScript interpreter in WebAssembly | It could limit memory and time exactly. It needs a new package, is much slower, and developers lose their browser's tools |
| `allow-same-origin` in the sandbox | The documentation warns of it: the frame could take off its own sandbox |
| Reading the plugin's code for forbidden words | It is easy to get around. It gives a false feeling of safety |

### 3. The package

**A plugin is one JavaScript file.** It begins with a comment that holds the manifest:

```js
/* leafpeek-plugin
name: kill_counter
title: Kill Counter
version: 1.2.0
kit: 1
events: [exp_received]
reads: []
*/
export default (leafpeek) => {
  let kills = 0;
  leafpeek.on("exp_received", () => { kills += 1; });
  leafpeek.draw(() => [{ type: "stat", label: "Kills", value: { number: kills } }]);
};
```

- **The manifest is what `plugin.yaml` holds today,** without `command`, and with `name`, `version` and `kit`. The core's own reader of `plugin.yaml` reads it (`host/src/plugins/manifest.rs`). So it is known before any of the plugin's code runs.
- **`name`** has 1 to 40 letters, of `a` to `z`, digits, `_` and `-`, as the overlay asks too.
- **`kit` is the number of the contract,** 1 at first. The kit itself is not in the file: LeafPeek brings it. A mistake that is mended in the kit is so mended for every plugin.
- **`version`** is three numbers. It is shown, and compared when the file is loaded again.
- **`reads` is needed.** A plugin without it is refused here. Today it would get everything.
- **At most 2 MB.** Our own largest plugin is far below that (assumed).
- **Several source files, or TypeScript,** need a build into one file. Ours are built with Vite, which the repository already has. No package is added.

Rejected: a ZIP file, which a browser cannot open without more code, and which a developer has to make anew after each change. A folder, which not every browser lets a page read. A manifest that the code exports, since the code would have to run before the player is asked.

### 4. Loading, keeping, updating, removing

**Loading.** On the page for plugins the player presses "Load a plugin from a file". Before anything of it runs they see: its title and version; what it reads, in words; how much it may keep; and whose place it takes. If it reads players' shops, that line says that it sees other players' names.

Below stands: "LeafPeek does not know who wrote this. It cannot reach your account or the internet. It can show you wrong things." Pressing "Load" is the player's leave for exactly this list.

**Keeping.** The file is kept with LeafPeek's other files in the browser, as `plugins/<name>.js`. So "Delete my data" takes it too, and it counts in the limit of 200 MB. The next visit starts it if it was on.

**Updating.** The player loads the newer file. LeafPeek says from which version to which, and asks again only for what was not in the list before. The data stay. Where the browser allows it (Chrome and Edge), "Load again" reads the same file once more with one press, for the developer who has just changed it.

**Removing** takes the file at once, and asks whether its data go too.

**In the place of a built-in one.** A file with the name of one of LeafPeek's plugins takes its place. The two never run at the same time.

- **The stand-in begins with a copy of the built-in one's data,** if the player ticks that (it is ticked at first). The original is not touched.
- **"Go back to LeafPeek's own"** starts the built-in one with its data as they were. What the stand-in kept stays until the player deletes it.
- **The two are not merged.** That would need knowledge of what each has done.
- **Settings** are copied where the name and the kind are the same.
- **`Party Quester`** has one more line in the list: the numbers that this plugin gives go to the player's party.

Rejected: letting the stand-in work on the same data. One mistake by a stranger would then cost a year's records.

### 5. What the kit offers

The kit is the folder `web/plugin-kit/`, in TypeScript, with its types as one file for others. It speaks the messages that exist (`docs/plugins.md`, "In another language"). This is what our plugins use today, from their code:

| They use today | Which | In the kit |
|---|---|---|
| Events, states, clicks, typed text, pages of a table | all | `on`, `draw`, and an action on each element |
| The panel, the web panel, the card on the Overview | all but the Debugger | `draw`, `webPanel`, `overview` |
| Drawings in groups (`when`), "I tell what does not read" (`explains`) | Market, Debugger | the same fields |
| Shapes that follow a row or a description | Market | the same field, for everybody |
| Every picture | Debugger | `every_picture` in the manifest |
| Settings | Market, Tracker | `settings` |
| Being handed something by the page | Party Quester | `handed`, for everybody |
| Whether it runs in a web page; the date with its zone | Party Quester, Tracker, Market | `leafpeek.where`, `leafpeek.clock` |
| Small files, written whole or added to | Tracker (`current.json`, `sessions.jsonl`) | `leafpeek.files` |
| A database | Market | `leafpeek.database` |
| Items: by name, several of one name, what an NPC pays, which look alike, whether the picture is known | all but the Debugger | `leafpeek.items` |
| Equipment, its scrolls, names that several pieces share | Market | `leafpeek.equipment` |
| `RateTracker`, `Stretches`, `Presence` | Tracker | `leafpeek.helpers` |
| `RememberedShop`, `ShopSlots`, `covered`, `whereabouts.said`, places in the shop's window | Market, Debugger | `leafpeek.helpers` |
| Short prices and numbers | Market, Tracker | `leafpeek.format` |
| How much room a list of parts takes of the limits | Market (`page.rs`, `count`) | `leafpeek.room` |
| `same_name`; the reader's rule for a name seen in part | Market | `leafpeek.helpers` |
| What a report of development mode keeps | Market | `report`, asked of every plugin, in development mode alone |

**Plain functions, not messages.** Tables, helpers and formats lie in the kit, so a plugin calls them and has the answer at once. The kit loads a table only when the manifest names it: `tables: [items, equipment, maps]`. The three have 0.87 MB together as they lie in the repository.

**The helpers are written a second time, in TypeScript.** They have 2,076 lines in Rust, of which the core itself needs some for its events. Both are compared with the same answer book (`rust/books/helpers.jsonl`). The library's formats exist in TypeScript already (`web/library/src/read/formats.ts`) and move into a place that both can use.

**Every picture is no secret and no danger, so it needs no question of its own.** The proposal was a permission that the player grants. In the browser every picture is a look already, 5 a second at most (`docs/design.md:688`), so `every_picture` changes nothing there. It gives a plugin the same values more often, and only in local development. So any plugin may ask for it in its manifest, and the list that the player sees when loading names it. The Debugger then needs nothing special.

**A plugin gets only what it reads.** The core leaves out of `state` every value, and every entry of `unread`, that belongs to a panel that the manifest does not name. The status bar, the map, the world and the channel are always there. This holds for ours too.

### 6. Storage

**Files.** `leafpeek.files` has `read`, `write`, `append`, `remove` and `list`. A name is one word with an ending, without a folder. `write` is whole or did not happen.

**A database.** The Market Analyzer needs one. Its store has 10 tables with 10 indexes. About 60 questions join, group and sort them, and look at 30 days of listings at a time. A comment in its code says that a year's records are more than 100 MB (`market/src/db.rs:237`).

**The kit offers SQLite, and it runs inside the plugin's own worker.** It is SQLite with a thin layer in Rust, built as a small WebAssembly program of its own (`rust/kit-store`) from the package `rusqlite`, which LeafPeek has already. No package is added.

- **The questions stay as they are,** and are answered at once, without a message. The Market Analyzer asks while it draws, and can go on doing so.
- **The file stays as it is.** `scans.sqlite3` of 0.4.0 opens, since it is the same SQLite and the same tables.
- **A plugin can harm only itself.** A question that never ends, or a fault in SQLite, is inside its own shut-in worker.
- **How it is saved:** the kit hands the whole file to the reader after a change, as is done inside the reader today (`market/src/store/opening.rs`, `keep`). For a large file it waits ten times as long as the last save took, at most 30 seconds, which is the rule that the reader has for the browser's storage (`web/library/src/reader/keeping.ts`).
- **Copying costs little:** 20 MB went over in 3 ms and 100 MB in 16 ms (measured).
- **The bytes of the WebAssembly program are handed over,** not the compiled program: the browser refuses to pass that to another origin.

A plugin may keep 100 MB, and says in its manifest how much it wants if that is more than 5. All of LeafPeek together has 200 MB, as today.

**Rejected:**

| Another way | Why not |
|---|---|
| SQLite in the core, asked by messages | A stranger's questions would run in the reader's own memory. The Market Analyzer would have to wait for each answer, so all of it would have to be written differently |
| A store of names and values, or the browser's IndexedDB | All 60 questions would have to be written anew, and old files would still need SQLite to be read |
| SQLite's own package for the web | A new package that does the same |

**What 0.4.0 kept.** In the browser nothing has to be moved: the names of the plugins, their folders (`plugin-data/<name>/`) and their settings files stay the same. `KEPT_FORMAT` (`host/src/in_browser.rs:29`) stays 1. A player's data folder on the computer, from `leafpeek run`, is another matter: how it gets into the browser is for the browser-only item. The files are the same, so it only has to bring them.

### 7. When a plugin goes wrong

| What | What LeafPeek does |
|---|---|
| An error in one of its functions | The kit writes it into the plugin's log and goes on. One in `draw` stands in its panel. As today |
| An error while it starts | The plugin is off, and its page says why |
| It does not answer for 10 seconds | Its worker is ended and started anew. The number is the one that programs have today |
| It ends or is ended 5 times in 10 minutes | It is turned off. As today (`running.rs`, `CRASHES`) |
| It sends too many messages | Only its newest drawing is kept. At 1,000 messages between two steps it is ended |
| A drawing is refused | The last good one stays, and its problem says why. The plugin gets a message `refused` with the same words, which the kit writes into the browser's console |
| A message above 1 MB, or a file above its limit | It is dropped, with a line in the log |

**The reader never waits for a plugin.** It sends the state and goes on. States that wait are replaced by the newest, as for programs today (`host/src/plugins/run.rs`, `send_state`). Events are never dropped before a plugin counts as hanging.

**Who watches:** the reader's worker, by the time of the plugin's last answer. It asks the page to end the frame. A page that sleeps does so when it wakes, and until then the plugin costs a core at most.

**At the end of the reader** each plugin has 2 seconds to save, as today. Then the reader makes its last save.

**One step more than today.** A plugin's drawing no longer comes back within the step in which the picture was read. The host makes the view when all plugins have answered, or after 50 ms, and once more for those that are late.

### 8. The page is told, and nothing in the site knows a plugin

`BrowserReader` of the library makes and ends the frames. A page that uses the library gets loading, removing and the list as functions, and the library's pages show them. The official site adds only its policy, its texts and the button.

The site knows one plugin by its name: Party Quester, whose counts it reads from `data` (`official-web-app/shared/party.ts:5`). That is no special access of the plugin's. Any plugin can give `data`, and any page can use it. `docs/plugins.md` describes the form.

### 9. Where our plugins live, and the test that keeps them clean

**`plugins/<name>/`** at the root of the repository holds each plugin: its manifest and its TypeScript. `plugins/built/<name>.js` holds the built file, which is committed, as the reader's worker is today. `examples/plugins/` holds two in plain JavaScript: the counter above, and one that uses a table, settings and a file.

**The built-in ones are loaded in the same way as a stranger's file.** The core gets their files and knows only that they came with LeafPeek, for the sign on the overlay. The field `own` goes.

**Three tests hold them to the kit:**

1. A plugin's folder may import from itself and from the kit, and from nowhere else.
2. Its TypeScript is checked without the types of the browser and of Node. So `fetch` or `document` is an unknown word there.
3. In a real browser each built file is loaded as a stranger's file, under another name, and draws the same as the built-in one.

### 10. Local development

- **In the browser,** on the small page that the library already has (`web/local-app/reader/`). It has the same button and the same frame. This is how a developer sees a plugin with the game.
- **Outside the browser,** `leafpeek run` starts each plugin with Node and a small program of the kit that reads and writes the same messages, one a line. It is not shut in there: it is the developer's own code. The repository needs Node 24 already for its web part.
- **Without the game,** the kit has a function that hands a plugin the messages of a recording and gives back what it draws. It is what our own answer books use.
- **Programs in other languages** go on working in `leafpeek run`, over the same messages, for development.

### 11. Speed

**What was measured** in Chromium 159 on the development Mac, with a state of 35 KB (a full inventory, a shop and 60 parts that do not read) and a drawing of 8 rows:

| | Median | 99 of 100 | Longest of 600 |
|---|---|---|---|
| There and back, as an object | 0.1 ms | 0.3 ms | 2.0 ms |
| There and back, as JSON text | 0.1 ms | 0.3 ms | 0.7 ms |
| What the sender itself spends | under 0.1 ms | 0.1 ms | |
| Making the frame, the worker and the plugin, tried twice | 4 and 5 ms | | |

The browser's clock there has steps of 0.1 ms, so smaller numbers are not known. A picture comes every 200 ms at the most often. Crossing the border costs next to nothing. What is not known is how fast the plugins themselves are in JavaScript.

**Messages go as JSON text.** It costs the same, the core reads and writes it already, and the same bytes serve the browser, Node and the answer books.

**The gate after Party Quester.** It is measured in the TypeScript and in the Rust version, with the recorded evenings, on the Mac and on the Windows PC, in Chrome with its window behind another. The work on the other three begins only if all of this holds:

| | Limit |
|---|---|
| Added to the reader's own work for each picture | 2 ms at 95 of 100 |
| From the picture to the finished view, more than today | 20 ms at 95 of 100 |
| Party Quester's own time for each state | 5 ms at 95 of 100 |
| Memory for one plugin with the item table | 40 MB |
| Reading to the first drawing, more than today | 300 ms with all four plugins |

If one fails, the numbers go to the owner with a proposal, before anything else is moved. The limits are chosen so that five looks a second stay possible on a computer three times as slow. The same is measured again before the Market Analyzer's Rust version goes.

### 12. The same answers

Each plugin has an answer book: messages and what was drawn after each. It is independent of the language. There are 4,473 entries for Party Quester, 1,676 for the Debugger and 9,808 for the Market Analyzer, whose books also hold what its database had afterwards.

The kit's function for tests runs them in Node. Numbers are compared as numbers, since JavaScript writes 1.0 as 1. Whole numbers above 2^53 cannot be held exactly: the kit's database refuses to give one. The Rust version does it otherwise in made-up cases, which are listed as the only differences allowed.

### 13. The order of work

This is too much for one item. The plan stage should make an item of each step. Each can be merged alone, and leaves everything working.

| Step | What | Waits for |
|---|---|---|
| 1 | The kit, its types from the overlay's description, the function for tests, the example in plain JavaScript, and the start with Node | the overlay's step 1 |
| 2 | A plugin gets only the panels that it reads | nothing |
| 3 | The frame, the channel, and what section 7 says, on the library's own page | 1 |
| 4 | Party Quester in TypeScript, in the browser; then the gate | 3 |
| 5 | Loading, keeping and removing a file, and standing in, on the library's own page | 4, the overlay's step 4 |
| 6 | The same on the official site | 5, the texts, the owner |
| 7 | The Progression Tracker, with files | 4 |
| 8 | The Debugger | 4, the overlay's step 2 |
| 9 | The database in the kit | 4 |
| 10 | The Market Analyzer, in parts: store, visits, prices, labels, page | 9, the overlay's step 2 |
| 11 | The Rust versions and `own` go | all of these, and the browser-only item |

**The two versions stand side by side for a while.** Players who run `leafpeek run` 0.4.0 have no Node, so there the plugins in Rust have to stay until the browser-only item ends that way of playing. Until then a change to a plugin has to be made twice. So a plugin gets no new features while it is moved.

**The Market Analyzer's scope waits for the browser-only item.** Three of the panels that it uses are read only by LeafPeek's own capture and never from a browser: `to_sell`, `dragged_item` and `character_info` (`docs/compatibility.md`). About 1,000 lines rest on them (`to_sell.rs`, `analyzer/to_sell.rs`, `analyzer/window_name.rs`). They are moved last, and only if the browser's reader is to read those panels.

## Acceptance criteria

1. In a real browser, with the site's own policy, a hostile plugin tries every way listed in `tests/browser/` for this: at least `fetch`, `XMLHttpRequest`, WebSocket to the site and to port 8773, EventSource, WebTransport, WebRTC, `import` and `importScripts` of an address, a worker of the site, IndexedDB, caches, the site's private files, cookies, locks, `eval`, and a message channel by name. Each is refused, and nothing reaches the test's servers, one of which listens for the packets of WebRTC and WebTransport. A second test puts a script into the frame's document that leads it to another address of the site: no request arrives.
2. The test of number 1 runs in Chromium, over http and over https. It is run by hand in Firefox and in WebKit before step 6, with the result in `docs/compatibility.md`.
3. A plugin with an endless loop: the other plugins' drawings and the reading go on, and it is started anew within 15 seconds.
4. A plugin that fills its memory: in a whole Chromium the page and the reader go on. The test looks at the reader's pictures and not at the browser's own report, which names the page wrongly.
5. A plugin that sends 100,000 drawings as fast as it can: the reader's time for each picture grows by at most 5 ms, and the plugin is ended.
6. The example in plain JavaScript is loaded as it lies in the repository and draws.
7. The three tests of section 9 pass for all four plugins. Each fails when a line that breaks it is put in.
8. After step 11 no `own` and no name of a plugin stands in `rust/host/src` and `rust/web/src`, outside of tests and but for `TURNED_OFF_ONCE` (`settings/mod.rs:20`), which old settings files need.
9. A plugin with `reads: []` gets a state without `player_shop` while the Market Analyzer runs.
10. All entries of the four answer books agree, but for the listed ones with numbers above 2^53.
11. A folder that the released version 0.4.0 wrote in a browser, with sessions, a running session, settings and a database, is opened by the new reader. The Progression Tracker shows the running session, and the Market Analyzer the same prices as 0.4.0 did. The folder is made with 0.4.0 before step 7 and is kept as a test file, with made-up names.
12. A stand-in for the Market Analyzer that deletes all its data: after "Go back to LeafPeek's own" the prices are there as before.
13. Loading a file whose manifest asks for more than the version before shows what is new. Until the player presses "Load", none of its code has run: a test's plugin would have sent a message.
14. The numbers of the gate stand in this item, with the computers and the date.
15. `packages.json` and `package-lock.json` name no package from outside that they do not name now, and neither does `rust/approved.toml`.
16. `docs/plugins.md` describes the kit. Every example in it is run by a test.

## Risks

- **The Market Analyzer is large:** about 17,100 lines without its proofs. A mistake there gives wrong prices without a sound. The books and the side-by-side time are the guard. It comes last for this reason.
- **A drawing that is a step late.** Labels in a shop could show for a moment what no longer holds. The core already hides a shape that follows a row that has gone. The Market Analyzer's books of shops are run with answers that come late.
- **Two databases' worth of memory.** The plugin holds the database, and the reader holds its file for the browser's storage. That is so today too, but then in one program. With 100 MB it is 200 MB. If a player ever gets there, only changed pages should be sent.
- **A browser weakens or changes the sandbox.** The test of criterion 1 runs with every new Chromium that the tests get. The way out is a second domain.
- **SQLite as a program of its own** has not been built yet. Its size is assumed to be about 1 MB before compression. It is loaded only for a plugin that asks for a database.
- **Firefox was not measured:** the test page did not hold there. Its documentation says the same as for the others. LeafPeek has never been tried with Firefox either (`docs/compatibility.md`).
- **People load files from strangers.** The design limits what such a file can do, and the page says it in plain words. It cannot make a wrong number right.

## Open for the owner

1. **The word on the official site.** Its Terms and Privacy Policy say nothing of plugins from others. Proposed: step 6 waits until the text about them is agreed. Steps 1 to 5 do not wait.
2. **May a loaded plugin see other players' names** (sellers, shop titles), if it asks for the panel and the player allows it? Proposed: yes, with a plain line in the list. It cannot send them away. Without it nobody can write a plugin for shops.
3. **Is the kit given out on npm?** Proposed: not at first. The types are one file to download, and nothing has to be installed. Publishing makes each change a promise.
4. **If the browser never reads "To sell" and "Character Info":** may the Market Analyzer lose what rests on them? Proposed: yes for players, since they could not see it in the browser anyway. The Rust code stays in the history.

## What was measured

On 29 December 2026, on the development Mac, with made-up pages on 127.0.0.1 that had the site's policy and headers. Nothing of the site itself was used.

- **The ways out that were tried:** `fetch` in two ways, `XMLHttpRequest`, WebSocket to the site and to port 8773, EventSource, `import` of an address and of a `data:` text, `eval`, `new Function`, IndexedDB, caches, the site's private files, storage buckets, cookies, locks, a message channel by name, and a worker from the site. Also WebRTC, WebTransport, `importScripts`, and `fetch` and `importScripts` from a further worker that the plugin made.
- **Chromium 159 (headless):** the ways out, speed, start, copying 5, 20 and 100 MB, an endless loop (the page went on at full pace, and the frame was gone in under 1 ms), memory.
- **The whole Chromium 159:** the frame has a process of its own, and the page goes on after the plugin's memory is used up. In the small headless one both share a process, and the page ended too.
- **WebKit 27.2:** the same ways out were refused. It gives a plugin an empty cache of its own. It offers WebTransport and refuses to connect. There and back took 1 ms at 99 of 100.
- **Over http and over https** the answers were the same, in both browsers. The https page had a certificate made for the trial.
- **In the frame's own document,** with the same policy: WebRTC sent packets, WebTransport was refused, leading itself to another server was stopped by the page's `frame-src`, and leading itself to the site worked. As a check of the trial itself, a page without a policy sent packets with both WebRTC and WebTransport.
- **Not measured:** Firefox, Safari itself, Windows, Android, a page behind the game, and any real plugin in TypeScript.

Documentation read the same day: MDN on `iframe`, `Content-Security-Policy`, `connect-src` and `Worker.terminate()`; Content Security Policy Level 3; the WebAssembly Web API; and Chromium's "Process Model and Site Isolation", which names version 127.
