# Plan: LeafPeek in the browser saves only the changed parts of a large file

The spec says what and why. "Criterion" is a number of its list. All commands run in the item's worktree, heavy ones through the lock.

## Order

| Step | What | Rests on |
|---|---|---|
| 1 | The reason of a failed save, in plain words | – |
| 2 | Files in memory lie in pieces and know what has changed | – |
| 3 | The program hands files out and in piece by piece | 2 |
| 4 | The store knows files in parts | – |
| 5 | Saving and loading by parts | 1, 3, 4 |
| 6 | Kills, two tabs, room, old data, in a real browser | 5 |
| 7 | The measurements by hand | 6 |
| 8 | Documents | 7 |

- **Steps 1, 2 and 4 can be built side by side.** They share no file but `store.ts` (1 and 4); 1 is small and goes first there.
- **The riskiest part is step 5.** It comes after both sides exist with their own tests.
- **Before the kit's steps 5a and 5b,** which change `keeping.ts`, `rust.ts` and the taking in of files. If one of them has begun when this item starts, the orchestrator decides which waits.

## 1. The reason of a failed save

- **Changed:** `web/library/src/reader/store.ts`: `save` keeps the first error; an `abort` that throws changes nothing. `web/library/src/reader/keeping.ts`: `words` has the table of the spec, Design, 9.
- **Tests:** `web/library/test/reader/keeping.test.ts`: each row of the table. New `web/library/test/reader/store.test.ts`: a made-up `IDBDatabase` whose `put` throws and whose `abort` throws too.
- **Done when:** criterion 9 holds, and `npm test` passes.

## 2. Files in memory

- **Changed:** `rust/files/src/memory.rs`
  - `Entry::File` holds pieces of 64 KB, the size, the time, and the numbers of the spec, Design, 4: one for each 4 KB, and for the file "changed" and "made". One counter for the whole folder.
  - One private function takes new bytes over an old file: it asks for all memory first, then compares and copies. `write`, `write_new_private` and `rename` over a file use it. `append` and `append_line` use its second half.
  - The comparison takes 64 bytes at once.
  - A change of the size alone gives the file a new "changed". A new entry gets a new "made", and so does each file that `rename` moves to a path where no file was, also below a folder. Without that it would keep its old numbers under a name that was never saved. A removal counts up too.
  - `look_at` gives one piece at a time.
  - The rule of `all()` stays: nothing is asked for while the lock is held that can end the program.
  - `Found` gets `version`, the file's "changed". `walk` gives the folder's counter with the list, from under the same lock. New: `changed_since(path, version)`: which parts, and whether these are all because "made" is newer.
- **Changed as callers:** `rust/web/src/page.rs` (`look_at_file`), so that everything builds.
- **Tests:**
  - `rust/files/tests/both.rs` goes on as it is: memory and disk behave alike.
  - New `rust/files/tests/parts.rs`: criterion 11 against plain lists of bytes, the random changes and each single case that it names; a file that grows a thousand times (criterion 13, second half), with an allocator that counts; a refused piece of memory leaves the file as it was.
- **Done when:** `cargo dev test` passes, and a planted fault in the comparison (it leaves out the last 64 bytes) fails `parts.rs`. So do three more: a cut at the end of a part gives no new number, a renamed file keeps its "made", and a file made again after a deletion gets its old numbers.

## 3. Out and in, piece by piece

- **Changed:** `rust/web/src/page_exports.rs`, `rust/web/src/page.rs`, `rust/host/src/in_browser.rs`
  - `page_files` gives `version` with each file, and the folder's counter.
  - New `page_changed(version)`: the path stands in the room; the answer is what `changed_since` says.
  - `page_file` becomes `page_piece(at)`: the bytes from there to the end of the piece of 64 KB, where they lie.
  - `page_put_back` becomes `page_take(path length, size, at)`: takes at most 1 MB of a file whose whole size is said with the first piece. All memory is asked for with that one, so that the later ones cannot fail. Over an old file it compares. Step 5a of the kit uses this same function.
