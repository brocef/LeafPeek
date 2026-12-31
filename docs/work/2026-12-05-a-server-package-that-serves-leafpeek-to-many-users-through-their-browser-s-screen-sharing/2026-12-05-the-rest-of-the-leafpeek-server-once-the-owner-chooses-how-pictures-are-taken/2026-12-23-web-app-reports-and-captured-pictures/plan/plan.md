# Plan: development mode for LeafPeek in the browser

"The site" is `official-web-app/`. Paths without a beginning are from the repository's top. Each step ends with `cargo dev test`, `npm test`, `cargo run -p leafpeek -- check-rules ..` and `tcw validate` passing, and is a commit or a few that can be merged alone.

**What proves a step** is named with it. A check that guards something is seen to fail once before it counts, by planting the fault it is for.

## Forms that several steps share

- **A request**, from the page's program through the worker, the site and the keeper, is: 4 bytes with the length of the head (little-endian), the head as JSON in UTF-8, then the pixels, if any. The head holds `number`, `ask` (the plugin's `collect` as it is), and with a picture `width`, `height`, `age` (seconds since the last look), `window`, `time`, `pictures_from`, `counted` and `readings` (the text of `readings.json`).
- **Pixels** are LeafPeek's own: blue, green, red, row by row, 3 bytes each. So nothing is converted in the step, and 2560x1440 is 11 MB.
- **An answer** is one line of JSON: `answers`, the list of `collected` and `tasks` messages for the plugin.
- **`number`** is a whole number that the plugin counts up from 1 in each of its runs, after a random beginning, so that two runs do not share numbers.

## Step 0. Three trials, whose code is thrown away

In a worktree of its own, on no branch that is merged. What was found goes into a comment of this item, with the numbers.

| Trial | How | It is enough when | If not |
|---|---|---|---|
| **A large body** | A route `.reader.ts` in the reader's folder and the checks in `only-ours.ts`, with `npm run dev`; a page in Chromium or Edge sends 15, 25 and 33 MB, then one that must be refused | The route gets every byte (checksum), at each size. The refused one has its answer while its body is still unsent (Node counts the bytes read) | The worker sends the picture in parts of 8 MB, put together by the site. Back to the spec for that alone |
| **The lock** | A small program holds `tasks/collecting.lock` through `Files::hold`; a second one tries; the first is killed | On macOS and Windows: the second is refused, and gets it after the kill | Back to the spec |
| **The time** | The page's program copies the kept picture out of a step, 20 times at 2560x1440, on the Windows computer while the game is closed | The step lasts at most 50 ms longer than the median of the others | The copy is taken in the pause after the step, before the next picture |

*Needs:* Windows for the lock and the time, the Mac for the lock. The large body on either.

## Step 1. The plugin in a package of its own

Nothing changes but the place.

- **New:** `rust/development/` (`Cargo.toml`, `src/lib.rs`, `src/menu.rs`, `src/panel.rs`), moved with `git mv` from `rust/leafpeek/src/development/`; `tasks.rs` goes to `rust/host/src/collecting/tasks.rs`, since from step 2 on the collector reads the task files.
- **Changed:** `rust/Cargo.toml` (member), `rust/leafpeek/Cargo.toml`, `rust/leafpeek/src/lib.rs`, `rust/leafpeek/src/own_plugins.rs`, `rust/dev/Cargo.toml`, `rust/dev/src/development.rs`, `rust/dev/tests/pictures_between/made.rs`, and the place of the plugin in `CONTRIBUTING.md`.

*Done when* the comparison with the old answers (`rust/dev/tests/program_books.rs`, "development", 10,081 lines) and `rust/leafpeek/tests/run.rs` pass unchanged but for the imports.

## Step 2. `leafpeek run`: tasks by message, numbers, one writer

The riskiest change for what works today, so it stands alone, and can be used before the browser needs it. In three commits:

**2a. The message `tasks`.**
- **New:** `rust/host/src/collecting/board.rs` makes the message from the disk (the spec's section 2 lists its fields).
- **Changed:** `rust/host/src/collecting/mod.rs` (`collect` of kind `tasks`; the message after every `collected`; on a thread of its own, as a discard is), `rust/development/src/panel.rs` and `lib.rs` (no files any more; `Panel` is made of the message; asks at each start), `rust/leafpeek/src/collecting.rs` (hands the folder of the task files to the collector), `rust/dev/src/development.rs` (the comparison makes the message from its folder with the same code, before each answer that needs it; what the old plugin never sent is taken out in `rust/dev/src/newer.rs`).
- **`about` is kept by the result's name.** A saved result never changes, so its entries are read once. Test in `board.rs`: `a_result_that_was_looked_at_is_not_read_again`, with files that count the reads: a second answer for the same task reads no `recording.jsonl`; a new result is read once.
- Other tests in `board.rs`: each field, a missing folder, a wrong task file, a damaged result, leftovers.

**2b. Numbers.**
- **Changed:** `rust/development/src/panel.rs`, `menu.rs` (each request has its number; only an answer with it ends a wait), `rust/host/src/collecting/mod.rs`, `report.rs`, `discard.rs` (repeat it).
- Tests in `panel.rs`, for a capture, a report and a discard: a `saved` after giving up is shown and ends no later wait; two presses, two answers in the other order; an answer to an earlier run.

**2c. One writer.**
- **Changed:** `rust/host/src/collecting/mod.rs` (`Tools` gets what holds the lock; every request but `tasks` is refused without it; it is tried at each `tasks` of a plugin's start), `rust/leafpeek/src/collecting.rs`.
- Tests in `rust/host/tests/threads.rs`: the second is refused with its sentence and makes no file; after the first lets go it collects; a disk without locks. In `rust/leafpeek/tests/run.rs`: two programs, the first killed.

*Done when* those pass, and the comparison still has all its 10,081 lines and no line is left out that is not named in `newer.rs`.

## Step 3. Exact pictures and a browser's

- **Changed:** `rust/host/src/collecting/tasks.rs` (field `pictures`), `board.rs`, `report.rs`, `rust/telling/src/readings_file.rs`, `rust/development/src/panel.rs` (what is not offered, counted by reason), the eleven files in `tasks/`, `docs/recordings.md`.
- Each task gets its value from its instructions: `browser` where they name the browser or Chrome, `exact` where letters or templates are cut from it, else `any`.
- Tests: in `tasks.rs` each value and a wrong one; `each_task_of_the_repository_loads…` as it is; in `panel.rs` the three reasons with their counts; in `joined.rs` and `readings_file.rs` that `leafpeek run` writes `exact`.

*Done when* those pass.

## Step 4. What is given out holds none of it: the tests first

Before anything could get into it.

- **New:** `tools/development-words.mjs`: the words of the plugin and the collector ("Unrecognized element", "Discard Last", "events.jsonl", "readings.json") and the address's name, and a function that finds them in a file. A test holds each word against the sources, so that a word that was changed there is noticed.
- **Changed:** `tools/build-reader.mjs` (`main` and `make` refuse to finish a reader for players with such a word; the version's name of the other kind; `put` leaves the other kind alone), `tools/what-it-holds.mjs` and `tools/build-program.mjs` (the overlay), `official-web-app/scripts/site/deploy.ts` (by name and by words), `official-web-app/shared/reader-files.ts` (`latestIn` for one kind).
- **Tests:** `tests/node/build-reader.test.mjs`, `tests/node/what-it-holds.test.mjs`, `official-web-app/test/plain/reader-files.test.ts`, `reader-script.test.ts`, `official-web-app/test/two-builds/deploy.test.ts` and `site.test.ts` (404 at the address), and the npm package's content in `web/library/scripts/import-check.mjs`.

At this step the tests are seen to fail on copies with a word written in. In step 6 each but the overlay's is seen to fail once more on real files for development, and the item says so.

## Step 5. The keeper

- **New:** `rust/keeper/` (`Cargo.toml`, `src/main.rs`, `src/given.rs`: the picture of a request as `Clips` and `Pictures`; `src/speaks.rs`: requests in, answers out), and `tests/keeper.rs`. Its arguments are the folder of the task files and, if given, the data folder; else it finds that as LeafPeek does (`rust/around/src/folder.rs`). Its first line says both folders.
- **Changed:** `rust/Cargo.toml`, `rust/host/src/collecting/mod.rs` only if `given.rs` needs something made public.
- **Free disk:** the head says how many bytes are free. The site asks Node (`statfs`) for the folder of the first line, so no system's own code is added. Below 1 GB, or when it is not said, the keeper refuses.
- **Tests:** the same picture and readings through `leafpeek run`'s collector and through the keeper give the same files and lines (criterion 3); names that are not taken, sizes that do not fit, a head that is cut off or no JSON; `complete` once; the number after a discard; two keepers; a kill, and the next one collects; it ends when its input closes; less than 1 GB.

*Done when* those pass on both systems.

## Step 6. The page's program and its worker

- **Rust, new:** `rust/web/src/development.rs`: the page's collector (`Reporting` without a thread) and what the worker fetches.
- **Rust, changed:** `rust/web/Cargo.toml` (feature `development = ["page", "dep:development"]`), `src/plugins.rs`, `src/page.rs`, `src/page_exports.rs`, `rust/host/src/in_browser.rs` (takes a collector and the plugin's folder; keeps the last picture then, and no samples; `Driven::with_everything`).
- **Worker, new:** `web/local-app/reader/development/worker.ts` and `results.ts` (asks for the secret, sends one request after another, says what failed), outside `web/library/src`; built into `web/library/reader-development/worker.js`, committed like the other.
- **Worker, changed:** `web/library/src/reader/work.ts` (`work(gets, more?)`: something may listen to a step and hand an answer in; nothing of what), `web/local-app/reader/worker.config.ts`, `package.json` there, `rust/dev/tests/repository/built.rs`, `tools/build-reader.mjs` (`--development`).
- **Tests:** in `rust/web/src/development.rs`: a report, a capture and a discard give the right head and the kept picture's bytes; a window that stood still for 10 seconds; a share that ended; the plugin started again; no file is added to LeafPeek's folder but the log's lines. In `tests/browser/development.test.mjs`, with a small server of its own in the site's place: the whole way to a made-up answer; no server; a server that breaks off; an answer that comes late; the frame in which a plugin is shut in gets nothing.

*Done when* those pass, and step 4's tests were seen to fail on what this step makes.

## Step 7. The site's door, and the start

- **New:** `official-web-app/shared/results.ts` (the keeper's process: started at the first request and again after it ended; one saved, one waiting).
- **Changed:** `official-web-app/app/only-ours.ts` (the checks before the body, the places, the limit for this address), `app/reader/[...path]/route.reader.ts` (`GET` of the secret, `POST`), `scripts/dev.ts` (`--plain`; the data folder as third argument; the secret; builds the keeper; prints both folders and the branch), `scripts/reader.ts` (the kind), `shared/settings.ts`, `README.md` there.
- **Tests:** `test/plain/only-ours.test.ts` and `only-this-computer.test.ts`: every row of criterion 7 for `GET` and `POST`, with a connection that says when a byte of the body was asked for. `test/plain/results.test.ts`: a keeper that ends, is held up, was not built. `test/browser/dev.test.ts`: the start with a folder of its own without and with the third argument, with `LEAFPEEK_DATA` naming another folder that has to stay as it is; `--plain`; a page of another port; the output holds no secret; after the end no keeper runs.

*Done when* those pass, `npm run test:full` there too, and the built site answers 404.

## Step 8. The whole way, and the numbers

- `official-web-app/test/browser/development.test.ts` with the real reader and the real keeper: a made-up game is shared, Report is pressed, and the folder in the test's data folder holds the picture that was shared (criteria 1, 2, 14), with the overlay's place taken by the page of `tests/browser/overlay.test.mjs`.
- `tests/browser/measure/report.mjs`: criterion 13, run on the Windows computer with the game closed. Its numbers go into the item.
- If a number does not hold, the step goes back to trial 3's other way.

## Documentation Sync

One block, in the change that brings step 7, but `docs/recordings.md`, which goes with steps 2 and 3.

| Document | Trigger | What |
|---|---|---|
| `docs/recordings.md` | Recordings | The field `pictures`; the number; one writer; reports from the browser |
| `docs/design.md` 12.5 | Design-Decision | The keeper, tasks by message, the door; a dated line in the review history |
| `docs/privacy.md` | Privacy | What a local site for development keeps, and where |
| `AGENTS.md` | Agent-Rules | `npm run dev` is development mode |
| `CONTRIBUTING.md` | Development-Workflow | "Development mode and collection tasks" |
| `docs/browser-reader.md` | none; the spec's criterion 18 | The two kinds of reader's files |
| `official-web-app/README.md` | the same | `--plain`, the folders |
| Capabilities and terms | `capabilities.yaml` | The three and the two that it names |

Not touched, since their triggers do not fire: `README.md`, `docs/displays.md` (it does not name these messages, which only this plugin has), `docs/plugins.md` (the public kit does not change), `docs/bundled-plugins.md` (the plugin does not come with LeafPeek), `docs/for-developers.md`, the release notes (no player or author of a plugin notices), `docs/compatibility.md`, `docs/screenshots/`.

## Who does what

| | Where |
|---|---|
| Trial 1, steps 1 to 7 | Either computer. Best one agent for all, since each step rests on the one before |
| Trial 2 and the keeper's tests | Both systems |
| Trial 3, step 8's numbers, the way with the real game | The owner's Windows computer, with the game closed for all but the last |
| Looking at `only-ours.ts` and the route | A reviewer who tries to get past them |

**What the owner tries at the end,** on Windows, started with one command (a start file for the site and the overlay together): the panel is over the game by itself; Report over an item that is not read; one capture task, then Discard Last. The agent watches the events file meanwhile and says what arrived.

## Verification

What tests cannot show:

- That the panel is well readable over the game, and that a report does not make the game or LeafPeek stutter for the player: the owner's try.
- That Chrome lets the worker send to the local site on the owner's computer as it does in the tests: the same try.
- That nothing is on leafpeek.app after the next version is put online: whoever puts it online looks for the panel and asks the address once, which has to give 404.

## Which step meets which criterion

| Criterion | Step | | Criterion | Step |
|---|---|---|---|---|
| 1 on by itself | 7, 8 | | 10 one writer | 2c, 5 |
| 2 a report | 6, 8 | | 11 late and missing answers | 2b, 6, 7 |
| 3 the same files | 5 | | 12 less than 1 GB | 5, 7 |
| 4 capture, discard | 5, 6 | | 13 the reading | 0, 8 |
| 5 tasks that do not fit | 3 | | 14 no traces | 6, 7, 8 |
| 6 a still window | 6 | | 15 nothing runs on | 5, 7 |
| 7 the door | 0, 7, 6 for the frame | | 16 the data folder | 7 |
| 8 names and sizes | 5 | | 17 `leafpeek run` | 1, 2, 3 |
| 9 given out | 4, 6, 7 | | 18 documents | the block above |
