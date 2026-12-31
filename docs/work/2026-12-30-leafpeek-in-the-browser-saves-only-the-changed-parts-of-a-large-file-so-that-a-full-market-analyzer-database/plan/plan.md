# Plan: LeafPeek in the browser saves only the changed parts of a large file

The spec says what and why. "Criterion" is a number of its list. All commands run in the item's worktree, heavy ones through the lock.

## Order

| Step | What | Rests on |
|---|---|---|
| 1 | The reason of a failed save, in plain words | – |
| 2 | Files in memory lie in pieces, know what has changed, and go out and in piece by piece | the kit's step 3b in the branch |
| 3 | The store knows files in parts; the format is 2 | 1 |
| 4 | Saving and loading by parts, and the test of the whole chain | 2, 3 |
| 5 | Kills, tabs, room, old data, in a real browser | 4 |
| 6 | The measurements by hand | 5 |
| 7 | Documents | 6 |

- **Each step leaves a tree that builds and passes its tests.** Steps 2 and 3 say how `Keeping` reads and saves until step 4.
- **No version is given out between steps 2 and 4.** Until step 4 `readWhole` in `rust.ts` holds a file that is saved twice: its pieces, and the whole.
- **Steps 1 and 2 can be built side by side,** and 3 beside 2 once 1 is in.
- **The kit's step 3b (`next-kit-3b`) has to be in before step 2 begins.** It changes `rust.ts`, `work.ts`, `page.rs`, `page_exports.rs` and `in_browser.rs`, all of which step 2 or 4 changes too.
- **`next-collected` need not be waited for.** It still changes `rust/files/src/memory.rs` beside `main`: files that somebody holds, by their path, in a list of their own. It does not touch how bytes lie there. Whoever comes second merges and runs `cargo dev test files`. Its new `hold` makes a file through `write_new_private`, so that goes through the one place of step 2 by itself.
- **Before the kit's steps 5a and 5b,** which change `keeping.ts`, `rust.ts` and the taking in of files. If one of them has begun when this item starts, the orchestrator decides which waits.
- **The riskiest part is step 4.** It comes after both sides exist with their own tests.

After each change under `web/library/src/reader/`: `npm run build:app`, and its files are committed.

## 1. The reason of a failed save

- **Changed:** `web/library/src/reader/store.ts`: `save` keeps the first error; an `abort` that throws changes nothing. `web/library/src/reader/keeping.ts`: `words` has the table of the spec, Design, 9.
- **Tests:** `web/library/test/reader/keeping.test.ts`: each row of the table; a save without an answer for 30 seconds of the made-up clock, which then ends. New `web/library/test/reader/store.test.ts`: a made-up `IDBDatabase` whose `put` throws and whose `abort` throws too.
- **Done when:** criterion 9 holds, and `npm test` passes.

## 2. Files in memory, and out and in

One step, since `page_file` gives the address of the whole file, which no longer exists once a file lies in pieces.

### In the folder

**Changed:** `rust/files/src/memory.rs`

- `Entry::File` holds pieces of 64 KB, the size, the time, and the numbers of the spec, Design, 4: one for each 4 KB, and for the file "changed" and "made". One counter for the whole folder, which goes up before a change gets its number.
- One private function takes new bytes over an old file: it asks for all memory first, then compares and copies. `write`, `write_new_private`, `rename` over a file and the last piece of a file that comes in use it. `append` and `append_line` use its second half. The comparison takes 64 bytes at once.
- A change of the size alone gives the file a new "changed". A new entry gets a new "made", and so does each file that `rename` moves to a path where no file was, also below a folder. Without that it would keep its old numbers under a name that was never saved. A removal counts up too.
- A write of the same bytes changes no number, but the file's time, as today.
- `look_at` gives one piece at a time.
- `Found` gets `version`, the file's "changed". New: `state` gives the folder's counter with the list, from under the same lock; `walk` stays, the list alone, since many tests use it. New: `changed_since(path, version)`: the parts whose number is greater, and whether these are all because "made" is greater.
- New: `take(path, size, at, bytes)` for a file that comes in pieces. They lie beside the files, in no list, until the last one; then the file takes its place in one step.
  - The first piece asks for all memory, so that a refusal shows early. The later ones can end the program all the same, since each access calls `needs_memory`.
  - An empty file has one piece without bytes, which is its first and its last.
  - One file comes at a time. A piece at 0 always begins anew and lets go of what is unfinished, also when it is for the same path. Any other piece that does not follow the one before is refused.
  - New: `let_go()` gives back what is unfinished, and the start of LeafPeek does so too. `Keeping` calls it after a damaged file, and `clear` includes it. Step 5a of the kit calls it when a plugin ends in the middle of a file.
  - **Step 5a refuses a size above its limit before the first piece.** The first piece asks for all memory: one byte of a file said to have 4,294,967,295 was refused in a trial, but by then the program's memory had grown to 4,295 MB, and it never shrinks.