- **Changed:** `web/library/src/reader/rust.ts`: `Folder` (declared in `keeping.ts`) as step 5 needs it: `walk` with the counter, `changed(path, since)`, `read(path, at, length)`, `take(path, size, pieces)`, `clear()`, and `program`, a number that is another one after `anew`. `anew` copies piece by piece.
- **Until step 5** `keeping.ts` gets whole files through a small function in `rust.ts` that joins the pieces. Step 5 removes it.
- **Changed as callers:** `tests/reader_page/both-worker.js`, `broken.mjs` and `full.mjs`, which use the folder's `walk`, `read` and `write`.
- **Tests:** `web/library/test/reader/rust.test.ts`; `rust/host/tests/handed.rs` and `breaks.rs`; the browser test `after-a-fault.test.mjs`, which takes files out after many kinds of fault, passes with its checks unchanged.
- **Done when:** these pass, and `npm run build:app` was run and its files are committed.

## 4. The store

- **Changed:** `web/library/src/reader/store.ts`
  - `save(changed, gone, list)`: `changed` gives for each path its size, its parts by number, and whether these are all of them. A file of at most 64 KB always comes whole. The store puts it under its path, and a larger one as parts under `[path, number]`.
  - For each file in `changed`, also one without a single part, it takes away the other form and the parts behind the end, in the same transaction. For each in `gone` it takes away both forms.
  - **One value in place of parts** (spec, Design, 3): of a large file of which only some parts are given, the store asks in the same transaction whether a value lies under its path (`getKey`). If so, it reads that value, lays the parts over it, puts all parts and takes the value away. It remembers no answer. The transaction is committed only after these answers.
  - New function `laidOver(old bytes, size, parts)`: a file with changed parts over it, cut or longer as the new size says. It throws when a part of the new file comes from neither side.
  - `read(path, size, take)` hands over piece after piece, at most 1 MB in one question to the browser, and says at the end whether the file is whole.
  - `paths()` gives each path once, whatever its form.
- **Changed:** `web/library/src/reader/pair.ts`
  - `lookAt` uses `read` without keeping anything.
  - `whole`, for a copy that is behind, gives each file of the new list with all its parts. If `changed` has all of them, it takes those. Else it reads the file from the newer copy and uses `laidOver` with whatever parts wait. Today it passes on what stands in `changed` and reads only the other files (`pair.ts:165`), which would lose a part that the copy missed before.
  - What it reads is checked against the newer copy's own list, and not against the new one as today (`pair.ts:167`), which can already have another size.
  - Files that the new list does not have are taken away, as today. The copy that is behind stays the first to be written.
  - It holds the files in memory for that one transaction, as today.
  - The time limit for one file (`FOR_A_FILE`) holds for each question.
- **Changed as callers:** `keeping.ts`, which gives all parts of each changed file until step 5; `tests/reader_page/*.js`, which call `save` and `read`.
- **Not changed:** a browser with one copy only has no `Pair` between (`pair.ts:79`). That is why one value in place of parts is the store's matter and not the pair's.
- **Tests, without a browser:** `web/library/test/reader/made-up-store.ts` gets both forms and uses the real `laidOver`. `pair.test.ts` and `deleting.test.ts` go on. New in `pair.test.ts`, with the clock that it already gives to `Pair`, so that nobody waits a minute:
  - one copy refuses a change of part X, then a save changes only part Y: of the same file, and of another one. The same with a cut at the end of a part and a deletion in the refused save (criterion 6);
  - one value in both copies, and one of them refuses the change: the next try is a whole one, and both are alike (criterion 10).
