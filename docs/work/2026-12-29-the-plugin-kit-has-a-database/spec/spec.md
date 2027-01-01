# Spec: the plugin kit has a database

31 December 2026. "Trial" means the numbers of the trial item (Apple M5 Max, Chromium 159, a made-up store of 121.9 MB). "Tried" means that it was asked of the trial's SQLite program in Node 24 on the same computer while this was written. What is assumed says so.

## Capability changes

`capabilities.yaml` has the list.

- **`plugins/write-one`:** a plugin can keep a database, in the browser and with Node, and use it in a test.
- **`plugins/load-from-file`:** a player reads before loading that a plugin keeps a database.
- **`host/isolation`:** a plugin that ends while it hands over changes leaves its database as it was.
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
| `saved()` | a promise, kept when the reader has all changes so far |
| `size`, `most` | bytes now, and how many it may have |
| `close()` | a promise: hands over what is left, and closes |

**Answers come at once,** without a message. Only `open`, `saved` and `close` wait.

**An object for each row,** because it is easiest to read. 680,000 letters of answers took 1.9 ms so, 1.3 as a list for each row and 0.8 as one flat list (tried). Two columns with one name are refused.

**Everything else goes by `leafpeek.files`,** which is there: `list`, `move` (to put a damaged file aside) and `remove`. `write` and `append` refuse a name that ends in `.sqlite3`. `move` and `remove` refuse the database that is open.

**Values**

| | In | Out |
|---|---|---|
| numbers | a whole one up to 2^53 as a whole number, others as `real` | the same |
| text, `null` | yes | yes |
| `true`, `false` | as 1 and 0 | as 1 and 0 |
| whole numbers beyond 2^53, NaN, infinity, bytes, `bigint`, text that is no valid UTF-8 | an error | an error |

The trial's program gave four of these wrongly without a word (tried): bytes as `null`, 2^53 + 1 as 2^53, broken text with replacement signs, and of two statements only the first ran. Infinity broke the answer.

**What SQL may not do:** `attach` and `vacuum`, a transaction of its own (`begin`; `whole` is there), and every `pragma` but `table_info`, `index_list`, `index_info`, `user_version`, `page_count`, `freelist_count` and `quick_check`. Reason: `pragma journal_mode = wal` was accepted, and then no statement worked any more (tried).

**SQL's own clock** (`datetime('now')`) is the kit's clock, so a test decides the time.

**Errors** are a `DatabaseError` with a `kind`:

| `kind` | When | The database afterwards |
|---|---|---|
| `"damaged"` | it is no database, is cut off, or a page is wrong | not opened; nothing was changed |
| `"journal"` | a journal lies beside it (section 5) | not opened; nothing was changed |
| `"full"` | a change has no room (section 6) | as before the change |
| `"too long"` | a statement took over 5 seconds | as before the statement |
| `"too much"` | too much memory, or an answer above 16 MB | as before the statement |
| `"refused"` | wrong SQL, a wrong value, something from the lists above | as before the statement |
| `"over"` | it was closed, or SQLite's program broke | no statement is taken any more |

An error within `whole` takes back the whole, unless the function catches it. **After `"full"`, `"too long"` and `"too much"` the whole is always taken back,** since SQLite may have ended the transaction by itself. A text in an error never holds a value that the plugin gave, as with the kit's other errors.

### 2. Who may have one

**Measured for this decision,** 31 December 2026: a worker in a plugin's frame ran an endless loop, and the frame was removed. Load below 5; one run each.

