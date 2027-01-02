# Plan: the plugin kit has a database

The [spec](../spec/spec.md) says what and why. "S4" means its section 4, "C3" its criterion 3.

## Order

| Step | What | After | Waits for the owner? |
|---|---|---|---|
| 1 | SQLite as a small program | – | no: question 3 was answered on 1 January 2027 |
| 2 | The reader takes changed parts | – | no |
| 3 | The manifest's line, more time to start, and WebKit's no | – | no |
| 4 | Endless loops, measured three times | – | no |
| 5 | The kit's database, in the memory and in tests | 1 (its number from Windows is there), 2 | no |
| 6 | The whole way in a browser; the frame's policy last | 2, 3, 4, 5 | **yes: question 2,** open again since 1 January 2027 |
| 7 | Measured in the browsers | 6 | no |
| 8 | Example, documents, records | 6 | no |
| 9 | With Node, on the disk | 5, 8 | no |

- **Steps 1 to 4 can begin at once.** All others need the program of step 1. The number from the Windows PC is there since 1 January 2027, and its way stays (S8). So step 5 may begin.
- **The Market Analyzer's change-over** waited for the owner's answer on 400 MB (the spec's question 4). It came on 1 January 2027: the file stays in memory as it is built, and old records are summed up, to 10 to 14 MB for a year.
- **Step 6 also needs the choice between the two ways of S2.** It is written here for way A, any plugin that asks. S2 has a table of what way B, LeafPeek's own alone, changes in it, in step 8, in the criteria and in the documents. Of step 3, which is built, B leaves the player's word `database` without use.
- **Each step is merged by itself.** The numbers of 4 and 7 are comments on the item.
- **Side by side:** what 2 and 3 change by hand lies in different places of the code. Both touch the built files (`web/plugin-kit/built/`, `web/library/reader/worker.js`, `leafpeek/host/web/app/`). Whoever is merged second runs the build commands again and commits what they write. Step 4 changes no file of the product.
- **Until step 6 no plugin has a database in a browser:** `open` says that it is not there yet. Until step 9 it says so with Node too.
- **The policy changes in step 6 and not before.** Until then no frame allows WebAssembly.
- **The riskiest step is 6.** All its parts are tested by themselves before it.

**Each step:** one agent, `npm ci` in its worktree first, the tests it names while building, then one full run before the merge, on a Mac and on the Windows PC. Heavy runs take turns with `lockf -k /tmp/mac-heavy-tests.lock`. The trial's code (commit 6e7913421) may be read and not copied unseen: S1 lists what it gave wrongly.

## Steps

### 1. SQLite as a small program

- **New, in `rust/kit-store/`:**
  - `Cargo.toml`, `sqlite-asks.txt`, and `build.rs`, which sets the 384 MB for this program alone. They must not stand in `rust/.cargo/config.toml`, where they would bind the reader's program too.
  - `src/exports.rs`: the one function that JavaScript calls, and the only file with `unsafe`.
  - `src/lib.rs`: what each call of S3's table does, and the clock.
  - `src/pages.rs`: puts the file's pages in, finds the changed parts, gives out their bytes, and keeps the checksums. `src/sums.rs`: XXH64.
  - `src/values.rs` and `src/answers.rs`: values in and out, 16 MB at most.
  - `src/allowed.rs`: which statements and pragmas, by SQLite's own authorizer. `src/trouble.rs`: the kinds of errors.
- **New beside it:** `tools/build-store.mjs`, which writes `web/plugin-kit/built/plugin-store.wasm`, and `tests/browser/measure/store.mjs`, which measures a look in Node, on the Mac and on the Windows PC.
- **Changed:** `rust/Cargo.toml` and `rust/Cargo.lock` (the package, and `sqlite-wasm-rs` by name, for WebAssembly alone), `.gitignore` (the built file), the root's `package.json` (`build:store`), `rust/.cargo/config.toml` (SQLite's table of pages), `rust/approved.toml` (only the reason at `sqlite-wasm-rs`), `rust/dev/tests/repository/rules.rs`, `AGENTS.md`, `docs/design.md` and `CONTRIBUTING.md` (below). `tools/build-reader.mjs` and the new tool share what both need: Clang, the archiver, and the program without what only developers read. The licences come with step 6, when the program is given out.

**How the changed parts are found** (S3, with the numbers):

- **`rusqlite`'s features:** `hooks` (authorizer, progress handler) and `limits`, named in this package's `Cargo.toml` alone, beside `bundled` and `serialize`. They bring no new package (compared with `Cargo.lock`). `set_db_config` needs none. When Cargo builds the whole workspace at once, `rust/market` gets the same `rusqlite` with them. That changes nothing for it.
- **`-DSQLITE_ENABLE_DBPAGE_VTAB`** in `SQLITE_WASM_RS_FLAGS`, and the same in `LIBSQLITE3_FLAGS` for the tests on the computer itself. Both stand in `rust/.cargo/config.toml`, so LeafPeek's other programs get it too: at most 6 KB, and no statement of theirs uses it.
- **Opening:** an empty database gets the page size of the file's header, then page by page `insert into sqlite_dbpage(pgno, data)` within one transaction. Then that connection is closed and another opened. **It has to be another:** one that goes on keeps what it knew of the empty first page, and `quick_check` then calls every page unused (tried with `:memory:`).
- **On the computer itself** the tests open `file:/<name>?vfs=memdb`, SQLite's own files in memory, and nothing comes onto the disk.
- **The kit's own look has no time limit,** and the authorizer lets it through by a mark that stands only while it runs. The mark is needed for each look, since SQLite asks the authorizer again when the tables have changed.
- **The new checksums lie aside** until "taken" or "not taken". The memory for putting them in is asked for while looking.
- **Each part that is given out** is compared with its new checksum.
- **Parts and pages:** the reader takes parts of 4,096 bytes. Smaller pages are put together, and larger ones divided. The last part of a file with small pages can be shorter.
- **SQLite's page at 1 GB,** which its table shows as zeros, lies far beyond what the program can hold.

**Memory** (S7): `try_reserve` wherever the size depends on the database, a statement or an answer. The kind "too much" is a number and needs none. SQLite's own limit is set only in WebAssembly: it holds for a whole process, and the tests on the computer run side by side in one.

**Tests in `rust/kit-store/tests/`,** run on the computer itself and not as WebAssembly:

