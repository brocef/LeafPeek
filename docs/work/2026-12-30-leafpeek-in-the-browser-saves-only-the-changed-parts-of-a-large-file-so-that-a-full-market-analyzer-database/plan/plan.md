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
  - `Entry::File` holds pieces of 64 KB, the size, the time, and for each 4 KB the number of the change that last gave it other bytes. One counter for the whole folder.
  - One private function takes new bytes over an old file: it asks for all memory first, then compares and copies. `write`, `write_new_private` and `rename` over a file use it. `append` and `append_line` use its second half.
  - The comparison takes 64 bytes at once.
  - `look_at` gives one piece at a time.
  - The rule of `all()` stays: nothing is asked for while the lock is held that can end the program.
  - `Found` gets `version`, the highest number in the file. New: `changed_since(path, version)`, the parts' numbers.
- **Changed as callers:** `rust/web/src/page.rs` (`look_at_file`), so that everything builds.
- **Tests:**
  - `rust/files/tests/both.rs` goes on as it is: memory and disk behave alike.
  - New `rust/files/tests/parts.rs`: criterion 11 against a plain list of bytes; a file that grows a thousand times (criterion 13, second half), with an allocator that counts; a refused piece of memory leaves the file as it was.
- **Done when:** `cargo dev test` passes, and a planted fault in the comparison (it leaves out the last 64 bytes) fails `parts.rs`.

## 3. Out and in, piece by piece

- **Changed:** `rust/web/src/page_exports.rs`, `rust/web/src/page.rs`, `rust/host/src/in_browser.rs`
  - `page_files` gives `version` with each file.
  - New `page_changed(version)`: the path stands in the room; the answer is the list of parts.
  - `page_file` becomes `page_piece(at)`: the bytes from there to the end of the piece of 64 KB, where they lie.
  - `page_put_back` becomes `page_take(path length, size, at)`: takes at most 1 MB of a file whose whole size is said with the first piece. All memory is asked for with that one, so that the later ones cannot fail. Over an old file it compares. Step 5a of the kit uses this same function.
- **Changed:** `web/library/src/reader/rust.ts`: `Folder` as step 5 needs it: `walk`, `changed(path, since)`, `read(path, at, length)`, `take(path, size, pieces)`, `clear()`, and `program`, a number that is another one after `anew`. `anew` copies piece by piece.
- **Until step 5** `keeping.ts` gets whole files through a small function in `rust.ts` that joins the pieces. Step 5 removes it.
- **Tests:** `web/library/test/reader/rust.test.ts`; `rust/host/tests/handed.rs` and `breaks.rs`; the browser test `after-a-fault.test.mjs`, which takes files out after many kinds of fault, passes unchanged.
- **Done when:** these pass, and `npm run build:app` was run and its files are committed.

## 4. The store

- **Changed:** `web/library/src/reader/store.ts`
  - `save(changed, gone, list)`: `changed` gives for each path its size, its parts by number, and whether these are all of them. The store puts a file of at most 64 KB under its path, and else its parts under `[path, number]`. It takes away the other form and the parts behind the end, in the same transaction.
  - `read(path, size, take)` hands over piece after piece, at most 1 MB in one question to the browser, and says at the end whether the file is whole.
  - `paths()` gives each path once, whatever its form.
- **Changed:** `web/library/src/reader/pair.ts`
  - `lookAt` uses `read` without keeping anything.
  - `whole` reads a file of the newer copy and gives it to the one behind. It holds the files in memory for that one transaction, as today.
  - The time limit for one file (`FOR_A_FILE`) holds for each question.
- **Changed as callers:** `keeping.ts`, which gives all parts of each changed file until step 5; `tests/reader_page/*.js`, which call `save` and `read`.
- **Tests:** `web/library/test/reader/made-up-store.ts` gets both forms. `pair.test.ts` and `deleting.test.ts` go on. New cases in `store.test.mjs` in the browser: whole to parts and back; shorter; a missing part, one of a wrong length, one too many, each told as damaged; the count of what is put (criteria 2 and 15).
- **Done when:** these pass in Chromium, and each new case fails with its planted fault.