- **Tests, in the browser,** new cases in `store.test.mjs`: whole to parts and back; shorter; a missing part, one of a wrong length, one too many, each told as damaged; one value of which only some parts are given, in two copies and in one alone; a file cut at the end of a part, with no part given; a deletion of both forms; the count of what is put (criteria 2 and 15).
- **Done when:** these pass in Chromium, and each new case fails with its planted fault. Two of these must be: a copy that is behind gets the changed parts alone, and parts are put beside an old value.

## 5. Saving and loading by parts

- **Changed:** `web/library/src/reader/keeping.ts`
  - **The state is taken in one go** at the beginning of `save`: the list of files, the folder's counter, `program`, and copies of the changed parts. Nothing waits in between, so no step of LeafPeek comes into it. The copies are held until both copies of the store have them.
  - **`saved` has for each path the counter of its last confirmed save,** in place of a `Found`, or null where that is not known, as today. When the save is confirmed, its files get the counter that was taken at its beginning, never the one of that moment. `program` is remembered in the same way.
  - **What is saved:** a file whose `version` is higher than its number in `saved`, with the parts that `changed` names, also when there are none. All parts for a path that is not in `saved` or is null there, for a file of at most 64 KB, and for every file after another `program`.
  - **After loading,** each file that came in whole gets the folder's counter of that moment.
  - **A failed save** leaves `saved` alone. `isNewest` stays as it is: it sets all to null, so everything is written anew.
  - The comparison by time, `surely` and `same` go.
  - `load` takes pieces straight into the folder. A file that turns out not to be whole is taken out again and named. When loading stops, the folder is emptied, so that LeafPeek never starts with a part of it.
- **Changed:** `web/library/src/reader/work.ts`, only where the folder's form asks for it. `rust/host/src/in_browser.rs`: `KEPT_FORMAT` is 2, with the reason.
- **Removed:** the function of step 3 that joins pieces.
- **Tests:** `keeping.test.ts`. The made-up store can already hold a save until the test lets it go (`waits` and `settle`), so nothing rests on time. All earlier cases stay in their meaning. New:
  - a change while the save waits: the store gets the state that was taken, and the next save the change. The same with a cut at the end of a part and with a deletion (criterion 16);
  - the same with a real `Pair` over two made-up stores, and the change between the first and the second (criterion 16);
  - a cut at the end of a part and a deletion, a refused save, and a new try that brings both; a refused save, then another change, then a good save that holds both (criterion 17);
  - the refused save lies there all the same: all is written whole (criterion 17);
  - a program anew, also while a save waits: that save's counter does not count for the new program (criterion 12);
  - a stop while loading leaves an empty folder; the parts that are asked for.
- **Done when:** `npm test` passes and the reader's browser tests (`reader.test.mjs`, `after-a-fault.test.mjs`, `deleting.test.mjs`) pass and were not skipped. A planted fault that takes the counter at the end of the save must fail the tests of criterion 16.

## 6. In a real browser

- **New:** `tests/browser/large-files.test.mjs` with `tests/reader_page/large-worker.js`, and `tests/made-database.mjs`, which makes the made-up database with Node's own SQLite.
- **What it holds:**
  - 195 MB, saved and opened (criterion 1);
  - 40 changed pages of 110 MB (criterion 2);
  - no room, by the browser's test interface, which was seen to work for the bucket, and with a copy that refuses for the usual place, where it did not (criterion 8);
  - what 0.4.0 kept. `tests/reader_page/first-version.js` shows how an older form is written; 0.4.0's own `Keeping` and `Pair` are built from the tag `v0.4.0` into the test's folder, not kept in the repository (criterion 10);
  - a fault during an open shop (criterion 12).