- **Values and statements:** each row of S1's table of values, with `Number.MAX_SAFE_INTEGER` and the number after it; broken text found and mended by `hex()`, and a row that refers to a missing one (C24); two statements in one; two columns with one name; each refused statement, and a virtual table of any module, by a name of its own; a plugin's statement on `sqlite_dbpage`, refused for reading and for writing, also through a view and a trigger; an error that does not hold a given value.
- **Limits:** a full database, which takes a change again after a deletion; the time limit with a clock that the test sets; an answer above 16 MB; the whole taken back after each of them.
- **Changed parts:** after a change, after one taken back, after the file grew and after it became shorter, and after 400 changes by chance, each time compared with the whole file (`serialize`). Pages of 512, 1,024, 8,192 and 65,536 bytes, with a last part that is short. Nothing changed after opening alone, and the first change brings the first part along, so that the copy made from the file as it came is equal.
- **Taken or not (C26):** refused, then a change elsewhere; refused, then the file shorter; refused twice; among the 400 changes by chance some are refused. Each compared with `serialize`.
- **A look that fails:** within a transaction (C27), and broken off in its middle by a damaged page. The next good look finds all.
- **A change between the look and its bytes:** the bytes are refused.
- **The checksum:** published values, and for whole parts of 4,096 bytes those that Node's `zstd` writes into its output (the lower half of each).

**`tests/node/plugin-store.test.mjs`** loads the built file:

- its size (C14), and that it asks for nothing but SQLite's four functions;
- the memory's limit: a sort that needs too much, room that is not to be had, and after each of them a next question that is answered;
- how large the file may become, set higher and lower in turn, with writes and a sort that needs too much after each;
- a small file in, changed, and its changed parts out, compared with Node's own SQLite.

**The number that decides** (S3, S8, C28): `tests/browser/measure/store.mjs` makes databases of 15, 118 and 180 MB in the system's temporary folder, hands over one visit 100 times, and says the middle and the 95th of 100. Above 100 ms for 180 MB on the Windows PC the file layer by `rsqlite-vfs` takes the place of `pages.rs`, and the one more `unsafe` goes to the owner first. Steps 5 and later wait for this number.

**On Windows:** the same tests, with LLVM's archiver, and that measurement.

**Who may have `unsafe`:**

- **`rules.rs`:** `rust/kit-store/src/exports.rs` joins the list, as a file and not as a package. And a new look: each package but the four that speak with the system has `[lints] workspace = true`. Without that line nothing is denied, and the test of today does not see it. Plant a package without it.
- **`AGENTS.md`,** once the owner has said so themselves: "`unsafe` is only for `rust/mac`, `rust/mac-dev`, `rust/windows`, `rust/windows-dev`, the two files that a web page calls (`rust/web/src/exports.rs`, `page_exports.rs`) and the one that the plugin kit calls (`rust/kit-store/src/exports.rs`); each use says why it is sound." `docs/design.md` has the same list, and changes with it.
- **In `exports.rs`** the allowance stands at the one function and not at the top of the file, so that a second use is refused by the compiler.

#### As it was built

1 January 2027, in `rust/kit-store/`. The calls and their numbers stand in `src/program.rs`, and how a statement and its values stand in the room in `src/values.rs`. Step 5 needs both; `tests/plugin-store.mjs` speaks with the program as the kit will, and can be read as a pattern.

**What is otherwise than planned**

- **Two files more:** `src/program.rs` has the calls and `src/store.rs` the database, in place of `src/lib.rs`.
- **The file's largest size is held below the memory** (S7). Otherwise a database that fills the memory could not even be made smaller.
- **After SQLite has ended a whole by itself,** every statement is refused until the kit has taken the whole back (call 12). The plan did not have that. `insert or rollback` does it too, and not only the three errors of S1.
- **`last` is `null`** where the new row's number is beyond `Number.MAX_SAFE_INTEGER`. The change is made, so an error would be wrong.
- **`changed` is 0** for `create table` and its like. SQLite itself goes on naming the number of the statement before.
- **The look that is broken off** is tested with pages that the test hands in, since SQLite's table shows a damaged page like any other.
- **The program gives out more functions than `store`:** ten of `sqlite-wasm-rs`, which SQLite's C code calls. None is ours, and the kit calls none of them.
- **The npm script in `package.json`** is an input of the page's build, so `leafpeek/host/web/app/built-from.json` changed with it.
- **`AGENTS.md` has the sentence.** The owner was asked with the words that the package joins the list there, and allowed it on 1 January 2027.

**Measured** on the Mac (Apple M5 Max, Node 24.17, load 7.0 to 7.4), three runs of `tests/browser/measure/store.mjs` with 100 hand-overs each, the smallest and the largest:

| | 15 MB | 118 MB | 180 MB |
|---|---|---|---|
| a look with its bytes, the middle | 2.0 to 2.2 ms | 13.5 to 18.2 ms | 20.4 to 24.3 ms |
| the same, 95 of 100 | 2.3 to 2.6 ms | 14.5 to 20.2 ms | 22.1 to 25.9 ms |
| opening | 19 to 22 ms | 40 to 47 ms | 77 to 89 ms |
| the check | 24 to 27 ms | 120 to 134 ms | 183 to 221 ms |
| SQLite's memory | 24 MB | 128 MB | 190 MB |
| after a new index | 32 MB | 233 MB | 352 MB |

**The number from the Windows PC is there, and the way stays** (C28): 33.0, 34.2 and 32.8 ms at 95 of 100 with 180 MB, where the limit is 100. S8 has the rest. It was taken with program 84f23001e8b8, before the mends below.

**Mended after two reviews,** on 1 January 2027, each with a test that failed before:

- **A plugin's statement is made anew each time.** `ask` gave the old names of the columns after a table had changed, and the kit's own statements could be reached in their very words.
- **Each look begins by emptying SQLite's cache.** After a deletion the bytes were refused though nothing had changed since the look.
- **`tests/parts.rs` has 600 changes by chance** in a database larger than that cache, with a fixed seed. Every byte is compared, also in unused pages. It takes some 2.5 seconds.
- **A call within a call is refused** and no longer ends the program.
- **A file whose tables, views, indexes or triggers were made by a statement that is no valid UTF-8** is refused at opening, as `"damaged"`.

Measured on the same Mac before and after, 180 MB, three runs each, load 3.7 to 4.6:

| | before | after |
|---|---|---|
| a look with its bytes, the middle | 18.2, 18.2, 18.2 ms | 17.5, 17.3, 17.3 ms |
| 95 of 100 | 19.2, 18.8, 19.0 ms | 17.9, 17.7, 18.5 ms |
| after a new index | 31.4, 31.4, 32.2 ms | 31.8, 31.5, 31.6 ms |
| SQLite's memory | 190 MB | 190 MB |

### 2. The reader takes changed parts

- **Changed:**
  - `rust/files/src/memory.rs` and `memory/pieces.rs`: `change_parts(path, change)`. It gets its memory before the lock. Version and room are looked at under the same lock as the putting in, since another change can come between; a look before it only saves work. It compares only the parts it was given, and gives one a new number only when its bytes differ. What is being gathered is kept for each caller apart, and not in the one place that `take` has.
  - `rust/host/src/plugins/room.rs`: LeafPeek's own databases go by their row alone; how large a database may become.
  - `rust/web/src/shut_in/own_files.rs`: three things.
    - The message `change`, in pieces. Name, version, size, room and the number of parts are looked at with the first piece, before memory is taken, and in `asked` too, for a piece that the guard holds back. With the last piece all of it, with the header.
    - The question `stands`: version, size, how large it may become, and of the last hand-over that was taken its number and the version after it. With a wanted size it also notes that the plugin lacks room.
    - The version in the answer of `read`.
    - That a plugin gave up changes, and since when (S6, point 7).
  - `rust/web/src/shut_in.rs`: what a plugin had gathered goes with its end.
  - **The rules for names that end in `.sqlite3`, on both sides at once:** `own_files.rs`, `web/plugin-kit/src/files.ts` and `tests/plugin-files.json`, which holds both to the same cases. `write` and `append` refuse such a name. `move` leaves the ending as it is. The kit's built files go with it.
  - `tests/room.json`: cases of a database beside small files, for own plugins and for those from files, and of one that was put aside.