- The rule of `all()` stays: nothing is asked for while the lock is held that can end the program. For that, `Pieces::ask` also sees that 64 KB are left behind the bytes (spec, Design 5).

### Between the program and the worker

- **Changed:** `rust/web/src/page_exports.rs`, `rust/web/src/page.rs`, `rust/host/src/in_browser.rs`
  - `page_files` gives `version` with each file, and the folder's counter.
  - New `page_changed(version)`: the path stands in the room; the answer is what `changed_since` says.
  - `page_file` becomes `page_piece(at)`: the bytes from there to the end of the piece of 64 KB, where they lie.
  - `page_put_back` becomes `page_take(path length, size, at)`: at most 1 MB of a file. Step 5a of the kit uses this same function.
  - New `page_clear`: empties the folder. New `page_let_go`: gives back an unfinished file.
- **Changed:** `web/library/src/reader/rust.ts`: the calls for these, and `program`, a number that is another one after `anew`. `anew` copies piece by piece.
- **Until step 4** the `folder` that `Keeping` gets stays as it is: `walk`, `read(path)` and `write(path, bytes)`. In `rust.ts` two small functions join the pieces for `read` and cut them for `write`. Step 4 removes both.

### Callers and tests

- **Changed as callers:**
  - `tests/reader_page/broken.js`, which waits for a break inside `page_file`: now inside `page_piece`
  - `official-web-app/test/real-reader.ts`, which calls `page_put_back`: now `page_take`
  - `web/library/test/reader/rust.test.ts`, whose made-up program has both names
  - `tests/reader_page/full.mjs`, which fills the program's memory with files of five sizes, all but a little, and then does something. The test wants at least 40 cases in which the program really breaks, so that it cannot pass by looking at almost nothing. With files in pieces only 24 were left: one of 100,000 bytes now takes two whole pieces of 64 KB, and after those no smaller file fitted any more, so there were fewer cases. The sizes below 1,000,000 are now 20,000, 2,000, 200 and 20 in place of 100,000, 10,000, 1,000 and 100, which gave 47 in a trial. The 40 stays. No file was lost with either.
- **Tests in Rust:**
  - `rust/files/tests/both.rs` goes on as it is: memory and disk behave alike.
  - New `rust/files/tests/parts.rs`: criterion 11 against plain lists of bytes, the random changes and each single case that it names; a file that grows a thousand times (criterion 13); a refused piece of memory leaves the file as it was.
  - These last two are in `rust/files/src/memory/tests.rs`, without an allocator that counts: that needs `unsafe`, which the repository allows in the system's packages alone (`rust/dev/tests/repository/rules.rs`). All room for files' bytes is asked for in two functions of `pieces.rs`, and in tests these tell how much was asked for and can refuse it. What is asked for past them is not seen there; the measurement by hand in step 6 sees it.
  - In the same file, for `take`: before the last piece the old file, the list and the numbers are as they were; with it only the parts with other bytes get a number; a piece out of order; a next file; an empty file over a full one; the same path begun again; `let_go` gives the memory back, and the old file stays.
  - `rust/host/tests/handed.rs` and `breaks.rs`.
- **Tests with the real program:** `after-a-fault.test.mjs` passes with its checks unchanged. New there: the program breaks between two pieces over an old file (`breaks.mjs` with "stack" at the second `page_take`). The old file is whole, before and after `anew` (criterion 12).
- **The site's own tests with the real reader:** in `official-web-app/`, `npm run library`, `npm test`, `npm run test:full`.
- **Done when:** all these pass, `cargo dev test` and `npm test` too. Each of these planted faults fails `parts.rs`: the comparison leaves out the last 64 bytes; a cut at the end of a part gives no new number; a renamed file keeps its "made"; a file made again after a deletion gets its old numbers. A piece that goes straight into the old file fails the new test of the break.

