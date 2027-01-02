# Spec: one kit for every plugin

The lines named here are those of commit 2771acca5. File names of Rust code begin at `rust/`. "The overlay's spec" is that of the item `2026-12-29-the-overlay-only-draws-what-a-fixed-checked-description-says-and-tells-the-plugin-what-was-clicked`, and "the browser-only item" is the one whose spec is `docs/work/2026-12-29-players-run-leafpeek-only-in-the-browser-the-overlay-is-the-one-program-on-their-computer/spec/spec.md`.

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
the site's page ── hidden frame, sandbox="allow-scripts"
       │                   └── the guard, a worker of LeafPeek's
       │                          │        └── the kit and the plugin, a worker made by the guard
       └── LeafPeek's reader ─────┘
           a worker          a channel
```

1. The page makes a frame with `sandbox="allow-scripts"` and nothing more. The browser then gives it an origin of its own that equals no other, not even that of the next plugin's frame.
2. The frame loads one small file, `plugin-frame.html`, which lies beside the reader's files and has a policy of its own.
3. The page hands it the code as text, and one end of a channel. The reader's worker gets the other end.
4. The frame makes the guard, and the guard makes the plugin's worker. From then on the page has no part in it.

**The guard** is a few lines of LeafPeek's own. The plugin can only speak to it, and it passes on to the reader what is allowed (section 7). It lies in the plugin's process and not in the reader's, so what it refuses never reaches the reader. The plugin cannot change it: a worker has no way into another one but messages.

**The frame's script does one thing once.**

- It says "ready" to the page, takes one message, and only from its parent. Then it listens no more.
- It makes the guard and gives it the channel. It listens to nothing from the guard, and keeps nothing by which it could pass something on.
- So nothing that a plugin sends is ever used in the frame's document, where more would be possible (below).

**The page takes one word from the frame:** "ready", once, and only if it comes from that frame's own window. It never does anything because of a plugin's message. Whether a plugin still lives, the reader finds out by itself.

**What stops what:**

| The plugin must not reach | What stops it | Measured |
|---|---|---|
| The sign-in | It lies in cookies and storage of the site's origin, which is not the plugin's | IndexedDB and the site's files are refused; no request arrived |
| The page | A worker has no `document`, `window` or `parent`; the frame is of another origin | none of them exists there |
| Other plugins' data | Each frame has an origin of its own; the data come only through the channel | a channel by name, IndexedDB, private files and locks: nothing was shared. **In WebKit the browser's `caches` were,** also after a restart of the browser. So strangers' plugins are not loaded there (below) |
| The pictures | They are never sent to it | |
| The internet | The policy of the frame, which the worker inherits | all 10 ways that were tried were refused, also from a further worker, and nothing arrived |
| The overlay's port on the computer | The same policy, and the browser's permission is the site's alone | refused |

**The policy of `plugin-frame.html`:**

```
default-src 'none'; script-src 'sha256-…' blob:; worker-src blob:;
frame-ancestors 'self'; sandbox allow-scripts
```

The checksum is that of the one script in the file (in the measurement `'unsafe-inline'` stood in its place). `blob:` is code that the frame was handed. `'wasm-unsafe-eval'`, which WebAssembly needs, is not there: in WebKit an endless loop in WebAssembly went on for more than 40 seconds after its worker was ended (tried on 30 December 2026). The kit's database needs it, and has to decide then what holds in WebKit. (**Changed on 1 January 2027** with the kit's database: the word stands there now, for every plugin. In Chromium and Firefox loops in JavaScript go on as long after the end as those in WebAssembly, and in WebKit no plugin of a stranger runs. See section 2 of that item's spec, `2026-12-29-the-plugin-kit-has-a-database`.) There is no `connect-src`, so `default-src 'none'` holds for every connection. `sandbox` stands there a second time so that the file is also shut in when somebody opens its address directly.

**The site's own policy** (`official-web-app/shared/policy.ts`) gets one entry: `frame-src <host>/reader/<version>/plugin-frame.html`. Today no frame is allowed at all. `'self'` would be too wide: a frame could then lead itself to any address of the site, with data in it. That was tried, and the request arrived, in WebKit with the site's cookie. With the narrow entry the frame loaded and that request did not arrive, in Chromium and in WebKit, over http and over https. The rules for the reader's files are made in `shared/reader-files.ts` and a second time in the Caddyfile. Both have to give this one file its own policy **in place of** the one for the reader's files. A browser applies two policies both, and the older one forbids the frame's script. Tried: with both, the script did not run.

**What the narrow entry does not stop** (found in the review of step 4c, 30 December 2026): what stands behind a `?` does not count for `frame-src`. The frame's document can load `plugin-frame.html?…` again, and that request reaches the site. Only the script in that document could do it, which is LeafPeek's. A plugin runs in a worker, which can lead nothing to another address. A test shows that the request arrives.

**The site's header says `'unsafe-inline'` where the checksum stands above** (corrected in step 4c, 30 December 2026). Caddy cannot work out a checksum, and its volume can hold two versions whose scripts differ. The file itself holds a policy with the checksum, and the browser holds to both, so still no other script runs there. A test puts another script into the file and sees that it does not run. The file's own policy has to stand before every script, since one before it would run; a test holds the built file to that. The library's own server sends the checksum as before.

**Why a worker inside the frame, and not the frame alone.** Four reasons:

- **WebRTC,** a way for browsers to talk directly, gets out of the frame's document in spite of the policy. Measured in Chromium and in WebKit: packets arrived. In the worker it does not exist.
- **A document can lead itself to another address.** Measured: to a stranger's server it was stopped, to the site it was not. A worker cannot do this.
- An endless loop in a frame can hold up the page where both share a process. A worker has a thread of its own.
- A worker can be ended at once, from outside.

**A detail that has to be known:** Chromium refuses a worker of the kind `module` made from such text inside the frame. An ordinary worker that then loads the plugin with `import()` works. This was measured.

**Strangers' plugins are not loaded in WebKit (Safari) at first.** Decided on 30 December 2026:

- **Why:** all plugins share the browser's `caches` there. What one writes, another can read, and "Delete my data" does not reach it.
- **LeafPeek's own run there.** They do not use it.
- **LeafPeek asks what the browser can do,** and not for its name: whether any storage opens in a worker of such a frame (`keepsPluginsApart` in `web/library/src/reader/plugins/keeps-apart.ts`). Without an answer it is a no.
- **Endless loops were the second reason.** Those that went on after the end were in WebAssembly, which no plugin has now (since 1 January 2027 every plugin may run it, and `keepsPluginsApart` says no in WebKit by itself, also once its storage is apart). In JavaScript every one that was tried had ended within 4 seconds in WebKit.
- **When a new WebKit keeps `caches` apart,** the function says yes by itself, and `tests/browser/plugin-apart.test.mjs` fails. Then somebody has to look at the loops again.

**Further precautions,** which the design does not rest on: the kit takes away `Worker` before the plugin's code runs, so that it cannot start more threads. Measured: it cannot be got back.

### 2. What this does not stop

- **Using the processor.** A plugin can keep one core busy. LeafPeek ends one that does not answer (section 7). One that answers and wastes time in between is only shown: the plugin's page says how much time it takes.
- **Using the processor after its end.** In Chromium a plugin that was ended inside one long call of the browser's own (sorting 30 million numbers) kept a core busy for another 20 to 40 seconds. Every other loop that was tried ended. *(1 January 2027: calls that are made to last went on for more than 60 seconds, in Firefox too, until the tab was closed. See `2027-01-01-a-plugin-from-a-file-that-does-not-stop-…`.)*
- **Using the graphics processor.** No plugin is promised WebGPU, and the kit takes it away with all other names. That is no protection. A plugin that got around the kit has it in WebKit, where strangers' plugins are not loaded. In Chromium a plugin's worker does not have it, and in Firefox it was there and gave nothing.
- **Using memory.** Chrome and Edge on a computer keep such frames out of the page's process since version 127. But **all plugins' frames share one process** (seen in Chromium 159). One that fills its memory ends all plugins, ours too. The page and the reader go on. Section 7 says how ours come back. On Android, and in a browser that does not separate them, the whole tab can end.
- **Large byte arrays.** A plugin can take several gigabytes in large byte arrays. LeafPeek does not notice it and cannot limit it; the computer can become slow until the player stops the plugin or closes the tab. In the trial a plugin took 4 GB and nothing ended. A worker is started without any setting for memory, and no other limit that a page can set was found. The one way to measure (`performance.measureUserAgentSpecificMemory()`) needs a page isolated by special headers, which the site's is not, and leaves out frames that have a process of their own.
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
- **The number grows only when something is taken away or changes its meaning,** and not when something is added. A LeafPeek refuses a plugin with a higher number than its own, and says that it needs a newer LeafPeek.
- **`version`** is three numbers. It is shown, and compared when the file is loaded again.
- **`reads` is needed.** A plugin without it is refused here. Today it would get everything.
- **At most 2 MB.** Our own largest plugin is far below that (assumed).
- **Several source files, or TypeScript,** need a build into one file. Ours are built with Vite, which the repository already has. No package is added.

Rejected: a ZIP file, which a browser cannot open without more code, and which a developer has to make anew after each change. A folder, which not every browser lets a page read. A manifest that the code exports, since the code would have to run before the player is asked.

### 4. Loading, keeping, updating, removing

**Loading.** On the page for plugins the player presses "Load a plugin from a file". Before anything of it runs they see: its title and version; what it reads, in words; how much it may keep; and whose place it takes. What it says of other players' names depends on the owner's answer (below).

Below stands: "LeafPeek does not know who wrote this. It cannot reach your account or the internet. It can show you wrong things." Pressing "Load" is the player's leave for exactly this list.

**Keeping.** Everything of a plugin from a file has one place, apart from ours: `loaded/<name>/` with `plugin.js`, `settings.yaml` and `data/`. The folders and settings files of LeafPeek's own plugins (`plugin-data/<name>/`, `settings/plugins/<name>.yaml`) are never given to it. "Delete my data" takes both, and both count in the limits of section 6. The next visit starts it if it was on.

**Other players' names.** Two values hold them: a player's shop (its seller and its title) and "Character Info". Whether a plugin from a file may see them is open for the owner. The core has one list of these fields and one switch, so either answer fits.

They reach a plugin by three ways, and the switch turns all three (the third was found while 7a was built, 31 December 2026):

1. what LeafPeek reads: the state, and the event `value_changed`;
2. the copy of what the built-in plugin has kept, for a stand-in;
3. what a page hands a plugin (`reader.hand`). LeafPeek does not know what is in it, and the official site hands Party Quester the names of the party.

| The answer | What happens |
|---|---|
| Yes, if the player allows it | A plugin that reads one of the two gets it whole. The list at loading says: "It sees the names of other players, as in their shops." |
| No | Such a plugin gets the shop's rows, items and prices, with seller and title as if they did not read, and never "Character Info". A stand-in for the Market Analyzer begins empty, since the store holds sellers' names. Nothing that a page hands over is passed on: the page is told so, and the plugin's own log says it once |

**Updating.** The player loads the newer file. LeafPeek says from which version to which, and asks again only for what was not in the list before. The data stay. Where the browser allows it (Chrome and Edge), "Load again" reads the same file once more with one press, for the developer who has just changed it.

**Removing** takes the file at once, and asks whether its data go too. If they stay, its title stays with them. Another plugin of the same name would get them, so the list then says whose data they are, and the player has to agree to that as to anything else that is new.

**In the place of a built-in one.** A file with the name of one of LeafPeek's plugins takes its place. The two never run at the same time.

- **The stand-in begins with a copy of the built-in one's data and settings,** if the player ticks that (it is ticked at first). The copy goes into the stand-in's own place. Where it does not fit (section 6), the tick is missing and a line says why. Settings are copied where the name and the kind are the same. The copy is offered only while nothing of the stand-in is there, neither files nor settings: it would take the place of what the stand-in has kept.
- **The place belongs to the channel and not to the name.** When the reader starts a plugin, it ties the channel to one place. No message names a place or a plugin, so a forged one cannot reach another.
- **A save that comes after "Go back"** still goes into the stand-in's place, during its 2 seconds to end. After that its channel is closed and nothing of it is read. The built-in one starts only then.
- **"Go back to LeafPeek's own"** starts the built-in one with its data as they were. What the stand-in kept stays until the player deletes it. The own one also gets what the page had last handed over meanwhile, such as a party. The stand-in was never told of that where it may not have it.
- **The two are not merged.** That would need knowledge of what each has done.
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
| The look's colours, by name and by tone (`market/src/analyzer/labels.rs:4`) | Market | `leafpeek.look`, written from `look.json` by the look's build |
| The names of an item that look like this one in this tab (`icons::could_be`, `quester/src/stacks.rs:181`) | Party Quester | `leafpeek.items.lookAlikes(name, tab)`, empty when the picture tells |
| A name in the form in which it is looked up (`tables::straight`, `market/src/page/cells.rs:5`) | Market | `leafpeek.items.straight(name)`; the kit's own searches use it too |
| The largest number, and the earliest and latest time that a drawing may hold (`page/cells.rs:6`) | Market | `leafpeek.limits`, from the overlay's description |
| What a report of development mode keeps | Market | `report`, asked of every plugin, in development mode alone. It stands beside `data` in the message `draw`, so that no page gets it |

**A wrong input is an error in plain words, with its place,** and never a wrong answer or nothing: a misspelt name, a time of the wrong clock, a function that is given after the start, something to click that nobody hears. The kit is strict from its first version, since it could not become so later without breaking plugins.

**Besides the kit a plugin has** the language itself, `setTimeout` and `setInterval` with their ends, `structuredClone`, and `console`, which writes into the plugin's log. The types know just these. Nothing else is promised, and the rest is taken away.

**Plain functions, not messages.** Tables, helpers and formats lie in the kit, so a plugin calls them and has the answer at once. The kit loads a table only when the manifest names it: `tables: [items, equipment, maps]`. The three have 0.87 MB together as they lie in the repository.

**The helpers are written a second time, in TypeScript.** They have 2,076 lines in Rust, of which the core itself needs some for its events. Both are compared with the same answer book (`rust/books/helpers.jsonl`). The library's formats exist in TypeScript already (`web/library/src/read/formats.ts`) and move into a place that both can use.

**Every picture is no secret and no danger, so it needs no question of its own.** The proposal was a permission that the player grants. In the browser every picture is a look already, 5 a second at most (`docs/design.md:688`), so `every_picture` changes nothing there. It gives a plugin the same values more often, and only in local development. So any plugin may ask for it in its manifest, and the list that the player sees when loading names it. The Debugger then needs nothing special.

**A plugin gets only what it reads.** The core leaves out of `state` every value, and every entry of `unread`, that belongs to a panel that the manifest does not name. The status bar, the map, the world and the channel are always there. This holds for ours too.

**Places stay for every plugin.** `areas` says where on the picture something lies, and nothing of what stands there. The Progression Tracker needs it: it uses the place of a player's shop, which its manifest does not name, to know that a shop is open (`tracker/src/looks.rs:10`, 103). What is bought there would else count as gained. The test on this (`test_what_is_bought_in_a_player_s_shop_that_is_not_read_counts_for_nothing`) stays, and runs with the state that the Tracker really gets.

**Events are limited in the same way:** a plugin gets the kinds that its manifest names, and the list shown at loading says them.

### 6. Storage

**Files.** `leafpeek.files` has `read`, `write`, `append`, `remove` and `list`. A name is one word with an ending, without a folder. `write` is whole or did not happen. A file has at most 1 MB; the database is the exception.

*Added in step 5a, 31 December 2026:*

- **`move` and `readBytes`,** and bytes beside texts in `write` and `append`. A plugin puts a damaged file aside under another name, and such a file may be no text. `move` never takes the place of another file.
- **A name has small letters only,** `a` to `z`, digits, `_` and `-`, begins with a letter or a digit, and has at most 100 letters. Windows and a Mac take `List.json` and `list.json` for one file, so in Node the second would overwrite the first, and in the browser it would not. The names that Windows keeps for itself are refused everywhere, since the same plugin has to run there under `leafpeek run`.
- **Every plugin has the same room so far:** 5 MB and 200 files, which is what this section gives to one from a file whose manifest says nothing. Step 5b divides the room, and the manifest has no field for it yet.
- **An `append` is whole or did not happen, too.**
- **A plugin's function may be `async`,** so that it can read its files first. It has 10 seconds for that, by the rule for one that hangs. Its files can be had before it is ready.

**A database.** The Market Analyzer needs one. Its store has 10 tables with 10 indexes. About 60 questions join, group and sort them, and look at 30 days of listings at a time. A comment in its code says that a year's records are more than 100 MB (`market/src/db.rs:237`).

**The kit offers SQLite, and it runs inside the plugin's own worker.** It is SQLite with a thin layer in Rust, built as a small WebAssembly program of its own (`rust/kit-store`) from the package `rusqlite`, which LeafPeek has already. No package is added.

- **The questions stay as they are,** and are answered at once, without a message. The Market Analyzer asks while it draws, and can go on doing so.
- **The file stays as it is.** `scans.sqlite3` of 0.4.0 opens, since it is the same SQLite and the same tables.
- **A plugin can harm only itself.** A question that never ends, or a fault in SQLite, is inside its own shut-in worker.
- **How it is saved:** the kit hands the whole file to the reader after a change, as is done inside the reader today (`market/src/store/opening.rs`, `keep`), but at most once in 5 seconds, so that several changes go over together.
- **Copying costs little:** 20 MB went over in 3 ms and 100 MB in 16 ms (measured).
- **The bytes of the WebAssembly program are handed over,** not the compiled program: the browser refuses to pass that to another origin.

#### Room

Today all of LeafPeek may keep 200 MB and 2,000 files, and **when that is passed nothing at all is saved any more** (`web/library/src/reader/keeping.ts:190`). A single store or plugin must not bring that about. So what is given up first has an order:

| | What | Stops when LeafPeek's own files together would pass |
|---|---|---|
| 1 | Plugins from files: their code, their data, and copies for a stand-in | at most 50 MB and 200 files for all of them, and nothing new once everything together, LeafPeek's own included, would pass 180 MB or 1,800 files |
| 2 | A database of LeafPeek's own plugins, when it grows | 180 MB |
| 3 | New small pictures of items, by which LeafPeek knows them again | 200 MB or 2,000 files |
| 4 | Settings, sessions and other files of LeafPeek and its own plugins, of at most 1 MB each | 220 MB or 2,200 files |

- **What plugins from files have takes nothing from rows 2 to 4** (decided on 31 December 2026, plan 7a): those count LeafPeek's own files alone.
- **Everything together has a limit of its own,** 270 MB (270,000,000 bytes) and 2,400 files. The rows do not reach beyond it by themselves. It is there so that a fault in one of them cannot fill the browser without end.
- **Small files go on being saved** when a store is over its limit. Only the store that does not fit is held back. What was kept of it last stays, whole.
- **The player is told which one:** "The Market Analyzer's records are full and get no new ones. Everything else is saved."
- **Only LeafPeek's own small files can reach the last line.** Then it is as today: nothing more is saved, and the page says so.
- **An old store above 180 MB** still opens and is shown whole, since 0.4.0 allowed up to 200. What the Market Analyzer deletes first, so that this never comes, is for its own spec: a year's records are more than 100 MB, and today it deletes none by age.

**A plugin from a file is let in only when there is room,** in bytes and in number of files, beside what already exists. This is looked at before the player is asked, for its code, for what its manifest asks to keep (5 MB if it says nothing), and for the copy if there is one. Without room for the copy, the copy is not offered. Without room for the rest, the plugin is not loaded, and a line says how much is missing.

**Who holds to it:**

- *The reader* refuses a write that does not fit, before it touches the folder. The plugin is told `no room`, and its page tells the player.
- *The guard* refuses it earlier: the reader tells it how much is left.
- *`Keeping`* holds back a store by itself when it saves, and saves the rest. That is needed while the Market Analyzer is still a part of the reader and writes into the folder directly. The list of a save names a store that is held back with the size that is kept.

#### When something counts as kept

There are two steps, and the kit has a word for each:

1. **Handed over:** the reader has the whole file. `write` is settled then, or fails with a reason.
2. **Kept:** the browser has it on the disk. The page says so, as it does today.

| What is ended | What is lost |
|---|---|
| The plugin, or the process of all plugins | What was not handed over. Small files are handed over at once, so the Tracker loses nothing of them. The Market Analyzer writes an open shop every 10 seconds (`market/src/visits.rs:44`), and the kit hands over what changed within about a second. So **at most the last 11 seconds or so of an open shop** (corrected on 1 January 2027: this said 15, with the whole database every 5 seconds) |
| The tab or the browser | Besides, what the reader had not kept yet: usually 1 second, and at most 30 when saving is slow (`keeping.ts`, `EVERY`, `LONGEST`) |

**No half file.** A file goes over as one message, which arrives whole or not at all. The reader compares its length with the one announced, and for a database the first 16 bytes and the number of pages in its header. Only then does it take the old file's place. In the browser's storage one save is one transaction, as today.

**No older file over a newer one.** A plugin has one handing-over at a time, and a new run starts only after the channel of the last one is closed.

**Two tabs.** The lock that the reader has today is enough. A reader takes the player's part before it loads anything (`web/library/src/reader/work.ts:57`, `hold.ts`), and lets it go after the last save (line 136). Plugins have no other way to the data than through their reader, and start after it has the part. So no plugin runs in a tab without the lock. When another tab asks for the part, plugins get their 2 seconds first.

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
| It owes an answer, and its guard has meanwhile answered 10 questions in a row, one second apart | It hangs. The reader has its frame removed, which ends the guard and the worker, and it is started anew. The number is the one that programs have today. See "What counts as hanging" |
| Its guard does not answer two questions in a row, one second apart | It is suspected to have ended. A new guard decides. See "When a guard is silent" |
| A plugin from a file ends or is ended 3 times in 10 minutes | It is turned off. After each end before that it waits 45 seconds. See "When all end at once". *(Since 1 January 2027 one that hangs is off at the first time.)* |
| One of ours is ended by its guard 5 times in 10 minutes for what it sent | It is turned off |
| One of ours is silent or hangs, however often | It is started again, never turned off. See "When all end at once" |
| It sends more than 200 messages or 4,000,000 letters a second, counted over 10 seconds by the guard and over 20 by the reader, also before it has said that it is ready. Files and their announcements are not among the 200 | The guard ends it |
| It sends something that no message may be | The guard ends it |
| A drawing is refused | The last good one stays, and its problem says why. The plugin gets a message `refused` with the same words, which the kit writes into the browser's console |
| A text above 1 MB | The guard ends it |
| A file above its room | It is refused, and the plugin is told (section 6) |
| Files that together pass its budget of bytes (below) | The guard ends it |

**The reader never waits for a plugin.** It sends the state and goes on. States that wait are replaced by the newest, as for programs today (`host/src/plugins/run.rs`, `send_state`). Events are never dropped before a plugin counts as hanging.

**Who watches:** the reader's worker. It counts questions without an answer and not seconds, so that a computer that slept should end nothing. (Tried by stopping the browser's processes, not yet with real sleep.) The browser itself gives no sign: the channel's `close` event did not come when the process ended (tried in Chromium 159).

**A stand-in that LeafPeek turns off gives its place back,** whatever the reason: an error at its start, three ends in 10 minutes, silence, or the end of another plugin that it may have caused. LeafPeek's own runs again, and the list says why the other one stands aside. Without this the player would have neither of the two. It is not tried again until the player loads it. One that the *player* turns off stays where it is, turned off. *(Decided on 2026-12-31.)*

#### What counts as hanging

*Written while step 3c was built, from the review of step 3b.*

**A plugin hangs when it owes something:** the drawing for a state, or the word that it is ready. The questions alone would not do. Only one state is on its way to a plugin at a time, so one that takes a state and never draws for it would get no further one for good, though it lives and its guard answers.

- **A plugin that owes nothing is never asked for a sign of life.** It is idle, and the next state shows whether it lives.
- **A drawing that nobody asked for counts as the answer to a state.** The kit never sends one, and a hostile plugin harms only what is shown of itself.
- **What a click changes is shown at once.** After a click, a typed text, a page of a table or something handed over, a drawing gets a view of its own, also when the one late view of that step is used up. There are at most as many such views as there were clicks.

#### What the channel takes

Hostile code can go around the kit and send anything that a browser can send. So neither the reader nor the guard relies on the kit.

- **Two kinds of messages:** a text, and the bytes of one file, right after a text that announced their name and length.
- **Anything else ends the plugin:** an object, a list, a number, a channel that is handed along, bytes that nobody announced.
- **The guard checks** the kind, the length and the pace. It looks into no text but to recognise the one that announces a file.
- **The pace is counted over several seconds,** because the guard and the reader can stand still, and what an honest plugin said meanwhile comes all at once. With one second in the guard a pause of 1.3 seconds ended a plugin that only wrote a log. The numbers follow from the kit's limit of 100 lines a second and from standstills of 5 seconds (T1 saw answers after 4.5). `allowed.ts` works them out: 25 drawings a second are left beside the lines, and LeafPeek asks for 5 at most.
- **What a flood can cost for that:** up to 2,000 messages with 40,000,000 letters reach the reader before the plugin is ended, where it was a tenth of it. Measured without the core, which does not look into them yet: the reader was held up for 12 ms at most, in Chromium, Firefox and WebKit, 9 floods each.
- **Files have a budget over time.** In any 10 seconds a plugin may hand over at most three times the room that it was given, also when it writes the same file again and again. A file counts at least as 64 KB. Files count against this budget alone and not among the 200 messages: a plugin that writes 200 small files one after the other does nothing wrong, and was ended for it in the trial. The next one goes over only when the reader has taken the last.
  - *Added in step 5a:* reading, moving, removing and listing count as 64 KB each as well, since they cost the reader work too. The budget is looked at in the guard and in the reader's TypeScript (`allowed.ts`), as the pace is, and names, lengths, room and number in the core. The kit waits by itself before the budget is reached, so an honest plugin is slowed down and not ended for it; only a start that needs more than its 10 seconds because of that counts as hanging. The kit keeps 1 MB of the budget back until the goodbye, for what is saved at the end.
- **The reader checks all of that once more,** and then the form, the names and the amounts, with the core's strict check. A text that is nested deeper than 900 is refused (`types/src/json_reader.rs:13`). The kind, the length and the pace are checked in the reader's TypeScript (`channels.ts`), before a text is copied into the core's memory; the rest is checked in the core.
- **Of drawings that take long to read, only one is looked into between two steps.** The heaviest text that is taken needs some 30 ms on this Mac, and two could otherwise follow each other at once. The newest one waits and is not lost.
- **Of one plugin at most 8,000,000 letters are copied into the core between two steps** (added while step 3c was built). Of the drawings beyond that the newest waits for the next step, and lines are only counted. 2,000 drawings of 20,000 Korean letters took up to 93 ms without this, and 22 with it.
- **Before the plugin has said that it is ready,** only that one message is taken.

**The budget fits the Market Analyzer:** its kit hands over only the changed parts, once a second at most (corrected on 1 January 2027: this said the whole database every 5 seconds). For plugins from files it comes to at most 150 MB in 10 seconds for all together, since their rooms together are 50 MB. Handing over 100 MB took 16 ms, so that is far from holding up the reader (criterion 5 measures it).

**The guard is not out of the plugin's reach.** It shares the plugins' process. A plugin cannot change it or get around it, but it can fill the memory or the guard's queue, and so end the guard together with itself. That costs no more than what the next part describes: all plugins end, and ours come back.

**Why the guard and not the reader alone.** When the reader sees a message, the browser has already delivered it, into the reader's memory. Tried, with the plugin going around the kit:

| | The reader alone | With the guard |
|---|---|---|
| Texts of 1,000 letters without a pause, in 3 seconds | about 850,000 arrived in Chromium, 4,000,000 in WebKit | 201 |
| Six texts of 500 million letters | all six arrived; the reader stood still for 0.5 s in Chromium and 1.4 s in WebKit | none; it stood still for 15 and 68 ms |
| There and back, 99 of 100 | 0.3 ms | 0.4 ms |

The flood then fills only the plugins' process, and what happens there is the next part.

#### When a guard is silent

**Silence is a suspicion and not a proof.** While somebody plays, the page is hidden, and on a busy computer the browser then gives its processes little time. In the trial a rule that took two unanswered questions for an end turned LeafPeek's own plugins off, though nothing had ended.

**So a new guard decides:**

1. A guard leaves two questions in a row unanswered. The reader has the page start one empty guard, without a plugin, beside the silent ones.
2. The reader asks the new one and the silent ones at the same time, three times, a second apart. (Until the review of step 3c the questions followed each other at once. An old guard that is slow by itself, beside a quick new one, had no time then.)
3. If the new one answers all three, each old one that is still silent has ended. If all the silent ones answer first, the new one is taken away and nothing has happened.

A plugin whose guard has not spoken since its start is treated in the same way.

**A new guard that does not answer is replaced** (added while step 3c was built): after 3 looks, then 6, 12, 24 and from there on 30, and after 30 seconds in any case, however late the looks are. One that cannot be loaded uses up the same time, so that the site is not asked every second. The shared process can end when the new guard is already in it. Without this nobody would ever judge, and all plugins would stay silent for good.

**When no new guard answers either,** nobody can tell what has ended. The plugin then counts as one that could not be loaded, which is no fault of its own. Its page says so, with the advice to load the page anew if a new try does not help. That is after five new guards, more than a minute, for a plugin whose guard has never answered or when the new ones cannot be loaded, and else after ten, about four minutes. In T1 one check took up to four minutes under a very heavy load.

**Loading has an end too.** Each file has 60 seconds. The frame's file is asked for at each start, since the site's new version takes the old one's files away and the frame itself would say nothing. The tries come after 10, 20, 40, 80 and then always 160 seconds.

**A look that comes late does not count.** When the reader itself stood still and asks more than half a second late, it leaves that look out. The count goes on afterwards and does not begin anew. **After 30 seconds without an answer the new guard is started in any case,** however late the looks are. That ends nothing by itself: the new guard has to answer three times while the old one does not.

**Which time counts:** an ended plugin is taken to have ended at its last answer, and not when that was noticed. Noticing takes 2 to 3 seconds, and on a busy computer longer.

#### When all end at once

All plugins' frames share a process, so one can end all.

**LeafPeek's own plugins are never turned off by silence,** however often. They are started again:

- **With a pause that grows:** none after the first end, then 5, 15 and 30 seconds, and then always one minute. After five minutes without an end the next pause is none again.
- **Without a pause while a plugin from a file runs, or if one stopped less than a minute before.** Such an end does not lengthen the next pause either.
- **One that hangs while its guard answers** has the same pauses, and is never turned off for it either. But it blames nobody: plugins from files go on, and it waits for its pause also beside them. The log keeps it apart from silence.
  - *Changed on 2026-12-31, after the review of step 3c.* No way is known by which a plugin from a file makes ours hang while the guard answers. The answering guard shows that the process that all share lives, and each plugin has a worker of its own in it.
  - *A known limit:* a stranger could take so much processor time that ours needs more than ten seconds for a drawing. On the Mac with 18 cores, 200 busy workers of a stranger's plugin, at a load of 225, did not come near it: a harmless plugin drew 120 times in a minute as before. A computer with few cores was not tried.

**When one of ours ends with its guard while a plugin from a file runs:**

1. All plugins from files are stopped first.
2. Then ours that ended start again, at once.
3. The ones from files stay off until the player starts them again, and a stand-in gives its place back. Their page says: "Stopped, because other plugins ended while it ran. It may have used too much memory. Start it again if you trust it."

This can stop a plugin from a file that did nothing wrong. The player can start it again, and nothing of its data is lost but what was not handed over.

**What turns off one of ours** is only what is proved to be its own fault: an error while it starts, or five ends in 10 minutes that its guard made because of what it sent.

"Its worker broke" counts as such an end. The kit catches every error of a plugin, so this one comes only where the kit itself does not run or was gone around. No other plugin can cause it, and one of ours whose kit does not run would do the same at every start.

**What a new run gets** (after the review of step 3c): the events of the pause, up to the limits of any subscription, and what the page handed the plugin last, such as a party. None of these events was sent to the run before, so nothing is counted twice. What was on its way to the old run when it ended is lost.

**A plugin from a file** that ends or hangs alone is started again after 45 seconds and counted: at the third end in 10 minutes it is off. *(Decided on 2026-12-30; until then it was the fifth, with the pauses of ours.)* In Chromium one that was ended inside a single long call of the browser's own kept a processor core busy for up to 40 seconds more, so 45 seconds let the old one be gone first. *(1 January 2027: one that hangs is off at the first time. The 45 seconds mostly let the old run be over, and promise nothing: see `2027-01-01-a-plugin-from-a-file-that-does-not-stop-…`.)* The 45 seconds belong to the name and not to the file: whoever goes back or removes it and then loads it again waits for the rest of them. LeafPeek's own never waits for them. It waits as long when LeafPeek itself begins anew after a fault of its own. When its guard is silent too, and the new guard has confirmed it, it stays off at once.

**The page says how often** a plugin was started again since the reader began: "Started again 6 times." The log says why each time: silent, hanging, or what the guard ended it for. Without this nobody would learn of a real fault, since silence turns off none of ours.

**What this costs:** one of ours that fills its memory goes on for ever, and takes the others with it each time. Up to some 11 seconds of an open shop are lost each time. That is a fault that we have to mend.

**Rejected:**

| Another way | Why not |
|---|---|
| Two unanswered questions are an end | 9, 13 and 14 false ends in 10 minutes behind another tab |
| Five unanswered questions are an end | None in a hidden page, but with only the plugins' process slowed down it turned all four of ours off. A real end is noticed 3 seconds later |
| Silence counts as a crash of ours, five and it is off | Even with the new guard there were up to 4 false ends in 10 minutes when only the plugins' process was slowed down |
| Starting ours one after the other after a shared end, to find the one at fault | A fault of ours that ends the shared process is one that we have to mend. The simpler rule is worth more |

**At each start of the reader ours come first,** and those from files once ours have drawn, or after 5 seconds.

**What was tried,** in the whole Chromium: with a plugin from a file that filled its memory six times, ours drew again after at most 3.2 seconds each time. With the new guard and a hidden page on a busy computer there was no false end in three runs of 10 minutes, and a single real end was mended after 2.2 to 4.6 seconds. **Not tried:** the growing pause, and leaving out a late look in this form.

**At the end of the reader** each plugin has 2 seconds to save, as today. Then the reader makes its last save.

**One step more than today.** A plugin's drawing no longer comes back within the step in which the picture was read. The host makes the view when all plugins have answered, or after 50 ms, and once more for those that are late.

### 8. The page is told, and nothing in the site knows a plugin

`BrowserReader` of the library makes and ends the frames. A page that uses the library gets loading, removing and the list as functions, and the library's pages show them. The official site adds only its policy, its texts and the button.

The site knows one plugin by its name: Party Quester, whose counts it reads from `data` (`official-web-app/shared/party.ts:5`). That is no special access of the plugin's. Any plugin can give `data`, and any page can use it. `docs/plugins.md` describes the form.

### 9. Where our plugins live, and the test that keeps them clean

**`plugins/<name>/`** at the root of the repository holds each plugin: its manifest and its TypeScript. `plugins/built/<name>.js` holds the built file, which is committed, as the reader's worker is today. `examples/plugins/` holds two in plain JavaScript: the counter above, and one that uses a table, settings and a file.

**The built-in ones are loaded in the same way as a stranger's file.** The core gets their files and knows only that they came with LeafPeek: for the sign on the overlay (`from`, which the overlay's step 4 makes), for their place and room, and for the order of starting. None of this gives a plugin more to see or to draw. The field `own` goes.

**Three tests hold them to the kit:**

1. A plugin's folder may import from itself and from the kit, and from nowhere else.
2. Its TypeScript is checked without the types of the browser and of Node. So `fetch` or `document` is an unknown word there.
3. In a real browser each built file is loaded as a stranger's file, under another name, and draws the same as the built-in one.

### 10. Local development

- **In the browser,** on the small page that the library already has (`web/local-app/reader/`). It has the same button and the same frame. This is how a developer sees a plugin with the game.
- **Outside the browser,** `leafpeek run` starts each plugin with Node and a small program of the kit that reads and writes the same messages, one a line. It is not shut in there: it is the developer's own code. The repository needs Node 24 already for its web part.
- **Without the game,** the kit has a function that hands a plugin the messages of a recording and gives back what it draws. It is what our own answer books use.
- **Programs in other languages** go on working in `leafpeek run`, over the same messages, for development.

**Saving there.** Messages are lines of text, so files do not go through them. `hello` names the plugin's folder, as today. The kit's program for Node writes there itself: a new file first, which then takes the old one's place. `write` and the database behave the same for the plugin. The database is the kit's own SQLite there too, so what is tried is what players get.

**One LeafPeek for each data folder.** This is so already: a second one says "LeafPeek already runs with the folder …" and does not start (`leafpeek/src/around.rs:175`, `making.rs:100`). One gap is closed: on a disk that knows no locks both start today. From now on LeafPeek says so there and does not start plugins that keep data.

**This matters now,** because the plugin holds the database in memory and writes it whole. Two would overwrite each other, which SQLite prevented until now. For the same reason a database with a journal left beside it (`-journal`, `-wal`) is not opened by the new version. A line says to start 0.4.0 with it once.

### 11. Speed

**What was measured** in Chromium 159 on the development Mac, with a state of 35 KB (a full inventory, a shop and 60 parts that do not read) and a drawing of 8 rows:

| | Median | 99 of 100 | Longest of 600 |
|---|---|---|---|
| There and back, as an object | 0.1 ms | 0.3 ms | 2.0 ms |
| There and back, as JSON text | 0.1 ms | 0.3 ms | 0.7 ms |
| What the sender itself spends | under 0.1 ms | 0.1 ms | |
| There and back as JSON text, through the guard | 0.2 ms | 0.4 ms | 0.7 ms |
| Making the frame, one worker and the plugin, tried twice, without the guard | 4 and 5 ms | | |

The browser's clock there has steps of 0.1 ms, so smaller numbers are not known. A picture comes every 200 ms at the most often. Crossing the border costs next to nothing. What is not known is how fast the plugins themselves are in JavaScript.

**Messages go as JSON text.** It costs the same, the core reads and writes it already, and the same bytes serve the browser, Node and the answer books.

**The gate after Party Quester.** It is measured in the TypeScript and in the Rust version, with the recorded evenings, on the Mac and on the Windows PC, in Chrome with its window behind another. The work on the other three begins only if all of this holds:

| | Limit |
|---|---|
| Added to the reader's own work for each picture | 2 ms at 95 of 100 |
| From the picture to the finished view, more than today | 20 ms at 95 of 100 |
| Party Quester's own time for each state | 5 ms at 95 of 100 |
| Memory for one plugin with the item table, the middle of the counts over a run; counted after the browser has cleared up, in a browser freshly started; the owner agreed on 1 January 2027 | 45 MB |
| Memory for four plugins, with their guards, counted in the same way | 120 MB |
| Reading to the first drawing, more than today, with four plugins | 300 ms |

**Four plugins** are four copies of Party Quester under different names, since no other one is moved by then.

**The memory for one plugin** was 40 MB until 31 December 2026. Measured were 40.7 in the middle of a run. The owner then allowed 45: an empty plugin already takes 34.7, so most of it is the browser's own, and the memory does not go on growing. Until 1 January 2027 the memory was counted as it runs. So a plugin took 47 to 54 MB on Windows, and some 36 after the browser had cleared up: the rest was garbage.

If one fails, the numbers go to the owner with a proposal, before anything else is moved. The limits are chosen so that five looks a second stay possible on a computer three times as slow. The same is measured with the real four before the Market Analyzer's Rust version goes. **1 January 2027:** the time added to the reader's own work has to be looked at then. Four copies of the Debugger added 5.00 ms at 95 of 100 on Windows, where the same version against itself gave 2.40, and 1.5 in the mean, of which 1.36 were the view with four drawings (item 2026-12-29-the-debugger-is-written-with-the-plugin-kit, comment of that day).

### 12. The Market Analyzer: a trial first, then an item of its own

**Decided:** the Market Analyzer gets an item and a spec of its own. Right after Party Quester's gate comes a trial, whose numbers that spec begins with.

**The trial,** all in TypeScript and in the shut-in worker: SQLite built for it; a made-up store of a year, of at least 120 MB; the heaviest of today's questions; the labels of one full shop; one save.

| | Limit |
|---|---|
| The heaviest question | 150 ms at 95 of 100 |
| From a state with a full shop to its labels | 50 ms at 95 of 100 |
| Opening the store | 2 s |
| One save, for the plugin | 250 ms |
| One save, for the reader's own work, with the handing over included | 100 ms |
| Memory of the plugin with the store | 400 MB |
| SQLite's program | 1.5 MB, and 0.6 MB as it is downloaded |

The same is measured with the Rust version, as a comparison. The limits are chosen and not measured. They follow from this: a look comes every 200 ms, a question that takes longer than that makes labels late, and the reader must never wait.

**If a limit fails,** the numbers go to the owner with a proposal: a smaller store (what is deleted by age), saving only the changed pages, or the fallback.

**The fallback, for the time between only:** the Rust version as WebAssembly, in the same shut-in worker behind the same guard, with the same messages and no special access. It ends when the version in TypeScript holds the limits. Until then the first two tests of section 9 name it as their one exception.

**"To sell" and "Character Info" are moved with it.** They stay in local development until the browser can read them; the owner has agreed. About 900 lines rest on them (`to_sell.rs`, `analyzer/to_sell.rs`, `analyzer/window_name.rs`). `leafpeek run` hands the new plugin those panels as it does today.

### 13. The same answers

An answer book holds messages and what was answered to each, whatever the language. This is what there is today:

| Plugin | What there is | What is missing |
|---|---|---|
| Party Quester | 4,473 messages with their drawings | nothing known |
| Debugger | 1,676 messages with their drawings | nothing known |
| Progression Tracker | 91 made-up runs of the whole plugin, of 2,541 steps, with what changed in panel, card, data and files; and 375 runs of its counting rule alone. All in the form for single functions | the messages as they are sent, the whole drawings, and long evenings: only 332 steps are events |
| Market Analyzer | five books, 9,808 messages of evenings among them | all that came after 0.3.0: "To sell", "Character Info", a dragged item, prices without a seller's name. The books were written by the Python version, which had none of it |

**New books are recorded from the Rust version before a plugin moves.** That is an item of its own, `2026-12-29-answer-books-of-the-progression-tracker-and-the-market-analyzer-recorded-from-the-rust-version-before-the…`. The form it needs, which is the one of Party Quester's and the Debugger's books:

- The first line names the book, its format and the version of LeafPeek.
- Then a line for each message: `run` (the name of the run), `given` (the message exactly as the host sends it), `answer` (every message that came back, whole), and at a run's first line `web`, `date` with its zone, and `files`, what lies in its folder at the beginning.
- `files` again wherever a file changed: a text file whole, and of a database the rows that are gone and that are new, as in the market's books.
- As in those books, a line may hold only what differs from the one before.
- **For the Tracker:** its 91 runs once more in this form, and made-up evenings with all kinds of events that it asks for, until each planted fault that they can notice is noticed (`leafpeek-dev faults`).
- **For the Market Analyzer:** runs with values for `to_sell`, `dragged_item` and `character_info`, and shops whose seller does not read, from the tests in `rust/market/tests`.
- No line holds a real player's name.

**The inner books.** They ask single parts of a plugin and not the whole:

| Book | | Why |
|---|---|---|
| `helpers.jsonl` | moves | the kit's helpers answer the same questions |
| the counting rule in `tracker.jsonl` | moves | rare cases of counting hardly show in a drawing |
| `market-store.jsonl.gz` | moves | it holds the database's answers, old and damaged files, and the page |
| `market-visits.jsonl.gz` | moves | it notices faults that no evening does (`faults-market.md`). So the new code keeps the same parts: visits, pages, rows |
| `market-held.jsonl.gz` | in part | runs in which another program holds the database are given up. Those with a write that is refused stay |
| `market-together.jsonl.gz` | given up | several LeafPeeks on one database, which can no longer be (section 10) |

The kit's function for tests runs them in Node. Numbers are compared as numbers, since JavaScript writes 1.0 as 1. Whole numbers above 2^53 cannot be held exactly: the kit's database refuses to give one. The Rust version does it otherwise in made-up cases, which are listed as differences that are allowed.

**A whole number written with .0** is the other difference that is allowed, and only in answers that are named one by one (added on 30 December 2026, when Party Quester was written in TypeScript). Rust tells `60.0` from `60`, and Party Quester refuses the first where a page hands it over. `JSON.parse` makes 60 of both, so in JavaScript the plugin takes it. A page in JavaScript never writes a number so.

**Which letters are shown in names** goes by the version of Unicode that the browser or Node has, and by version 16 in Rust (added on 30 December 2026). With Unicode 17 in Node, 4,803 letters differ. JavaScript shows each of them and Rust hides it, never the other way round. None of them is invisible or turns the direction of writing, and no number depends on a name. So this difference is accepted, and the plugin has no table of letters of its own. No answer in the books shows it.

- **In `quester.jsonl` these are the lines 1754, 1763 and 2333.** `plugins/test/quester-otherwise.json` holds the plugin's whole answer to each. The test fails when one agrees with the book again or becomes a third answer, and compares the messages after them as before.
- **A number with a real fraction, such as 60.5, is refused as before.** A test holds that with the same lines.
- **The books of the plugins that move later can hold such numbers too.** Whoever moves one names each answer that differs, with its line, and makes no general rule.

### 14. The order of work

This is too much for one item. The plan stage should make an item of each step. Each can be merged alone, and leaves everything working.

**The browser-only item comes first.** With its step 5 the program `leafpeek` is no longer given out, so no player of a new version runs a plugin outside the browser, and none needs an old version there. Its spec leaves the plugins in Rust and keeps `leafpeek run` for developers, which is what step 1 here builds on.

| Step | What | Waits for |
|---|---|---|
| 1 | The kit, its types from the overlay's description, the function for tests, the example in plain JavaScript, and the start with Node | the overlay's step 1 |
| 2 | A plugin gets only what it reads | nothing |
| 3 | The frame, the guard, the channel, and what section 7 says, on the library's own page | 1 |
| 4 | Party Quester; then the gate | 3, step 5 of the browser-only item |
| 5 | Files, room and saving, in the browser and with Node | 3 |
| 6 | The trial for the Market Analyzer | 4 |
| 7 | Loading, removing and standing in, on the library's own page | 2, 4, 5, the overlay's step 4 |
| 8 | The same on the official site | 7, the texts, the owner |
| 9 | The Progression Tracker | 4, 5, its new book |
| 10 | The Debugger | 4, the overlay's step 2 |
| 11 | The Market Analyzer, with the kit's database: **an item with its own spec** | 5, 6, its new book, the overlay's step 2 |
| 12 | The field `own` goes | 9, 10, 11 |

**Each Rust version goes in its plugin's own step,** once the books agree and `leafpeek run` starts the new one with Node. So a plugin exists twice only while it is being moved, and gets no new features in that time.

**No circle with the overlay's item.** Its step 4 makes the field `from` out of what the core knows today: a plugin came with LeafPeek, or it lay in the folder for plugins of `leafpeek run`. It needs nothing of the kit. Step 7 here then sets the same field for a plugin from a file.

## Acceptance criteria

1. In a real browser, with the site's own policy, a hostile plugin tries every way listed in `tests/browser/` for this: at least `fetch`, `XMLHttpRequest`, WebSocket to the site and to port 8773, EventSource, WebTransport, WebRTC, `import` and `importScripts` of an address, a worker of the site, IndexedDB, caches, the site's private files, cookies, locks, `eval`, and a message channel by name. Each is refused, and nothing reaches the test's servers, one of which listens for the packets of WebRTC and WebTransport. A second test puts a script into the frame's document that leads it to another address of the site: no request arrives.
2. The test of number 1 runs in Chromium, over http and over https. It is run by hand in Firefox and in WebKit before step 8, with the result in `docs/compatibility.md`.
3. One of LeafPeek's own with an endless loop (one from a file waits 45 seconds, section 7): the other plugins' drawings and the reading go on, and it is started anew within 15 seconds.
4. A plugin from a file that fills its memory, in a whole Chromium, with all of ours running: the page and the reader go on. Within 10 seconds all of ours draw again. After the player has started it five times more within 10 minutes, ours are still on, and none had to wait for a pause. The plugin from the file is off after each time. The same with ends that are made to lie apart: one of ours ends, and others of ours 5 and 30 seconds after it. None waits for a pause, the plugin from the file is stopped at the first, and ours run again after each. An end 59 seconds after the last plugin from a file has stopped does not lengthen the pause, also when it is noticed after the minute. From 61 seconds on the pauses are none, 5, 15, 30 and 60 seconds, then 60 again, and none after five minutes without an end. Ten such ends do not turn that plugin of ours off, and its page says how often it was started again. The 10 seconds hold on a computer whose load average is below the number of its cores. The test looks at what the page tells the test's server and not at the browser's own report, which names the page wrongly.
5. **Plugins that go around the kit** and speak to the channel directly. One each sends: small texts without a pause, also before it is ready; a text of 500 million letters; an object; an object with a channel handed along; bytes that it did not announce; bytes of another length than announced; a text nested 10,000 deep; a file named `../x`; drawings without a pause; a file as large as its room, announced rightly, again and again without a pause; and 1,000 small files, again and again. An honest plugin that writes 200 files of 1 KB, each after the last was taken, is not ended. Each of the others is ended or refused as section 7 says, and the reader is never held up for more than 100 ms. A stand-in with the Market Analyzer's room, and a store of 120 MB that is handed over every 5 seconds for 10 minutes, is not ended. The reader's own checks are tested once more without the guard, with all of these but the first two.
6. The example in plain JavaScript is loaded as it lies in the repository and draws.
7. The three tests of section 9 pass for each plugin from the step that moves it on. Each fails when a line that breaks it is put in.
8. After step 12 no `own` and no name of a plugin stands in `rust/host/src` and `rust/web/src`, outside of tests and but for `TURNED_OFF_ONCE` (`settings/mod.rs:20`), which old settings files need.
9. While the Market Analyzer and the Debugger run, a plugin with `reads: []` gets a state in which `values` and `unread` name nothing but the status bar, the map, the world and the channel, and only the events that it named. For each panel there is a plugin that reads it alone and gets no other. `areas` is whole for all.
10. All entries of the books that section 13 keeps agree, also the newly recorded ones, but for those that section 13 allows and that are listed one by one: made-up cases with numbers above 2^53, and the lines 1754, 1763 and 2333 of `quester.jsonl`, in which a page hands over a whole number written with .0.
11. A folder that the released version 0.4.0 wrote in a browser, with sessions, a running session, settings and a database, is opened by the new reader. The Progression Tracker shows the running session, and the Market Analyzer the same prices as 0.4.0 did. The folder is made with 0.4.0 before step 9 and is kept as a test file, with made-up names.
12. A stand-in for the Market Analyzer that deletes all its data, changes its settings, and hands over another database in its last 2 seconds: after "Go back to LeafPeek's own" the bytes of the built-in one's database and settings file are those from before.
13. Loading a file whose manifest asks for more than the version before shows what is new. Until the player presses "Load", none of its code has run: a test's plugin would have sent a message.
14. The numbers of the gate stand in this item, with the computers and the date.
15. `packages.json` and `package-lock.json` name no package from outside that they do not name now, and neither does `rust/approved.toml`.
16. `docs/plugins.md` describes the kit. Every example in it is run by a test.
17. **A greedy plugin does not stop saving.** A plugin from a file writes until it is refused, with LeafPeek's own data at 10 MB and again at 175 MB. Each time the Tracker's running session is saved afterwards, and is there after the page is loaded anew. The same without a plugin from a file, in these folders:
    - *a store of 199 MB, as 0.4.0 can have kept it:* it opens and shows its prices; a new visit is held back and the player is told which store is full; a changed setting and the Tracker's session are kept;
    - *1,995 files:* ten new files of settings and sessions are kept; a new picture of an item is not, from the 2,000th file on;
    - *in both* a plugin from a file is not let in, and the line says what is missing.
18. A worker that is ended in the middle of handing over a database leaves the file before it, whole. After a kill during an open shop at most 15 seconds of that shop are missing.
19. With two tabs only the one that holds the part has running plugins. After the part goes over, the second one shows what the first saved last.
20. The answer for `plugin-frame.html` has one policy and not two, from the site's own server and with the Caddyfile.
21. A frame that gets a second message, or one from another window than its parent, does nothing. A page that gets "ready" from another window, or twice, does nothing.
22. A second `leafpeek run` on the same folder does not start and says why. On a disk without locks no plugin that keeps data starts.
23. The switch for other players' names is tested in both positions: with "no", no message to a plugin from a file holds a seller, a shop's title or "Character Info", nothing that a page hands over reaches it, and the copy of the Market Analyzer's store is not offered.
24. The numbers of the trial of section 12 stand in the Market Analyzer's item.
25. **A hidden page on a busy computer.** Ours and a harmless plugin from a file run, and nothing is ended by the test. No plugin is started again, and none is off.
    - *A test that repeats exactly:* the page lies behind another tab. The test stops the plugins' process by its number for 1 to 6 seconds, 20 times, while the reader goes on. As a control, the same with the new guard switched off has to show false ends.
    - *Under load, by hand on the Mac and on Windows:* the page lies behind another tab for 10 minutes, while twice as many programs as the computer has cores each keep one busy, at the lowest ordinary priority. The load average is written down.
    - *With a page that really records,* before step 3 is accepted: the same 10 minutes behind another window, on the Mac and on Windows.

## Risks

- **The Market Analyzer is large:** about 17,100 lines without its proofs. A mistake there gives wrong prices without a sound. The books are what protects against it, and they have to be completed first (section 13). It comes last for this reason.
- **A drawing that is a step late.** Labels in a shop could show for a moment what no longer holds. The core already hides a shape that follows a row that has gone. The Market Analyzer's books of shops are run with answers that come late.
- **A very busy computer.** At a load of about 130 on 18 cores the plugins' process got almost no time, and ours did not come back within 10 seconds. If each look of the reader is late, none counts, and an end is noticed only after 30 seconds.
- **Two databases' worth of memory.** The plugin holds the database, and the reader holds its file for the browser's storage. That is so today too, but then in one program. With 100 MB it is 200 MB. The trial of section 12 measures it.
- **All plugins share a process,** so a plugin from a file can interrupt ours, once for each time that the player starts it. The open shop's last 11 seconds or so are then lost, and nothing is noted for the few seconds until ours run again. Only a second domain for each plugin might separate them, and that was not tried.
- **The guard is one more worker for each plugin.** Its memory is in the gate's limit.
- **A browser weakens or changes the sandbox.** The test of criterion 1 runs with every new Chromium that the tests get. The way out is a second domain.
- **SQLite as a program of its own** has not been built yet. Its size is assumed to be about 1 MB before compression. It is loaded only for a plugin that asks for a database.
- **Firefox was not measured:** the test page did not hold there. Its documentation says the same as for the others. LeafPeek has never been tried with Firefox either (`docs/compatibility.md`).
- **People load files from strangers.** The design limits what such a file can do, and the page says it in plain words. It cannot make a wrong number right.

## Decided since the first version

- "To sell" and "Character Info" stay in local development until the browser can read them, and move with the Market Analyzer.
- The kit is not given out on npm at first. Its types are one file to download.
- Loading on the official site waits for the texts of its Terms and Privacy Policy, and for the owner.
- Strangers' plugins are not loaded in Safari at first, and no plugin has WebAssembly until the kit has its database (30 December 2026, section 1). It has one since 1 January 2027, and with it WebAssembly.
- A plugin from a file has the word "file" as its sign, and no button "Report issue" (the overlay's spec).

## Open for the owner

**May a loaded plugin see other players' names** (sellers, shop titles), if it asks for the panel and the player allows it? Proposed: yes, with a plain line in the list. It cannot send them away. Without it nobody can write a plugin for shops that tells sellers apart. The design holds for either answer (section 4).

## What was measured

On 29 December 2026, on the development Mac, with made-up pages on 127.0.0.1 that had the site's policy and headers. Nothing of the site itself was used.

- **The ways out that were tried:** `fetch` in two ways, `XMLHttpRequest`, WebSocket to the site and to port 8773, EventSource, `import` of an address and of a `data:` text, `eval`, `new Function`, IndexedDB, caches, the site's private files, storage buckets, cookies, locks, a message channel by name, and a worker from the site. Also WebRTC, WebTransport, `importScripts`, and `fetch` and `importScripts` from a further worker that the plugin made.
- **Chromium 159 (headless):** the ways out, speed, start, copying 5, 20 and 100 MB, an endless loop (the page went on at full pace, and the frame was gone in under 1 ms), memory.
- **The whole Chromium 159:** the frame has a process of its own, and the page goes on after the plugin's memory is used up. In the small headless one both share a process, and the page ended too.
- **WebKit 27.2:** the same ways out were refused. It seemed to give a plugin an empty cache of its own; on 30 December it turned out that all plugins share that one. It offers WebTransport and refuses to connect. There and back took 1 ms at 99 of 100.
- **Over http and over https** the answers were the same, in both browsers. The https page had a certificate made for the trial.
- **In the frame's own document,** with the same policy: WebRTC sent packets, WebTransport was refused, leading itself to another server was stopped by the page's `frame-src`, and leading itself to the site worked. As a check of the trial itself, a page without a policy sent packets with both WebRTC and WebTransport.
- **The narrow `frame-src`,** over http and https in both browsers: the frame ran, and its request to another address of the site did not arrive. With `'self'` it arrived. With the reader files' policy beside the frame's own, the script did not run.
- **The guard,** in the whole Chromium and in WebKit: a flood, very large texts, and the way there and back (section 7).
- **The two trials of the plan,** the same evening: the rule for ends and the budget for files, with their controls. The numbers are a comment on this item. The scripts are on the branch `trial-plugin-frames`.
- **One plugin that fills its memory beside four others,** before these trials, in the whole Chromium, whose memory for JavaScript was set to 200 MB so that it went quickly: section 7. There an end was noticed by drawings that did not come for 2 seconds, and not yet by the guard's answers.
- **Not measured:** Firefox, Safari itself, Windows, Android, a page that records behind the game, real sleep, and any real plugin in TypeScript.

Documentation read the same day: MDN on `iframe`, `Content-Security-Policy`, `connect-src`, `Worker()`, `Worker.terminate()` and `measureUserAgentSpecificMemory()`; the draft "Measure Memory API"; Content Security Policy Level 3; the WebAssembly Web API; and Chromium's "Process Model and Site Isolation", which names version 127.
