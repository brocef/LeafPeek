# Plan: the plugin kit has a database

The [spec](../spec/spec.md) says what and why. "S4" means its section 4, "C3" its criterion 3.

## Order

| Step | What | After | Merged by itself? |
|---|---|---|---|
| 1 | SQLite as a small program | – | yes |
| 2 | The reader takes changed parts | – | yes |
| 3 | The manifest's line and the frame's policy | – | yes, after the owner's word on question 2 |
| 4 | The kit's database, in the memory and in tests | 1 | yes |
| 5 | With Node, on the disk | 4 | yes |
| 6 | The whole way in a browser | 2, 3, 4 | yes |
| 7 | Measured everywhere | 5, 6 | its numbers are a comment |
| 8 | Example, documents, records | 6 | yes |

- **Side by side:** 1, 2 and 3 touch different files. Later 5 and 6 can run together; both touch `web/plugin-kit/built/`, so the second one merged builds it again.
- **Until step 6 no plugin has a database in a browser:** `open` says that it is not there yet.
- **The riskiest step is 6.** All its parts are tested by themselves before it.

**Each step:** one agent, `npm ci` in its worktree first, the tests it names while building, then one full run before the merge, on a Mac and on the Windows PC. Heavy runs take turns with `lockf -k /tmp/mac-heavy-tests.lock`. The trial's code (commit 6e7913421) may be read and not copied unseen: S1 lists what it gave wrongly.

## Steps

### 1. SQLite as a small program

- **New:** `rust/kit-store/Cargo.toml`, `build.rs`, `sqlite-asks.txt`, `src/lib.rs` (the calls from JavaScript), `src/pieces.rs` (SQLite's file layer, which notes the changed parts), `src/answers.rs` (values in and out, 16 MB at most), `src/allowed.rs` (which statements and pragmas, by SQLite's own authorizer). `tools/build-store.mjs`, which writes `web/plugin-kit/built/plugin-store.wasm`.
- **Changed:** `rust/Cargo.toml` and `rust/Cargo.lock` (the package), `.gitignore` (the built file), the root's `package.json` (`build:store`), `rust/dev/tests/repository/rules.rs` and `AGENTS.md` (who may have `unsafe`, after the owner's word on question 3). `tools/build-reader.mjs` and the new tool share what both need: Clang, the archiver, the list of licences.
- **Tests,** in `rust/kit-store/tests/`, run on the computer itself and not as WebAssembly: each row of S1's table of values; each refused statement; two statements in one; the changed parts after a change, after one taken back and after the file grew, compared with the whole file before and after; a full database; the time limit with a clock that the test sets. `tests/node/plugin-store.test.mjs` loads the built file: size (C14), the memory's limit, "out of memory" and then a next question.
- **On Windows:** the same, with LLVM's archiver.

### 2. The reader takes changed parts

- **Changed:**
  - `rust/files/src/memory.rs` and `memory/pieces.rs`: `change_parts(path, change)`. It looks at everything first, gets its memory before the lock, and gives a part a new number only when its bytes differ. What is being gathered is kept for each caller apart, and not in the one place that `take` has.
  - `rust/host/src/plugins/room.rs`: LeafPeek's own databases go by their row alone; `most` for a database.
  - `rust/web/src/shut_in/own_files.rs`: the message `change` in pieces, the version in the answers of `read` and `change`, and the look at the header. `write` and `append` refuse `.sqlite3`.
  - `rust/web/src/shut_in.rs`: what a plugin had gathered goes with its end.
  - `tests/room.json`: cases of a database beside small files, for own plugins and for those from files.
- **Tests:** `rust/files/tests/parts.rs`: random changes against a plain copy, and `changed_since` after each; each refusal of C7 with the file unchanged; memory refused in the middle. `rust/web/src/shut_in/tests.rs`: an end after the first piece, two plugins that hand over in turns, another version. `web/library/test/reader/room.test.ts` takes the new cases of `room.json`.
- **On Windows:** `cargo dev test` has all of it.

### 3. The manifest's line and the frame's policy

