# Spec: the plugin kit has a database

31 December 2026. "Trial" means the numbers of the trial item (Apple M5 Max, Chromium 159, a made-up store of 121.9 MB). "Tried" means that it was asked of the trial's SQLite program in Node 24 on the same computer while this was written. What is assumed says so.

Changed on the same day after two reviews: sections 1, 2, 4, 5, 6 and 7, and criteria 7, 8, 10 and 17 to 25. Changed on 1 January 2027 after the loops were measured: section 2 has two ways and no choice, and open question 2 waits for an answer. Changed once more on that day after the owner's answer on `unsafe`: section 3 and open question 3. The rest is written for way A of section 2, which also says what way B changes.

## Capability changes

`capabilities.yaml` has the list.

- **`plugins/write-one`:** a plugin can keep a database, in the browser and with Node, and use it in a test.
- **`plugins/load-from-file`:** a player reads before loading that a plugin keeps a database.
- **`host/isolation`:** a plugin that ends while it hands over changes leaves its database as it was. One with a database has 60 seconds to start, and its page says that it is still starting.
- **New word `plugin-database`.** The words for the manifest and the kit name it.

## Problem

- **A plugin has only small files:** 1 MB each, 5 MB together (`LARGEST` and `EACH` in `rust/host/src/plugins/room.rs:51-53`). The Market Analyzer's store passes 100 MB in a year.
- **A plugin cannot run SQLite.** The frame's policy allows no WebAssembly (`loads`, `tools/plugin-files.mjs:17`).
- **Handing over the whole file is dear.** After each change it takes 15 ms in the plugin and 16 in the reader, and moves 122 MB. Only the changed parts take 4 and 1 ms, and 0.13 MB (trial).

## Goals

1. A small interface for SQL, the same in the browser, with Node and in tests.
2. No silent wrong answer and no silent loss.
3. A file that LeafPeek could not read is never written over.
4. Any plugin can ask for it, LeafPeek's own and a stranger's alike.
5. A statement that does not end, or wants too much memory, costs that statement and not the plugin.

## Non-goals

- The Market Analyzer, its questions and its comparison with the Rust version.
- More than one open database for one plugin at a time, and `attach`.
- Bytes (blobs) as values, full text search, JSON functions, functions of the plugin's own.
- Plugins from files in Safari. They stay out for another reason (section 2).
- Opening a database while another program writes to it.

## Design

### 1. What a plugin gets

The manifest says `database: true`. Without it `leafpeek.database` throws an error that says so.

```ts
const db = await leafpeek.database.open("scans.sqlite3"); // made when it is not there

db.run("create table if not exists visits (id integer primary key, world text, start real)");
const { last } = db.change("insert into visits (world, start) values (?, ?)", ["Windia", 12.5]);
const rows = db.ask("select id, world from visits where start > ?", [10]); // [{ id: 1, world: "Windia" }]
db.whole(() => { /* several changes: all or none */ });
await db.saved();
```

| | What it does |
|---|---|
| `open(name)` | a promise. The name ends in `.sqlite3`. One database is open at a time |
| `ask(sql, values?)` | one statement that only reads; gives an object for each row |
| `change(sql, values?)` | one statement; gives `{ changed, last }`: how many rows, and the last new row's number |
| `run(sql)` | one or more statements without values, for the tables; all or none |
| `whole(does)` | all changes in the function, or none when it throws. It cannot be `async`, nor stand within another |
| `saved()` | a promise, kept when the reader has all changes made before the call. **It does not say that the browser's storage has them** (section 4). It fails when they were refused |
| `size`, `most` | bytes now, and how many it may have |
| `close()` | a promise: hands over what is left, and closes. It closes also when that is refused, and then the promise fails |

**Answers come at once,** without a message. Only `open`, `saved` and `close` wait.

**An object for each row,** because it is easiest to read. 680,000 letters of answers took 1.9 ms so, 1.3 as a list for each row and 0.8 as one flat list (tried). Two columns with one name are refused.

**Everything else goes by `leafpeek.files`,** which is there: `list`, `move` (to put a damaged file aside) and `remove`. `write` and `append` refuse a name that ends in `.sqlite3`. `move` and `remove` refuse the database that is open. `move` gives a database only another name that ends in `.sqlite3`, and no other file such a name: the ending decides which room a file counts in (section 6).

**Values**

| | In | Out |
|---|---|---|
| numbers | a whole one up to `Number.MAX_SAFE_INTEGER` (2^53 - 1), above or below zero, as a whole number; others as `real` | the same; a `real` of any size |
| text, `null` | yes | yes |
| `true`, `false` | as 1 and 0 | as 1 and 0 |
| whole numbers beyond that, NaN, infinity, bytes, `bigint`, text that is no valid UTF-8 | an error | an error |

The trial's program gave four of these wrongly without a word (tried): bytes as `null`, 2^53 + 1 as 2^53, broken text with replacement signs, and of two statements only the first ran. Infinity broke the answer.

**Broken text in an old store** can still be found and mended, by `hex()`. The old Market Analyzer reads such text as bytes (`rust/market/src/store/opening.rs:166-173` and `:240`), which the kit does not give. Tried with the trial's program:

- `select distinct hex(server) from visits where server is not null` gave broken and right texts alike, in 6 ms for 121.9 MB.
- `update visits set server = null where hex(server) = ?` took the broken ones away.
- In JavaScript `decodeURIComponent(hex.replace(/../g, "%$&"))` gives the text, and an error for a broken one.
- `hex(null)` is an empty text, so a question also asks `server is null`.

So the kit needs no bytes as values for this.

**What SQL may not do:** `attach` and `vacuum`, a transaction of its own (`begin`; `whole` is there), and every `pragma` but `table_info`, `index_list`, `index_info`, `user_version`, `page_count`, `freelist_count` and `quick_check`. Reason: `pragma journal_mode = wal` was accepted, and then no statement worked any more (tried).