## 3. The store

- **Changed:** `rust/host/src/in_browser.rs`: `KEPT_FORMAT` is 2, with the reason. This is the first step that writes parts, and a LeafPeek that still knew only 1 would take them for damaged files. `reader.test.mjs` and `as-python.test.mjs` expect 1 today and get the 2.
- **Changed:** `web/library/src/reader/store.ts`
  - `save(changed, gone, list)`: `changed` gives for each path its size, its parts by number, and whether these are all of them. A file of at most 64 KB always comes whole. The store puts it under its path, and a larger one as parts under `[path, number]`.
  - For each file in `changed`, also one without a single part, it deletes the other form and the parts behind the end, by their range of keys and without a question. For each in `gone` it deletes both forms. Then `commit()`, as today: the transaction waits for no answer.
  - When `save` fails, the order of step 1 stays (criterion 9): the transaction's own error first, then what a call threw.
  - New `asOneValue()`: the paths that lie as one value. `openStore` and `findStore` ask for them before they are settled, with one `getAllKeys` for the keys that are texts, so the parts are not among them. If that fails, they close the database and fail. Only a confirmed save changes the list.
  - A save that gives only some parts of a file in that list fails before it puts anything. So does one with a part that does not fit the file's size, with a small file in part, or with a part missing of a file that is said to be complete: each would make a damaged file.
  - It also remembers the sizes of its last confirmed list, and refuses what does not agree with them: a file or a list with another size, a listed file that was neither there nor given, one that is listed and is to go, and a part that is new or has another length and was not given. It asks for that list once, when it is opened. The made-up store of the tests refuses the same. A part whose bytes alone changed cannot be noticed so; criteria 11 and 18 stand for that.
  - `read(path, size, take)` hands over piece after piece, at most 1 MB in one question to the browser, and says at the end whether the file is whole. It counts the parts before the first piece and looks at each length, and gives the last piece only when all is right. An old value comes from the browser whole and is cut there.
  - Parts that lie beside a value of the same path do not count, and go with the file's next save. Version 0.4 leaves them so when it writes a copy whole that this version had written before: it does not know parts, and its value is the newer one.
  - `paths()` gives each path once, whatever its form.
- **Changed:** `web/library/src/reader/pair.ts`
  - `lookAt` uses `read` without keeping anything.
  - `asOneValue()` gives the paths of all copies that are not behind, together. With one copy there is no `Pair` between (`pair.ts:79`), and its own store answers.
  - `whole`, for a copy that is behind, gives each file of the new list with all its parts. If `changed` has all of them, it takes those. Else it reads the file from the newer copy and lays the waiting parts over it. Today it passes on what stands in `changed` and reads only the other files (`pair.ts:165`), which would lose a part that the copy missed before.
  - New private function `laidOver(old bytes, size, parts)` for that: cut or longer as the new size says. It throws when a part of the new file comes from neither side. Each part that it gives has memory of its own.
  - What it reads is checked against the newer copy's own list, and not against the new one as today (`pair.ts:167`), which can already have another size.
  - Files that the new list does not have are taken away, as today. The copy that is behind stays the first to be written. The files are held in memory for that one transaction, as today.
  - The time limit for one file (`FOR_A_FILE`) holds from one piece to the next: `Pair` sees the pieces, and not the questions behind them. A piece that comes after the limit is not handed on.
  - A whole copy of a lower format may stand in for a damaged newest one (spec, Design, 8). For that `Pair` is told the format of this LeafPeek, by `work.ts`.
  - When both copies fail, `save` tells the first one's reason. Today it tells the second one's, since each failure takes the place of the one before, and "the first reason is told" (spec, Design, 9) asks for the other.