- **Tests:**
  - `rust/files/tests/parts.rs`: random changes against a plain copy, and `changed_since` after each; each refusal of C7 with the file unchanged; memory refused in the middle; a part that was not given is not looked at.
  - `rust/web/src/shut_in/tests.rs`:
    - an end after the first piece, and another version;
    - two plugins that hand over in turns;
    - **two that hand over when there is room for one (C22):** the second is refused, at its first piece when the room went before that, and at its last when it went in between;
    - **a lost answer (C18):** `stands` after a hand-over that was taken, after one that was not, and after a change by somebody else;
    - a size without room is refused before memory is asked for.
  - `web/library/test/reader/room.test.ts` and `web/plugin-kit/test/files.test.ts` take the new cases.
- **On Windows:** `cargo dev test` and `npm test` have all of it.

#### As it was built

31 December 2026. The reader's side is in `rust/files/src/memory/parts.rs`, `Memory::change_parts` and `rust/web/src/shut_in/own_files/database.rs`.

**The messages,** for steps 5 and 6. Each text begins with `"type":"file"`, as for any file.

| `does` | What else stands in it | The answer |
|---|---|---|
| `change` | `name`, `number`, `version` (`null`: no file yet), `size`, `parts` (how many in all), `before` (how many came before this piece), `bytes` | after the last piece `version` and `may_become`; after any other nothing |
| `stands` | `name`, and `wants` where a size is wanted | `version` (missing where there is no file), `size`, `may_become`, and `taken` with `number` and `version` once one was taken |
| `gave_up` | `name` | nothing |
| `read` | as before | `version` too, and for a database `may_become` |

- **A piece:** how many parts, their numbers, then their bytes. The count and each number have four bytes, the lowest first.
- **Refused as:** `"another version"`, `"no room"`, `"too many"` (files), `"no database"` (the name), and `"failed"` for all else, also for want of memory.

**What is otherwise than planned**

- **A part that cannot be is refused with its own piece,** not only with the last one: one that comes twice, goes backwards or lies beyond the end.
- **A refused piece ends the hand-over.** What had gathered is gone, and the next one begins with its first piece. Other questions about files may come between two pieces.
- **A hand-over's number has to be higher than that of the last one taken.** Otherwise `stands` could not tell two of them apart.
- **The memory for the parts is asked for before the lock.** That by which the file itself grows is asked for under it, as for every other write: by a call that gives an error and leaves the file as it was.
- **Only the last answer of a hand-over, `stands` and `read` say how large the database may become.** After a refusal the kit asks `stands`.
- **Pages of every size that SQLite has are taken,** not only those of 4,096 bytes.
- **A word more for `leafpeek.files`:** `"a database"`, for a write to such a name and for a move that would change the ending. `docs/plugins.md` has a sentence on it already, since it holds from now on.
- **Names that end in `.sqlite3-journal`, `.sqlite3-wal` and `.sqlite3-shm` are refused too,** for `write`, `append` and the target of `move`. They go by the row of databases, so a small file with such a name got around the 5 MB and 200 files of LeafPeek's own plugins. `read` and `remove` take them: step 5 looks for a journal.
- **`gave_up` is kept with the run** (`Run::gave_up`), and the first time stays. The reader takes the time from the file, and not from the plugin.

**Left for later steps**

- **What was given up is gone with the run.** The step that shows it to the player has to keep it beyond that, if the plugin ends before the player has looked. The line in the log is not written yet either.
- **The kit's own `refusal` counts a database among the 5 MB,** which is right for a plugin from a file. With Node one of LeafPeek's own would be refused small files beside a large store (steps 5 and 9).

### 3. The manifest's line, more time to start, and WebKit's no

- **Changed:**
  - `rust/host/src/plugins/package.rs`, `web/plugin-kit/src/declared.ts` and `tests/plugin-manifests.json`: `database`, true or false.
  - `rust/host/src/plugins/loaded.rs`: the word `database` in what the player agrees to. `web/library/src/pages/plugin-words.ts`: its sentence, in a group of its own, "It keeps".
  - `rust/web/src/shut_in.rs`: 60 answers of the guard in place of 10 (`HANGS_AFTER`) until such a plugin is ready. `rust/host/src/plugins/running.rs`: the log names the right number of seconds. `rust/host/src/plugins/blame.rs`: an end while it opens its records counts like `End::Sent` (S5).
  - `rust/host/src/core/view.rs`, `web/library/src/read/view.ts`, `web/library/src/pages/PluginPage.tsx` and `Overview.tsx`: that such a plugin is still starting, after 3 seconds, with S5's sentence in the place of the empty panel.
  - `web/library/src/reader/plugins/keeps-apart.ts`: no in WebKit, whatever the look at the storage finds (S2).
- **Tests:**
  - `rust/host/tests/loaded.rs`: an update that begins to ask waits for the player's word (C10).
  - `rust/web/src/shut_in/tests.rs`, with answers of the guard and a clock that the test sets, and no waiting: ready after 30, ended after 60, without the line ended after 10, and ended after 10 once it was ready (C21). Ended after 60 again and again: it stays off, and the player's word starts it anew (C20).
  - `rust/host/tests/` and the tests of both pages: the word that it is still starting comes after 3 seconds, goes when the plugin is ready, and never comes for a plugin without the line (C21).
  - `web/library/test/reader/plugins.test.ts`: a look that finds all shut, with each browser's description of itself (C23).
  - `tests/browser/plugin-apart.test.mjs`: the same answer in the three browsers themselves. There it also shows that a worker gets the description that S2 assumes. If it does not, the step stops and the lead decides. The test says at that place what has to be measured before WebKit's no may go.
- **On Windows:** the tests in a browser, with Chrome's engine.

#### As it was built

- **`End::NotInTime`** is an end of its own in `blame.rs`. It is counted in a row and not within 10 minutes (changed after the review), and is the plugin's own fault, so no plugin from a file is stopped for it.
- **What the page says between two tries** is "… was not ready after 60 seconds. It starts again 5 seconds after that." The second sentence goes when it has started again. The spec's sentence on the records comes once the plugin is off.
- **The sentence that it is still starting is left out while the browser does not seem to start the frame,** which the page says then. The two would contradict each other.
- **In WebKit the look at the storage is not made at all,** since its answer would change nothing. A worker gets the same description as its page in all three browsers.
- **In the question to the player** the line under "It keeps" is "Records in a database, within the 5 MB below". On "Manage plugins", where a kept plugin asks for it anew and no number stands below, it is "Records in a database". "Keeps a database" under that title would say "keeps" twice.
- **The notice that LeafPeek's own plugin runs again in the place of one from a file** now names the plugin where the reason does not. That also changes the one for a plugin that was stopped because others ended.
- **The records of what was given up** (`Run::gave_up`) are still shown nowhere.