**What the kit sets by itself**

- **`foreign_keys` is off.** The SQLite of `rusqlite` has it on, and 0.4.0 turns it off (`rust/market/src/db.rs:227`). `references` in a table is a note and is not checked.
- **`temp_store` is not needed:** the program is built so that SQLite sorts in memory (the trial's says `TEMP_STORE=2`), and there is no second file to which it could write.
- **`busy_timeout` is not needed:** one connection has the database, so nobody else's lock is ever waited for.

**SQL's own clock** (`datetime('now')`) is the kit's clock, so a test decides the time.

**Errors** are a `DatabaseError` with a `kind`:

| `kind` | When | The database afterwards |
|---|---|---|
| `"damaged"` | it is no database, is cut off, or a page is wrong | not opened; nothing was changed |
| `"journal"` | a journal lies beside it (section 5) | not opened; nothing was changed |
| `"full"` | a change has no room, or a hand-over was refused for want of room (section 6) | as before the change; after a refused hand-over see section 6 |
| `"not saved"` | only from `saved()` and `close()`: the reader could not take the changes, for instance for want of memory | goes on; the changes go with the next hand-over |
| `"too long"` | a statement took over 5 seconds | as before the statement |
| `"too much"` | too much memory, or an answer above 16 MB | as before the statement |
| `"refused"` | wrong SQL, a wrong value, something from the lists above, or no `database: true` in the manifest | as before the statement |
| `"over"` | it was closed, somebody else changed the file, or SQLite's program broke | no statement is taken any more |

An error within `whole` takes back the whole, unless the function catches it. **After `"full"`, `"too long"` and `"too much"` the whole is always taken back,** since SQLite may have ended the transaction by itself. A text in an error never holds a value that the plugin gave, as with the kit's other errors.

### 2. Who may have one

**Measured for this decision,** 31 December 2026: a worker in a plugin's frame ran an endless loop, and the frame was removed. Load below 5; one run each.

| | WebAssembly after the frame is gone |
|---|---|
| Chromium 159, with and without windows | ends within 4 seconds |
| Firefox (Playwright's) | ends at once |
| WebKit (Playwright's) | still one full core after 48 seconds, when the look ended |

So the danger seemed to be in WebKit alone. Chromium and Firefox treat such a loop like one in JavaScript. **That is not the whole of it:** see the measurement of 1 January 2027 below the next table.

| Way | What it costs a player | What it costs an author |
|---|---|---|
| **LeafPeek's own alone** | no stand-in for the Market Analyzer | no database; and LeafPeek's own plugins would have something that others cannot get, against the parent's section 9 |
| **Any plugin that asks; policy with the word for all frames** (proposed until 1 January 2027) | nothing new in WebKit, where strangers' plugins are not loaded | one line in the manifest |
| The same, with a second frame file for those that ask | the same | the same; and everybody with a page of their own adds a second address to its policy |
| Any, but none in WebKit | no Market Analyzer in Safari | another case to handle |
| SQLite in a worker apart | nothing; but the frame, and so its policy, is the same | each question waits for a message. The Market Analyzer asks while it draws, and drawing cannot wait |
| SQLite turned into JavaScript | slower (assumed: several times) | none; but it needs a tool from outside |

**Open again since 1 January 2027.** Until then this section proposed the second way of the table, any plugin that asks, under one condition: in Chromium and Firefox every loop in WebAssembly has ended 45 seconds after the frame is gone. That is how long a plugin from a file waits before it is started again (`REST`, `rust/host/src/plugins/blame.rs`). Two measurements came out otherwise. The table above, with one plain loop in each browser, shows neither.

**What was measured on 1 January 2027.** A second plugin's frame stays, as other plugins do. Three runs each, and all numbers are in the two comments of that day.

| Goes on for more than 60 seconds after the frame is gone | Chromium | Firefox | WebKit |
|---|---|---|---|
| WebAssembly: `memory.fill` of 512 MB, in a loop | yes | no, under 0.3 s | yes, as every loop in WebAssembly |
| WebAssembly: the same, 20,000 in a row without a loop | yes | yes | yes |
| **JavaScript:** `Uint8Array.fill` or `copyWithin` of 512 MB, 20,000 in a row without a loop | **yes** | **yes** | no, under 0.3 s (one run) |
| **JavaScript:** one single `Array.prototype.lastIndexOf.call({ length: 2 ** 53 - 1 }, 1)` | **yes** | no, under 0.3 s (one run) | no, under 0.3 s (one run) |

**So in Chromium and Firefox a plugin can do the same without WebAssembly,** with the policy as it is today and with names that every plugin has. There the ban on WebAssembly protects nobody from this. In WebKit it does make a difference, but strangers' plugins are not loaded there.

**This is so today, without any database.** One plugin from a file can already keep a core busy after its end, and after each new start one more: up to three, until it is off at the third end in ten minutes (reckoned, not measured). The last part of this section says what LeafPeek could do.

#### The two ways, side by side

Neither is chosen here. The lead and the owner decide.

| | A: any plugin that asks | B: LeafPeek's own alone, for now |
|---|---|---|
| **The policy** | `'wasm-unsafe-eval'` in the one frame, for all plugins | the frame of today stays as it is; a second file, `plugin-own-frame.html`, has the word |
| **Against a hostile plugin, in Chromium and Firefox** | no worse than today, as far as was measured | the same as today |
| **What a hostile plugin gets besides** | WebAssembly itself: a larger part of the browser in which a fault can lie (not measured) | nothing |
| **A player** | can load a stand-in for the Market Analyzer, or any plugin with records | cannot: such a file is refused, with a sentence that says so |
| **An author** | one line in the manifest | no database. A plugin that needs one waits |
| **The parent's section 9,** by which ours have nothing that others cannot get | holds | a dated exception, which ends when the browsers end such loops or the owner decides otherwise |
| **Who has a page of their own** | a new policy for the frame's file | that, for a second file, and a second address in `frame-src` |
| **Work** | as planned | more in step 6, less in step 3's words (below) |

**What speaks for each.** For A: the reason for the ban is gone in the browsers where strangers' plugins run. For B: WebAssembly can be given later and hardly be taken away again, and nobody has asked yet.

#### How way B would be built

- **Two files with one script.** `tools/plugin-files.mjs` makes both from the same form, and only `loads` differs by the word.
- **Who chooses: LeafPeek's program, by where the file came from, and never by the manifest's text.** `Manifest::own` in `rust/host` is no line of a manifest. It is set by the list in which the page handed the file over (`ours`, `web/library/src/reader/rust.ts:288`; `rust/web/src/plugins.rs:77`), and `one_apart` sets it to false for every file that the player loads (`rust/host/src/plugins/manifest.rs:241`).
- **So `ShutIn::start` gets a word more for the worker,** `own_frame`: true only for `Source::OfThePage` with `manifest.own` and `database`. The worker hands it on with `start_plugin`, and the page's `Frames`, which knows one address today (`reader.ts:379`), takes the second one by it. That a start has `file` and not `kept` is not enough: a page can also bring files that are not LeafPeek's own, as our tests do.
- **A stand-in for the Market Analyzer** has the same name, but is `Source::Kept` with `own` false, so it comes into the frame of today. The name plays no part in the choice.
- **No way from one frame to the other.** A plugin runs in a worker, which can neither make a frame nor lead one to another address. The page's `frame-src` would name both files; the only script that could use that is LeafPeek's own in the frame.
- **`database: true` in a plugin from a file is refused when it is looked at,** before the player is asked, and again when it is started: "This plugin keeps a database. For now only LeafPeek's own plugins can." The reader of manifests stays one for both (`rust/host/src/plugins/package.rs`); the refusal stands where a file is loaded (`loaded.rs`) and in `ShutIn::start`.
- **With Node and in tests** the kit opens one for any plugin, so that an author can try it. The guide says at that place that LeafPeek does not load such a plugin yet.

| What changes under B | |
|---|---|
| Goal 4 | waits |
| C10 | a plugin from a file with the line is refused with the sentence, in all browsers; one of LeafPeek's own keeps rows over a reload |
| C11 | `plugin-ways-out` passes in both frames; in today's frame "WebAssembly from bytes" says the same as before |
| C22 | with two of LeafPeek's own |
| a new one | a stand-in with the Market Analyzer's name, and a file that the page brings and that is not LeafPeek's own, both get the frame without the word, where WebAssembly is refused; a kept file whose manifest was given the line afterwards is refused at its start |
| Step 3, which is built | the word `database` in the player's list, its group "It keeps" and the question after an update wait: no such file gets so far. The longer start, the word that a plugin is still starting, and WebKit's no are needed as they are, the last for storage |
| Step 6 | the second file; `rust/web/src/shut_in.rs`; `files.ts` (asks whether the right one is there), `frames.ts`, `work.ts`, `messages.ts`, `reader.ts` |
| Step 8 | the example `boss-log.js` can only be run with Node and in tests |
| The site | `official-web-app/shared/reader-files.ts` (`FRAME`, `frameOf`, `policyOf`, `ASKED_FOR`), `shared/policy.ts` (`frame-src`), `Caddyfile` (four patterns), and their tests; `tools/reader-page.mjs` |
| Documents | `docs/plugins.md` (who may have a database), `docs/browser-reader.md` (the second file, and the page's own policy), `docs/design.md` and the parent's section 9 (the exception with its date), `docs/displays.md`, the release notes |
| Capabilities | `plugins/load-from-file` says that such a file is refused; `plugins/write-one` says for whom a database is |

#### What changes under way A

- **The policy changes in the step that first uses it,** as before.
- **C25 cannot stay as it is.** It would become: no loop in WebAssembly goes on longer than the worst in JavaScript does in the same browser, in Chromium and Firefox. That holds by the numbers above, as far as "more than 60 seconds" can be compared.
- **Why not a second frame for those that ask.** It would keep nobody out: a hostile plugin writes the line in its manifest.
- All else in this spec is written for way A.

#### What ends such a plugin, and what LeafPeek could do

Measured with the worst call in JavaScript, 5 seconds after the frame was removed:

| What the player or LeafPeek does | Chromium | Firefox |
|---|---|---|
| the tab is closed | ends after 4.5 s (3 runs) | ends after 1.2 s (3 runs) |
| the tab is closed while another tab of the same site stays | ends after 5 s (1 run) | **goes on for more than 60 s** (1 run) |
| the page is loaded anew | **goes on** (1 run) | **goes on** (1 run) |
| LeafPeek's reader starts anew: all frames go, and new ones come at once | **goes on** (1 run) | **goes on** (1 run) |
| all frames go, and no new one comes | ends after 10 s (3 runs) | **goes on** (1 run) |

A page cannot see that a worker that it ended still runs, and no call ends it for certain. So LeafPeek cannot tell a player that it is so, only that it can be. What is possible, for an item of its own and for both ways:

1. **A word on the page,** when a plugin from a file was ended because it did not answer: "It did not stop by itself. Your browser may go on working on it. To be sure, close all tabs with LeafPeek and open it again; loading the page anew is not enough."
2. **Off at the first such end** in place of the third, for plugins from files. Then one plugin keeps one core at most until the player turns it on again. The cost: an honest plugin that hangs once stays off.
3. **In Chromium alone, a pause for all:** LeafPeek removes every plugin's frame, waits some 15 seconds and starts them again. The cost: no plugin draws for that time, for a fault that LeafPeek only suspects. It does not help in Firefox.

The first is cheap and true in both browsers. The new start of the reader by itself helps in neither.

**What `REST` says today is wrong,** and so are the sentences that rest on it: "up to 40 seconds more", "the old one is gone by then" and "one plugin never keeps more than one core busy" (`rust/host/src/plugins/blame.rs:19`, `docs/browser-reader.md`, `docs/design.md`, the parent's sections 2 and 7). They came from a sort of 30 million numbers. This item does not change them yet. *(Put right on 1 January 2027 by `2027-01-01-a-plugin-from-a-file-that-does-not-stop-…`, which also built the first two of the three above. Its words are: "If your computer stays busy, close all tabs with LeafPeek. Loading the page anew is not enough.")*

#### What holds for both ways

- **WebKit: strangers' plugins are not loaded there.** LeafPeek's own run there, and their only WebAssembly is the kit's SQLite. It ends each statement by time (section 7).
- **`keepsPluginsApart` says no in WebKit by itself,** whatever its look at the storage finds (`web/library/src/reader/plugins/keeps-apart.ts`). Today it asks about storage alone. Should a new WebKit keep storage apart, a site that is online would load strangers' plugins there at once, loops and all, and no test of ours would reach it in time. The no stays until somebody has measured loops in WebAssembly in that WebKit.
- **How it knows WebKit:** by the browser's own description of itself, which has `AppleWebKit/` and not `Chrome/` (assumed for a worker; tried in all three browsers in the step that builds it). Elsewhere LeafPeek asks what a browser can do, and not for its name. Here it cannot: a page does not see whether a worker that it ended still runs.
- **A plugin does not find the name `WebAssembly`,** like every name that the kit does not promise (`web/plugin-kit/src/shut-in/take-away.ts`). That keeps honest plugins from leaning on it. It is no protection.
- **A player reads it before loading:** "Records in a database, within the 5 MB below", and below that how much it may keep. It is a word of the list that the player agrees to, `database`, so an update that begins to ask for it asks the player again.

### 3. The program, and where it runs

- **`rust/kit-store`** is SQLite with a thin layer, from `rusqlite`, built for WebAssembly alone as `plugin-store.wasm`. The trial's has 1.22 MB, 0.45 compressed.
- **`unsafe` stands at one place,** the name of the one function that JavaScript calls. The package follows no address and has no `unsafe` block ("Almost without `unsafe`", below).
- **In the browser** it lies beside the plugins' other files. The reader loads it only for a plugin that asks, and hands it over as bytes. The plugin's worker makes the program.
- **With Node** the same file, read from `web/plugin-kit/built/`. It is built and not committed, like `leafpeek.wasm`, since another Clang gives other bytes. Where it is missing, `open` says which command makes it.
- **The database lies in this program's memory,** in the files that `rusqlite` brings for a browser. Which 4 KB parts got other bytes is found by a checksum of each part, before each hand-over.
- **Each `open` makes a new copy of the program.** The old file goes with the old copy, and so does memory that a large sort once took: WebAssembly never gives back a part of it.

#### Almost without `unsafe`

The owner answered question 3 on 1 January 2027: "It may, but I prefer it not to." So each way was built as real WebAssembly and measured on that day. "Parts" are 4 KB. One visit more changes some 18 of them.

| How the changed parts are found | `unsafe` in our code | One hand-over, 118 MB | 194 MB | Memory, 118 MB | 194 MB |
|---|---|---|---|---|---|
| **pages through SQLite's own table `sqlite_dbpage`, a checksum for each** (chosen) | none | 11 ms | 21 ms | 123 MB | 200 MB |
| a file layer of our own, by the safe traits of `rsqlite-vfs` | one call, which makes it known to SQLite | 0.04 ms | 0.05 ms | 123 MB | 199 MB |
| a file layer and all else written by hand, as in the trial | 56 lines | 0.06 ms | 0.03 ms | 122 MB | 198 MB |
| the file in one piece (`deserialize`, `serialize`), with a checksum for each part or a second copy | none | **out of memory** | **out of memory** | – | – |

Node 24 on the Mac, one run with 30 hand-overs, load 6 to 7. The same way in a worker, 118 MB: Chromium 12 ms, Firefox 13, WebKit 11. In Chromium slowed down four times 47 ms, and 50 for 95 of 100. With 0.95 MB, more or less what a small plugin has, 0.1 ms and 4.6 MB. The program has 1.28 MB, 0.37 compressed.

- **How it works.** SQLite is built with `-DSQLITE_ENABLE_DBPAGE_VTAB`. Then a table `sqlite_dbpage` has a row for each page. At opening the kit puts the file's pages in by `insert`, and opens the database anew. Before a hand-over it reads all pages by `select`, and compares a checksum of 64 bits for each with that of the last time. SQLite's own tool `sqlite3_rsync` finds changed pages in the same manner.
- **It keeps within the limit** of 50 ms in the plugin (section 8) on the Mac. It is dearer than a file layer by some 11 ms for each second in which something changed, with 118 MB.
  - It looks only after a statement that can change something, so an idle plugin costs nothing.
  - On a computer ten times slower it would be a tenth of a second for each such second (reckoned). Step 7 measures it in a slowed browser and on Windows.
- **What can go wrong: two contents with one checksum.** Then a changed part would not be handed over. By chance that is one in 2^64 for each changed part. One single changed word of 8 bytes always gives another checksum. A plugin could build such a case on purpose, and would harm only its own records.
- **Nobody but the kit gets at the pages.** SQLite's authorizer refuses `sqlite_dbpage` in a plugin's statement, and after opening the setting `SQLITE_DBCONFIG_DEFENSIVE` refuses every write to it (both tried).
- **The first page changes by opening alone,** since SQLite counts its writes there. So the first checksums are taken after the pages are in, and nothing is handed over before the plugin has changed something.
- **Why not in one piece:** SQLite takes twice the size when such a file has to grow, and needs the old piece until then. 118 MB came to more than the 384 that the program may have, and with 48 MB it took 195.
- **If it proves too slow,** the file layer by `rsqlite-vfs` takes its place. It is a file of some 120 lines with one `unsafe` call, and nothing outside the package changes. It was built and tried too.

**The one place that is left: `#[unsafe(no_mangle)]`** in `rust/kit-store/src/exports.rs`, on one function:

`pub extern "C" fn store(what: u32, bytes: usize) -> usize`

| `what` | It does | It answers |
|---|---|---|
| 0 | makes room for so many bytes | where the room is |
| 1 | tells where the last answer is | where |
| any other | that call, with what stands in the room | how long the answer is |

- **Why it is sound.** Rust counts a fixed name as unsafe because two functions of one name would be mixed up. This program has one, and no package in it has another `store`. The function takes two numbers and gives one. Room and answer belong to the program all the time, and Rust follows no address that JavaScript gave. It is the pattern of `rust/web/src/exports.rs`.
- **No functions from JavaScript of our own.** A block for them would be a second place. The clock comes by the one that SQLite asks for anyway, through the safe `WasmOsCallback` of `sqlite-wasm-rs`. That package and its licence are in `rust/approved.toml` already.
- **No `unsafe` at all is possible, and not taken.** Rust gives a program's `main` a name by itself. JavaScript can call it again and again, and hand over bytes by the function from which SQLite wants random ones. That ran as fast and had the same size. But it uses two things for what they are not made for, nobody promises that `main` can be called twice, and JavaScript writes into the same memory as before. It would hide the place and not make it safer.
- **Why not one of the two files that may have it already:** they belong to the reader's program, which would then be built for each plugin's store.

**What the rule looks for** (`rust/dev/tests/repository/rules.rs`). The whole workspace denies Rust's `unsafe_code`, which counts blocks, `unsafe fn`, `unsafe extern` blocks and fixed names (tried). The test finds each `.rs` and `.toml` file that loosens this. **It does not find a package that leaves out `[lints] workspace = true`,** where nothing is denied. Step 1 adds that.

### 4. Saving

**In one sentence:** the kit copies all changed parts at one moment and hands over that copy, the reader puts it in at once or not at all, and the browser's storage takes those same parts.

**When**

- Within a second after a change, and once a second at most while changes go on.
- At the plugin's end the last one goes within the 2 seconds that it has.
- One hand-over at a time for each database. The next begins when the one before is answered.

**What goes over comes from one moment**

1. The kit takes the copy when no `whole` is open: the size, the numbers of the changed parts, and their bytes. Nothing else of the plugin runs meanwhile.
2. With the copy made, these parts no longer count as changed. What changes from then on is noted for the next hand-over, also a part that is in this one and has not left yet.
3. So what the reader gets is the database as it was at that moment, however many pieces it goes in and whatever the plugin does between them.
4. If the hand-over is refused, its parts are noted again. The next copy takes them as they are then.

The copy costs memory for as long as it is on its way: usually some 0.13 MB, and tens of MB after a new index. It lies beside SQLite's program and not in it.

**How it goes**

- **Each piece has at most 1,000,000 bytes,** as every file of a plugin (`LARGEST`). In it stand how many parts it has, their numbers, and then their bytes, as in the trial. That is 243 parts of 4 KB.
- **The text before each piece is short:** the file's name, the number of this hand-over, the version on which it rests, the new size, how many parts come in all, and how many came before this piece. The numbers of the parts cannot stand there: such a text has at most 1,000 letters (`web/library/src/reader/plugins/allowed.ts:13` and `:100`), and the guard ends a plugin for a longer one.
- **The next piece goes when the one before is answered.** So never more than 1 MB is on its way.
- **The version** is the number that the reader's folder gives a file with each change (`Pieces::version`, `rust/files/src/memory/pieces.rs:65`). The kit gets it with the file it reads, and anew when a hand-over was taken. "None" stands for a file that is not there.

**What the reader looks at**

1. **With the first piece, before it takes any memory for the whole:** the name, the version, the new size and its room, and that no more parts are announced than a file of that size has. Where the guard holds a piece back and asks first, this look comes even before the bytes (`Folder::asked`, `rust/web/src/shut_in/own_files.rs:67`).
2. It gathers the pieces beside the file, for each plugin apart.
3. **With the last piece, all of it:**
   - the name, the version and the room once more, since others may have changed something meanwhile;
   - that each part's number is within the file and higher than the one before, and that no new part is missing;
   - the first 16 bytes, the size of a page, and that the number of pages in the header fits the length.
4. **Then it puts them in, in one step,** under the lock of the folder. It compares only the parts it was given with the old ones, and not the whole file as `Pieces::number` does (`pieces.rs:128`). A part with the same bytes keeps its old number.
5. **The browser's storage** asks the folder which parts changed since its last save, as today (`changed_since`, `rust/files/src/memory.rs:190`). It gets just these.

**What `saved()` says, and what not.** It says that the reader has the changes: they survive the plugin's end. Whether the browser's storage has them is another matter, about a second later and up to 30 when saving is slow (`EVERY` and `LONGEST`, `web/library/src/reader/keeping.ts`). The page tells the player when it has not.

**What an end in the middle leaves**

| When | What is there |
|---|---|
| before the last piece came | the file as it was; the pieces are dropped |
| after the last piece | the new file |
| the page closes before the storage has saved | the state of the last save, whole: each save is one transaction (built already) |

Lost are at most the changes of the last second, and with a page that closes those since the storage's last save.

**When the reader refuses**

- **For want of room:** section 6.
- **Because it could not,** for instance for want of memory: `saved()` fails with `"not saved"`, the log has a line, and the parts go with the next hand-over.
- **Because of another version:** the kit first finds out how things stand, as below.

**How kit and reader find together again.** A hand-over can have been taken without the kit knowing it, when the answer was lost or said only that something failed.

1. The reader keeps, for each run of a plugin and its database, the number of the last hand-over that it took, and the version that the file had after it. The kit counts its hand-overs through the whole run, also when it closes the database and opens it again.
2. After every hand-over that did not end with a clear yes, and after "another version", the kit asks before it does anything else: **how does this file stand?** It gets the file's version now, its size, how large it may become, and what the reader keeps by point 1.

| The answer | What the kit does |
|---|---|
| the number is that of its last hand-over, and the file still has the version that it had after it | it was taken: the kit goes on from this version, and `saved()` is kept |
| the number is an earlier one, or there is none, and the file still has the version on which the kit rests | it was not taken: the parts are noted again, and go with the next |
| anything else | somebody else changed the file, and it must not be written over: the database closes with `"over"`, and the log says so |

3. **An answer that does not come at all** cannot be told from a late one, and the guard ends a plugin that asks for a second thing before the first is answered. So the kit waits, and notes what changes. An answer stays away for good only when the reader's program has broken. Then LeafPeek ends all plugins, goes on with the files that it has, and starts the plugins again (`anew`, `web/library/src/reader/reading.ts:292`). The plugin opens the file as the reader has it, with a version that holds there.

**After a fault in SQLite's program nothing more is handed over.** Its memory may be half written. The plugin gets `"over"` and can open the file again.

**With Node** the whole file is written: to a new file, flushed to the disk, then renamed over the old one, as the kit writes its other files (`web/plugin-kit/src/files-on-disk.ts`).

- At most every 5 seconds, and not before ten times the length of the last write has passed.
- Before each write it looks whether the file's size and time are still those it knows. If not, it writes nothing and closes with `"over"`.
- It looks at the new file's size and time before it renames it. So after an error while renaming it knows its own file again, which is here what the number is in the browser.
- A journal of our own would save writes, but has to be right after every power cut, and Node is for who develops a plugin.

### 5. Opening

In this order. Nothing is written until all of it is right.

1. **Journals.** A file of that name with `-journal` or `-wal` at its end, and not empty: `"journal"`, with "Version 0.4.0 of LeafPeek was stopped while it wrote. Start it once with this folder; it puts that right." So does a header that says WAL: SQLite cannot open it here (tried).
2. **An empty file** counts as a new database, as in SQLite.
3. **The length.** SQLite does not see a page too many: with 4 KB of zeros at the end its check said "ok" (tried). So the kit compares the length with the header's number of pages, where the header says that this number is right.
4. **SQLite's `quick_check`,** each time, as 0.4.0 does (`rust/market/src/store/opening.rs:153`). It found a file cut off in a page and one without its last page (tried).

| With 121.9 MB | |
|---|---|
| all of opening, in the browser (trial) | 530 ms |
| of it `quick_check` | 210 ms the first time, 130 when repeated |
| `integrity_check` in its place, which also compares the indexes | 560 ms: not worth it |

**The check has no time limit.** A database whose check is not finished is not open: nothing can be asked of it or changed in it, and nothing is handed over. Opening it all the same after some seconds would let a damaged page stand unseen while others are written.

**So a plugin with a database has longer to start: 60 seconds in place of 10** (`HANGS_AFTER`, `rust/web/src/shut_in.rs:52`).

- **Why 60.** All of opening takes 0.5 seconds here with 121.9 MB, and about 0.8 with 180 (reckoned). A computer ten times slower needs 8 seconds, and has other work at the start. 60 leaves room for one that is some seventy times slower.
- **It holds until the plugin has said that it is ready,** and only with `database: true` in its manifest. Afterwards the 10 seconds hold again. So the guide says: open the database while the plugin starts.
- **What it costs:** a plugin with a database that hangs while it starts is found after a minute and not after 10 seconds. Nobody else waits for it, since no view waits for a plugin that has not begun.

**What a player sees meanwhile.** LeafPeek reads and the other plugins draw. When the plugin has not begun after 3 seconds, its page and its card say in the place of the empty panel: "It is still starting. With many records this can take up to a minute." It is no problem and has no red mark.

**When the 60 seconds are over,** the plugin is ended, and its page says so. The file is as it was. **It does not start again without end:** one of LeafPeek's own that hangs is started again each time today, and a check that always needs longer would take a whole core for ever. So such ends are counted in a row (`End::NotInTime`, `rust/host/src/plugins/blame.rs`), and after as many as turn a plugin off for what it sent it stays off. They are not counted within 10 minutes, as this said first: on a busy computer, whose guard answers every 2.5 seconds, five tries take longer than that. The count begins anew once the plugin was ready. Its page then says: "Its records could not be opened in time. They are kept as they are." The player can turn it on again, and that begins anew. The same holds when the plugin is turned off or the page closes during the check.

In WebKit the check would go on for a while after such an end. It does end by itself, since it looks at each page a set number of times.

**A damaged file is never written over:** it is not opened, so nothing is handed over, and a hand-over for a new database is refused where a file is (section 4). The plugin can `move` it aside and begin anew, as 0.4.0 does, to a name such as `scans-damaged.sqlite3`.

**Files of 0.4.0** need no change: same name, same folder, same format. The one in `tests/from_0_4_0/` opened, with pages of 4,096 bytes and no WAL (tried). An older LeafPeek can read what this one writes, so `KEPT_FORMAT` stays.

### 6. Room

- **LeafPeek's own plugins:** the row for databases that exists (`rust/host/src/plugins/room.rs:64`). They no longer count in a plugin's 5 MB of small files, nor against the 1 MB for one file.
- **Its 180 MB are not for databases alone.** A database may grow as long as **all** of LeafPeek's own files together stay within them: settings, sessions, pictures of items and every database (`room.rs:159`).
- **Plugins from files:** their database counts within their 5 MB, and within the 50 MB of all of them. More would take room from other plugins that a player loaded; who needs more can ask (open question 1).
- **A file that was put aside counts too.** With a damaged file of 120 MB less than 60 are left for the new one, until it is removed. It keeps the ending `.sqlite3`, so that it stays in the same row (`room.rs:72`). With another ending it would count among the small files, and could keep settings from being saved.

**At the limit.** Each answer of the reader says how large the database may become, and the kit sets that as SQLite's own limit. So:

- A change that does not fit fails with `"full"` and is taken back whole.
- It fails at once, since a change does not wait. Right after it the kit asks the reader how the file stands. If there is more room by now, the limit grows, and a later try succeeds. If not, the reader notes that the plugin lacks room, and the page tells the player.
- Reading goes on, and so does deleting. Room that deleting frees is used again (tried: insert refused, 300 visits deleted, insert taken).
- The file does not become smaller by deleting. `vacuum` would need the file twice.
- A database above the limit opens. It may not grow.

**"Full" before a change is only what was known then.** Another plugin, or LeafPeek itself, can use the room between a change and its hand-over. The change has succeeded by then, and the hand-over is refused. So that nobody misses it:

1. `saved()` fails with `"full"`, and so does `close()`. The log has a line also when the plugin does not look.
2. Every change after that gives `"full"` at once, a deletion too. The file in the plugin is larger than it may be, and no deletion makes it smaller.
3. Reading goes on.
4. The page tells the player that the plugin has no room (`no_room`, as for its small files).
5. Every 10 seconds, and with each `saved()`, the kit asks whether there is room by now. If so, it hands over, and changes are taken again.
6. **The plugin's own way out** is `close()` and `open()`. It then has the database as the reader last took it, without the changes since. In that one it can delete, and use what that frees.
7. **The player is told what is missing.** When the kit opens a database again and changes were not handed over, it tells the reader, and the plugin's page says until the player has seen it: "There was no room. What came in after <time> was not kept." The time is that of the last hand-over that was taken. The log has the same line.

The guide for authors says so: who must know that something is kept waits for `saved()` and looks at its error.

**Why no room is set aside beforehand.** The reader would have to hold it for a plugin that may never use it, and give it back at each end. Two plugins that reach the limit within the same second are rare, and nothing that was taken is lost.

**Memory.** The file is held twice: in the plugin, where SQLite needs it, and in the reader, which saves it.

| With 121.9 MB (trial) | |
|---|---|
| the plugin's process, SQLite's 153 MB in it | 214 MB |
| the reader's copy | 122 MB (reckoned) |
| the Rust version, for comparison | 490 MB for its program alone |

The reader could do without its copy if it only passed the parts on. Then a fault in the plugin would leave nobody with a whole file until the page is loaded again, and two ways of saving would exist. Not now.

### 7. A statement that does not end, and too much memory

- **5 seconds for each statement** of the plugin's, well below the 10 after which it counts as hanging. Only the kit's own check at opening has no limit (section 5). SQLite itself asks the clock while it works. With a limit of 50 ms a check ended after 51 and the making of an index after 158 (tried).
- **What the clock does not see** is a single step of SQLite's that takes long, such as a `like` with many `%` on a long text. So a pattern has 100 letters at most, and a text 1 MB. What still slips through is a hang like any other: the plugin is ended and started again. *(Since 1 January 2027 one from a file is off at once.)*
- **384 MB for SQLite's program,** fixed when it is built. A sort that needed more gave "out of memory", and the next question was answered (tried). Above that comes the browser's own limit, which ends every plugin at once.
- **16 MB for one answer.** Without that limit an answer that was too large broke the program for good (tried). So the layer counts while it writes the answer.
- **The guard's budget.** A plugin may hand over three times its room in 10 seconds (`TIMES_ITS_ROOM`, `web/library/src/reader/plugins/allowed.ts`). For a database its room is the database's. Each piece has to be answered before the next, so what waits between the two stays small.

### 8. What an author reads, and what is measured

**`docs/plugins.md`** gets a section "A database": the example above as a plugin in `examples/plugins/` that the tests run, the tables of values and errors, what is lost at an end, what `saved()` says and what not, what to do after `"full"`, that a database is opened while the plugin starts, how broken text is found, and three warnings: `?/2` with a whole number divides as whole numbers; deleting does not make the file smaller; a question for each row is slower than one for all.

**Measured,** with the computer, its load and the date:

| | Chromium | Firefox | WebKit | Node | Windows PC |
|---|---|---|---|---|---|
| opening 120 and 180 MB | yes | yes | yes | yes | Chrome |
| a hand-over, and how long the reader stands still for it | yes | yes | yes | writing the file | Chrome |
| memory of plugin and reader together | yes | no | no | yes | Chrome |
| a slowed processor (the browser's own setting, 4 times) | yes | no | no | no | no |

Limits: opening 120 MB within 2 seconds; a hand-over of one visit within 50 ms in the plugin and 20 in the reader (95 of 100); the plugin's process below 400 MB. They hold for the Mac. The other numbers are written down. An opening above 5 seconds anywhere is a finding for the lead. So is one above 20 seconds in the slowed browser, a third of the time to start.

"WebKit" is Playwright's, not Safari. Safari itself opens a window, so it is the owner's to try.

## Acceptance criteria

1. **The store of 0.4.0** in `tests/from_0_4_0/` opens in Chromium, Firefox, WebKit and Node, and each table gives the same rows as Node's own `node:sqlite`.
2. **The same cases in every place.** One file of cases (statement, values, answer or `kind`) is run in Chromium, Firefox, WebKit and Node, with the same outcome. It has every line of the two tables in section 1.
3. **Ended in the middle:** a worker ended after the first of several pieces leaves the file byte for byte as it was; ended after the last, the new one. Both open. (The parent's criterion 18.)
4. **Random changes:** after each of 200 random changes from a fixed seed, and after a reload of the page, the reader's file and the one in the browser's storage equal SQLite's own, byte for byte.
5. **Only what changed is saved:** one visit more in a store of 120 MB writes less than 1 MB to the browser's storage.
6. **Not written over:** a text file, one cut off in a page, one without its last page, one with a page too many, one with a journal and one with WAL in its header are each refused with their `kind`, and are byte for byte the same after the plugin has ended.
7. **Refused hand-overs** change nothing: another version, a part twice, a part beyond the end, a missing new part, a wrong first line, a wrong number of pages, more bytes or parts than announced. A wrong name, another version and a size without room are refused with the first piece, before memory for the whole is taken.
8. **Full:** at the limit an insert gives `"full"`, a delete works, an insert after it works, the page says on the plugin's page that it has no room, and settings are still saved.
9. **No end:** an endless question gives `"too long"` after 5 to 6 seconds on the Mac, the next one is answered, and the plugin was not started again. The same with `"too much"`, for a sort and for an answer.
10. **Who may:** a plugin from a file with `database: true` keeps rows over a reload in Chromium and Firefox. One without the line gets an error that names it when it opens a database, in the browser, with Node and in the kit's function for tests. The player's list names the database, and an update that begins to ask is not started before the player agrees.
11. **The ways out stay shut:** `tests/browser/plugin-ways-out.test.mjs` passes in all three browsers with the new policy; only its case "WebAssembly from bytes" says another thing than before.
12. **The time** of `datetime('now')` is that of the kit's clock in a test.
13. **No package:** `package.json` files, `package-lock.json` and `rust/approved.toml` name none that they did not name before.
14. **The program** has at most 1.5 MB, and 0.6 compressed with brotli. A page without a plugin that asks does not load it.
15. **The example** in `docs/plugins.md` is run by a test.
16. **The measurements** of section 8 stand in the item, with the limits held or named as missed.
17. **From one moment:** in a hand-over of more than 1 MB a part that has not left yet, and one that has, are changed after the first piece. The reader's file is then the database of the moment of the copy, byte for byte, and after the next hand-over that of the later moment.
18. **A lost answer:** a hand-over is taken, and the kit gets an error in place of the answer. The next one is taken, and both changes are there. The same when it was not taken. When somebody else changed the file meanwhile, the database closes with `"over"`, and the file is as that one left it.
19. **The reader's program breaks** right after it took a hand-over: the plugin runs again and has the rows.
20. **Ended during the check:** a plugin that is turned off while its database is checked, and one whose 60 seconds are over, leave the file byte for byte as it was. Nothing of them was handed over. One whose time is over again and again stays off after the number that `End::Sent` has, its page says why, and turned on again by the player it starts anew.
21. **A slow start:** a plugin with a database that is ready after 30 seconds is not ended, and its page says from the third second on that it is still starting. One without a database is ended after 10 seconds as before.
22. **Room for one:** two plugins change their databases when there is room for one. One hand-over is taken. The other's `saved()` fails with `"full"`, its next change gives `"full"`, and its page says that it has no room. After `close()` and `open()` it has the rows of its last hand-over that was taken, and a deletion and an insert work, and its page says since when nothing was kept. When room comes instead, the changes are handed over by themselves.
23. **WebKit:** `keepsPluginsApart` says no there also when its look at the storage finds all of it shut.
24. **Broken text and links:** a store with a world that is no valid text is mended by the two statements of section 1. A row that refers to a missing one is taken, since foreign keys are off.
25. **Loops:** three runs in each browser, with a plain loop, one that writes, and one of long `memory.fill` calls, stand in the item before the policy changes. In Chromium and Firefox each has ended within 45 seconds. **Measured on 1 January 2027, and not met.** The same calls in JavaScript do not meet it either, so the criterion is to be changed or dropped with the choice in section 2. **Changed on 1 January 2027** (section 2, way A): in Chromium and Firefox no loop in WebAssembly goes on longer after its plugin's end than the worst in plain JavaScript does in the same browser.

## Risks

- **The clock for statements is the only thing that ends SQLite in WebKit.** A statement of LeafPeek's own that gets around it leaves a busy core until the tab closes. The Market Analyzer's statements are fixed, and its item tries them on a large store.
- **SQLite in C, inside the plugin's process.** A fault in it reaches no further than the plugin's worker and what it hands over. That the reader takes only a file with the right header says nothing of its pages.
- **WebKit is known by its name for itself.** A browser that describes itself falsely is taken for another one. One that says it is WebKit loses plugins from files. One that hides it is its user's own doing.
- **After a refused hand-over a plugin that does not look goes on without saving.** Its log and its page say so, as today when records are full.
- **Twice the memory** on a computer with little of it. 180 MB mean about 270 in the plugin and 180 in the reader (reckoned). Tried only on large computers so far.
- **A change to the tables of a large store** hands over much at once: a new index over 120 MB is some tens of MB, gathered in the reader beside the file. The plugin has its copy beside that. If memory does not suffice, the hand-over is refused with `"not saved"` and goes with the next one.
- **Numbers from a fast Mac.** Windows and the slowed browser are measured in the last steps, late. The step that joins the parts has a first look for that reason.
- **Two others plan at the same time,** the Progression Tracker and the Debugger. The plan names the shared files.

## Open questions for the owner

1. **May plugins from files have more than 5 MB for a database?** Suggested: no for now. It is one number (`EACH`), and nobody has asked yet.
2. **May strangers' plugins run WebAssembly outside Safari?** That follows from section 2, and is more than the trial proposed. **Nothing is assumed any more.** The assumed yes rested on loops that end, and they do not. But JavaScript, which every plugin has, goes on just as long in Chromium and Firefox. Section 2 has both ways side by side. **Assumed by the lead on 1 January 2027, until the owner answers: way A,** any plugin that asks, since way B protects nobody from this and costs a second frame. Step 6 builds way A. What a plugin that does not stop costs a player is an item of its own, `2027-01-01-a-plugin-from-a-file-that-does-not-stop-…`, and the official site waits for that one before it offers plugins from files.
3. **May `rust/kit-store` have `unsafe`?** **Answered by the owner on 1 January 2027: "It may, but I prefer it not to."** This question said that SQLite cannot be called without it, and that was wrong: `rusqlite` has safe functions for all that is needed. One place is left, the name of the one function that JavaScript calls, in `rust/kit-store/src/exports.rs` (section 3). Step 1 can begin.
