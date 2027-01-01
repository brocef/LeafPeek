# Plan: development mode for LeafPeek in the browser

"The site" is `official-web-app/`. Paths without a beginning are from the repository's top. Each step has a branch of its own from `main` and is merged alone.

**What each step ends with:** `cargo fmt --all --check`, `cargo clippy --workspace --all-targets`, `cargo dev test`, `cargo run -q -p leafpeek -- check-rules .`, `cargo build -p leafpeek-web --target wasm32-unknown-unknown`, `npm test` and `tcw validate`. Steps 1, 2, 3 and 6 change the plugin, the host or the reader, so they also end with `npm run test:browser`; what is skipped there is named with its reason. After a change under `web/library/` comes `npm run build:app`, and what it writes is committed.

**What proves a step** is named with it. A check that guards something is seen to fail once before it counts, by planting the fault it is for.

## Forms that several steps share

- **A request**, from the page's program through the worker, the site and the keeper, is: 4 bytes with the length of the head (little-endian), the head as JSON in UTF-8, then the pixels, if any. The head holds `number`, `ask` (the plugin's `collect` as it is), and with a picture `width`, `height`, `age` (seconds since the last look), `window`, `time`, `pictures_from`, `counted` and `readings` (the text of `readings.json`).
- **Pixels** are LeafPeek's own: blue, green, red, row by row, 3 bytes each. A row has width × 3 bytes with nothing after it, also where the width is odd, and the whole has height × width × 3. So nothing is converted in the step, and 2560x1440 is 11 MB.
- **An answer** is one line of JSON: `answers`, the list of `collected` and `tasks` messages for the plugin.
- **`number`** is a whole number that the plugin counts up in each of its runs, from a random beginning, so that two runs do not share numbers. The beginning is handed in, as the clock is, so that the comparison with the old answers repeats exactly.

## Step 0. Three trials, whose code is thrown away

In a worktree of its own, on no branch that is merged. What was found goes into a comment of this item, with the numbers.

| Trial | How | It is enough when | If not |
|---|---|---|---|
| **A large body** | A route `.reader.ts` in the reader's folder and the checks in `only-ours.ts`, with `npm run dev`; a page in Chromium or Edge sends 15, 25 and 33 MB, then one that must be refused | The route gets every byte (checksum), at each size. The refused one has its answer while its body is still unsent (Node counts the bytes read). A number that `only-ours.ts` puts under one name into `globalThis` is seen by the route, also after the route's file was changed and loaded anew | The worker sends the picture in parts of 8 MB, put together by the site. Back to the spec for that alone |
| **The lock** | A small program holds `tasks/collecting.lock` through `Files::hold`; a second one tries; the first is killed | On macOS and Windows: the second is refused, and gets it after the kill | Back to the spec |
| **The time** | The whole way in the step, 20 times at 2560x1440, on the Windows computer while the game is closed: the readings as text, the head, the copy of the kept picture, and handing both over from the worker | The step lasts at most 50 ms longer than the median of the others, and 4 pictures a second are still read | The same work in the pause after the step, before the next picture. It has to pass the same two; else the plan goes back to its reviewer |

*Needs:* Windows for the lock and the time, the Mac for the lock. The large body on either.

## Step 1. The plugin in a package of its own

Nothing changes but the place.

- **New:** `rust/development/` (`Cargo.toml`, `src/lib.rs`, `src/menu.rs`, `src/panel.rs`), moved with `git mv` from `rust/leafpeek/src/development/`; `tasks.rs` goes to `rust/host/src/collecting/tasks.rs`, since from step 2 on the collector reads the task files.
- **Changed:** `rust/Cargo.toml` (member), `rust/leafpeek/Cargo.toml`, `rust/leafpeek/src/lib.rs`, `rust/leafpeek/src/own_plugins.rs`, `rust/dev/Cargo.toml`, `rust/dev/src/development.rs`, `rust/dev/tests/pictures_between/made.rs`, and the place of the plugin in `CONTRIBUTING.md`.