- **Until step 4** `keeping.ts` joins the pieces that it reads, as its `whole` holds files today, and gives all parts of each changed file. So it need not ask `asOneValue()` yet.
- **Changed as callers:** the scripts in `tests/reader_page/` that call `save` or `read` of a store, and `official-web-app/test/browser/share.test.ts`, whose test of a player with version 0.3 reads the database by itself.
- **Tests, without a browser:** `web/library/test/reader/made-up-store.ts` gets both forms and `asOneValue`. `pair.test.ts` and `deleting.test.ts` go on. New in `pair.test.ts`, with the clock that it already gives to `Pair`, so that nobody waits a minute:
  - one copy refuses a change of part X, then a save changes only part Y: of the same file, and of another one. The same with a cut at the end of a part and a deletion in the refused save (criterion 6);
  - a copy that is missing, or empty, at the beginning is made whole; one deleted during the visit is not made anew (criterion 6);
  - both copies refuse a save, each for another reason: the first one's is told (criterion 9);
  - `asOneValue()`: two copies in different forms; one that is behind does not count; after a refused save the name is still there.
- **Tests, in the browser,** new cases in `store.test.mjs`: whole to parts and back; shorter; a missing part, one of a wrong length, one too many, each told as damaged; a file cut at the end of a part, with no part given; a deletion of both forms; some parts alone over one value, refused with nothing changed; the count of what is put, and the memory behind it (criteria 2 and 15).
- **Done when:** these pass in Chromium, and each new case fails with its planted fault. Two of these must be: a copy that is behind gets the changed parts alone, and a part is given as a view of a larger piece.

## 4. Saving and loading by parts

- **Changed:** `web/library/src/reader/keeping.ts`
  - **`Folder` gets its last form:** `walk` with the counter, `changed(path, since)`, `read(path, at, length)`, `take(path, size, at, bytes)`, `letGo()`, `clear()` and `program`. What `read` gives has memory of its own.
  - **The state is taken in one go** at the beginning of `save`: `asOneValue()`, the list of files, the folder's counter, `program`, and copies of the changed parts. Nothing waits in between, so no step of LeafPeek comes into it. The copies are held until both copies of the store have them.
  - **`saved` has for each path the counter of its last confirmed save,** in place of a `Found`, or null where that is not known, as today. When the save is confirmed, its files get the counter that was taken at its beginning, never the one of that moment. `program` is remembered in the same way.
  - **What is saved:** a file whose `version` is greater than its number in `saved`, with the parts that `changed` names, also when there are none. All parts of such a file when `asOneValue()` has its path, and when it has at most 64 KB. All parts, too, for a path that is not in `saved` or is null there, and for every file after another `program`.
  - **After loading,** each file that came in whole gets the folder's counter of that moment.
  - **A failed save** leaves `saved` alone. `isNewest` stays as it is: it sets all to null, so everything is written anew.
  - The comparison by time, `surely` and `same` go.
  - **`load` gives the pieces straight to the folder,** before the player is asked. A file that is not whole never gets its last piece, so it is not there and is only named. When loading stops, and when the player chooses to keep nothing, `clear()` empties the folder. An error of the folder is no error of reading: it stops the loading and does not make the file a damaged one.
  - **The end of the connection is no damage either.** The review of step 3 found an older fault: when the browser ends the connection while the files are read, each file after that was named as damaged. So after a file that cannot be read the list is asked for once more. When that fails too, the loading stops, nothing is named, and the player reads that it could not be loaded.
- **Changed:** `web/library/src/reader/work.ts`, only where the folder's form asks for it. `rust.ts`: the two functions of step 2 that join and cut go.
- **Changed as callers:** `tests/reader_page/both-worker.js`, `broken.mjs` and `full.mjs`, which use the folder's `read` and `write`.
- **Tests without a browser:** `keeping.test.ts`. The made-up store can already hold a save until the test lets it go (`waits` and `settle`), so nothing rests on time. All earlier cases stay in their meaning. One check changes: while the player is asked, the good files are in the folder already. New:
  - a change while the save waits: the store gets the state that was taken, and the next save the change. The same with a cut at the end of a part and with a deletion (criterion 16);
  - the same with a real `Pair` over two made-up stores, and the change between the first and the second (criterion 16);
  - a cut at the end of a part and a deletion, a refused save, and a new try that brings both; a refused save, then another change, then a good save that holds both (criterion 17);
  - the refused save lies there all the same: all is written whole (criterion 17);
  - one value in both copies, and one of them refuses the change: the next try is a whole one, and both are alike. The same with one copy alone, and with a file that grows beyond 64 KB (criterion 10);
  - a program anew, also while a save waits: that save's counter does not count for the new program (criterion 12);
  - a last part of a wrong length, with each of the two answers; a stop while loading, which leaves an empty folder (criterion 19).