### 4. Endless loops, measured three times

- **New:** `tests/browser/measure/loops.mjs`, run by hand, with a page and a policy of its own. So the product's policy is not touched.
- **What:** in Chromium, Firefox and WebKit three runs each of a plain loop, one that writes to memory, and one of long `memory.fill` calls (512 MB each). The worker is nested as the guard nests the plugin's. The frame is removed, and the processor time of the browser's processes is looked at until the loop has ended, for 60 seconds at most.
- **Done when** the numbers are a comment on this item (C25). If a loop in Chromium or Firefox goes on for more than 45 seconds, the policy does not change, and the lead decides.

#### As it was built

1 January 2027. The numbers are in the comment of that day. **The limit does not hold for long `memory.fill` calls,** so the policy stays as it is until the lead has decided.

- **A second plugin's frame stays** while the loop's frame is removed. Chromium runs both in one process and can then not end the loop by ending the process. Without it both kinds of `memory.fill` ended after 10 seconds there (one run), and the limit would have seemed to hold.
- **Four loops and not three:** the fourth has 20,000 `memory.fill` calls one after the other, without a loop around them, and so no place at which a browser looks whether it is to stop.
- **The four loops of a browser run side by side,** each in a browser of its own, so that three runs take about three and a half minutes.
- **Chromium is the whole one** and not the small one that the other tests use, which gave the same in one run.
- **JavaScript can do the same** (measured afterwards, on the same day, with the product's own policy; the second comment). Long `fill` and `copyWithin` calls in a row went on for more than 60 seconds in Chromium and Firefox. `loops.mjs --in=JavaScript` measures it, and `--then=tab`, `reload`, `all` or `anew` what ends such a loop.
- **WebKit runs from a copy** in the measurement's folder. Its helpers are started by the system, and nothing else tells them apart from those of another WebKit.

### 5. The kit's database, in the memory and in tests

- **New:** `web/plugin-kit/src/database.ts` (what the plugin calls, and its errors), `web/plugin-kit/src/database-program.ts` (loads the program and speaks with it), `web/plugin-kit/src/database-opening.ts` (S5: journal, length, header, check), `web/plugin-kit/src/database-saving.ts` (S4: the copy of one moment, one hand-over at a time, and the question how the file stands), `tests/plugin-database.json` (the cases of C2), `web/plugin-kit/test/database.test.ts`.
- **Changed:** `leafpeek.ts` and `index.ts` (the types), `kit.ts` (hands it over, by the manifest's line), `files.ts` (`move` and `remove` refuse the one that is open), `files-in-memory.ts`, `stage.ts` and `testing.ts` (a plugin with a database can be played), `limits.ts`.
- **One small inner interface** for "read the file", "hand over this piece" and "how does it stand". The memory has it here, the guard in step 6, the disk in step 9.
- **Tests:**
  - all cases of `tests/plugin-database.json`, and the store of 0.4.0 against `node:sqlite` (C1);
  - each file of C6, unchanged afterwards;
  - `whole` within `whole`, with a promise, with an error that the plugin catches, and with `saved()` called inside it;
  - **a change between two pieces of a hand-over above 1 MB (C17),** to a part that has left and to one that has not;
  - **an answer that is replaced by an error (C18),** after the hand-over was taken, after it was not, and after somebody else's change;
  - a refused hand-over: `saved()` fails with its reason, the next change gives `"full"`, and both ways out of it work (C22);
  - `"not saved"`, and the same parts in the next hand-over;
  - **a plugin without `database: true` that opens one gets the error that names the line (C10);**
  - **a refused hand-over and then a change elsewhere (C26),** through the kit's own saving;
  - the clock (C12).
- **Three things that the program leaves to this step:**
  - **After any trap, and after an error of JavaScript's own in the middle of a call, that copy of the program is never called again** (S4). The plugin gets `"over"`. Test: a clock that throws within a question.
  - A text with half a letter (a lone surrogate) is refused here, by `isWellFormed`. `TextEncoder` would put a replacement sign in its place without a word.
  - The limit of 5 seconds goes by the same clock as `datetime('now')`. A test whose clock stands still has no limit then, and the guide for authors says so.
- **On Windows:** `npm test`.

#### As it was built

1 January 2027. `web/plugin-kit/src/database.ts` has what a plugin calls, `own-database.ts` its types, `database-program.ts` speaks with SQLite, `database-opening.ts` opens and `database-saving.ts` hands over.

**For step 6**

- **The inner interface is `DatabasePlace`,** in `database-place.ts`: `program`, `read`, `change`, `stands`, `gaveUp` and `after`. `Around.databases` of `Running` takes it. Where it is missing, `open` says that there are no databases here yet. So it is now in a browser and with Node.
- **The manifest's line** goes in as `database` of `Around.manifest`. The browser's worker and Node do not hand it on yet.
- **Hand-overs and the plugin's files share one queue** (`inTurn` in `files.ts`), since the guard takes one question at a time. So a small file can go between two pieces.
- **A piece that gets no clear answer** is an error of `change`, or a word in `refused`. In both cases the kit asks `stands`. So an answer that is late must not become an error: the place waits for it.
- **At the goodbye** `Running` waits for the plugin's `end` and its files, then closes the database, then waits for files once more. What the two seconds allow is the place's business.
- **The word that the check has begun, `start_anew`, and the guard's budget** are not there.

**What is otherwise than planned**

- **The spec says that `leafpeek.database` throws without the line in the manifest.** It is `open` whose promise fails, with the same sentence. There is nothing else to call.
- **`saved()` and `close()` within `whole` are refused.** What they would promise is not committed yet and may be taken back.
- **An `async` function for `whole` does not even begin.** What it does after its first `await` would otherwise be kept change by change. One that only gives a promise is taken back.
- **After any refusal the next try comes by itself after 10 seconds,** and not only for want of room. A new change or `saved()` does not wait for it. A hand-over that always fails would otherwise look through the whole file every second.
- **A call of `saved()` or `close()` fails only through a try that began after it.** The orders by chance showed why: a `close()` that came while an older try was failing gave up its changes, though the next try would have been taken.
- **`open()` tells the reader what was given up only when there was no room,** since the player's sentence speaks of room alone. All other losses stand in the plugin's log, and in the error.
- **`leafpeek.files` has one word more, `"open"`,** for `move` and `remove` of the database that is open. Step 8 adds it to the guide's table.
- **A test can say how much room there is:** `room` in the third argument of `play` and `playInTurn`. Without it 5,000,000 bytes. The guide gets it in step 8.
- **In a test a change goes over at once** and not after a second, so that a test finds it after each message. What waits longer goes by the clock of the messages.
- **A new database has no file** until its first change.
- **`npm test` builds SQLite's program,** where the computer can. Elsewhere the tests that need it are left out and say why. So `package.json` changed, and with it `leafpeek/host/web/app/built-from.json`.
- **`leafpeek-dev kit-reader`** is new: the files of one plugin as LeafPeek's reader has them, for the tests. For it `own_files` of `rust/web` is public.

**Orders by chance** (`web/plugin-kit/test/database-orders.test.ts`), with LeafPeek's own reader at the other end:

- **What happens in them:** changes between any two messages, lost answers and lost questions, refusals, room that goes and comes, somebody else who touches the file, a program that breaks, small files in between, and `close` at any moment.
- **How it is compared:** a second copy of SQLite's program is asked the same, and never handed over anything. So it can say what the whole file was at the moment of each copy. LeafPeek's file has to equal that in every byte.
- **150 orders from a fixed seed** run with the tests, in about 4 seconds. By hand 4,513 others ran in 75 seconds, with 34,893 hand-overs taken, 5,213 questions or answers lost and 730 programs broken. All were right.

**Left for later steps**

- **For room, the kit's own rule still counts a database among the 5 MB,** as step 2 said. With Node that is wrong for LeafPeek's own plugins (step 9).
- **After `"too much"` by a sort the memory stays.** Starting anew is step 6.
- **A misspelt column of a row is `undefined` and no error,** unlike the kit's own objects: rows are plain objects, for speed. The guide should say it.

**Mended after two reviews,** on 1 January 2027, each with a test that failed before, where the code was wrong:

- **A statement that fails halfway keeps nothing.** With `or fail`, `raise(fail)` or `on conflict fail` SQLite kept the first rows, the kit counted no change, and `saved()` promised what LeafPeek never got. Each change now stands within a transaction or savepoint of the kit's (`all_or_none` in `rust/kit-store/src/store.rs`). Measured with 10,000 small changes in Node on the Mac, three runs, load 4.5 before and 9.4 after: 3.6 to 5.3 µs each before and 3.8 to 6.1 after outside a `whole`, 2.5 to 3.5 before and 3.3 to 4.7 after within one. So it stands around every change, and nobody has to know which could fail that way.
- **`"not usable"`** is a new kind, for a file that only another SQLite can use.
- **What is not allowed is named,** and for a transaction `whole`.
- **The types refuse a function for `whole` that gives a promise,** in words (`NoPromise` in `own-database.ts`). A generic function of an author's own that hands another on to `whole` has to name `NoPromise` too. The error says that what such a function changes after an `await` is kept.
- **`last` is `null` when `changed` is 0.** After `update`, `delete` and `on conflict … do update`, and with a table `without rowid`, it can still be the number of an older row: SQLite does not say whether a row was added. The types say so.
- **After `close()`, and after any other end of a database, SQLite's memory goes,** also when the plugin keeps the old object. The compiled program stays with the plugin's run, for the next `open`.
- **Tests never run against an old program:** when it is older than its sources and cannot be built, they are left out, and the reason stands in the output (`notForTests` in `tools/build-store.mjs`).
- **The look at the version while there is no room stays.** The reader's refusal says the same only once there is room again. Until then the plugin would hear "no room" for changes that are lost already. It has a test now.

### 6. The whole way in a browser

- **Changed:**
  - `tools/plugin-files.mjs` and `tools/build-reader.mjs`: `plugin-store.wasm` among the reader's files, with its licences.
  - **The policy, as the last change of the step and only once step 4's numbers are there:** `'wasm-unsafe-eval'` for the plugins' frame in `tools/plugin-files.mjs`, `official-web-app/shared/reader-files.ts` and `official-web-app/Caddyfile`. In the same commit dated notes in the parent's spec, at its lines 105, 127 and 685, which say that no plugin has WebAssembly.
  - `web/library/src/reader/plugins/files.ts` and `handed.ts`: the program goes only to a plugin that asks. `allowed.ts`: the budget by the database's room.
  - `web/library/src/reader/rust.ts` and `work.ts`: the version with a file that is read, and the answer to `stands`.
  - `web/plugin-kit/src/shut-in/files.ts`, `worker.ts` and `guard.ts`: the hand-over in pieces; the last one at the goodbye; the kit takes `WebAssembly` for itself before the name goes.
  - `web/plugin-kit/built/`, `web/library/reader/worker.js` and `leafpeek/host/web/app/`, each by its command (`build:kit`, `build:shut-in`, `build:app`).
- **Tests that change on purpose:** "WebAssembly from bytes" (`tests/reader_page/ways-out.js:56`, for `plugin-ways-out.test.mjs` here and in `official-web-app/test/browser/`); the policies in `tests/node/plugin-files.test.mjs`, `tests/node/reader-page.test.mjs`, `official-web-app/test/plain/reader-files.test.ts` and `official-web-app/test/container/compose.test.ts`.
- **New:** `tests/browser/plugin-goes-wrong.test.mjs` gets an endless loop in WebAssembly in a plugin from a file, which is ended like one in JavaScript. And `tests/browser/plugin-database.test.mjs`: the cases of C2 and C1 in three browsers; an end after the first and after the last piece (C3); the random changes with a reload (C4); the bytes that the storage gets (C5); the files of C6; full (C8); no end and too much (C9); a plugin from a file over a reload, and one without the line (C10); **a plugin that is turned off during the check, and the file afterwards (C20)**; the reader's program broken right after it took a hand-over (C19); **two plugins that save when there is room for one, and what the page says (C22)**; a page without such a plugin does not load the program (C14).
- **Also run:** all of `npm run test:browser`, and nothing skipped. `plugin-ways-out` in three browsers is C11. `npm test` and `npm run test:full` in `official-web-app/`, after `npm run library`.
- **During the check** is found without waiting: the test gives the plugin a store whose check is long, and turns the plugin off when the kit has said that the check has begun. For that the kit tells the reader so in a message of its own, which also the page's word can use. The same once more with the 60 seconds over, by the guard's answers: no byte of the file differs, and nothing was handed over (C20).
- **Started anew after a large change** (S6, C29):
  - **Changed for it:**
    - `web/plugin-kit/src/shut-in/`: the kit's word `start_anew`, sent when S6's conditions hold.
    - `rust/web/src/shut_in/own_files.rs` and `own_files/database.rs`: the word and its answer. A piece of a hand-over takes the wish back.
    - `rust/web/src/shut_in.rs` and `rust/host/src/plugins/run.rs`: a run says that it wants it, and only once it is ready. A start says whether it is still possible.
    - `rust/host/src/plugins/running.rs`: at the end of a step in which the events were passed on (not with more than `MOST_WAITING` on their way), the goodbye by `let_end`, then `listens`. That it was done stays with `Running`. `comes_back` stays false, so that the page counts nothing.
  - **Tests without a browser,** in `rust/web/src/shut_in/tests.rs`, where the test plays the plugin:
    - the word, the goodbye, a hand-over after it that is taken, "bye", and the new start;
    - an event that comes between the goodbye and the new start reaches the new run, and what the page had handed over comes again;
    - with more than 100 messages on their way the new start waits, and no event is lost;
    - no new start before the plugin is ready, after a hand-over that took the wish back, for a second word, and for one after the player turned it off and on;
    - a plugin that the player turns off after its word stays off;
    - one from a file that does not say "bye" rests;
    - the view has no problem and no count.
  - **A test in `tests/browser/plugin-database.test.mjs`:** a plugin whose sort takes 200 MB in a small database is started anew once, has its rows, and is not started anew by the same sort once more.
  - **What was given up** (`Run::gave_up`) must outlive the run by then, or a new start takes the player's notice away.
- **The database's part of the kit goes only to a plugin that asks.** Step 5 made the script that every plugin loads 30 KB larger (17%, and 9 KB with gzip). It can come apart simply:
  - A fourth script, `web/plugin-kit/built/plugin-database.js`, is built by `scripts/shut-in.mjs` from `database.ts`. It lays one function under a name of its own. The kit's script takes it from there before the plugin's file is loaded, and removes the name.
  - `PluginFiles.forPlugin` puts its bytes before those of `plugin-kit.js` when the manifest says `database: true`. So the frame, the guard and their messages stay as they are.
  - `kit.ts` no longer imports `DatabasesOfPlugin` but gets it through `Around`, as it gets the place now. Without it `open` gives the sentence on the manifest's line, and no file counts as open. Node and the tests hand it in always.
  - The script has some 45 KB by itself (tried with a build), since 15 KB of it are helpers that the kit has too. That is for the few plugins that ask.
  - **What it saves is small:** each page loads the kit once for all plugins, so 9 KB for each player without such a plugin, and 30 KB of text for each worker. If it turns out to need more than this, leave it.
  - **Its test:** a page without such a plugin loads neither this script nor SQLite's program (C14), and the cases of C2 run in a browser with it.
- **A first look at the time:** opening 120 MB and one hand-over, on the Mac and in Chrome on the Windows PC, there with 180 MB too (the number that decides, now in the browser). An opening above 5 seconds stops the step, and the lead decides.

#### As it was built

Built on 1 January 2027 in three commits: SQLite's program among the reader's files; what goes between kit, guard and reader, together with the new start; the policy, with the tests in browsers.

**Otherwise than planned**

- **Parts 2 and 3 are one commit.** The word for the new start goes through the same functions as the pieces of a hand-over, and apart neither would have stood by itself.
- **What was given up lies in a small file** beside the plugin's folder, `<folder>.not-kept.json`. The plan wanted it to outlast the run. So it outlasts a reload and a reader that broke too. It goes by a new message of the page, `seen`, from the button "OK" on the plugin's page, and with the plugin when that is removed. After a review it counts among LeafPeek's own small files, also for a plugin from a file (`room.ts`, `room.rs`, `tests/room.json`). Before that it was held back with all that the plugin had, and after a reload neither the changes nor the note was there.
- **LeafPeek notes a loss by itself as well:** when a run ends, however it does, and a refused hand-over was never taken. A plugin that is ended by force can say nothing.
- **No word of its own that the check has begun.** The reader's answer with the file is the sign: in the plugin's worker the check follows at once. The test waits for that answer.
- **The guard's budget** is not counted by database. One of LeafPeek's own with a database simply has 185 MB in place of 5, three times of it in 10 seconds as before. One from a file keeps 5 MB for all it has. The kit keeps back one whole room for the goodbye.
- **The wish to be started anew** is taken back by a piece of a hand-over alone, and not by a small file.
- **The database's part of the kit is a script of its own,** as step 5's mends had it. It needed the kit to get the databases handed in, and nothing more.
- **In the browsers the shared cases run without four:** the one with a room of 200,000 bytes, and those in which somebody else writes into the file (`over`, `damaged`, `journal`). No plugin can write such a file past the reader. The files of criterion 6 are laid into the browser's storage before LeafPeek starts, and a full database has a test of its own. **Not so any more since the review, 1 January 2027:** all cases run in all three browsers, as criterion 2 of the spec says now.
- **The case of an endless change** adds few rows now. In a browser the old one filled 178 MB within 5 seconds and ended with `"full"`.

**What the tests found**

- **The state's lock was held while a plugin started,** since a value was read within the call. Two older tests of the host stood still. Mended.
- **Two statements of 5 seconds in one turn end the plugin:** it owes its drawing for 10 seconds. That is the rule for every plugin, and `docs/plugins.md` says so already.

**What the second review found,** each mended with a test that was seen failing

- **A refused hand-over was lost without a word** when the tab was closed, the browser was killed or LeafPeek broke. The note is now written at the first refusal and goes when a later hand-over is taken. While the plugin runs, its page speaks only of the missing room. An older loss that nobody has seen stays.
- **The kit kept the whole file a second time after `open`.** The queue of its files kept the last result, and the answer of LeafPeek stayed until the next one. With 120 MB the plugin had 276 MB, and has 161 now. A test with a `WeakRef` holds it. The guard, the frame and the library's side keep nothing.
- **"No room" went with any hand-over that was taken.** Now each says what the plugin still has no room for (`wants`), until it has deleted something or there is more room.
- **The new start came between two steps of a plugin that changes its tables.** It waits until nothing was changed for 5 seconds. And the log says why a hand-over was not taken.
- **Three rules that no test held:** what is kept back for the goodbye, the last hand-over in the answer to `stands`, and the larger room for LeafPeek's own alone.
- **The page** says of a plugin with a database that new records are not being kept, and what the player can do (`no_room_for_records` in the view).
- **A failure while the kit looks at its memory** takes the place of no answer and stops no saving.

**Criteria, and where they are tested** (in `tests/browser/plugin-database.test.mjs` where nothing else stands)

| | |
|---|---|
| 1, 2, 4, 6, 9 | in Chromium, Firefox and WebKit, in both visits of a page that is loaded anew |
| 3, 5, 8, 14, 17, 19 | in Chromium. For 5 and 3 the plugin itself makes 120 MB, and stands still for ever after the piece |
| 10 | in Chromium and Firefox from a file, and in WebKit as LeafPeek's own |
| 11 | `plugin-ways-out.test.mjs`, in all three |
| 20 | turned off during the check in Chromium; the 60 seconds in `rust/web/src/shut_in/tests/` by the guard's answers |
| 22 | a plugin whose small files took the room, in Chromium; two plugins in `tests/databases.rs` |
| 29 | in Chromium, and `tests/started_anew.rs` |

An endless loop in WebAssembly is in `plugin-goes-wrong.test.mjs`.

**Each plugin has its own data alone** (the owner's answer of 1 January 2027: any plugin that asks may have a database, and none reaches another's). In `plugin-database.test.mjs` a plugin from a file tries to reach the databases and files of one of LeafPeek's own and of another stranger: by names with `..`, `/`, `\` or a whole path, by `attach` and `vacuum into`, and by messages that it makes itself, with the guard and without it. The same messages are taken for its own file. For small files `plugin-files.test.mjs` had this already.

**A first look at the time,** in Chromium on the Mac, three runs, load 4.2 to 5.0: opening 123 MB took 109 to 112 ms, and the hand-over of one visit more 13.8 to 13.9 ms. It put 24,576 bytes into the browser's storage. Windows was not tried.

**What a player loads, in bytes** (raw, and with brotli):

| | Before | Now |
|---|---|---|
| `leafpeek.wasm` | 8,317,498 / 2,029,322 | 8,326,034 / 2,032,993 |
| `plugin-kit.js` | 204,915 / 52,225 | 178,264 / 45,603 |
| `worker.js` | 142,504 / 38,137 | 143,269 / 38,365 |
| With a plugin that asks: `plugin-database.js` | | 48,561 / 13,850 |
| With a plugin that asks: `plugin-store.wasm` | | 1,334,495 / 387,596 |

So a player without such a plugin loads about 2,600 bytes less than after step 5.

**Left for later:** the measurements of step 7, Chrome on Windows with 180 MB among them; the guide and the records of step 8.

### 7. Measured in the browsers

- **New:** `tests/browser/measure/database.mjs`, run by hand, and its line in `docs/browser-reader.md`. The stores are made by `tests/made-database.mjs`: 14 MB as the usual size, since old market records are summed up (decided on 1 January 2027), and 120 and 179 MB as the large ones. Not 180, since the visits need some room too.
- **What:** the table in S8, without its column for Node, which step 9 measures. And the memory after a change to every row, before and after the plugin was started anew (S6): that the browser gives it back is only assumed so far. Three runs each, load below 4 before each, the smallest and the largest written down.
- **Done when** the numbers are a comment on this item and on the Market Analyzer's, with each limit held or named as missed (C16).

#### As it was built

1 January 2027. The numbers are in the spec, section 8.

- **Node's column is measured here too,** by the same file, and not in step 9. So one run gives all.
- **The reader's time** is taken around each message about a file, until the browser can give the reader's worker something else. Beside it stands the longest pause of any kind, while no picture comes: 10 ms at most.
- **Memory is counted after clearing up,** in the plugin, the page and the reader's worker. Without that the page seemed to have 200 MB more.
- **The data are laid in by a browser of their own,** which ends before the measured one begins.
- **For Windows:** `node tests/browser/measure/database.mjs`, after `npm ci`, `npm run build` and `npm run build:kit`. It was not run there. WebKit is left out there, and the load is not known. With Node each visit writes the whole file, so three runs write some 10 GB.

### 8. Example, documents, records

- **New:** `examples/plugins/boss-log.js`, a plugin with a database, and its test beside those of the other examples (C15).
- **Changed:** the documents below; the records that `capabilities.yaml` names, by `tcw capabilities` and `tcw taxonomy`.
- **Also:** the sentence in the parent's spec, section 6, that up to 15 seconds can be lost becomes what S4 says.

#### As it was built

1 January 2027. `boss-log.js` asks the player for the name of each boss that was killed. It shows a number for its tables, records that are summed up, `last`, and what the player reads without room.

- **The guide shows the example whole,** as it does the others, so the same test runs both (C15).
- **The guide says besides what the plan lists** that the whole database lies in memory, twice, and that a plugin sums up or removes what it no longer needs.
- **`AGENTS.md` is not changed.** A line on `npm run build:store` would stand there, and the owner has to allow a change of that file themselves. `CONTRIBUTING.md` has it.
- **`docs/displays.md` needed nothing:** steps 3 and 6 had written the words of the view already.
- **`host/isolation` still said that only Party Quester is shut in.** That is put right with it.

### 9. With Node, on the disk

- **Changed:** `web/plugin-kit/src/files-on-disk.ts` (the inner interface: whole file, flushed, renamed; the look at size and time before it, and of the new file before it is renamed), `node.ts` (reads the program beside `node.mjs`, and says `npm run build:store` where it is missing), `web/plugin-kit/built/node.mjs`, and a few lines on it in `docs/plugins.md`.
- **Tests:** in `web/plugin-kit/test/database.test.ts` with folders of the test's own: the cases of C2 and C1; a file that somebody else changed meanwhile is not written over; a write that fails leaves the old file; an error after the renaming, and the kit knows its own file again (C18); the pace, with a clock that the test sets. `tests/node/plugin-in-node.test.mjs`: a plugin with a database, run as `leafpeek run` does it, ended in the middle of changes and started again.
- **Measured:** Node's column of S8.
- **C13** is looked at here, at the end: a comparison with `main` of the three files that it names.
- **On Windows:** the same. The rename over an open file is the place to look at.

#### As it was built

1 January 2027. `web/plugin-kit/src/databases-on-disk.ts` is new. It shares what it does in the folder with `files-on-disk.ts` (`folderOnDisk` there).

**What is otherwise than planned**

- **The new file begins as a copy of the old one,** and gets the changed parts. The kit hands over parts alone, so the rest has to come from the file itself. Where the disk can copy without writing (APFS on a Mac, ReFS on Windows), only the parts are written.
- **`saved()` and `close()` do not wait for the pace** of 5 seconds (the spec's section 4 says why). For it `DatabasePlace` has `every`, which a place may leave out.
- **The file is looked at once more right before each try to give the new one its name.** A look at the beginning alone would write over what somebody changes while the new one is made, or while it is waited for.
- **`leafpeek run` tells the kit the room for databases** (`room_for_databases`, `rust/leafpeek/src/with_node.rs`), which only LeafPeek's own plugins have. So their small files are no longer refused beside a large store.
- **The player's page says nothing of missing room under `leafpeek run`.** In Node LeafPeek hears nothing of a plugin's files. The plugin's log says it.
- **A plugin that gets no folder** has no database either, and the error says so.

**Tests**

- All tests of a database at LeafPeek's reader run on a disk too, those by chance as well (`database.test.ts`, `database-orders.test.ts`). By hand 1,302 other orders ran in 40 seconds, with 10,192 hand-overs taken. All were right.
- `tests/node/plugin-in-node.test.mjs`: a plugin that is ended by force in the middle of its changes, five times.
- `rust/leafpeek/tests/with_node.rs`: the same rows after a new start of LeafPeek itself.

**Mended after two reviews and a trial on Windows** (2 January 2027)

- **Unfinished files have names of their own:** `<name>~new-<number of the program>-<letters by chance>-<count>`. At its start a run removes those whose program is gone, and leaves those of one that runs.
- **The folder is flushed too after a rename,** where the system can. Windows cannot be asked for it.
- **A time that alone is another one, a journal of another SQLite, and a full disk:** see the spec, section 4.
- **What another program changed and took back while the file was copied:** the file has its old bytes again, and the copy can be of the time between. So it is made anew, up to three times.
- **A disk that takes no bytes and says nothing of it** is an error, and no longer a loop without an end.
- **When LeafPeek was ended by force,** a line for the log or a drawing that nobody reads ended the plugin's program before its database was saved. Now the plugin has its end all the same.
- **The example** goes back to what LeafPeek has after `"full"` from `saved()`, and its notice goes once the kit has saved the change by itself.
- **The measurement** counts as "in use" what Node uses of its memory, without what it only holds ready. No picture comes while it measures, and it no longer says so.
- **Rules that no test held** have one now: the 200 files, the guards against links, the size in the comparison, the time taken after closing, the small files beside a large database, the 180 MB for LeafPeek's own plugins, and the word `database` in the list of those that keep data.

**For Windows**

- **To run again after the mending:** the tests on a disk, and the real program that holds the file. New there: asking whether a program with a number runs, the bytes that are compared, and the end of a plugin whose output nobody reads.
- **The rename while somebody has the file open:** Windows refuses it, unless whoever opened it allows that. It is tried for 2 seconds, and then the kit tries again after 10. No test there has a real program holding the file: the tests play the refusal.
- **The time of a file's last change** is how the kit knows its own file. Look whether the time from `lstat` after closing is the one that `lstat` gives after the rename. If it were not, each `saved()` would end with `"over"`, and nearly all tests on the disk would fail.

## Files that others touch too

The Progression Tracker's plan is on the branch `tracker-in-typescript`. The Debugger's was not there to read, so its column is assumed.

| File | Here | Tracker | Debugger |
|---|---|---|---|
| `web/plugin-kit/built/`, `web/library/reader/worker.js`, `leafpeek/host/web/app/` | 2, 3, 5, 6, 9 | yes | probably |
| `web/plugin-kit/src/files.ts`, `files-in-memory.ts`, `index.ts` | 2, 5 | its steps 1 and 2 | perhaps |
| `rust/host/src/plugins/room.rs`, `tests/room.json` | 2 | yes | no |
| `rust/web/src/shut_in.rs`, `shut_in/tests.rs` | 2, 3 | yes | perhaps |
| `rust/Cargo.toml`, `rust/Cargo.lock` | 1 | yes | probably |
| `docs/plugins.md`, `docs/design.md`, `docs/browser-reader.md` | 3, 6, 8, 9 | yes | probably |

**The built files are never merged by hand:** whoever merges second runs the build commands again. The Tracker's step 1 gives an error of `leafpeek.files` a field `reason`. Step 5 here uses it if it is in `main` by then.

## Documentation Sync

One block, in step 8. Two things come earlier, with what they describe: step 3 writes the longer start, the new word of the view and WebKit's no into `docs/browser-reader.md` and `docs/displays.md`, and step 6 the policy into `docs/browser-reader.md` and `docs/design.md`.

- **`docs/plugins.md`** [Public-Plugin-API]: "A database", the manifest's line, and "What the kit has". Also what S8 lists for authors: `saved()`, `"full"`, opening while the plugin starts, broken text. And three sentences: temporary tables are never saved; large changes to the tables belong to the plugin's start; after a large change or question LeafPeek may end the plugin and start it again, once, so what matters is saved and not only kept in memory. **Found by the review of step 5,** each a sentence or two:
  - **`saved()` promises that LeafPeek has the changes, and no more.** They outlast the plugin. The browser stores them afterwards, mostly within seconds, and can refuse to; then the page tells the player. What is not stored yet is lost when the tab is closed. The same holds for `close()`.
  - **`returning` works nowhere:** `ask` only reads, and `change` gives no rows. For the number of a new row there is `last`, and for anything else a question afterwards, both within one `whole`.
  - **`last` counts only after an `insert` that added a row.** It is `null` when `changed` is 0, which does not count what a trigger changed. After `update`, `delete` and `on conflict … do update`, and with a table `without rowid`, it can be the number of an older row.
  - **A misspelt column of a row is `undefined` and no error,** unlike a misspelt name of the kit's own. So give rows a type (`db.ask<{ id: number }>(…)`), and name every `max(…)` and `count(*)` with `as`.
  - **A file that a newer version of the plugin wrote opens like any other.** So the plugin sets `pragma user_version` within the `whole` that changes its tables, and looks at it after each `open`. Where the number is higher than its own it changes nothing and tells the player.
  - **`whole` waits for nothing.** What a function changes after an `await` is not part of it.
  - **The kinds `"damaged"`, `"journal"` and `"not usable"`** mean that the file stays as it is, and that `leafpeek.files.move` can put it aside. `"refused"` from `open` means that the plugin called it wrongly.
- **`docs/browser-reader.md`** (the guide that `docs/displays.md` points to): the policy and why the word is back, how changes are handed over, the room, the tests, the new file among the reader's files.
- **`docs/displays.md`** [Public-Display-API]: the new word `database` in what a page shows before loading, and the view's word that a plugin is still starting.
- **`docs/design.md`** [Design-Decision]: "A plugin has no WebAssembly" is replaced, with the measurement and the date; the database, and why not the whole file.
- **`docs/privacy.md`** [Privacy]: what a plugin may keep.
- **`docs/compatibility.md`** [Compatibility]: a database in each browser, with its test.
- **`CONTRIBUTING.md`** [Development-Workflow] and **`AGENTS.md`** [Agent-Rules]: `npm run build:store`, and the one file of `rust/kit-store` that may have `unsafe`. `CONTRIBUTING.md` already with step 1, and `docs/design.md`'s list of who may have `unsafe` too.
- **`docs/release-notes/upcoming/2026-12-29-the-plugin-kit-has-a-database.md`** [User-Visible]: under "For plugin authors", and one sentence for who has a page of their own: the frame's policy changed.

These do not fire: `README.md`, `docs/for-developers.md` (no command changes), `docs/bundled-plugins.md`, the screenshots, `docs/recordings.md`, `docs/game-data.md`, `docs/items.md`.

## Verification

What the tests cannot show:

- **The numbers** of step 7.
- **Safari itself.** The tests have Playwright's WebKit. The owner can try it with the Market Analyzer, when that is moved.
- **A computer with little memory.** Nobody has one here. The comment of step 7 says so.
- **The four scenarios of the QA plan,** in its later comment.

## Each criterion and its step

| C | Step | C | Step | C | Step |
|---|---|---|---|---|---|
| 1 | 5, 6, 9 | 10 | 3, 5, 6 | 19 | 6 |
| 2 | 5, 6, 9 | 11 | 6 | 20 | 3, 6 |
| 3 | 2, 6 | 12 | 5 | 21 | 3 |
| 4 | 2, 6 | 13 | 9 | 22 | 2, 5, 6 |
| 5 | 6 | 14 | 1, 6 | 23 | 3 |
| 6 | 5, 6 | 15 | 8 | 24 | 1, 5 |
| 7 | 2 | 16 | 7, 9 | 25 | 4 |
| 8 | 1, 2, 6 | 17 | 5, 6 | 26 | 1, 5 |
| 9 | 1, 6 | 18 | 2, 5, 9 | 27, 28 | 1 |
| | | | | 29 | 6 |
