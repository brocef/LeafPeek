# Spec: the plugin kit has a database

31 December 2026. "Trial" means the numbers of the trial item (Apple M5 Max, Chromium 159, a made-up store of 121.9 MB). "Tried" means that it was asked of the trial's SQLite program in Node 24 on the same computer while this was written. What is assumed says so.

Changed on the same day after two reviews: sections 1, 2, 4, 5, 6 and 7, and criteria 7, 8, 10 and 17 to 25. Changed on 1 January 2027 after the loops were measured: section 2 has two ways and no choice, and open question 2 waits for an answer. Changed once more on that day after the owner's answer on `unsafe`: section 3 and open question 3. And after two reviews of that answer: sections 3, 4, 6, 7 and 8, criteria 26 to 28, and open question 4. And after two reviews of the built program: sections 1, 3, 4, 5, 6, 7 and 8, criteria 4, 26, 28 and 29, and open question 4. The rest is written for way A of section 2, which also says what way B changes.

**Decided by the owner on 1 January 2027, after the rest was written:** the file stays in the plugin's memory with LeafPeek's copy beside it, and old market records are summed up. So a year of the Market Analyzer has 10 to 14 MB, and some 14 MB is the usual size. 120 and 180 MB below are large ones, which the room still allows. The browser's private files wait until a plugin really needs them.

## Capability changes

`capabilities.yaml` has the list.

- **`plugins/write-one`:** a plugin can keep a database, in the browser and with Node, and use it in a test.
- **`plugins/load-from-file`:** a player reads before loading that a plugin keeps a database.
- **`host/isolation`:** a plugin that ends while it hands over changes leaves its database as it was. One with a database has 60 seconds to start, and its page says that it is still starting.
- **New word `plugin-database`.** The words for the manifest and the kit name it.

## Problem

- **A plugin has only small files:** 1 MB each, 5 MB together (`LARGEST` and `EACH` in `rust/host/src/plugins/room.rs:51-53`). The Market Analyzer's store would pass 100 MB in a year as it was first reckoned. Summed up it has 10 to 14.
- **A plugin cannot run SQLite.** The frame's policy allows no WebAssembly (`loads`, `tools/plugin-files.mjs:17`).
- **Handing over the whole file is dear.** After each change it takes 15 ms in the plugin and 16 in the reader, and moves 122 MB. Only the changed parts take 4 and 1 ms, and 0.13 MB (trial).

## Goals

1. A small interface for SQL, the same in the browser, with Node and in tests.
2. No silent wrong answer and no silent loss, with these exceptions, which are named:
   - Two contents of one part with the same checksum (section 3). Nobody notices that.
   - What had no room and was never taken is lost when the plugin or LeafPeek ends. The player reads of it on the plugin's page, however it ended.
   - What could not be handed over in the 2 seconds of a goodbye, for another reason than want of room, is lost too. Only the plugin's log says so, with the reason. Of an end without a goodbye, such as a closed tab, nobody says anything: then up to about a second of changes is missing (section 4).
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
| `change(sql, values?)` | one statement, all of it or nothing; gives `{ changed, last }`: how many rows, and after an `insert` the last new row's number (`null` when that is 0) |
| `run(sql)` | one or more statements without values, for the tables; all or none |
| `whole(does)` | all changes in the function, or none when it throws. It cannot be `async` or give a promise, which the types refuse too, nor stand within another |
| `saved()` | a promise, kept when the reader has all changes made before the call. **It does not say that the browser's storage has them** (section 4). It fails when they were refused |
| `size`, `most` | bytes now, and how many it may have |
| `close()` | a promise: hands over what is left, and closes. It closes also when that is refused, and then the promise fails |

**Answers come at once,** without a message. Only `open`, `saved` and `close` wait.

**An object for each row,** because it is easiest to read. 680,000 letters of answers took 1.9 ms so, 1.3 as a list for each row and 0.8 as one flat list (tried). Two columns with one name are refused.

**Everything else goes by `leafpeek.files`,** which is there: `list`, `move` (to put a damaged file aside) and `remove`. `write` and `append` refuse a name that ends in `.sqlite3`. `move` and `remove` refuse the database that is open. `move` gives a database only another name that ends in `.sqlite3`, and no other file such a name: the ending decides which room a file counts in (section 6).

**Values**

| | In | Out |
|---|---|---|
| numbers | a whole one up to `Number.MAX_SAFE_INTEGER` (2^53 - 1), above or below zero, as a whole number, and -0 as 0; others as `real` | the same; a `real` of any size |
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

**What SQL may not do:** `attach` and `vacuum`, making a virtual table of any module, a transaction of its own (`begin`; `whole` is there), and every `pragma` but `table_info`, `index_list`, `index_info`, `user_version`, `page_count`, `freelist_count` and `quick_check`. Reason: `pragma journal_mode = wal` was accepted, and then no statement worked any more (tried). The error names what is not allowed, and for a transaction `whole`.

**Temporary tables are allowed and never saved.** They are not in the file, so `saved()` says nothing of them, and they are gone when the database is closed or the plugin ends.

**What the kit sets by itself**