- **The whole chain (criterion 18):** new `tests/browser/whole-chain.test.mjs` with `tests/reader_page/chain-worker.js`.
  - The page's functions can write a file, but not append, rename or remove one. So the test builds the program with one function more, which does that to the same folder. It has a feature of its own in `rust/web/Cargo.toml`, `tried`, that is never in what is given out. `make` in `tools/build-reader.mjs` can be asked for it.
  - LeafPeek itself is not started, so only the test changes files. `soon()` begins each save, and the worker waits for what `Keeping` tells.
  - The special sequences of the criterion come in a fixed order, and changes by chance with a set start between them.
  - One of them is there for the boundary, so that both faults are noticed for certain. Parts P and Q are changed, Q last, and saved: Q has the number N of that save. Then P alone is changed, which gets N + 1, and saved with nothing in between. Exactly P is put. "Greater or equal" puts Q too, and one number too far leaves P out.
  - The worker counts what is put, and measures each handing over (criterion 13).
  - **The program with `tried` is built in a folder of its own,** `rust/target/tried`. Cargo gives both programs the same name, and several files of tests build and read the reader at the same time, so one could get the other's.
  - **A file that takes the place of another counts as changed only where the bytes differ,** as Design, 4 says of a rename. The worker's own account does the same.
- **The line about this item in `tools/no-release-yet.txt`** (branch `overlay-alone-12`) says that no version may be given out between steps 2 and 4. It goes with this step. Whichever of the two branches comes into main second deletes it.
- **Done when:** `npm test` passes, and the reader's browser tests (`whole-chain`, `reader`, `after-a-fault`, `deleting`) pass and were not skipped. The site's tests of step 2 pass again. Planted faults that must be noticed: the counter taken at the end of the save (criterion 16); in `changed_since` "greater or equal", and one number too far (criterion 18).

## 5. In a real browser

- **New:** `tests/browser/large-files.test.mjs` with `tests/reader_page/large-worker.js`, and `tests/made-database.mjs`, which makes the made-up database with Node's own SQLite.
- **Beside it, as built:** `counted.js`, `visits.js`, `held-store.js` and `reader-that-breaks.js` in `tests/reader_page/` hold what several tests need, taken out of `chain-worker.js`, `kept.js` and `broken.js`. The fault during an open shop needs LeafPeek's whole reader, so it has a page and a worker of its own, `shop-breaks.js` and `shop-breaks-worker.js`.
- **What it holds:**
  - exactly 200,000,000 bytes, saved and opened, and then one byte more (criterion 1);
  - 40 changed pages of 110 MB (criterion 2);
  - no room, by the browser's test interface (criterion 8). **Corrected while building:** it works for both places, and no copy has to be made to refuse. The browser asks how much room is left when it opens a database, and seems to remember that for a while. In the trial the usual place had been opened before the limit was set, and the bucket after it. So the test keeps something in one visit, and in the next one sets the limit before anything is opened;
  - what 0.4.0 kept, with 5 MB and with 130 MB (criterion 10). `get` is counted while the first save runs: no old value is read;
  - a last part of a wrong length in both copies, put there by the test (criterion 19);
  - a fault during an open shop (criterion 12).