- **Changed:**
  - `rust/host/src/plugins/package.rs`, `web/plugin-kit/src/declared.ts` and `tests/plugin-manifests.json`: `database`, true or false.
  - `rust/host/src/plugins/loaded.rs`: the word `database` in what the player agrees to. `web/library/src/pages/plugin-words.ts`: its sentence, in a group of its own, "It keeps".
  - `tools/plugin-files.mjs`, `official-web-app/shared/reader-files.ts`, `official-web-app/Caddyfile`: `'wasm-unsafe-eval'` in the frame's policy.
  - `tests/browser/plugin-apart.test.mjs`: what has to be measured before strangers' plugins are loaded in WebKit (S2).
- **Tests that change on purpose:** "WebAssembly from bytes" (`tests/browser/ways-out-servers.mjs`, for `plugin-ways-out.test.mjs` here and in `official-web-app/test/browser/`); the policies in `tests/node/plugin-files.test.mjs`, `tests/node/reader-page.test.mjs`, `official-web-app/test/plain/reader-files.test.ts` and `official-web-app/test/container/compose.test.ts`.
- **New tests:** `tests/browser/plugin-goes-wrong.test.mjs`: an endless loop in WebAssembly in a plugin from a file is ended like one in JavaScript. `rust/host/tests/loaded.rs`: an update that begins to ask waits for the player's word (C10).
- **Also run:** `npm test` and `npm run test:full` in `official-web-app/`, after `npm run library`.
- **On Windows:** the tests in a browser, with Chrome's engine.

### 4. The kit's database, in the memory and in tests