- **New:** `tests/reader_page/states.js`: says for the number of a save which files there are then, with their sizes and bytes. It changes a few parts with each number, and now and then cuts a file at the end of a part, deletes one or makes one again. The worker saves these states, and after a kill compares all that is there with the state of the number in the list (spec, after criterion 17).
- **Changed:** `tests/browser/store.test.mjs` and `tests/reader_page/store-worker.js`: the 100 kills with two copies save these states, at moments left to chance.
- **The worst moments are made, not waited for** (criterion 5). `tests/reader_page/first-save-worker.js` already does this for the first save after the update: its copies hold still before a write, and the page asks the test for the kill (`/kill`). It gets the three things to save of the spec's table, each with its four moments. What 0.4.0 left is written into both copies by 0.4.0's own `Pair`, as above, since `first-version.js` fills the first copy only. So there are 12 kills, each for certain. The kill between the two copies of a file of 0.4.0 is the case in which only one copy has changed its form (criterion 10).
- **Only "during a write" cannot be held still.** There the kill comes right after the write was handed to the browser, as in today's test, and the state before and the new one are both right.
- **A refused copy in a real browser** (criteria 6 and 10): a case in `store.test.mjs` whose worker has one copy refuse, with a clock given to `Pair`.
- **Changed:** `tests/browser/hold.test.mjs`: a file in parts goes from tab to tab (criterion 7).
- **Time:** the large file is made once for each run of the file. If the whole takes more than 60 seconds, the case of 195 MB moves to the tests that run only when they are asked for, and the implement round says so.
- **Done when:** criteria 1, 2, 5 to 8, 10, 12 and 15 pass three times in a row.

## 7. By hand

- **Criteria 3, 4, 13 (first half) and 14** with the recorded shop and the scripts of the measurement of 30 December. Three rounds, with today's build next to it.
- **Criterion 1 in Firefox and WebKit** with the page of step 6.
- **On Windows,** by the Windows session: the browser tests of step 6 in Edge, and the time of a save at 110 MB.
- **Done when:** the numbers stand in the implement round. A number that misses its limit goes to the orchestrator and is not explained away.

## 8. Documentation Sync

| Document | What | Trigger |
|---|---|---|
| `docs/design.md` | "What it keeps": parts, the numbers and which of them count as saved, what a copy gets that is behind or still has one value, memory in pieces, `KEPT_FORMAT` 2, why still not OPFS, what a full disk does; a dated line in the review history | Design-Decision |
| `docs/displays.md` | "Keeping a player's data": how much is written, what `why` can say, what an older reader does | Public-Display-API |
| `docs/browser-reader.md` | How files are taken out after a fault, if its words no longer fit | – |
| `docs/compatibility.md` | Only if step 7 shows something new for Firefox, WebKit or Edge | Compatibility |
| `docs/release-notes/upcoming/<this item>.md` | Large records are saved; less work for the computer; clear words when the browser refuses a save for want of room. No promise for a full disk | User-Visible |
| `docs/capabilities/apps/reader-in-browser`, `docs/capabilities/official-web-app/kept-between-visits` | As the spec declares | – |

- **Not changed:** `docs/privacy.md`, since what is kept, where and for whom stays the same. `docs/plugins.md`, since a plugin notices nothing. `README.md` names no limit.
- **The kit's item:** its spec says that `KEPT_FORMAT` stays 1 (section 6). A comment there corrects it, and says that step 5a uses `page_take`.

## Verification

What the tests cannot show:

- **A disk that is really full.** The three trials of the spec stay the only ones. The item `2026-12-30-the-browser-can-delete-leafpeek-s-data-when-the-disk-is-full-…` looks further.
- **A year of real records.** All large databases are made up.
- **Weeks of use.** How Chromium tidies up its files over a long time was tried for 600 saves only.

## Which step meets which criterion

| Criterion | Step |
|---|---|
| 1 | 6, 7 |
| 2, 15 | 4, 6 |
| 3, 4, 14 | 7 |
| 5, 7, 8 | 6 |
| 6, 10 | 4, 6 |
| 12 | 5, 6 |
| 9 | 1 |
| 11 | 2 |
| 13 | 2, 7 |
| 16, 17 | 5 |