- **0.4.0's own code:** its `Hold`, `Keeping`, `Pair` and store are built from the tag `v0.4.0` into the test's folder, not kept in the repository. Where the tag is missing, these tests are skipped and say so, with the command that fetches it. That is the rule for all tests in a browser (CONTRIBUTING.md). Nobody counts this step as done with one of them skipped.
- **New:** `tests/reader_page/states.js`: says for the number of a save which files there are then, with their sizes and bytes. It changes a few parts with each number, and now and then cuts a file at the end of a part, deletes one or makes one again. The worker saves these states, and after a kill compares each copy with the state of the number in its own list (spec, after the criteria).
- **Changed:** `tests/browser/store.test.mjs` and `tests/reader_page/store-worker.js`: the 100 kills with two copies save these states, at moments left to chance.
- **The worst moments are made, not waited for** (criterion 5). `tests/reader_page/first-save-worker.js` already does this for the first save after the update: its copies hold still before a write, and the page asks the test for the kill (`/kill`). It gets the three things to save of the spec's table, each with its four moments, so 12 kills. What 0.4.0 left is written into both copies by 0.4.0's own `Pair`, since `first-version.js` fills the first copy only. The kill between the two copies of a file of 0.4.0 is the case in which only one copy has changed its form (criterion 10).
- **Only "during a write" cannot be held still.** There the kill comes right after the write was handed to the browser, as in today's test, and the state before and the new one are both right.
- **The planted fault "the list in a transaction of its own"** is a changed `store.js` that ends the first transaction, asks the page for the kill, and never begins the second one. So it always fails.
- **A refused copy in a real browser** (criteria 6 and 10): a case in `store.test.mjs` whose worker has one copy refuse, with a clock given to `Pair`.
- **Changed:** `tests/browser/hold.test.mjs`: a file in parts goes from tab to tab; and a tab of 0.4.0, the new version, and the old tab again, in one test (criterion 7).
- **Time:** the large file is made once for each run of the file. If the whole takes more than 60 seconds, the cases of 130 and 200 MB move to the tests that run only when they are asked for, and the implement round says so.
  **Result:** some 36 seconds by itself on the development Mac, so all cases stay in the common run.
- **Done when:** criteria 1, 2, 5 to 8, 10, 12, 15, 18 and 19 pass three times in a row.

## 6. By hand

- **Criteria 3, 4, 13 (first half) and 14** with the recorded shop and the scripts of the measurement of 30 December. Three rounds, with today's build next to it.
- **The first save after the update,** with 110 MB that 0.4.0 kept: its time, the pause of the reader, and the memory of the worker and the program, beside a save of the same file with 0.4.0 (criterion 14).
- **Criterion 1 in Firefox and WebKit** with the page of step 5.
- **On Windows,** by the Windows session: the browser tests of steps 4 and 5 in Edge, and the time of a save at 110 MB.
- **Done when:** the numbers stand in the implement round. A number that misses its limit goes to the orchestrator and is not explained away.

## 7. Documentation Sync

| Document | What | Trigger |
|---|---|---|
| `docs/design.md` | "What it keeps": parts, the numbers and which of them count as saved, what a copy gets that is behind or still has one value, how a file that comes in takes its place, memory in pieces, `KEPT_FORMAT` 2, why still not OPFS, what a full disk does; a dated line in the review history | Design-Decision |
| `docs/displays.md` | "Keeping a player's data": how much is written, what `why` can say, what an older reader does | Public-Display-API |
| `docs/browser-reader.md` | How files are taken out after a fault, if its words no longer fit | – |
| `docs/compatibility.md` | Only if step 6 shows something new for Firefox, WebKit or Edge | Compatibility |
| `docs/release-notes/upcoming/<this item>.md` | Large records are saved; less work for the computer; clear words when the browser refuses a save for want of room. No promise for a full disk | User-Visible |
| `docs/capabilities/apps/reader-in-browser`, `docs/capabilities/official-web-app/kept-between-visits` | As the spec declares | – |

- **Not changed:** `docs/privacy.md`, since what is kept, where and for whom stays the same. `docs/plugins.md`, since a plugin notices nothing. `README.md` names no limit.
- **The kit's item:** its spec says that `KEPT_FORMAT` stays 1 (section 6). A comment there corrects it. It also says that step 5a uses `page_take`, one file at a time, and measures the room that an old and a new file take together.

## Verification

What the tests cannot show:

- **A disk that is really full.** The three trials of the spec stay the only ones. The item `2026-12-30-the-browser-can-delete-leafpeek-s-data-when-the-disk-is-full-…` looks further.
- **A computer with little memory.** The first save of 130 MB is tried on the development Mac only.
- **A year of real records.** All large databases are made up.
- **Weeks of use.** How Chromium tidies up its files over a long time was tried for 600 saves only.

## Which step meets which criterion

| Criterion | Step |
|---|---|
| 1 | 5, 6 |
| 2, 15 | 3, 5 |
| 3, 4, 14 | 6 |
| 5, 7, 8 | 5 |
| 6 | 3, 5 |
| 9 | 1, 3 |
| 10 | 4, 5 |
| 11 | 2 |
| 12 | 2, 4, 5 |
| 13 | 2, 4, 5, 6 |
| 16, 17, 18 | 4 |
| 19 | 4, 5 |