| | WebAssembly after the frame is gone |
|---|---|
| Chromium 159, with and without windows | ends within 4 seconds |
| Firefox (Playwright's) | ends at once |
| WebKit (Playwright's) | still one full core after 48 seconds, when the look ended |

So the danger is in WebKit alone. Chromium and Firefox treat such a loop like one in JavaScript.

| Way | What it costs a player | What it costs an author |
|---|---|---|
| **LeafPeek's own alone** | no stand-in for the Market Analyzer | no database; and LeafPeek's own plugins would have something that others cannot get, against the parent's section 9 |
| **Any plugin that asks; policy with the word for all frames** (proposed) | nothing new in WebKit, where strangers' plugins are not loaded | one line in the manifest |
| The same, with a second frame file for those that ask | the same | the same; and everybody with a page of their own adds a second address to its policy |
| Any, but none in WebKit | no Market Analyzer in Safari | another case to handle |
| SQLite in a worker apart | nothing; but the frame, and so its policy, is the same | each question waits for a message. The Market Analyzer asks while it draws, and drawing cannot wait |
| SQLite turned into JavaScript | slower (assumed: several times) | none; but it needs a tool from outside |

**Proposed: any plugin whose manifest says `database: true`.** The frame's policy gets `'wasm-unsafe-eval'` again, for all plugins.

- **Why not a second frame.** It would keep nobody out: a hostile plugin writes the line in its manifest. Its cost is real, in the site, in the library and for every page's author.
- **WebKit: strangers' plugins are not loaded there** (`keepsPluginsApart`, `web/library/src/reader/plugins/keeps-apart.ts`). LeafPeek's own run there, and their only WebAssembly is the kit's SQLite. It ends each statement by time (section 7).
- **What is left open by that.** `keepsPluginsApart` asks about storage and not about loops. Should a new WebKit keep storage apart, strangers' plugins would be loaded there by themselves, loops and all. So `tests/browser/plugin-apart.test.mjs`, which fails on that day already, says at that place what has to be measured first.
- **A plugin does not find the name `WebAssembly`,** like every name that the kit does not promise (`web/plugin-kit/src/shut-in/take-away.ts`). That keeps honest plugins from leaning on it. It is no protection.
- **A player reads it before loading:** "Keeps a database, in the room that every plugin from a file has". It is a word of the list that the player agrees to, `database`, so an update that begins to ask for it asks the player again.

### 3. The program, and where it runs

- **`rust/kit-store`** is SQLite with a thin layer, from `rusqlite`, built for WebAssembly alone as `plugin-store.wasm`. The trial's has 1.22 MB, 0.45 compressed.
- **It needs `unsafe`,** for the calls from JavaScript and for SQLite's file layer. So it joins the packages that may have it, in `AGENTS.md` and `rust/dev/tests/repository/rules.rs`. Each use says why it is sound.
- **In the browser** it lies beside the plugins' other files. The reader loads it only for a plugin that asks, and hands it over as bytes. The plugin's worker makes the program.
- **With Node** the same file, read from `web/plugin-kit/built/`. It is built and not committed, like `leafpeek.wasm`, since another Clang gives other bytes. Where it is missing, `open` says which command makes it.
- **The database lies in this program's memory.** SQLite reads and writes it through a file layer that notes each 4 KB part that gets other bytes.

### 4. Saving

**In one sentence:** the kit hands over the changed parts, the reader puts them in at once or not at all, and the browser's storage takes those same parts.

1. **When.** Within a second after a change, and once a second at most while changes go on. At the plugin's end the last one goes within the 2 seconds that it has. Never in the middle of a `whole`.
2. **What.** A text with the file's name, its new size, the numbers of the parts and **the version on which it rests**; then the bytes, in pieces of 1 MB at most. The next piece goes when the one before is answered, so never more than 1 MB is on its way.
3. **The version** is the number that the reader's folder gives a file with each change (`Pieces::version`, `rust/files/src/memory/pieces.rs:65`). The kit gets it with the file it reads, and anew with each answer. "None" stands for a file that is not there.
4. **The reader gathers the pieces beside the file.** With the last one it looks at everything first:
   - the name, and the room for the new size;
   - that the version is still the file's;
   - that each part's number is within the file, comes once, and that no new part is missing;
   - the first 16 bytes, the size of a page, and that the number of pages in the header fits the length.
5. **Then it puts them in, in one step,** under the lock of the folder. A part with the same bytes keeps its old number.
6. **The browser's storage** asks the folder which parts changed since its last save, as today (`changed_since`, `rust/files/src/memory.rs:190`). It gets just these. So nothing is compared a second time over the whole file.

**What an end in the middle leaves**

| When | What is there |
|---|---|
| before the last piece came | the file as it was; the pieces are dropped |
| after the last piece | the new file |
| the page closes before the storage has saved | the state of the last save, whole: each save is one transaction (built already) |

Lost are at most the changes of the last second, and with a page that closes those since the storage's last save.

**When the reader refuses,** the parts stay noted and go with the next hand-over. When the version is another one, the database closes with `"over"`, and a line in the log says so: somebody else changed the file, and it must not be written over.

**After a fault in SQLite's program nothing more is handed over.** Its memory may be half written. The plugin gets `"over"` and can open the file again.

**With Node** the whole file is written: to a new file, flushed to the disk, then renamed over the old one, as the kit writes its other files (`web/plugin-kit/src/files-on-disk.ts`). At most every 5 seconds, and not before ten times the length of the last write has passed. Before each write it looks whether the file's size and time are still those it knows. If not, it writes nothing and closes with `"over"`. A journal of our own would save writes, but has to be right after every power cut, and Node is for who develops a plugin.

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

**A slow computer.** A plugin has 10 seconds to start (`rust/web/src/shut_in.rs:51`). One ten times slower would need 5 seconds here and 8 with 180 MB. So the check has 4 seconds: when they are over, the database opens without a full check, and a line in the log says so. A wrong page then shows when it is read, as `"damaged"`.

**A damaged file is never written over:** it is not opened, so nothing is handed over, and a hand-over for a new database is refused where a file is (section 4). The plugin can `move` it aside and begin anew, as 0.4.0 does.

**Files of 0.4.0** need no change: same name, same folder, same format. The one in `tests/from_0_4_0/` opened, with pages of 4,096 bytes and no WAL (tried). An older LeafPeek can read what this one writes, so `KEPT_FORMAT` stays.

### 6. Room

- **LeafPeek's own plugins:** the row of 180 MB for databases that exists (`rust/host/src/plugins/room.rs:64`). They no longer count in the 5 MB of small files, nor against the 1 MB for one file.
- **Plugins from files:** their database counts within their 5 MB, and within the 50 MB of all of them. More would take room from other plugins that a player loaded; who needs more can ask (open question 1).
- **A file that was put aside counts too.** With a damaged file of 120 MB, 60 are left for the new one until it is removed.

**At the limit.** Each answer of the reader says how large the database may become, and the kit sets that as SQLite's own limit. So:

- A change that does not fit fails with `"full"` and is taken back whole.
- Reading goes on, and so does deleting. Room that deleting frees is used again (tried: insert refused, 300 visits deleted, insert taken).
- The file does not become smaller by deleting. `vacuum` would need the file twice.
- The player is told by what is there: the kit says it to the reader, and the page shows that the plugin's records are full (`web/library/src/read/held-back.ts`).
- A database above the limit opens. It may not grow.

**Memory.** The file is held twice: in the plugin, where SQLite needs it, and in the reader, which saves it.

| With 121.9 MB (trial) | |
|---|---|
| the plugin's process, SQLite's 153 MB in it | 214 MB |
| the reader's copy | 122 MB (reckoned) |
| the Rust version, for comparison | 490 MB for its program alone |

The reader could do without its copy if it only passed the parts on. Then a fault in the plugin would leave nobody with a whole file until the page is loaded again, and two ways of saving would exist. Not now.

### 7. A statement that does not end, and too much memory

- **5 seconds for each statement,** well below the 10 after which a plugin counts as hanging. SQLite itself asks the clock while it works. With a limit of 50 ms a check ended after 51 and the making of an index after 158 (tried).
- **What the clock does not see** is a single step of SQLite's that takes long, such as a `like` with many `%` on a long text. So a pattern has 100 letters at most, and a text 1 MB. What still slips through is a hang like any other: the plugin is ended and started again.
- **384 MB for SQLite's program,** fixed when it is built. A sort that needed more gave "out of memory", and the next question was answered (tried). Above that comes the browser's own limit, which ends every plugin at once.
- **16 MB for one answer.** Without that limit an answer that was too large broke the program for good (tried). So the layer counts while it writes the answer.
- **The guard's budget.** A plugin may hand over three times its room in 10 seconds (`TIMES_ITS_ROOM`, `web/library/src/reader/plugins/allowed.ts`). For a database its room is the database's. Each piece has to be answered before the next, so what waits in the reader stays small.

### 8. What an author reads, and what is measured

**`docs/plugins.md`** gets a section "A database": the example above as a plugin in `examples/plugins/` that the tests run, the tables of values and errors, what is lost at an end, and three warnings: `?/2` with a whole number divides as whole numbers; deleting does not make the file smaller; a question for each row is slower than one for all.

**Measured,** with the computer, its load and the date:

| | Chromium | Firefox | WebKit | Node | Windows PC |
|---|---|---|---|---|---|
| opening 120 and 180 MB | yes | yes | yes | yes | Chrome |
| a hand-over, and how long the reader stands still for it | yes | yes | yes | writing the file | Chrome |
| memory of plugin and reader together | yes | no | no | yes | Chrome |
| a slowed processor (the browser's own setting, 4 times) | yes | no | no | no | no |

Limits: opening 120 MB within 2 seconds; a hand-over of one visit within 50 ms in the plugin and 20 in the reader (95 of 100); the plugin's process below 400 MB. They hold for the Mac. The other numbers are written down. An opening above 5 seconds anywhere is a finding for the lead.

"WebKit" is Playwright's, not Safari. Safari itself opens a window, so it is the owner's to try.

## Acceptance criteria

1. **The store of 0.4.0** in `tests/from_0_4_0/` opens in Chromium, Firefox, WebKit and Node, and each table gives the same rows as Node's own `node:sqlite`.
2. **The same cases in every place.** One file of cases (statement, values, answer or `kind`) is run in Chromium, Firefox, WebKit and Node, with the same outcome. It has every line of the two tables in section 1.
3. **Ended in the middle:** a worker ended after the first of several pieces leaves the file byte for byte as it was; ended after the last, the new one. Both open. (The parent's criterion 18.)
4. **Random changes:** after each of 200 random changes from a fixed seed, and after a reload of the page, the reader's file and the one in the browser's storage equal SQLite's own, byte for byte.
5. **Only what changed is saved:** one visit more in a store of 120 MB writes less than 1 MB to the browser's storage.
6. **Not written over:** a text file, one cut off in a page, one without its last page, one with a page too many, one with a journal and one with WAL in its header are each refused with their `kind`, and are byte for byte the same after the plugin has ended.
7. **Refused hand-overs** change nothing: another version, a part twice, a part beyond the end, a missing new part, a wrong first line, a wrong number of pages, more bytes than announced.
8. **Full:** at the limit an insert gives `"full"`, a delete works, an insert after it works, the page names the plugin, and settings are still saved.
9. **No end:** an endless question gives `"too long"` after 5 to 6 seconds on the Mac, the next one is answered, and the plugin was not started again. The same with `"too much"`, for a sort and for an answer.
10. **Who may:** a plugin from a file with `database: true` keeps rows over a reload in Chromium and Firefox. One without the line gets an error that names it. The player's list names the database, and an update that begins to ask is not started before the player agrees.
11. **The ways out stay shut:** `tests/browser/plugin-ways-out.test.mjs` passes in all three browsers with the new policy; only its case "WebAssembly from bytes" says another thing than before.
12. **The time** of `datetime('now')` is that of the kit's clock in a test.
13. **No package:** `package.json` files, `package-lock.json` and `rust/approved.toml` name none that they did not name before.
14. **The program** has at most 1.5 MB, and 0.6 compressed with brotli. A page without a plugin that asks does not load it.
15. **The example** in `docs/plugins.md` is run by a test.
16. **The measurements** of section 8 stand in the item, with the limits held or named as missed.

## Risks

- **The clock for statements is the only thing that ends SQLite in WebKit.** A statement of LeafPeek's own that gets around it leaves a busy core until the tab closes. The Market Analyzer's statements are fixed, and its item tries them on a large store.
- **SQLite in C, inside the plugin's process.** A fault in it reaches no further than the plugin's worker and what it hands over. That the reader takes only a file with the right header says nothing of its pages.
- **Twice the memory** on a computer with little of it. 180 MB mean about 270 in the plugin and 180 in the reader (reckoned). Tried only on large computers so far.
- **A change to the tables of a large store** hands over much at once: a new index over 120 MB is some tens of MB, gathered in the reader beside the file. If its memory does not suffice, the hand-over is refused and tried again with the next one.
- **Numbers from a fast Mac.** Windows and the slowed browser are measured in the last steps, late. The step that joins the parts has a first look for that reason.
- **Two others plan at the same time,** the Progression Tracker and the Debugger. The plan names the shared files.

## Open questions for the owner

1. **May plugins from files have more than 5 MB for a database?** Suggested: no for now. It is one number (`EACH`), and nobody has asked yet.
2. **May strangers' plugins run WebAssembly outside Safari?** That follows from section 2. Suggested: yes, by the measurement there.
3. **May `rust/kit-store` have `unsafe`?** It changes a line of `AGENTS.md`. Suggested: yes. SQLite cannot be called without it.