## 5. Saving and loading by parts

- **Changed:** `web/library/src/reader/keeping.ts`
  - It remembers the folder's highest number at the last confirmed save, and `program`. A file with a higher one is saved with the parts since then. After another `program` all count as changed.
  - The comparison by time, `surely` and `same` go.
  - `load` takes pieces straight into the folder. A file that turns out not to be whole is taken out again and named. When loading stops, the folder is emptied, so that LeafPeek never starts with a part of it.
- **Changed:** `web/library/src/reader/work.ts`, only where the folder's form asks for it. `rust/host/src/in_browser.rs`: `KEPT_FORMAT` is 2, with the reason.
- **Removed:** the function of step 3 that joins pieces.
- **Tests:** `keeping.test.ts`: a failed save, then another change, then a good save holds both; a program anew; a stop while loading leaves an empty folder; the parts that are asked for. All earlier cases stay in their meaning.
- **Done when:** `npm test` passes and the reader's browser tests (`reader.test.mjs`, `after-a-fault.test.mjs`, `deleting.test.mjs`) pass and were not skipped.

## 6. In a real browser

- **New:** `tests/browser/large-files.test.mjs` with `tests/reader_page/large-worker.js`, and `tests/made-database.mjs`, which makes the made-up database with Node's own SQLite.
- **What it holds:**
  - 195 MB, saved and opened (criterion 1);
  - 40 changed pages of 110 MB (criterion 2);
  - no room, by the browser's test interface, which was seen to work for the bucket, and with a copy that refuses for the usual place, where it did not (criterion 8);
  - what 0.4.0 kept. `tests/reader_page/first-version.js` shows how an older form is written; 0.4.0's own `Keeping` and `Pair` are built from the tag into the test's folder, not kept in the repository (criterion 10);
  - a fault during an open shop (criterion 12).
- **Changed:** `tests/browser/store.test.mjs`: the 100 kills with two copies use a file in parts, each part with the number of its save, and the three special moments of criterion 5. The test counts how often it met each moment and fails when one was never met. `tests/browser/hold.test.mjs`: a file in parts goes from tab to tab (criterion 7).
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
| `docs/design.md` | "What it keeps": parts, the numbers, memory in pieces, `KEPT_FORMAT` 2, why still not OPFS, what a full disk does; a dated line in the review history | Design-Decision |
| `docs/displays.md` | "Keeping a player's data": how much is written, what `why` can say, what an older reader does | Public-Display-API |
| `docs/browser-reader.md` | How files are taken out after a fault, if its words no longer fit | – |
| `docs/compatibility.md` | Only if step 7 shows something new for Firefox, WebKit or Edge | Compatibility |
| `docs/release-notes/upcoming/<this item>.md` | Large records are saved; less work for the computer; clear words when there is no room | User-Visible |
| `docs/capabilities/apps/reader-in-browser`, `docs/capabilities/official-web-app/kept-between-visits` | As the spec declares | – |

- **Not changed:** `docs/privacy.md`, since what is kept, where and for whom stays the same. `docs/plugins.md`, since a plugin notices nothing. `README.md` names no limit.
- **The kit's item:** its spec says that `KEPT_FORMAT` stays 1 (section 6). A comment there corrects it, and says that step 5a uses `page_take`.

## Verification

What the tests cannot show:

- **A disk that is really full.** The three trials of the spec stay the only ones. The separate item, if it is wanted, looks further.
- **A year of real records.** All large databases are made up.
- **Weeks of use.** How Chromium tidies up its files over a long time was tried for 600 saves only.

## Which step meets which criterion

| Criterion | Step |
|---|---|
| 1 | 6, 7 |
| 2, 15 | 4, 6 |
| 3, 4, 14 | 7 |
| 5, 6, 7, 8, 10, 12 | 6 |
| 9 | 1 |
| 11 | 2 |
| 13 | 2, 7 |