- **`foreign_keys` is off.** The SQLite of `rusqlite` has it on, and 0.4.0 turns it off (`rust/market/src/db.rs:227`). `references` in a table is a note and is not checked.
- **`temp_store` is not needed:** the program is built so that SQLite sorts in memory (the trial's says `TEMP_STORE=2`), and there is no second file to which it could write.
- **`busy_timeout` is not needed:** one connection has the database, so nobody else's lock is ever waited for.

**SQL's own clock** (`datetime('now')`) is the kit's clock, so a test decides the time.

**Errors** are a `DatabaseError` with a `kind`:

| `kind` | When | The database afterwards |
|---|---|---|
| `"damaged"` | it is no database, is cut off, a page is wrong, or a statement that made a table, view, index or trigger is no valid UTF-8 (section 5) | not opened; nothing was changed |
| `"journal"` | a journal lies beside it, or its header says WAL (section 5) | not opened; nothing was changed |
| `"not usable"` | SQLite here cannot use the file, though nothing shows that it is damaged: a newer format, or a table with a function that is not there (added 1 January 2027, after the review of step 5) | not opened; nothing was changed |
| `"full"` | a change has no room, or a hand-over was refused for want of room (section 6) | as before the change; after a refused hand-over see section 6 |
| `"not saved"` | only from `saved()` and `close()`: the reader could not take the changes, for instance for want of memory | goes on; the changes go with the next hand-over |
| `"too long"` | a statement took over 5 seconds | as before the statement |
| `"too much"` | too much memory, or an answer above 16 MB | as before the statement |
| `"refused"` | wrong SQL, a wrong value, something from the lists above, or no `database: true` in the manifest | as before the statement |
| `"over"` | it was closed, somebody else changed the file, or SQLite's program broke | no statement is taken any more |

**"As before the statement" holds for every statement.** By itself SQLite keeps what one with `or fail` had done before its error, and so do `raise(fail)` in a trigger and `on conflict fail` in a table. So each change stands within a transaction or savepoint of the kit's. `or rollback` and `raise(rollback)` also end a `whole` around them, and then nothing of it is kept.

An error within `whole` takes back the whole, unless the function catches it. **After `"full"`, `"too long"` and `"too much"` the whole is always taken back,** since SQLite may have ended the transaction by itself. Whatever the function then still asks for is refused: otherwise those changes would be kept one by one. A text in an error never holds a value that the plugin gave, as with the kit's other errors.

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
- **The database lies in this program's memory,** in the files that `rusqlite` brings for a browser. Which parts of 4,096 bytes the reader does not have yet is found by a checksum of each part, before each hand-over.
- **Each `open` makes a new copy of the program.** The old file goes with the old copy, and so does memory that a large sort once took: WebAssembly never gives back a part of it. But it goes only when the browser clears up, which nobody can ask for. So after a large change the whole plugin is started anew (section 6).

#### Almost without `unsafe`

The owner answered question 3 on 1 January 2027: "It may, but I prefer it not to." So each way was built as real WebAssembly and measured on that day. "Parts" are 4 KB. One visit more changes some 18 of them.

| How the changed parts are found | `unsafe` in our code | One hand-over, 118 MB | 194 MB | Memory, 118 MB | 194 MB |
|---|---|---|---|---|---|
| **pages through SQLite's own table `sqlite_dbpage`, a checksum for each part** (chosen) | none | 12 ms | 21 ms | 123 MB | 200 MB |
| a file layer of our own, by the safe traits of `rsqlite-vfs` | one call, which makes it known to SQLite | 0.04 ms | 0.05 ms | 123 MB | 199 MB |
| a file layer and all else written by hand, as in the trial | 56 lines | 0.06 ms | 0.03 ms | 122 MB | 198 MB |
| the file in one piece (`deserialize`, `serialize`), with a checksum for each part or a second copy | none | **out of memory** | **out of memory** | – | – |

Node 24 on the Mac, 30 hand-overs in a run. The chosen way: three runs, the middle one, load 5 to 7, with the checksum XXH64. The others: one run each, load 6 to 7.

**In browsers,** one run each with 30 hand-overs, with the trial's own checksum, which is some 2 ms quicker. In a worker, 118 MB: Chromium 12 ms, Firefox 13, WebKit 11. In Chromium slowed down four times 47.3 ms, and **50.2 at 95 of 100, so not within 50.** That one ran in the page and not in a worker, since the browser's setting slows no worker. All of them measure the look and the copy of the bytes, and not the whole way to the reader.

**Small and large.** With 0.95 MB, more or less what a small plugin has, 0.1 ms and 4.6 MB. The program has 1.28 MB, 0.37 compressed.

- **How it works.** SQLite is built with `-DSQLITE_ENABLE_DBPAGE_VTAB`. Then a table `sqlite_dbpage` has a row for each page. At opening the kit puts the file's pages in by `insert`, and opens the database anew. Before a hand-over it reads all pages by `select`, and compares a checksum of 64 bits for each part with the one that it has. SQLite's own tool `sqlite3_rsync` finds changed pages in the same manner.
- **The checksums describe what the reader has,** and not what was last looked at. So nothing has to be noted or sent again by a rule of its own.
  - **A look** gives the size and the numbers of the parts that the reader does not have, and keeps their new checksums aside.
  - **"Taken"** puts these in. **"Not taken"** drops them, and the next look finds the same parts again, as they are then.
  - **An error in the middle of a look** changes nothing, since nothing is put in before "taken". The memory that "taken" needs is asked for while looking, so "taken" cannot fail.
  - **While one look waits for its answer** there is no other.
- **No look while a transaction is open.** SQLite's table also shows pages that nobody has committed. The program asks SQLite itself (`is_autocommit`) and refuses, whatever the kit's JavaScript believes.
- **Each look begins by emptying SQLite's cache** (`sqlite3_db_release_memory`). SQLite does not write a page whose content nobody needs any more, such as one that a deletion has emptied, but its cache of 2 MB still has that content. So a look saw another content than `bytes` did after it, and the hand-over was refused though nothing had run in between: in 2 of 32 chosen cases. With the cache empty both see the file itself. It costs nothing that can be measured: with 180 MB on the Mac 17.7 to 18.5 ms at 95 of 100, and 18.8 to 19.2 before.
- **So the reader's file is SQLite's own in every byte, also in pages that are not used,** from the first change after opening on. Before that change a few bytes of the first page differ (below).
- **The bytes are fetched after the look,** in pieces of 1 MB at most, before anything else of the plugin runs. The program compares each part that it gives out with its new checksum. If something did change in between, that piece is refused and the hand-over does not take place.
- **On the Mac it keeps within the limit** of 50 ms in the plugin (section 8). It is dearer than a file layer by some 12 ms for each second in which something changed, with 118 MB.
  - It looks only after a statement that can change something, so an idle plugin costs nothing.
  - On a computer ten times slower it would be 0.1 to 0.2 seconds for each such second (reckoned). The Market Analyzer in Rust writes an open visit every 10 seconds, so there it would be one such pause in 10 seconds.
- **The checksum is XXH64** by Yann Collet, with 0 as its start: a published one of 64 bits, some 40 lines of safe Rust, and no package. Node has it too, inside its `zstd`, so a test can compare. With 118 MB a look takes 12 ms with it and 10.5 with the trial's own, with 194 MB 21 and 17.5. A name that others know is worth that.
- **What can go wrong: two contents with one checksum.** Then a changed part is not handed over, and nobody notices: the kept file is wrong in that part until it changes again. This is the exception in the goals.
  - If the checksums of changed parts fall like random numbers, it happens once in 2^64 changed parts. That is what such a checksum is made for, but nobody has proved it, and not for SQLite's pages either.
  - XXH64 is no protection against contents that are made to collide. A plugin that does so harms only its own records.
- **Nobody but the kit gets at the pages.**
  - SQLite's authorizer refuses `sqlite_dbpage` in a plugin's statement.
  - It is asked when a statement is made, and not each time that it runs. So only the kit's own statements are kept ready for the next time. A plugin's is made anew each time, and never gets one of the kit's, also not in the very same words. That costs some 2 millionths of a second for each question. It is needed for another reason too: a statement that was kept from before a change to its table gives the old names of the columns with the new values.
  - The authorizer refuses making a virtual table of any module. Otherwise `create virtual table mine using sqlite_dbpage` would read the pages under another name, and stay in the file (tried).
  - After opening, the setting `SQLITE_DBCONFIG_DEFENSIVE` refuses every write to the pages.
- **Opening alone changes a few bytes of the first page,** since SQLite counts its writes there. So the checksum of the first part is taken after opening, and those of all others from the file as it came. Until the first change the reader's file differs in these bytes, which mean nothing to SQLite's contents. The first change writes that page again, and so brings it along.
- **Why not in one piece:** SQLite takes twice the size when such a file has to grow, and needs the old piece until then. 118 MB came to more than the 384 that the program may have, and with 48 MB it took 195.
- **The number that decides:** above 100 ms at 95 of 100 on the Windows PC, for a look and its bytes with 180 MB, the file layer by `rsqlite-vfs` takes the place of this way. It is measured at the end of step 1, where the change costs one file. That file has some 120 lines and one `unsafe` call, was built and tried too, and nothing outside the package changes. **Measured on 1 January 2027: 33.0, 34.2 and 32.8 ms, so this way stays** (section 8).

**The one place that is left: `#[unsafe(no_mangle)]`** in `rust/kit-store/src/exports.rs`, on one function:

`pub extern "C" fn store(what: u32, bytes: usize) -> usize`

| `what` | It does | It answers |
|---|---|---|
| 0 | makes room for so many bytes | where the room is; 0 when there is no memory for it |
| 1 | tells where the last answer is | where |
| 2 | tells how long the last answer is | how many bytes |
| any other | that call, with what stands in the room | how it ended: 0 when all is well, or the number of its `kind` (below) |

| Call | What stands in the room | The answer |
|---|---|---|
| 3 begin | the file's size (0: a new database), and how large it may become | – |
| 4 pages | the next bytes of the file, whole pages, 1,048,576 at most | – |
| 5 open | – | – |
| 6 check | – | – (`quick_check`; what it found is the error) |
| 7 ask | the statement and its values | the columns' names and all values, as JSON |
| 8 change | the statement and its values | how many rows, and the last new row's number, as JSON |
| 9 run | the statements | – |
| 10, 11, 12 | – | – (`whole` begins, is committed, is taken back) |
| 13 may become | how large the database may become | – |
| 14 look | – | the size, how many parts, and their numbers. With none, nothing waits for "taken" |
| 15 parts | from which of them on, and how many, 256 at most | their bytes |
| 16 taken, 17 not taken | – | – |
| 18 size | – | the size now, and whether a transaction is open |

**How a call says that it failed.** The number that it gives is the `kind`: 1 `"refused"`, 2 `"full"`, 3 `"too long"`, 4 `"too much"`, 5 `"damaged"`, 6 `"over"`. The answer then has a sentence, or nothing when there was no memory for one. So "out of memory" can be said by every call and needs no memory itself.

**A call within a call** is refused. SQLite asks JavaScript for the time in the middle of a call, and a clock could ask the database something. It gets no room, no answer, and 1 from everything else, and the call around it goes on.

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

1. The kit looks when no `whole` is open (section 3), and the program refuses a look within a transaction. It gets the size and the numbers of the changed parts, and right after that their bytes, in pieces of 1 MB at most. Nothing else of the plugin runs meanwhile.
2. So what the reader gets is the database as it was at that moment, however many pieces it goes in and whatever the plugin does between them.
3. What changes from then on is found by the next look, also in a part that is in this hand-over and has not left yet. The next look comes after this hand-over was answered.
4. When the reader has taken it, the kit says "taken" to the program. When it was refused, "not taken". Then the next look finds the same parts again, as they are then, together with all that has changed since.
5. When fetching the bytes fails, the kit says "not taken" and sends nothing.

The copy costs memory for as long as it is on its way: usually some 0.13 MB, tens of MB after a new index, and as much as the database when all of it is new. The kit's JavaScript holds it. In SQLite's program there is never more of it than one piece.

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
| the number is that of its last hand-over, and the file still has the version that it had after it | it was taken: the kit says "taken" to the program, goes on from this version, and `saved()` is kept |
| the number is an earlier one, or there is none, and the file still has the version on which the kit rests | it was not taken: the kit says "not taken" to the program, and the next look finds the parts again |
| anything else | somebody else changed the file, and it must not be written over: the database closes with `"over"`, and the log says so |

3. **An answer that does not come at all** cannot be told from a late one, and the guard ends a plugin that asks for a second thing before the first is answered. So the kit waits, and makes no other look. An answer stays away for good only when the reader's program has broken. Then LeafPeek ends all plugins, goes on with the files that it has, and starts the plugins again (`anew`, `web/library/src/reader/reading.ts:292`). The plugin opens the file as the reader has it, with a version that holds there.

**After a fault in SQLite's program nothing more is handed over.** Its memory may be half written. So after any trap (the error with which WebAssembly ends a call for good), and after an error of JavaScript's own in the middle of a call, the kit never calls that copy of the program again. The program does not say by itself that it broke: it refuses each later call like one within a call. The plugin gets `"over"` and can open the file again.

**With Node** the whole file is written: to a new file, flushed to the disk, then renamed over the old one, as the kit writes its other files (`web/plugin-kit/src/files-on-disk.ts`).

- **What goes by itself:** a second after a change, at most every 5 seconds, and not before ten times the length of the last write has passed. `saved()` and `close()` do not wait for that, as in the browser: who awaits `saved()` wants to go on, and the plugin's end has 2 seconds.
- **Only the changed parts are written where the disk can copy a file without writing it** (built on 1 January 2027): the new file begins as such a copy of the old one. Elsewhere the whole of it is written.
- **The room** is that of section 6, as far as the plugin's own folder goes: 5 MB with its small files, and 180 MB for one of LeafPeek's own. What other plugins have is not counted there.
- Before each write, and once more right before the new file gets its name, it looks whether the file's size and time are still those it knows. If not, it writes nothing and closes with `"over"`.
- **Where the time alone is another one,** as after a backup or a virus scanner, the bytes decide (changed after the reviews of 1 January 2027). The kit keeps a checksum for each part of the file, and reads the file once to compare them. That takes some 50 ms more when a file of 120 MB is opened, and next to nothing at a write.
- **While a journal with something in it lies beside the file,** another SQLite is in the middle of a change. Then nothing is written and nothing decided: the changes stay, and it is tried again.
- **A full disk is `"not saved"` and not `"full"`.** No other change is refused for it: the limit of section 6 is LeafPeek's own, and a disk can have room again at any moment. All changes stay in the open database until then.
- **Each new file has a name of its own,** with the number of the program that writes it. So two runs on one folder never take each other's unfinished file. They can still lose changes of each other's, which the guide says: LeafPeek's own lock prevents two runs, and only some disks know none.
- It looks at the new file's size and time before it renames it. So after an error while renaming it knows its own file again, which is here what the number is in the browser.
- A journal of our own would save writes, but has to be right after every power cut, and Node is for who develops a plugin.

### 5. Opening

In this order. Nothing is written until all of it is right.

1. **Journals.** A file of that name with `-journal` or `-wal` at its end, and not empty: `"journal"`, with a sentence that the file alone may be half written, and that the program which wrote it puts that right, such as version 0.4.0. It says "may", since some programs leave their journal there after every change. So does a header that says WAL: SQLite cannot open it here (tried). Version 0.4.0 never wrote such a one, so its error names `pragma journal_mode = delete` in the program that made it.
2. **An empty file** counts as a new database, as in SQLite.
3. **The length.** SQLite does not see a page too many: with 4 KB of zeros at the end its check said "ok" (tried). So the kit compares the length with the header's number of pages, where the header says that this number is right.
4. **SQLite's `quick_check`,** each time, as 0.4.0 does (`rust/market/src/store/opening.rs:153`). It found a file cut off in a page and one without its last page (tried).
5. **The statements that made its tables, views, indexes and triggers** are valid UTF-8, for the names in them. `quick_check` does not look at that, and `rusqlite` ends the whole program at a column whose name is not. The program looks when it opens the file, and answers `"damaged"`. It looks at each statement as a whole, which is simpler than to take the names out. So a file with broken text in a comment, a default value or a trigger there is refused too, though it would do no harm. LeafPeek never made such a file. Broken text in rows is another matter: it can be found and mended (section 1). No statement of a plugin's can make such a name later, since a statement is valid text as a whole.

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
- The file does not become smaller by deleting. `vacuum` would need the file twice. Only a file from elsewhere that was made with `auto_vacuum = full` does: it shrinks with each deletion, and its hand-overs are then shorter than the reader's file. The kit makes none, and those of 0.4.0 are none (looked at).
- A database above the limit opens. It may not grow.

**"Full" before a change is only what was known then.** Another plugin, or LeafPeek itself, can use the room between a change and its hand-over. The change has succeeded by then, and the hand-over is refused. So that nobody misses it:

1. `saved()` fails with `"full"`, and so does `close()`. The log has a line also when the plugin does not look.
2. Every change after that gives `"full"` at once, a deletion too. The file in the plugin is larger than it may be, and deleting does not make it smaller (but for the files with `auto_vacuum` above, which are treated alike).
3. Reading goes on.
4. The page tells the player that the plugin has no room (`no_room`, as for its small files).
5. Every 10 seconds, and with each `saved()`, the kit asks whether there is room by now. If so, it hands over, and changes are taken again.
6. **The plugin's own way out** is `close()` and `open()`. It then has the database as the reader last took it, without the changes since. In that one it can delete, and use what that frees.
7. **The player is told what is missing.** When the kit opens a database again and changes were not handed over, it tells the reader, and the plugin's page says until the player has seen it: "There was no room. What came in after <time> was not kept." The time is that of the last hand-over that was taken. The log has the same line.

The guide for authors says so: who must know that something is kept waits for `saved()` and looks at its error.

**Why no room is set aside beforehand.** The reader would have to hold it for a plugin that may never use it, and give it back at each end. Two plugins that reach the limit within the same second are rare, and nothing that was taken is lost.

**Memory.** The file is held twice: in the plugin, where SQLite needs it, and in the reader, which saves it.

**The 45 MB for one plugin do not hold for a plugin with a large database,** and cannot. The owner set them on 31 December 2026 for plugins without one. The parent's spec has 400 MB for the plugin with the store (its section 12), a number that was chosen and not measured. Whether the owner agrees is question 4.

**Measured on 1 January 2027, with the plugin in a browser.** Whole Chromium 159 without a window, on the Mac, load 3 to 10, in MB of 1,048,576 bytes:

| | The plugin's process | LeafPeek's own process |
|---|---|---|
| no database | 30 to 32 | 68 |
| 1 MB of records | 44 | 77 to 79 |
| 120 MB, opened | 161 | 195 to 200 |
| 120 MB, after 10 visits more | 162 to 165 | 198 to 200 |
| 120 MB, every row changed, then started anew | 164 to 165 | 314 to 320 |
| the same once more, not started anew | 268 to 269 | 321 to 322 |

- **So 120 MB of records cost about 165 MB in the plugin,** and some 120 more in LeafPeek. That is less than the 186 reckoned below.
- **LeafPeek's program keeps what a large hand-over took.** The parts gather beside the file. After a change to every row it grew from 133 to 238 MB, and stays so until the page is loaded anew. The plugin's new start gives back the plugin's memory alone.
- **Measured here with 120 MB at most.** What stands below for 180 MB is reckoned. Step 7 has measured 179 MB since (section 8), and on the Mac alone.

**What was reckoned before that:**

| The database has | SQLite's program | The copy on its way, in JavaScript | The plugin's whole process | The reader's copy |
|---|---|---|---|---|
| 1 MB | 5 MB | 0.1 MB | 66 MB | 1 MB |
| 120 MB | 125 MB | 0.1 MB | 186 MB | 120 MB |
| 180 MB | 186 MB | 0.1 MB | 247 MB | 180 MB |
| 118 MB, after a new index on its largest table | 233 MB | 22 MB | 316 MB | 140 MB |
| 178 MB, all of it new in one change | 187 MB | 178 MB | 426 MB | 178 MB |
| 118 MB, every row changed at once | 243 MB | 116 MB | 420 MB | 118 MB |
| 175 MB, every row changed at once | 358 MB | 172 MB | 591 MB | 175 MB |
| the most that the first two columns can have with 180 MB | 403 MB | 180 MB | 644 MB (reckoned) | 180 MB |

- **Where the numbers come from.**
  - SQLite's program and the copy: measured in Node with the program of step 1 on 1 January 2027; the first three rows with the trial's, and 120 MB reckoned.
  - The process: 61 MB more than these two, which is what the first trial had beside SQLite (one run in Chromium). So that column is reckoned.
  - The reader's copy: the file's size. While a hand-over gathers there, its parts lie beside that.
  - For 1 and 120 MB the table above has what was measured. Section 8 has what step 7 measured, also for 179 MB.
- **With one visit at a time it is well below 400 MB. After a change to nearly all records it can be above, and stay so.**
  - The copy goes once the reader has taken it.
  - What SQLite's program once took stays as long as the plugin runs, since WebAssembly gives no memory back. So after every row of 175 MB has changed, 419 MB stay (358 and 61), and not 247. A large sort does the same, also with a small file.
  - **So LeafPeek starts such a plugin anew, once** (below). After that it has 247 again. Where that was done already, the 419 stay until the page is closed or the player turns the plugin off and on.
- **644 MB is no limit that anything enforces.** Only the 403 of SQLite's program is one. The 61 come from that one run.
- **For comparison:** the Rust version has 490 MB for its program alone.

#### Started anew after a large change

Decided on 1 January 2027: **the reader ends the plugin and starts it once more,** as when the player turns it off and on. Its worker ends, and its memory with it.

**Why not only the database.** This spec first had the kit open the database anew by itself. That was not sound. The file would have to come from the reader, in messages, while `ask` and `change` answer at once. Both programs would stand side by side for a while. And the old one's memory goes only when the browser clears up: in Node it was all still there after ten seconds.

**When.** All of this has to hold:

- the plugin has said that it is ready, so that nothing interrupts what it does to its tables at its start;
- the reader has taken every change;
- no `whole` is open;
- the plugin has changed nothing for 5 seconds. Else one that changes its tables in steps, and waits for `saved()` after each, would be ended between two of them, and its last step can be more than goes over at a goodbye (found in the review of step 6). A plugin that changes something more often than that is never started anew, and keeps the memory;
- SQLite's program has more than 100 MB beyond the file's size;
- the plugin has not been started anew for this reason before.

**Who tells whom**

1. **The kit tells the reader,** since only the kit knows how much SQLite's program has. It looks after each hand-over that was taken and after a statement, and once more after 5 seconds without a change. When that look itself fails, nothing comes of it. The message is one about files like `stands`: `{"type":"file","does":"start_anew","name":"scans.sqlite3"}`. So it passes the guard as it is.
2. **The reader notes it with the run and answers at once** whether it will. When the plugin was started anew before, the answer is no, and the kit does not ask again in this run.
3. **A hand-over that begins before the reader has acted takes the wish back.** The kit tells once more when that one was taken.
4. **At its next step,** which comes within about a second, the reader passes on the events that wait. It does so only with at most 100 messages on their way to the plugin (`MOST_WAITING`); with more it also leaves the new start for a later step, since the events that still wait would be lost with their subscription. Then it says goodbye to the plugin by the same way as when the player turns it off (`Running::let_end`), and subscribes at once to the events for the next run (`Running::listens`).
5. **The next run starts by itself** at the first step after the old one has ended: `ShutIn::ready` says no as long as one of that name still runs. So there are never two.

The page's part does not change. It gets the goodbye, the end and the start as it knows them, and removes the old frame with its workers.

**It is no crash.** The plugin stays on, and no setting is written. Nothing is counted in `blame.rs`, and the count "Started again" on its page does not go up. Both logs have a line: "started anew, to give back memory after a large change or question".

**What becomes of what was not saved.** The goodbye comes first. The plugin has its 2 seconds, in which its `end` runs and the kit hands over what has changed since. That is little, since everything was taken a moment before. What the plugin had only in its memory is gone, as at each end.

**What the player sees.** Nothing, or the plugin's page and card empty for a moment, as at its start: up to 2 seconds for the goodbye, and then the opening, 0.5 to 0.8 seconds with a large file on the Mac. After 3 seconds the page says that the plugin is still starting. What a page has handed to the plugin it gets again. A click in that moment is lost. A new version that changes its tables does so at its start, so the player is hardly disturbed.

**One from a file** keeps at most 5 MB, so only a large question brings it there. It is treated alike, with one difference that holds for each of its goodbyes: when it has not ended after 2 seconds and has to be ended, it rests for 45 seconds, and its page says so.

**At most once.** The reader remembers it beside the plugin's run (`Running`), also when the player turns the plugin off and on. So a plugin whose large question comes again and again is started anew once, and then keeps the memory. The count begins anew only where the reader itself makes that place anew: after a fault of LeafPeek's own, which happens a few times at most, and when the player loads another version of the plugin.

**A plugin that says it without reason** only ends itself, once.

**With Node** nothing is started anew. Whoever develops a plugin there can end it.

**Measured on 1 January 2027:** the browser gives the memory back at the worker's end. After a change to every row of 120 MB the plugin had 164 to 165 MB again, and without the new start 268.

#### One copy less in the reader

The reader could do without its copy if it only passed the parts on. Then a fault in the plugin would leave nobody with a whole file until the page is loaded again, and two ways of saving would exist. Not now.

### 7. A statement that does not end, and too much memory

- **5 seconds for each statement** of the plugin's, well below the 10 after which it counts as hanging. Only two things of the kit's own have no limit: the check at opening (section 5), and a look at the pages with the fetching of their bytes (section 3), which a limit could only break off and not make shorter. SQLite itself asks the clock while it works. With a limit of 50 ms a check ended after 51 and the making of an index after 158 (tried).
- **What the clock does not see** is a single step of SQLite's that takes long, such as a `like` with many `%` on a long text, or `instr` with two long texts. So a pattern has 100 letters at most, and a text 1 MB. `instr` has no such limit: with two texts within theirs one step took 50 seconds (tried in the review). What still slips through is a hang like any other: the plugin is ended and started again. *(Since 1 January 2027 one from a file is off at once.)*
- **384 MB for SQLite's program** (times 1,048,576, so 403 million bytes), fixed when it is built, in `rust/kit-store/build.rs` and for this program alone. A sort that needed more gave "out of memory", and the next question was answered (tried). Above that comes the browser's own limit, which ends every plugin at once.
- **Asking for memory can fail, and then the call fails and not the program.**
  - The program's own code asks with `try_reserve` wherever the size depends on the database, a statement or an answer. An ordinary `Vec` ends the whole program when it is refused.
  - Inside `rusqlite` there are small requests that cannot fail in that way, such as a copy of the statement's text. So SQLite gets a limit of its own (`hard_heap_limit`), and each call first asks whether 1 MB is to be had.
  - **How the 403 are shared:** 16.8 for that side and for answers, as much as the file may become, and the rest for SQLite, 33.6 at least. So a file never becomes larger than 352 MB, whatever the reader allows: with the whole memory full not even a deletion worked (tried in step 1).
  - With a file that may become 180 MB, SQLite has at most 206 MB for sorting and for taking back. It is less when the file was allowed more before: SQLite's limit can only be made lower, and is as at the start again once the plugin has closed the database and opened it again. A change that needs more gives `"too much"`.
  - That makes such an end unlikely and does not rule it out: memory can be there and lie in pieces. Then the plugin gets `"over"`, and what was not handed over is lost.
- **16 MB for one answer** (16,000,000 bytes). Without that limit an answer that was too large broke the program for good (tried). So the program counts while it writes the answer.
- **The guard's budget.** A plugin may hand over three times its room in 10 seconds (`TIMES_ITS_ROOM`, `web/library/src/reader/plugins/allowed.ts`). For a database its room is the database's. Each piece has to be answered before the next, so what waits between the two stays small.

### 8. What an author reads, and what is measured

**`docs/plugins.md`** gets a section "A database": the example above as a plugin in `examples/plugins/` that the tests run, the tables of values and errors, what is lost at an end, what `saved()` says and what not, what to do after `"full"`, that a database is opened while the plugin starts, how broken text is found, and three warnings: `?/2` with a whole number divides as whole numbers; deleting does not make the file smaller (but for a file from elsewhere with `auto_vacuum = full`); a question for each row is slower than one for all.

**Measured,** with the computer, its load and the date:

| | Chromium | Firefox | WebKit | Node | Windows PC |
|---|---|---|---|---|---|
| opening 14, 120 and 179 MB | yes | yes | yes | yes | Chrome |
| a hand-over, and how long the reader stands still for it | yes | yes | yes | writing the file | Chrome |
| memory of plugin and reader together | yes | no | no | yes | Chrome |
| a slowed processor (the browser's own setting, 4 times) | yes | no | no | no | no |

Limits: opening 120 MB within 2 seconds; a hand-over of one visit in 120 MB within 50 ms in the plugin and 20 in the reader (95 of 100); the plugin's process below 400 MB with one visit at a time (question 4); what it takes after the large changes of section 6, and has after it was started anew, is written down beside it. They hold for the Mac. The other numbers are written down.

**Measured on 1 January 2027** by `tests/browser/measure/database.mjs`, on an Apple M5 Max, three runs each, the load 2.4 to 4.0 before each, the smallest and the largest. MB of memory have 1,048,576 bytes. Windows stands below the table.

| | Limit | 14 MB, a year of summed up records | 120 MB | 179 MB |
|---|---|---|---|---|
| opening, Chromium | 2,000 ms | 41 to 42 | 198 to 199 | 280 to 286 |
| opening, Firefox | 2,000 ms | 40 to 41 | 295 to 313 | 440 to 462 |
| opening, WebKit | 2,000 ms | 31 to 34 | 181 to 188 | 244 to 254 |
| opening, Node | 2,000 ms | 43 to 45 | 221 to 225 | 323 to 325 |
| opening, Chromium slowed four times, SQLite's part | 20 s | 126 to 159 | 629 to 689 | 908 to 952 |
| one visit handed over, 95 of 100, Chromium | 50 ms | 1.7 to 1.8 | 11.9 to 12.1 | 17.4 to 18.0 |
| the same, Firefox | 50 ms | 2 to 3 | 13 | 19 to 20 |
| the same, WebKit | 50 ms | 2 | 12 | 17 to 18 |
| the same, slowed, without the way to the reader | none | 6.3 to 6.5 | 47.4 to 49.0 | 70.7 to 73.0 |
| one visit written to the disk, the longest of 10, Node | none | 19 to 20 | 83 to 88 | 118 to 135 |
| the reader stands still for a visit, 95 of 100, Chromium | 20 ms | 0.3 | 0.3 | 0.3 |
| the same, Firefox and WebKit, whose clocks count whole ms | 20 ms | 1 to 2 | 0 to 1 | 1 |
| every row changed, Chromium | none | 21 | 261 to 279 | 434 to 439 |
| these changes handed over, Chromium | none | 11 | 119 to 129 | 200 to 205 |
| memory of the plugin after 100 visits, Chromium | 400 MB | 63 | 164 | 220 |
| the same after a change of every row | none | 73 to 74 | 279 | 393 |
| the same after its new start | none | no new start | 163 to 164 | 220 |
| memory of the page with the reader, after 100 visits | none | 73 to 74 | 176 to 177 | 235 to 236 |
| the same after a change of every row | none | 95 to 96 | 430 to 433 | 619 |
| the same after the plugin's new start | none | no new start | 303 to 305 | 422 |
| memory of the plugin with Node, after 10 visits | 400 MB | 144 to 145 | 350 | **463 to 464, above** |
| of it in use | none | 27 | 128 | 186 |

- **Every limit is held but one:** with Node and 179 MB the system counts 464 MB for the plugin's program, where 400 was the limit. Node uses 186 of them. The rest it has given back after reading the file, and the system has not taken it yet, since nobody wanted it. With 120 MB it is within the limit. Only who develops a plugin runs it so.
- **Node's rows were measured anew on 2 January 2027,** after the mending that the reviews asked for, with a load of 3.8 to 3.9. The checksums by which the kit knows a file again take some 50 ms at the opening of 120 MB. "In use" had counted memory that Node only held ready.
- **With 14 MB, the usual size, nothing comes near a limit.**
- **The browser gives the memory back when the plugin is started anew** (section 6): from 279 to 164 MB, and from 393 to 220.
- **LeafPeek's own program keeps what a change of every row took,** until the page is loaded anew: 303 to 305 MB in place of 176 with 120 MB.
- **On a slowed processor** the look for one visit with 120 MB takes up to 49 ms, all in the plugin's own worker.

**On Windows, the same day:** Ryzen 7 9800X3D, Edge without a window, Node 24.24.0, three runs.

| | Limit | 14 MB | 120 MB | 179 MB |
|---|---|---|---|---|
| opening, Edge | 2,000 ms | 60 to 69 | 308 to 332 | 444 to 454 |
| opening, Node | 2,000 ms | 65 to 69 | 317 | 464 to 495 |
| one visit handed over, 95 of 100, Edge | 50 ms | 2.5 | 15.2 to 15.9 | 22.1 to 22.8 |
| the same, slowed four times, without the way to the reader | none | 8.7 to 8.9 | 73 to 74 | 109 to 111 |
| the reader stands still for a visit, 95 of 100, Edge | 20 ms | 0.3 | 0.3 to 0.4 | 0.3 to 0.4 |
| memory of the plugin after 100 visits, Edge | 400 MB | 61 to 64 | 162 to 165 | 220 to 222 |
| memory of the page with the reader, after 100 visits | none | 76 to 78 | 179 to 182 | 238 to 241 |
| the same after a change of every row, and the plugin's new start | none | no new start | 432 to 443 | 622 to 624 |
| memory of the plugin with Node, after 10 visits | 400 MB | 74 to 75 | 178 | 235 |

- **Every limit is held there.** Right after the opening Node's program has 404 to 405 MB with 179, and 235 once visits were written.
- **LeafPeek's page keeps more there than on the Mac** after a change of every row, until it is loaded anew.

**One number decides before that,** at the end of step 1: a look with its bytes for one visit more in 180 MB, on the Windows PC, 100 hand-overs in Node 24, which has Chrome's engine. Above 100 ms at 95 of 100 the file layer takes the place of the checksums (section 3). Step 6 looks at it once more in Chrome there.

**It was measured on 1 January 2027, and the way stays.** Windows, AMD Ryzen 7 9800X3D, Node 24.24.0, program 84f23001e8b8, 180 MB, three runs:

| | | | |
|---|---|---|---|
| a look with its bytes, 95 of 100 | 33.0 ms | 34.2 ms | 32.8 ms |
| the middle | 28.8 ms | 29.5 ms | 29.1 ms |
| opening | 157 ms | 148 ms | 149 ms |
| the check | 246 ms | 209 ms | 212 ms |
| the look after a new index | 43.7 ms | 42.9 ms | 48.4 ms |

SQLite's program had 190 MB, and 352 after the new index.

- **That was before each look emptied SQLite's cache** (section 3). On the Mac that made no look slower. On Windows it was not measured again.
- **It is a fast computer.** So step 7 also measures in a slowed browser.

**What the slowed browser can show.** The browser's setting slows the page and not its workers, so there the page itself does the work. That says how long the work takes on a slower processor, and not how the plugin's worker feels it.

An opening above 5 seconds anywhere is a finding for the lead. So is one above 20 seconds in the slowed browser, a third of the time to start.

"WebKit" is Playwright's, not Safari. Safari itself opens a window, so it is the owner's to try.

## Acceptance criteria

1. **The store of 0.4.0** in `tests/from_0_4_0/` opens in Chromium, Firefox, WebKit and Node, and each table gives the same rows as Node's own `node:sqlite`.
2. **The same cases in every place.** One file of cases (statement, values, answer or `kind`) is run in Chromium, Firefox, WebKit and Node, with the same outcome. It has every line of the two tables in section 1. **Made exact on 1 January 2027, after the review:** no case is left out in any browser. Four things a plugin cannot bring about by itself there, so the test does them for it, and what comes of them is LeafPeek's own doing:
   - Files that are damaged, have a journal or are not usable lie in the browser's storage before LeafPeek starts, since the kit writes no file whose name ends in `.sqlite3`. So does a large file that leaves 200,000 bytes of room, since LeafPeek's own plugins have 180 MB.
   - Somebody else's change is a message to LeafPeek that goes past the kit. It changes `user_version` and is not a text, since LeafPeek takes no file that does not begin like a database.
   - A hand-over that does not arrive is held back between the kit and LeafPeek.
   - SQLite's program breaks by an error that the test throws in its place. With Node it is an error in the clock. No statement is known that breaks it.
   - **One clause is not in the file of cases:** `"refused"` for want of `database: true`, since the plugin that plays the cases has that line. Another plugin without it is tried in each of the three browsers and with Node.
3. **Ended in the middle:** a worker ended after the first of several pieces leaves the file byte for byte as it was; ended after the last, the new one. Both open. (The parent's criterion 18.)
4. **Random changes:** after each of 200 random changes from a fixed seed, and after a reload of the page, the reader's file and the one in the browser's storage equal SQLite's own, byte for byte and also in pages that are not used. The first of the changes comes before the first comparison, since opening alone changes a few bytes of the first page (section 3).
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
26. **Refused, and then something else changes:** a hand-over is refused, then a change in another part is taken. The reader's file equals SQLite's own, byte for byte. The same when the file became shorter after the refusal, and when two hand-overs in a row were refused.
27. **Nothing uncommitted:** a look while a transaction is open is refused, and after a rollback nothing is handed over.
28. **The number that decides** (section 8) is measured on the Windows PC before step 5 rests on step 1. **Met on 1 January 2027:** 34.2 ms at most, with a limit of 100.
29. **Started anew:** after a change or a question that leaves SQLite's program more than 100 MB beyond the file's size, the plugin is ended and runs again by itself, and has all its rows. A row that it changed between its word and the goodbye is there too, as far as the 2 seconds of the goodbye suffice (Risks). It stays on, its page shows no problem and no "Started again", and its log has the line. It does not happen before the plugin is ready, while changes wait to be taken, or a second time.

## Risks

- **The clock for statements is the only thing that ends SQLite in WebKit.** A statement of LeafPeek's own that gets around it leaves a busy core until the tab closes. The Market Analyzer's statements are fixed, and its item tries them on a large store.
- **SQLite in C, inside the plugin's process.** A fault in it reaches no further than the plugin's worker and what it hands over. That the reader takes only a file with the right header says nothing of its pages.
- **WebKit is known by its name for itself.** A browser that describes itself falsely is taken for another one. One that says it is WebKit loses plugins from files. One that hides it is its user's own doing.
- **After a refused hand-over a plugin that does not look goes on without saving.** Its log and its page say so, as today when records are full.
- **Twice the memory** on a computer with little of it. 120 MB of records take about 165 in the plugin and 120 in the reader (measured). 180 MB mean about 247 and 180 (reckoned, section 6), and some 590 in the plugin when every row changes at once, of which some 420 stay until the plugin is started anew (section 6). Tried only on large computers so far.
- **A change to the tables of a large store** hands over much at once: a new index over 120 MB is some tens of MB, gathered in the reader beside the file. The plugin has its copy beside that. If memory does not suffice, the hand-over is refused with `"not saved"` and goes with the next one.
- **A large change in the very moment before a plugin is started anew** (section 6) may not go over within the 2 seconds of the goodbye. Then it is lost, as when the player turns the plugin off in that moment. It would have to come at the end of 5 seconds in which the plugin changed nothing, and after its start. The guide says that large changes to the tables belong to the start.
- **Numbers from a fast Mac.** The one that decides on the way in section 3 is measured on Windows at the end of step 1. All others from Windows and the slowed browser come in the last steps, late, and the step that joins the parts has a first look for that reason.
- **A checksum can miss a change** (section 3). Nothing would notice it.
- **Two others plan at the same time,** the Progression Tracker and the Debugger. The plan names the shared files.

## Open questions for the owner

1. **May plugins from files have more than 5 MB for a database?** Suggested: no for now. It is one number (`EACH`), and nobody has asked yet.
2. **May strangers' plugins run WebAssembly outside Safari?** That follows from section 2, and is more than the trial proposed. **Nothing is assumed any more.** The assumed yes rested on loops that end, and they do not. But JavaScript, which every plugin has, goes on just as long in Chromium and Firefox. Section 2 has both ways side by side. **Assumed by the lead on 1 January 2027, until the owner answers: way A,** any plugin that asks, since way B protects nobody from this and costs a second frame. Step 6 builds way A. What a plugin that does not stop costs a player is an item of its own, `2027-01-01-a-plugin-from-a-file-that-does-not-stop-…`, and the official site waits for that one before it offers plugins from files.
   - **The owner's answer on 1 January 2027, on who may have a database:** any plugin may, and each uses its own data alone. It reaches no other plugin's, unless that was granted explicitly; the way to grant it is an item of its own for later (`2027-01-01-a-plugin-uses-another-plugin-s-data-only-where-the-player-has-allowed-it`). Here that is held by a database of its own for each plugin, which is stricter than a table of its own.
3. **May `rust/kit-store` have `unsafe`?** **Answered by the owner on 1 January 2027: "It may, but I prefer it not to."** This question said that SQLite cannot be called without it, and that was wrong: `rusqlite` has safe functions for all that is needed. One place is left, the name of the one function that JavaScript calls, in `rust/kit-store/src/exports.rs` (section 3). Step 1 can begin.
4. **May a plugin with a large database take up to 400 MB in normal play, and about 600 for a moment when nearly all records change?** (14.1 in the owner's list.) The 45 MB of 31 December 2026 cannot hold for it: SQLite needs the whole file in memory (section 6).
   - **In normal play,** with one visit at a time: 161 to 165 MB with 120 MB of records, and 44 with 1 MB (measured in Chromium on the Mac, section 6). LeafPeek's own process has the records once more, some 120 MB. With 180 MB of records it is not measured, and about 247 by reckoning.
   - **When nearly all records change at once,** such as with a new version that changes the tables: 591 MB with 175 MB of records. Afterwards LeafPeek starts the plugin anew, and it is at 247 again. That happens once in a visit. After a second such change about 420 stay until the page is closed. These numbers are reckoned, with 61 MB beside SQLite from one run.
   - **The same with 120 MB of records, measured:** 164 to 165 after the new start, and 268 after a second such change. LeafPeek's own process grows from about 200 to 314 to 322 MB, and that stays until the page is loaded anew.
   - **Answered on 1 January 2027: it goes into use as it is built,** and old records are summed up. So these sizes are for a store that is not summed up, and the change-over waits for nothing here.