- **New:** `web/plugin-kit/src/database.ts` (what the plugin calls, and its errors), `web/plugin-kit/src/database-program.ts` (loads the program and speaks with it), `web/plugin-kit/src/database-opening.ts` (S5: journal, length, header, check), `tests/plugin-database.json` (the cases of C2), `web/plugin-kit/test/database.test.ts`.
- **Changed:** `leafpeek.ts` and `index.ts` (the types), `kit.ts` (hands it over, by the manifest's line), `files.ts` (names that end in `.sqlite3`), `files-in-memory.ts`, `stage.ts` and `testing.ts` (a plugin with a database can be played), `limits.ts`.
- **One small inner interface** for "read the file" and "hand over these parts", with the version in both. The memory has it here, the disk in step 5, the guard in step 6.
- **Tests:** all cases of `tests/plugin-database.json`; the store of 0.4.0 against `node:sqlite` (C1); each file of C6, unchanged afterwards; `whole` within `whole`, with a promise, and with an error that the plugin catches; `saved` while changes go on; a hand-over that is refused and comes again with the next; the clock (C12).
- **On Windows:** `npm test`.

### 5. With Node, on the disk

- **Changed:** `web/plugin-kit/src/files-on-disk.ts` (the inner interface: whole file, flushed, renamed; the look at size and time before it), `node.ts` (reads the program beside `node.mjs`, and says `npm run build:store` where it is missing), `web/plugin-kit/built/node.mjs`.
- **Tests:** in `web/plugin-kit/test/database.test.ts` with folders of the test's own: a file that somebody else changed meanwhile is not written over; a write that fails leaves the old file; the pace, with a clock that the test sets. `tests/node/plugin-in-node.test.mjs`: a plugin with a database, run as `leafpeek run` does it, ended in the middle of changes and started again.
- **On Windows:** the same. The rename over an open file is the place to look at.

### 6. The whole way in a browser

- **Changed:**
  - `tools/plugin-files.mjs` and `tools/build-reader.mjs`: `plugin-store.wasm` among the reader's files, with its licences.
  - `web/library/src/reader/plugins/files.ts` and `handed.ts`: the program goes only to a plugin that asks. `allowed.ts`: the budget by the database's room.
  - `web/library/src/reader/rust.ts` and `work.ts`: the version with a file that is read.
  - `web/plugin-kit/src/shut-in/files.ts`, `worker.ts` and `guard.ts`: the hand-over in pieces; the last one at the goodbye; the kit takes `WebAssembly` for itself before the name goes.
  - `web/plugin-kit/built/`, `web/library/reader/worker.js` and `leafpeek/host/web/app/`, each by its command (`build:kit`, `build:shut-in`, `build:app`).
- **New:** `tests/browser/plugin-database.test.mjs`: the cases of C2 and C1 in three browsers; an end after the first and after the last piece (C3); the random changes with a reload (C4); the bytes that the storage gets (C5); the files of C6; full (C8); no end and too much (C9); a plugin from a file over a reload (C10); a page without such a plugin does not load the program (C14).
- **Also run:** all of `npm run test:browser`, and nothing skipped. `plugin-ways-out` in three browsers is C11.
- **A first look at the time:** opening 120 MB and one hand-over, on the Mac and in Chrome on the Windows PC. An opening above 5 seconds stops the step, and the lead decides.

### 7. Measured everywhere

- **New:** `tests/browser/measure/database.mjs`, run by hand, and its line in `docs/browser-reader.md`. The large stores are made by `tests/made-database.mjs`, which gets sizes of 120 and 180 MB.
- **What:** the table in S8. Three runs each, load below 4 before each, the smallest and the largest written down.
- **Done when** the numbers are a comment on this item and on the Market Analyzer's, with each limit held or named as missed (C16).

### 8. Example, documents, records

- **New:** `examples/plugins/boss-log.js`, a plugin with a database, and its test beside those of the other examples (C15).
- **Changed:** the documents below; the records that `capabilities.yaml` names, by `tcw capabilities` and `tcw taxonomy`.
- **Also:** the sentence in the parent's spec, section 6, that up to 15 seconds can be lost becomes what S4 says.
- **C13** is looked at here: a comparison with `main` of the three files that it names.

## Files that others touch too

The Progression Tracker's plan is on the branch `tracker-in-typescript`. The Debugger's was not there to read, so its column is assumed.

| File | Here | Tracker | Debugger |
|---|---|---|---|
| `web/plugin-kit/built/`, `web/library/reader/worker.js`, `leafpeek/host/web/app/` | 4, 5, 6 | yes | probably |
| `web/plugin-kit/src/files.ts`, `files-in-memory.ts`, `index.ts` | 4 | its steps 1 and 2 | perhaps |
| `rust/host/src/plugins/room.rs`, `tests/room.json` | 2 | yes | no |
| `rust/web/src/shut_in/tests.rs` | 2 | yes | perhaps |
| `rust/Cargo.toml`, `rust/Cargo.lock` | 1 | yes | probably |
| `docs/plugins.md`, `docs/design.md`, `docs/browser-reader.md` | 8 | yes | probably |

**The built files are never merged by hand:** whoever merges second runs the build commands again. The Tracker's step 1 gives an error of `leafpeek.files` a field `reason`. Step 4 here uses it if it is in `main` by then.

## Documentation Sync

One block, in step 8:

- **`docs/plugins.md`** [Public-Plugin-API]: "A database", the manifest's line, and "What the kit has".
- **`docs/browser-reader.md`** (the guide that `docs/displays.md` points to): the policy and why the word is back, how changes are handed over, the room, the tests, the new file among the reader's files.
- **`docs/displays.md`** [Public-Display-API]: the new word `database` in what a page shows before loading.
- **`docs/design.md`** [Design-Decision]: "A plugin has no WebAssembly" is replaced, with the measurement and the date; the database, and why not the whole file.
- **`docs/privacy.md`** [Privacy]: what a plugin may keep.
- **`docs/compatibility.md`** [Compatibility]: a database in each browser, with its test.
- **`CONTRIBUTING.md`** [Development-Workflow] and **`AGENTS.md`** [Agent-Rules]: `npm run build:store`, and `unsafe` in `rust/kit-store`.
- **`docs/release-notes/upcoming/2026-12-29-the-plugin-kit-has-a-database.md`** [User-Visible]: under "For plugin authors", and one sentence for who has a page of their own: the frame's policy changed.

These do not fire: `README.md`, `docs/for-developers.md` (no command changes), `docs/bundled-plugins.md`, the screenshots, `docs/recordings.md`, `docs/game-data.md`, `docs/items.md`.

## Verification

What the tests cannot show:

- **The numbers** of step 7.
- **Safari itself.** The tests have Playwright's WebKit. The owner can try it with the Market Analyzer, when that is moved.
- **A computer with little memory.** Nobody has one here. The comment of step 7 says so.
- **The three scenarios of the QA plan.**

## Each criterion and its step

| C | Step | C | Step |
|---|---|---|---|
| 1 | 4, 5, 6 | 9 | 1, 6 |
| 2 | 4, 6 | 10 | 3, 6 |
| 3 | 2, 6 | 11 | 3, 6 |
| 4 | 2, 6 | 12 | 4 |
| 5 | 6 | 13 | 8 |
| 6 | 4, 6 | 14 | 1, 6 |
| 7 | 2 | 15 | 8 |
| 8 | 1, 2, 6 | 16 | 7 |