**What imports what afterwards:** `panel.rs` takes `Computer`, `Kind`, `Task`, `read_all` and `steps` from `host::collecting::tasks`, and `Menu` and `whole_seconds` from `menu.rs`; `menu.rs` takes `Action` from `panel.rs`. `tasks.rs` takes `is_task`, `LONGEST` and `MOST_AMOUNT` from its own package, and nothing from the plugin. So the plugin depends on the host's package and never the other way.

*Done when* the comparison with the old answers (`rust/dev/tests/program_books.rs`, "development", 10,081 lines) and `rust/leafpeek/tests/run.rs` pass unchanged but for the imports.

## Step 2. `leafpeek run`: tasks by message, numbers, one writer

The riskiest change for what works today, so it stands alone, and can be used before the browser needs it. In three commits:

**2a. The message `tasks`.**
- **New:** `rust/host/src/collecting/board.rs` makes the message from the disk (the spec's section 2 lists its fields).
- **Changed:** `rust/host/src/collecting/mod.rs` (`collect` of kind `tasks`; the message after every `collected`; on a thread of its own, as a discard is), `rust/development/src/panel.rs` and `lib.rs` (no files any more; `Panel` is made of the message; asks at each start), `rust/leafpeek/src/collecting.rs` (hands the folder of the task files to the collector), `rust/dev/src/development.rs` (the comparison makes the message from its folder with the same code, before each answer that needs it; what the old plugin never sent is taken out in `rust/dev/src/newer.rs`).
- **`about` is kept by the result's name.** A saved result never changes, so its entries are read once. Test in `board.rs`: `a_result_that_was_looked_at_is_not_read_again`, with files that count the reads: a second answer for the same task reads no `recording.jsonl`; a new result is read once.
- Other tests in `board.rs`: each field, a missing folder, a wrong task file, a damaged result, leftovers.
- **From the collector to the plugin,** in `rust/host/tests/threads.rs`, with every expected message written out by hand. The comparison makes `tasks` itself, so it would also pass if the product never sent it. One `tasks` comes at the plugin's start, and one after each of saved, failed, refused and discarded. When it comes, the disk already has what it says: the test looks at the folder in the moment of the message. With two requests that end at the same time, no older `tasks` comes after a newer one.

**2b. Numbers.**
- **Changed:** `rust/development/src/panel.rs`, `menu.rs` (each request has its number; only an answer with it ends a wait), `rust/host/src/collecting/mod.rs`, `report.rs`, `discard.rs` (repeat it).
- Tests in `panel.rs`, for a capture, a report and a discard: a `saved` after giving up is shown and ends no later wait; two presses, two answers in the other order; an answer to an earlier run.

**2c. One writer.**
- **Changed:** `rust/host/src/collecting/mod.rs` (`Tools` gets what holds the lock; every request but `tasks` is refused without it; it is tried at each `tasks` of a plugin's start), `rust/leafpeek/src/collecting.rs`.
- Tests in `rust/host/tests/threads.rs`: the second is refused with its sentence and makes no file; after the first lets go it collects; a disk without locks. In `rust/leafpeek/tests/run.rs`: two programs, the first killed. `leafpeek run` beside a keeper is tested in step 5, since two of a kind would also pass with two different lock files.

*Done when* those pass, and the comparison still has all its 10,081 lines and no line is left out that is not named in `newer.rs`.

**As it was built** (2026-12-31):

- The host adds the number to the answers in one place, `TaskCollector::ask`, so `report.rs` and `discard.rs` did not change.
- The old plugin read the disk at other moments and told by kind, task and name which wait an answer ended. The comparison holds back what it had not read yet (`dev/src/newer.rs`), and numbers the book's answers by the old rules (`Matched` in `dev/src/development.rs`).
- Between a `collected` and its `tasks` the panel offers no Discard Last.
- Two `leafpeek run` never share a data folder, so the first program in the lock's test is a small one of the test's own. The real pair comes in step 5.
- Who is refused for want of the lock writes no line in `events.jsonl`: that file belongs to whoever holds it.
- The lock is tried on the thread that reads the plugin's requests. A disk that stands still holds that thread up, as it did before, when the same thread read the disk for a request.
- `Tools` says whether the collector makes sure that it is alone (`Alone`), so that whoever makes one has to choose.
- A result is remembered only when its folder was listed before the results being written were asked for. Else one that began in between was taken for whole.

## Step 3. Exact pictures and a browser's

- **Changed:** `rust/host/src/collecting/tasks.rs` (field `pictures`), `board.rs`, `report.rs`, `rust/telling/src/readings_file.rs`, `rust/development/src/panel.rs` (what is not offered, counted by reason), the eleven files in `tasks/`, `docs/recordings.md`.
- Each task gets its value from its instructions: `browser` where they name the browser or Chrome, `exact` where letters or templates are cut from it, else `any`.
- Tests: in `tasks.rs` each value and a wrong one; `each_task_of_the_repository_loads…` as it is; in `panel.rs` the three reasons with their counts; in `joined.rs` and `readings_file.rs` that `leafpeek run` writes `exact`.

*Done when* those pass.

**As it was built:**

- The notes of an exact result stay `task <id>`, so what was collected before stays valid; a browser's has `task <id>, pictures browser`.
- Whether a result counts goes by what its task needs, which each request says, as it says the amount. One that does not count can still be discarded.
- The five tasks that record or capture while a browser looks on (`seller-info-browser-*`, `shop-hovers-browser-windows`, `shop-selected-row-browser`, `to-sell-browser-mac`) are `exact`, not `browser` as said above: what they collect is the game's own picture, to compare the browser's with. A recording that needs a browser's pictures is a wrong task file, since nothing could collect it.

## Step 4. What is given out holds none of it: the tests first

Before anything could get into it.

- **New:** `tools/development-words.mjs`: the words of the plugin and the collector ("Unrecognized element", "Discard Last", "events.jsonl", "readings.json") and the address's name, and a function that finds them in a file. A test holds each word against the sources, so that a word that was changed there is noticed.
- **Changed:** `tools/build-reader.mjs` (`main` and `make` refuse to finish a reader for players with such a word; the version's name of the other kind; `put` leaves the other kind alone), `tools/what-it-holds.mjs` and `tools/build-program.mjs` (the overlay), `official-web-app/scripts/site/deploy.ts` (by name and by words), `official-web-app/shared/reader-files.ts` (`latestIn` for one kind).
- **Tests:** `tests/node/build-reader.test.mjs`, `tests/node/what-it-holds.test.mjs`, `official-web-app/test/plain/reader-files.test.ts`, `reader-script.test.ts`, `official-web-app/test/two-builds/deploy.test.ts` and `site.test.ts` (404 at the address), and the npm package's content in `web/library/scripts/import-check.mjs`.

At this step the tests are seen to fail on copies with a word written in, and that of the route on one made for the test. In steps 6 and 7 each but the overlay's is seen to fail once more on the real thing, and the item says so.

**As it was built:**

- The address is called `development-results` and not `results`, so that it can be looked for as the other words are. Every check looks for it.
- `tools/development-words.mjs` is a command too, since the site may import nothing from outside its folder. Putting a version online runs the one of the fresh clone, on the reader's files of the finished result.
- The word `development` counts only right before the checksum of a version's name.
- The collector hands the sort of the pictures to a report's readings. Before, whoever made the engine said it a second time.

## Step 5. The keeper

- **New:** `rust/keeper/` (`Cargo.toml`, `src/main.rs`, `src/given.rs`: the picture of a request as `Clips` and `Pictures`; `src/speaks.rs`: requests in, answers out), and `tests/keeper.rs`. Its arguments are the folder of the task files and, if given, the data folder; else it finds that as LeafPeek does (`rust/around/src/folder.rs`). Its first line says both folders.
- **Changed:** `rust/Cargo.toml`, `rust/host/src/collecting/mod.rs` only if `given.rs` needs something made public.
- **Free disk:** the head says how many bytes are free, or why that is not known. The site asks Node (`statfs`) for the **data folder** of the keeper's first line, not the folder of the task files, so no system's own code is added. While that folder is not there yet, it asks for the nearest one above it that is. Below 1 GB the keeper refuses, and also when it is not known, with that reason in the panel.
- **Tests:** the same picture and readings through `leafpeek run`'s collector and through the keeper give the same files and lines (criterion 3); names that are not taken, sizes that do not fit, a head that is cut off or no JSON; `complete` once; the number after a discard; two keepers; it ends when its input closes; less than 1 GB, and not known.
- **One lock for both programs:** a keeper beside `leafpeek run` in development mode, once with each as the first. The second is refused; the first is killed, and the second collects.
- **The bytes of a picture:** 5 wide and 3 high, without any symmetry, each of its 45 bytes written out in the test. The PNG that the keeper writes gives these colours at these places. The same picture stands in step 6's test of the head, so neither side is only compared with the other.

*Done when* those pass on both systems.

**As it was built** (2026-12-31):

- **The site puts one line of JSON before each request,** `length` and `free`, and passes the page's bytes on as they came. So it never reads the head, a page cannot say how much of the disk is free, and bytes that are no request do not put the next one out of step.
- **The head is shorter than said above:** `ask`, which holds the request's number; `picture` with `width`, `height`, `time` and `age`; and `readings`. The window is known from the picture's size, the keeper counts the readings itself as `leafpeek run` does, and nobody needed `pictures_from`.
- An answer has `wrong` when the bytes were no request; then nothing was done. A request has at most 128 MB, a picture at most 16,384 pixels on each side.
- **The head has at most 1 MB,** and a longer one is not read: as a tree JSON takes many times its length. The largest `readings.json` of a real report has 91 KB.
- **Readings that do not say `"pictures": "browser"` are refused,** and nothing is written. They are saved as the page wrote them, so the keeper compares what they say of the picture and changes nothing in them.
- The keeper uses the package `leafpeek` for the clocks, the folders and the computer's name in a recording, so that they are the same. It is a library with a thin program, so that the tests of `leafpeek run` can start it too.
- `discard`, `capture` and `report` are refused below 1 GB, and `tasks` is still answered.
- What it saves is compared with what `leafpeek run` saves: a capture in `rust/keeper/tests/keeper.rs`, a report in `rust/leafpeek/tests/beside_a_keeper.rs`, where the two also stand beside each other.
- It lets Ctrl+C pass and ends when its input does, so what it is saving is saved to its end.

## Step 6. The page's program and its worker

- **Rust, new:** `rust/web/src/development.rs`: the page's collector (`Reporting` without a thread) and what the worker fetches.
- **Rust, changed:** `rust/web/Cargo.toml` (feature `development = ["page", "dep:development"]`), `src/plugins.rs`, `src/page.rs`, `src/page_exports.rs`, `rust/host/src/in_browser.rs` (takes a collector and the plugin's folder; keeps the last picture then, and no samples; `Driven::with_everything`).
- **Worker, new:** `web/local-app/reader/development/worker.ts` and `results.ts` (asks for the secret, sends one request after another, says what failed), outside `web/library/src`; built into `web/library/reader-development/worker.js`, committed like the other.
- **Worker, changed:** `web/library/src/reader/work.ts` (`work(gets, more?)`: something may listen to a step and hand an answer in; nothing of what). It is a parameter of the call that starts the worker, and the players' worker gives none. Test in `tests/browser/reader.test.mjs`: a message from the page and one from a plugin that look like an answer do nothing there. Also `web/local-app/reader/worker.config.ts`, `package.json` there, `rust/dev/tests/repository/built.rs`, `tools/build-reader.mjs` (`--development`).
- **Tests:** in `rust/web/src/development.rs`: a report, a capture and a discard give the right head and the kept picture's bytes; a window that stood still for 10 seconds; a share that ended; the plugin started again; no file is added to LeafPeek's folder but the log's lines. In `tests/browser/development.test.mjs`, with a small server of its own in the site's place: the whole way to a made-up answer; no server; a server that breaks off; an answer that comes late.

*Done when* those pass, and step 4's tests of the reader's program, the worker, the npm package and the tool that puts a site online were seen to fail on what this step makes. That of the route follows in step 7, where the route is made.

**As it was built** (2026-12-31):

- **A request without a fresh picture goes out all the same,** without one. The keeper refuses it in the collector's words and writes the line of that, as it does for `leafpeek run`. The page decides nothing.
- **The worker makes the answer when none came** (`results.ts`): `collected` with `failed` and the request's number. To the question for the tasks it answers `tasks` with `collects` false and the reason, since the panel would else wait for them for ever. That message has no list, so the panel keeps the one it has, and shows the reason in red.
- **After such an answer the worker asks for the tasks once by itself,** since the count can have changed. It hands them on only when they come.
- **The worker gives a request up after 90 seconds,** the plugin after 60 at most. At most four are there at once, since each can hold a whole picture; the next is refused at once.
- **"Nothing was saved" is said only where that is sure:** no secret, a refusal (4xx), or the keeper's `wrong`. After an answer of 500 or more, a broken connection, or an answer without the one that was asked for, it "may still have been saved".
- **A plugin from a file with this plugin's name** takes its place, but never the right to collect. That comes back with LeafPeek's own.
- **It asks for the secret before each request,** so a site that was started again is no trouble. The header is `X-LeafPeek-Development`, and the secret is the whole text of the answer to `GET`. A refusal by the site is shown with the first line of its text.
- **From which computer the pictures come** is known only once a share has begun, after the plugin's start. So the page's program asks for the tasks once more then, and puts `pictures_from` into the message `tasks` for the plugin, which leaves out the other computer's tasks from there on.
- **A stop goes nowhere:** a page records nothing. The plugin sends one at each start.
- **For step 7: the site answers every request that it has taken, whatever became of the keeper.** A browser sends a `POST` once more by itself when a connection that it had used before ends without an answer (seen in Edge, 2026-12-31: the same number came twice), and the page
  cannot see it. A site that has ended takes no second one, and one that was started again has another secret and refuses it. A site that runs on and only closes the connection could save a capture twice.
- **Of an answer only `collected` and `tasks` reach the plugin,** whatever else the site sends.
- **`work(gets, more?)` stays the only way in.** That no message of a page is taken for an answer is tested in `web/library/test/reader/work.test.ts` with the players' worker, and in `tests/browser/development.test.mjs` with the one for development, whose program would take it.
- A build with the feature is for development by itself; the tests, which have all features at once, choose (`Page::for_development`).
- A program without the feature holds none of this: `page_handed_out` is not there, and the worker is not asked to look.

## Step 7. The site's door, and the start

- **New:** `official-web-app/shared/results.ts`: the keeper's process, started at the first request and again after it ended; the run's secret; the two places, one saved and one waiting; the free disk space.
- **One state for two places.** `only-ours.ts` is loaded by `instrumentation.ts`, and the route by Next.js in a bundle of its own that `next dev` loads anew after a change. In a module the state would exist twice, and the second keeper would be refused by our own lock. So all of it lies in one object in `globalThis`, under `Symbol.for("leafpeek.results")`, which `results.ts` makes only when it is not there. The secret comes from `scripts/dev.ts` in the environment.
- **Changed:** `official-web-app/app/only-ours.ts` (the checks before the body, the places, the limit for this address), `app/reader/[...path]/route.reader.ts` (`GET` of the secret, `POST`), `scripts/dev.ts` (`--plain`; the data folder as third argument; the secret; builds the keeper; prints both folders and the branch), `scripts/reader.ts` (the kind), `shared/settings.ts`, `README.md` there.
- **Tests:** `test/plain/only-ours.test.ts` and `only-this-computer.test.ts`: every row of criterion 7 for `GET` and `POST`, with a connection that says when a byte of the body was asked for. `test/plain/results.test.ts`: a keeper that ends, is held up, was not built; the module loaded twice has one keeper and one pair of places; free space of two different folders, of one that is not there, and an error. The same with `npm run dev` in `test/browser/dev.test.ts`: the route's file is changed between two requests, and both are answered by the same keeper (it has the same process number). `test/browser/dev.test.ts`: the start with a folder of its own without and with the third argument, with `LEAFPEEK_DATA` naming another folder that has to stay as it is; `--plain`; a page of another port, and the frame in which a plugin is shut in, get nothing. **The end is two tests:** Ctrl+C on the Mac, and the closed window on Windows, as `rust/leafpeek/tests/closing.rs` closes one; after each no keeper runs. The one for the other system is skipped with that reason.

*Done when* those pass, `npm run test:full` there too, and the built site answers 404.

**As it was built** (2026-12-31):

- **The tests with the real `npm run dev` and the real keeper are in a file of their own,** `test/browser/results.test.ts`. They and `dev.test.ts` are a group of their own, `dev`, since Next.js allows one `next dev` in a folder at a time. That a file loaded twice has the same keeper is tested without Next.js (`test/plain/results.test.ts`): the route's own file is in the repository, where no test writes.
- **"No keeper runs" is seen by the site's output:** the keeper writes its warnings there too, so that output closes only when both have ended.
- **Each request has a name,** `X-LeafPeek-Request`, which the worker makes. The site keeps the answers of the last 20, and gives one of a name that was done the answer of then. The number of the plugin would not do: it begins anew with each page.
- **`npm run dev` prints both folders and the branch.** With another folder for the settings there is development mode only with a third argument, the data folder, so no test can write into the developer's own.
- **When the keeper cannot be built or ends,** the site answers all the same, with a sentence for the panel. The next request starts it again. One that does not answer within 75 seconds is ended by force, below the 90 that the page waits.

## Step 8. The whole way, and the numbers

- `official-web-app/test/browser/development.test.ts` with the real reader and the real keeper: a made-up game is shared, Report is pressed, and the folder in the test's data folder holds the picture that was shared (criteria 1 and 2), with the overlay's place taken by the page of `tests/browser/overlay.test.mjs`.
- **The late answer, as one sequence with the real keeper** (criterion 11): the first report's keeper is held up until the panel gave up; the button is pressed again; the first answer comes late; the count is two; Discard Last takes the newer away, and the count is one. With a capture task, since reports are not counted.
- **No traces** (criterion 14): what the browser keeps, LeafPeek's log and the whole output of `npm run dev` are searched for a row of the picture's bytes, plain and as PNG has it packed in the file that was saved, for the readings' text, for a value that only this picture has, and for the secret. The search is seen to find each of them where it was planted.
- `tests/browser/measure/report.mjs`: criterion 13, run on the Windows computer with the game closed. Its numbers go into the item.
- If a number does not hold, the step goes back to trial 3's other way.

**As it was built** (2026-12-31):

- **The late answer is held on its way back,** between the site and the page, and not in the keeper: the real keeper has saved the picture by then, as it would have in a slow moment. The second capture's answer is held too, until the first has been counted. Else a late answer that is dropped would not be noticed, since the next one brings the count of both. A keeper that a test holds up is in step 7's tests.
- **The saved picture is compared with the made-up game,** and each colour may be 6 away, as in step 6's test: a canvas and the browser's stream change colours a little. That the file holds what was handed in, byte for byte, is tested in the keeper's own tests.
- **LeafPeek keeps no log in the browser.** It goes to the browser's console, so that is searched, beside what the browser keeps.
- **A start can name the folder of the task files,** as a fourth argument of `scripts/dev.ts`, so that the test has a task of its own.
- **The numbers of criterion 13,** three runs on the Windows computer with the game closed, Edge without a window: a step without reports takes 17.5 to 17.6 ms in the middle. The step that takes the picture takes at most 25.5 ms, the longest step of all while reports were saved 26.4 ms, and handing the picture to the browser, in a later step, at most 8.9 ms. The longest step and the longest handing over of a run together are at most 17.4 ms longer than a step without (limit 50 ms). 4.00 pictures a second were read with reports and without. So trial 3's other way is not needed.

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
| Trial 1, steps 1 to 8 | The session on the Windows computer, one step after the other. The reviewer on the Mac looks at each and merges it |
| Trial 2, the keeper's tests, Ctrl+C at the end | The Mac runs them too |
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
| 2 a report | 6, 8 | | 11 late and missing answers | 2b, 6, 7, 8 |
| 3 the same files | 5 | | 12 less than 1 GB | 5, 7 |
| 4 capture, discard | 5, 6 | | 13 the reading | 0, 8 |
| 5 tasks that do not fit | 3 | | 14 no traces | 6, 8 |
| 6 a still window | 6 | | 15 nothing runs on | 5, 7 |
| 7 the door | 0, 7 | | 16 the data folder | 7 |
| 8 names and sizes | 5 | | 17 `leafpeek run` | 1, 2, 3 |
| 9 given out | 4, 6, 7 | | 18 documents | the block above |
