# Plan: the Progression Tracker is written with the plugin kit

The [spec](../spec/spec.md) says what and why. "The book" is `rust/books/tracker-played.jsonl.gz`.

## Order

| Step | What | After | Merged by itself? |
|---|---|---|---|
| 1 | The kit's gaps | – | yes |
| 2 | The book can be played in TypeScript | – | yes |
| 3 | The counting rule | – | yes |
| 4 | The session, the card and the files | 1, 2, 3 | yes |
| 5 | Is it fast and small enough? | 4 | yes |
| 6 | The change-over | 5 | yes, as one commit |
| 7 | The whole in a browser and under `leafpeek run` | 6 | together with 6 |

- **Steps 1 to 3 touch different files,** so three agents can do them at the same time.
- **Until step 6 no player and no tool sees the new plugin,** and every test passes after each step. Nothing of 1 to 5 has to be taken back if the item stops.
- **Steps 6 and 7 go into `main` together.** 6 changes what the player has, and 7 shows that it is right.

Each step: `npm ci` in its worktree first, the tests it names, one full run before the merge, and that run on Windows too. Heavy runs take turns with `lockf -k /tmp/mac-heavy-tests.lock`.

## Steps

### 1. The kit's gaps

- **Changed:**
  - `web/plugin-kit/src/helpers/presence.ts`: `awayAfter` can be read and set. Setting looks at the number as the constructor does. It counts from the next `see`, and a silence that lasts already goes on.
  - `web/plugin-kit/src/files.ts` and `own-files.ts`: an error of `leafpeek.files` has `reason`, one of the words of `Refused` or `"no text"`. Its type is exported from `web/plugin-kit/src/index.ts`. The sentences stay.
  - `web/plugin-kit/src/files-on-disk.ts`: an error of the disk has a reason too, "no room" when the disk is full and else "failed". A folder in a file's place is refused by every function but `list`.
  - `rust/web/src/shut_in/own_files.rs`: the same for a folder in the page, with "failed". `web/plugin-kit/src/files-in-memory.ts` can hold such a folder for tests, and refuses it in the same way.
  - `docs/plugins.md`, "Whether the player is there" and "Files"; the release note of this item, for plugin authors; the capability `plugins/write-one`; `web/plugin-kit/built/` by `npm run build:kit` and `npm run build:app`.
- **Tests:** `web/plugin-kit/test/helpers.test.ts`: a shorter and a longer time set in the middle of a silence, and numbers that are refused. The kit's tests of files: the reason of each word, in the memory, on the disk and shut in. `tests/plugin-files.json` gets a run with a folder in a file's place, which holds the kit in each place and the core (`rust/web/src/shut_in/tests.rs`) to the same answers.
- **On Windows:** `npm test`, for the files on the disk.

### 2. The book can be played in TypeScript

- **Changed:** `web/plugin-kit/src/book.ts` gets `playBookInTurn(plugin, text, around)`, and `src/testing.ts` exports it. `playBook` stays as it is, but for the sentence with which it refuses files: it names the new function. The code that both use is written once.
- **What it does beyond `playBook`:**
  - waits after each message until the plugin has done what it began;
  - lays texts, `{"bytes"}`, `{"folder": true}` and null into the folder. After each message it compares the whole folder with what the book says lies there by then, by value. So a file that is written anew with the same value in other letters is no difference;
  - starts the plugin anew at each `hello`, on the folder as it is;
  - makes a row without a type into the row that the core makes of it;
  - leaves out the system's own words after `could not save the session: `, and those in brackets after `could not be opened`, in the rows of the panel and the Overview alone, and hands them to the test;
  - refuses a line with `database`, which the Market Analyzer's item will need.
- **Also changed:** `cargo dev check-drawing --drawn` also writes the drawing as LeafPeek makes it, which the test of the old rows compares.
- **Tests:** `web/plugin-kit/test/testing.test.ts`, with small books written there: each kind of laid file, a file that changes and one that should have, a wrong log line, a plugin that is started twice. Each difference is found, with its line. `tests/node/plugin-kit-drawings.test.mjs`: a drawing with old rows, asked of LeafPeek's own check (`cargo dev check-drawing`), becomes what the function makes of it, for each of the nine colours.
- **What it does not show yet:** that the real book can be played. Step 4 does.

### 3. The counting rule

- **New:** `plugins/progression_tracker/bag/` with `index.ts`, `told.ts`, `stretch.ts`, `look.ts`, `compare.ts` and `counts.ts`, after the files of the same names in `rust/tracker/src/bag/`. `plugins/test/progression-tracker-bag.test.ts`.
- **Watch for:** names in the order of their code units, as Rust's maps have them and JavaScript's `Map` does not; what is counted is kept until something changes; no time is asked for here.
- **Tests:** all 375 entries `tracker_bag` of `rust/books/tracker.jsonl`. Each answer is compared whole, with each fraction by its bits. The place of an item stands there as null, 0, "?" or [name, count]; `rust/web/src/proof/tracker.rs` shows how an entry is played. Then the property that the running sums are the sums, as in `bag/told.rs:141`, with made-up numbers from a fixed beginning.
- **Planted faults:** the nine of `rust/books/faults-played.md` that only these entries notice are planted in the new code, and each is noticed.
- **On Windows:** nothing of its own. `npm test` runs there before the merge.

### 4. The session, the card and the files

Two agents, one after the other, with a review of `saving.ts` by itself.

**4a. All but the saving**

- **New:** in `plugins/progression_tracker/`: `index.ts`, `tracker.ts`, `session.ts`, `things.ts`, `looks.ts`, `panel.ts`, `card.ts`, `texts.ts`, `kept.ts`, and a `saving.ts` that reads and writes as long as nothing goes wrong. The manifest as `plugin.waiting.yaml`. `plugins/test/progression-tracker.test.ts`, `plugins/test/tracker-otherwise.json`.
- **Changed:** `plugins/test/books.test.ts` plays the book. `tests/node/plugins-use-the-kit.test.mjs` also takes a folder with a `plugin.waiting.yaml`. `plugins/tsconfig.json` only if it lacks the new files.
- **Tests:**
  - every run of the book but the seven that the spec's section 2 names;
  - the tests of `session.rs:289`, `kept.rs:57`, `panel.rs:263`, `texts.rs:52` and `texts.rs:60` in TypeScript;
  - the four of `rust/dev/tests/what_they_read.rs`, through the kit's `playInTurn` with the manifest: a state with the place `player_shop` and without the value. That the core hands on the place and not the value is held by the core's own test for `reads`, and the agent names that test in the new one.

**4b. The saving**

- **Changed:** `saving.ts` whole, as the spec's sections 5 and 6 say, and `tracker.ts` where Start and Clear wait.
- **Tests,** in `plugins/test/progression-tracker-files.test.ts`:
  - the 14 of `rust/tracker/tests/files.rs`. The two on rights run on a real folder, with the kit's files on the disk, and say that they looked at nothing where the user may read everything, as on Windows;
  - **with promises that the test itself settles,** since a book that waits after each message cannot show what overlaps. Each use of a file waits until the test lets it be done, or refuses it:
    - End, then Start, and then Pause, End or a second Start while a write is under way;
    - Start and then Clear, and Clear and then Start, while a write is under way: the last one holds;
    - events and a state between the click on Start and its effect: they count for the new session, and for the old one when saving is refused;
    - a save of every 10 seconds that is late, also by more than 10 seconds, and then End: nothing of the old session is written after its `current.json` is gone;
    - End while the save of every 10 seconds is under way, then Start, and the plugin ends before `current.json` is removed: the next start has the session once, in the list, and not paused;
    - the write with `ended` is refused: the line is added all the same, and the next start, which finds a `current.json` without `ended`, does not show the session again and has the file under `current-in-the-list.json`;
    - removing `current.json` is refused, once and for good, with a Start that waits and with Clear: no second line, the new session begins, its `current.json` takes the place of the old one at once, and the notice is the one of its own and goes then;
    - the plugin's goodbye in the middle of each step;
  - the plugin is ended during each single use of a file and right after it, at Start, at End, at the moving of the list and at a retry. During it there are two cases: the use was still done, or it was not. The next start has the session once, but for the rows of the table in the spec's section 5. **Each row of that table that can be made is a test of its own,** which says what is lost or there twice;
  - **what the plugin finds at its start,** one test with a table of `current.json`, the lists and what must come of it:
    - with `ended`: the same line in the middle of the list, before an empty line, in a full list, which is then not moved, and in a list that was moved. Lines that differ in one value only, each value once, are another session;
    - without `ended`: a line with the same beginning that is longer, as long and shorter; another beginning; a beginning that is no date;
    - a session that came back although it was in the list, and was played on: it is shown;
    - a list with bytes that are no text, before and in the line that is looked for; a moved list that cannot be read; a folder in the place of `sessions.jsonl`. Start and Clear work in all but the last, and there as soon as the folder is gone;
  - two sessions with the same beginning and end in one run are both in the list, as in line 15010 of the book;
  - the list with 999,900 bytes, with 1,300,000, with `sessions-1.jsonl` there already, with `sessions-2.jsonl` alone, and with all 5 MB used;
  - the words that `playBookInTurn` left out (`leftOut`), in every run: each is one of the spec's section 5, and none names a cause that is not so;
  - the seven runs of the book that were left out. The book's first line says 491 runs and 19,744 messages, and `playBookInTurn` holds it to that: a test that plays a part changes these numbers. Each answer that is otherwise is looked at and named in `tracker-otherwise.json`, and a test fails when one of them is not needed any more.
- **Changed for the evenings by chance:** `rust/dev/src/played/tracker/chance.rs`, `of`: the numbers from 4,000,001 play `long` of `evenings.rs`, whose numbers 1 to 6 are in the book.
- **Then, once: 3,000 bags and 400 whole evenings by chance,** before step 6. `cargo dev write-played tracker --tries 1100000 1102999 <file>` and `--tries 4000007 4000406 <file>` in the scratch folder, played by the new plugin. Only numbers from 1,000,000 to 1,999,999 make a bag by chance, and the book has none of these. A click on Start or Clear in whose line `files` has `sessions.jsonl` may be answered with the next message (spec, section 2). A difference is mended, and its evening written as a test. The numbers, the count of messages and the date go into the item. If an evening finds a fault in the Rust version, it goes to the lead and is not decided here.
- **Planted faults:** at least 30 in the new code, spread over the files, half of them in `saving.ts`. Each is noticed or its reason is written down.
- **On Windows:** `npm test`.

### 5. Is it fast and small enough?

- **Changed:** `tests/browser/measure/gate.mjs`, `gate-parts.mjs` and `gate-page.js` get `--plugin <name>`. They build the plugin into a folder of their own, from `plugin.waiting.yaml` or `plugin.yaml`, by a new option of `plugins/scripts/build.mjs`. Before the pictures the page presses "Start session" in each copy, and a run in which no session runs does not count. The plugin of the same name in Rust stays on in all runs, without a session (why: "As it was built", step 5). Without the option all is as today. `CONTRIBUTING.md`, "Measuring the gate".
- **Measured:** on the Mac, with the recordings that have an open inventory, and the memory once more after a long session with many kinds of items, `uptime` before and after, at a load below 12. On Windows `--trial` alone, to see that it works there.
- **Done when** every limit of the spec's section 8 holds and the numbers stand in the item.
- **If the memory is above 45 MB:** first look whether the table of items was read, which should not happen here. Then stop: the numbers go to the owner. No other way is decided beforehand.
- **If a time is above its limit:** the numbers say whether the plugin, the kit or the reader took it. Only the plugin is mended here.

### 6. The change-over

One commit. Half of it would leave a player with two Trackers, or with none.

**What players get:**

- `plugins/progression_tracker/plugin.waiting.yaml` becomes `plugin.yaml`, and `plugins/built/progression_tracker.js` is built and added.
- `web/library/src/reader/plugins/own.ts`: its name in `OWN`.
- `rust/web/src/plugins.rs`: out of `MANIFESTS` and `made`. What only the Tracker needed of `Clocks` goes.
- `rust/leafpeek/src/own_plugins.rs`: from `OWN` to `WITH_THE_KIT`, and out of `speak_as`. `KEEP_DATA` stays.
- Built again: `web/library/reader/worker.js`, `web/library/reader-development/worker.js`, `leafpeek/host/web/app/`.

**Gone:** `rust/tracker/`, `leafpeek/plugins/progression_tracker/`, `rust/web/src/proof/tracker.rs`, `rust/dev/src/played/tracker/`. The package leaves `rust/Cargo.toml`, `rust/Cargo.lock` and the `Cargo.toml` of `web`, `leafpeek` and `dev`.

**Developers' programs:**

| File | What |
|---|---|
| `rust/dev/src/played/mod.rs`, `playing.rs`, `tests.rs` | without the Tracker. The Market Analyzer's book stays |
| `rust/dev/src/testing.rs` | `tracker-played.jsonl.gz` and the line `tracker.jsonl`, `functions` go to `IN_TYPESCRIPT`. `through-overlay` stays |
| `rust/dev/src/through_overlay.rs:37` | takes the plugins' titles and groups from the program, where the Tracker is no more. The Debugger's item, which goes first, lets `Way` take the manifests of built files too. This step relies on that; if it is not there yet, it is made here |
| `rust/web/src/proof/mod.rs`, `tools/compare-reader.mjs` | without `tracker.jsonl` |
| `rust/dev/src/plugin_program.rs`, `main.rs`, `process.rs` | out of the names and the help. `rust/web/src/plugins.rs`, `as_it_gets`, if nobody asks it for the Tracker any more |
| `rust/dev/src/making/readme/shown.rs`, `scenes.rs`, `tests.rs` | the picture of the Tracker's card is not made any more, and the one that is there stays |
| `rust/dev/src/replay_live.rs` | nothing but its comments: it starts the real `leafpeek run`, which starts Node |
| `rust/dev/src/replay_live/counted.rs:47` | counts the sessions in `sessions.jsonl` and in every `sessions-<number>.jsonl`, with a test |

**Tests in Rust:**

| File | What |
|---|---|
| `rust/dev/tests/what_they_read.rs` | goes, since step 4a has its four tests |
| `rust/leafpeek/src/own_plugins.rs:198` | its test reads `../tracker/src` to see who uses a folder: now `../../plugins/progression_tracker` |
| `rust/dev/src/on_and_off.rs` | the list of what each plugin names stays. Its two tests with the Tracker go to step 7 |
| `rust/dev/tests/pace.rs:510,529`, `rust/web/src/page.rs:458`, `rust/web/src/shut_in/tests.rs:918,949` | the lists of names |
| `rust/dev/tests/pictures_between.rs:220`, `pictures_between/made.rs:786`, `story.rs:92,237` | without the session's two numbers and the clicks. That each event is told once is still seen by the plugin that records them |
| `rust/leafpeek/tests/run.rs:33,479,859,873,901`, `zones.rs`, `old_folder.rs`, `with_node.rs:158`, `names.rs:34` | give the run a Node, as `with_node.rs` does, or say that the Tracker is off without it. `zones.rs`: the third zone is asked of the log alone (spec, section 9, number 5) |

**Tests in a browser and in Node:**

| File | What |
|---|---|
| `tests/reader_page/kept.js`, `shop-breaks.js`, `try.js`, `room.js`, `load-plugin.js`, `broken.js` | wait until the Tracker draws after the click, where they took its answer for granted |
| `tests/reader_page/full.mjs`, `tests/browser/after-a-fault.test.mjs` | in Node no plugin runs shut in. There the step "a click" becomes a file that a plugin shut in hands over, by the same function that its guard calls. It still changes one small file and nothing else |
| `tests/browser/room.test.mjs:71` | the list that passes 1 MB: now `sessions-1.jsonl` has the old one to the last byte, and the new one has the session |
| `tests/room.json`, `rust/host/src/plugins/room.rs` | a case with `sessions-1.jsonl`, in the same row as `sessions.jsonl`, and the comment there |
| `tests/browser/reader.test.mjs:68`, `as-python.test.mjs`, `load-plugin.test.mjs`, `party-quester-in-a-page.test.mjs` | run again, and changed where they count frames or files |
| `tests/browser/built-as-a-strangers.test.mjs` | the Tracker too: a start, clicks, a picture with the inventory, an end |
| `web/library/test/reader/keeping.test.ts:530`, `room.test.ts:62` | beside the list that grows beyond 1 MB, which older files can have, a list that is moved: `sessions-1.jsonl`, the new `sessions.jsonl` and the missing `current.json` are saved together |
| `official-web-app/shared/feedback.ts:41`, `test/plain/feedback.test.ts:211` | `PACKAGES` goes without `tracker`, since a test holds it to the folders of `rust/`. A second list, of packages that there were earlier, keeps places in reports from 0.4.0 allowed; `isOfLeafPeek` takes both, and a test reads such a report |
| `official-web-app/test/browser/share.test.ts:127` | `own-progression_tracker.js` in `TO_READ`, and the tables and frames that are loaded for two plugins |

- **Looked at, and they stay:** `rust/overlay-program/tests/promises.rs:196`, `rust/dev/tests/repository/shared.rs:141`, `tests/browser/overview.test.mjs:12`, `tests/browser/shown-page.mjs:36` and `tests/data/overview-cards.json:16`. They only name the Tracker in made-up data.
- **The list is from a search for the names.** The agent searches again at the beginning, since the Debugger's item changes the same files, and writes down what is new.
- **Done when** `grep -rn "leafpeek-tracker\|tracker::" rust` finds nothing, no line of a book differs from `main`, and everything of criterion 15 passes on the Mac and on Windows.

### 7. The whole in a browser and under `leafpeek run`

- **New:** `tests/browser/progression-tracker-in-a-page.test.mjs`, with its page `tests/reader_page/progression-tracker.js`:
  - the folder of 0.4.0, laid by 0.4.0's own code (`tests/browser/version-04.mjs`): "Resume", the setting of 3 minutes, Resume, End, the list with the old line and the new one, and the same at the next visit;
  - a page that is closed during a session, and one in which the plugin's worker is ended: the session comes back paused and lacks at most 10 seconds;
  - another plugin that is turned on and off changes no number, and a message from while the Tracker was off is not counted. These are the two tests of `on_and_off.rs`, with the same pictures from `rust/books/pictures/`.
- **Changed:** `rust/leafpeek/tests/old_folder.rs` also takes `tests/from_0_4_0/folder/`, beside the folder of 0.3.
- **Planted faults:** each of the three tests on the kit (parent, section 9) fails once a line that breaks it is put into the Tracker. What was planted stands in the item.
- **On Windows:** `npm run test:browser`, and `cargo dev test leafpeek` with Node on the `PATH`.
- **Then** the documents below, and the review.

## Criteria and steps

| Criterion of the spec | Step |
|---|---|
| 1 | 2, 4a, 4b; the built file in 6 |
| 2 | 3 |
| 3 | 4b |
| 4, 12, 13, 15 | 6 |
| 5 | 3, 4a, 4b, 7 |
| 6 | 4a (its first two tests), 6 and 7 |
| 7 | 4a |
| 8 | 7 |
| 9, 10, 11 | 4b; 9 also in a real browser in 6 |
| 14 | 5 |
| 16 | each step: `package-lock.json` and `rust/approved.toml` have no new name |

## Files that the Debugger's item changes too

| Kind | Files |
|---|---|
| The lists of plugins | `web/library/src/reader/plugins/own.ts`, `rust/web/src/plugins.rs`, `rust/leafpeek/src/own_plugins.rs` |
| Packages | `rust/Cargo.toml`, `rust/Cargo.lock`, the `Cargo.toml` of `web`, `leafpeek` and `dev` |
| Developers' programs | in `rust/dev/src/`: `through_overlay.rs`, `plugin_program.rs`, `on_and_off.rs`, `testing.rs`, `main.rs`, `process.rs`, `replay_live.rs`, `small_plugins.rs` |
| Tests in Rust | `rust/web/src/page.rs`, `rust/web/src/shut_in/tests.rs`, `rust/dev/tests/pace.rs`, `rust/dev/tests/pictures_between/made.rs`, `rust/leafpeek/tests/run.rs`, `names.rs`, `with_node.rs` |
| Tests in TypeScript | `plugins/test/books.test.ts`, `web/plugin-kit/src/book.ts`, `web/plugin-kit/test/testing.test.ts`, `tests/browser/built-as-a-strangers.test.mjs`, `party-quester-in-a-page.test.mjs`, `tests/browser/measure/gate.mjs`, `official-web-app/test/browser/share.test.ts` |
| Built files | `web/plugin-kit/built/`, `web/library/reader/worker.js`, `web/library/reader-development/worker.js`, `leafpeek/host/web/app/` |
| Documents | `docs/bundled-plugins.md`, `docs/plugins.md`, `docs/design.md`, `docs/browser-reader.md`, `CONTRIBUTING.md` |

- **Steps 1 to 4 collide hardly,** and can run beside the Debugger's. In `book.ts` the Debugger needs old rows too, if it still sends them: step 2 should go into `main` first, and both use it.
- **The two change-overs go one after the other,** and not side by side. The second merges `main`, builds the built files again instead of mending them by hand, and repeats its full runs.
- **`plugin.waiting.yaml`** and `--plugin` of the gate are for both. Whoever comes first builds them.

## Documentation Sync

One block, with step 7. Evaluated were all entries of `tcw work docs`.

| Document | What |
|---|---|
| `docs/plugins.md` [Public-Plugin-API] | in step 1: `awayAfter`, `reason`, a folder in a file's place. Here: the table at the top says in which language the Tracker is |
| `docs/bundled-plugins.md` [Bundled-Plugins] | the Tracker's files, that there can be several lists and which is the newest, and Node 24 for `leafpeek run` |
| `docs/design.md` [Design-Decision] | the Tracker runs shut in, saving with answers that come later, the second list; a dated line in the review history |
| `docs/browser-reader.md` [Public-Display-API] | the table of files: `own-progression_tracker.js` is new, and `leafpeek.wasm` is without the Tracker; the row of sessions, line 270 |
| `docs/displays.md` [Public-Display-API] | who has the reader on a page of their own gives out the new file too |
| `docs/compatibility.md` [Compatibility] | the three rows of the Tracker on each system: what the new tests show |
| `docs/for-developers.md` [Building-On-LeafPeek] | the example that clicks "Start session" still runs |
| `CONTRIBUTING.md` [Development-Workflow] | "LeafPeek's own plugins", "Measuring the gate", and "Answer books": the Tracker's book is closed, and `write-played` is for the Market Analyzer alone |
| `rust/books/tests-tracker.md`, `faults-played.md` | a line at the top: where each Rust test named there is now |
| `docs/release-notes/upcoming/2026-12-29-the-progression-tracker-is-written-with-the-plugin-kit.md` [User-Visible] | in step 1: the changes of the kit for authors. Here: Node 24 for `leafpeek run`, the new file for who has the reader on their own page, and what the spec's section 9 says a player may notice |
| `docs/capabilities/plugins/progression-tracker/`, `write-one/` | as `capabilities.yaml` declares |

No change: `README.md` names the plugin and not its language; `docs/privacy.md`, since nothing else is read, kept or sent; `AGENTS.md`, `docs/recordings.md`, `docs/game-data.md`, `docs/items.md`; `docs/screenshots/`, since the card looks the same.

## Verification

What the tests cannot show:

- **A real hunt.** The comment "QA plan" has the steps for a person.
- **The look of the card.** The rows become the same parts in the core, which step 2 holds. One look at a picture of the page before and after step 6 is taken by the agent.
- **Memory on other computers.** The gate measures on one Mac, and by a trial on one Windows PC.
- **Node in an unusual time zone** (spec, section 9, number 5) is named and not mended.

## As it was built

What turned out otherwise than planned, by step.

**Step 1**

- **The core's rule for a folder** is in `rust/web/src/shut_in/own_files.rs`. `rust/host` has no such file.
- **Who is away already stays so** when `awayAfter` is made longer, until the next sign. It is so in Rust too, and the guide says it.
- **The guide has a table of the reasons and an example,** which runs in `tests/node/example-plugins.test.mjs`.

**Step 2**

- **The code is in three files:** `book.ts` plays, `book-files.ts` knows the folder, and `old-rows.ts` has the rows from before parts. `playBook` and `playBookInTurn` are one function that hands out what has to be waited for.
- **That the real book can be read was tried once, on 31 December 2026:** a made-up plugin, not committed, drew and wrote just what the book says. All 491 runs with 19,744 messages were played in 2 seconds, without a difference.
- **Of 22 planted faults in steps 1 and 2** the tests noticed 20 at first. One more is noticed since a test for it was added: a folder whose name differs only in capital letters. The last changes nothing: whether the goodbye's promise is waited for by itself, since every message is waited for afterwards.

**What the review of steps 1 and 2 changed, on 31 December 2026**

- **The spec's section 5** now writes `current.json` with `ended` before the line is added, and no longer lets Start and Clear wait for a file that cannot be removed. Section 2 says more exactly what counts when the book is played.
- **On the disk** whatever is no regular file is refused, a link too, and the folder is looked at once for each thing that a plugin asks for. Reading waits for a file that another program holds, 2 seconds at most, as writing does.
- **A file is opened without following a link.** Windows has no such way, and the comment in `files-on-disk.ts` says what is left there.
- **The player of books** tells JSON from a text of the same letters, looks at the end of the last line, holds laid lines to the letter, compares the numbers in the book's first line, and hands the words that it leaves out to the test.

**Step 3**

- **A seventh file, `bag/places.ts`,** has what a place holds and the numbers by which looks are judged. In Rust both stand in `mod.rs`. In TypeScript `index.ts` takes from the other files, and they would have to take from it in turn.
- **All 375 entries `tracker_bag` agree,** each answer whole and each fraction by its bits.
- **A comparison that the plan does not name, once, on 31 December 2026:** 6,000 tabs made by chance, with a scrolled tab, covered places, shortened names, things thrown down and pauses, were handed to this rule and to the one in Rust. All 509,178 steps were answered alike. It does not take the place of the evenings by chance in step 4b, which go through the whole plugin. The files are not committed.
- **The nine faults that only these entries notice are noticed.** Of 26 more, 24 were noticed at first. One changed nothing, and the line is simpler now. For the other there is a test now: a gain that is seen in a part of the tab and in the joined tab is one gain.

**What the review of steps 1 to 3 changed for step 4b, on 31 December 2026**

- **The spec's section 5 has fewer cases.** The line is added also when `current.json` with `ended` could not be written. Whether a session is in the list already is asked at the plugin's start alone, and no longer before its line is added or by reading `current.json` back after a refusal.
- **A session without `ended` is found by its length, and not by the time of its end.** `current.json` has no time of its last moment: only the beginning, and the seconds that counted. The spec says why the one errs and the other does not.
- **What is taken for put away by its length alone is moved and not removed,** since two files cannot tell surely.

**Step 4a**

- **487 of the book's 491 runs agree, with 19,574 of its 19,744 messages,** their files too. The other four are about saving and come with step 4b: "a session that cannot be saved", and the three in which the list ends in empty lines. `books.test.ts` holds both numbers, and that the four still differ.
- **`tracker-otherwise.json` comes with step 4b,** since nothing that is otherwise lies outside of these four runs.
- **The two runs with a click on Start that saves (lines 308 and 1087) agree so far,** because `saving.ts` does not let Start wait yet.
- **The times of 12 runs are moved.** Their evenings count from 1970, and the kit refuses such a time where one of LeafPeek's own clock belongs. `plugins/test/trackers-book.ts` takes the same whole number from each time. The evenings by chance in step 4b need it too.
- **The panel and the card are classes of their own** and not parts of the `Tracker`, which knows nothing of what is drawn.
- **Two lines of the Rust version are left out, since they change no answer:** the 0 that began the rate's clock at a loss of EXP, which the loss itself begins in the same moment, and what the panel forgot when there is no session.
- **A whole number that is written with .0 in a kept session** is taken here, where Rust refuses it: JavaScript cannot tell it from the same one without. LeafPeek never wrote one.
- **Of 58 planted faults outside of `saving.ts` and `bag/`** the book and the first tests noticed 49. Three more are noticed since a test for each was added: a gain told late that takes back an absence, "Not now" that holds for one session alone, and the request for the inventory that waits for who is away. The other six change no answer: a length or a time to the next level below 0, what the card's numbers are made anew by beside the time of the last click (two), an absence that ends at a pause without a click, and what is seen after End once another character came, since the session is written within 2 seconds.

**Step 4b**

- **`saving.ts` has the three steps, the lists and the words for the player.** What waits for it lies in `tracker.ts`: a click on Start or Clear, and the events and states that come meanwhile.
- **All 491 runs of the book with 19,744 messages agree,** but for 15 lines in six runs. `plugins/test/tracker-otherwise.json` names each with its reason. "A kept session that cannot be opened" is not among them: it differs in the system's own words alone.
- **The evenings by chance that Rust wrote, on 1 January 2027:** numbers 1,100,000 to 1,102,999 (3,000 bags, 213,201 messages) are answered alike, each of them. So are 4,000,007 to 4,000,406 (400 whole evenings, 302,098 messages), but for 3 clicks on Start or Clear that save and are answered with the next message, as the spec allows.
- **The date goes on in these whole evenings,** unlike in the book. With a date that stands still 9 of the 400 differed: a session was taken for the one before it, which had begun in the same second. That is the row of the spec's table about a clock that was set back.
- **Evenings by chance for the files** (`plugins/test/trackers-evenings.ts`): the folder refuses or answers late, and LeafPeek ends at any moment. What must hold is looked at after each use of a file. Evenings 100,001 to 130,000 were played once with the finished code, without a fault; `npm test` plays 400. Before that they found faults in the test alone, and none in the plugin.
- **The spec was silent or wrong in some places,** and section 5 says now what holds: a list that cannot be read at the start, a session from an old version whose line has other values than `current.json`, a paused session whose save was refused, a late click on the old drawing, and three rows of the table.
- **The Tracker's card with each of its notices** is in `tests/data/overview-cards.json`, so `tests/browser/overview.test.mjs` measures it in four widths.
- **Of 62 planted faults,** 45 in `saving.ts` and 17 in the waiting in `tracker.ts`, 52 were noticed at first. Four changed nothing, and the code is simpler now. For the other six there are tests: a save that is repeated for nothing, letters counted for bytes, an empty line at the beginning of a new list, a list with CR alone that is no text, a copy that is removed while the new session runs, and a notice that has nothing to do with saving. One planted later, and two that the simpler code had hidden, are noticed too.

**What the review of step 4 changed, on 1 January 2027**

- **States that say nothing new were left out for a while, and are not any more.** A second review showed a case in which the session then counted otherwise: a gain told late, just after the picture in which the player was found to be away (spec, section 5). Now every state waits, in its order.
- **The settings of then hold** for each state that waits: the switch and the minutes. Before, those of the moment at which the file was answered held for all of them.
- **One save waits at most** beside the one under way, whatever comes while a file gives no answer. It writes the newest.
- **The judge of the evenings by chance** excuses only what the spec's table names for the very use that was refused. A copy that cannot be removed excuses nothing any more. Evenings 1 to 6,000 and 10,001 to 50,000 held.
- **What the Tracker answers otherwise than the book** is now made of the book's own lines (`plugins/test/tracker-otherwise.json`, `books.test.ts`): the whole drawing before, or the book's answer with the notice as it was before. So another number in the same line is noticed.
- **The player reads `saving the last session…`** once a click has waited for more than 2 seconds. No answer of the book changed.
- **The evenings by chance for the files** now require what was told after Pause, as long as the session is only paused.
- **Restless evenings** (`rust/dev/src/played/tracker/restless.rs`, numbers from 5,000,001): many short sessions, clicks around a gain and without a picture, two characters, names in two tabs, sessions from old versions, tabs that need scrolling, things thrown down and picked up again, also by the other character, and settings changed just after a click on Start. Numbers 5,000,001 to 5,000,400 (675,421 messages) were answered alike by both versions on 1 January 2027, but for 7 clicks on Start or Clear that save.
- **The same with a folder that is slow in the TypeScript version alone:** the 300 of them that are not in a web page, where it answered nothing from the click on End until just before the next click after Start. 259,976 states and 5,404 changes of the settings came while a click waited, up to 407 states at once. After the wait every number of the session was the same in all 300. In two a line of the panel differed that goes by earlier drawings, of which there are none while a click waits: how long the inventory has been asked for (evening 191), and `EXP waits: level not read` (evening 398). The card's rates were left out, since they are made anew only every few seconds.
- **Of 13 faults planted in scrolled tabs and in what another character means,** 120 of these evenings noticed 11. The bag's book notices one more, and a new test the last: that the number of a tab's rows is remembered.
- **Of 11 faults planted after the second review** in what waits, in the one save that waits and in what a refused removal does, the tests notice all.

**Step 5: measured on 1 January 2027,** on a Mac (Apple M5 Max, 18 cores, 128 GB, macOS 27.3.0) in Chrome 159.0.8154.6, which Playwright keeps, with the four longest recordings, 60 pictures of each. Nobody was at the computer. The load was 1.5 to 4.3 before and after the three measurements of the times.

| | Limit | 1 | 2 | 3 |
|---|---|---|---|---|
| The reader's work for a picture, one plugin | 2 ms more | 1.4 | 1.9 | 1.8 |
| The same with four | 2 ms more | 2.0 | 2.6, cannot be told | 2.3, cannot be told |
| From a picture to the finished view, one and four | 20 ms more | 2.8 and 3.4 | 3.5 and 4.3 | 4.1 and 5.2 |
| The plugin's own time for a state, alone and beside three | 5 ms | 1.9 and 1.8 | 1.9 and 1.7 | 2.3 and 2.1 |
| From reading to the first drawing, four | 300 ms more | 12 | -3 | 15 |
| Memory of one plugin | 45 MB | 41.6 | 41.8 | 41.8 |
| Memory of four | 120 MB | 105.8 | 106.8 | 105.9 |

"Cannot be told": LeafPeek without the plugin differed from itself by 0.9, 1.4 and 1.0 ms.

- **After a long session one plugin takes 47.9 MB, and the limit of 45 is missed.** 10,000 things of 100 kinds were told to it, as in 7 hours. This is one count, with a browser of its own for each run; in the same way one plugin without that came to 42.5 and four to 105.6. An earlier count of the long session, alone in its browser too, had 48 in the middle.
- **The three measurements above said 62.6, 62.3 and 63.3 for it,** which was the script's fault: that run came after the one with four plugins, in the same process. Now each run for the memory has a browser of its own.
- **Where the memory goes.** When the browser was made to clear up, 35.7 MB were left after the long session and 31.4 after a short one. JavaScript's own share was 2.8 and 1.5 MB. So the plugin holds little more. The other 12 MB are texts of messages that the browser has not cleared up yet, and a drawing with 100 kinds of items is a longer text. Single runs in the middle: 44 MB with 5 kinds, 45 with 30, 48 with 100, and 47 with 100 kinds of which only one each was told. So it is the kinds on the panel that count, and not the length of the session.
- **The table of items is not read** in these runs.
- **The plugin in Rust stays on in every run, without a session.** With it off, the reader had nobody to read the inventory and the messages for without the plugin, and their reading, 5 ms in the mean, counted as the plugin's.
- **The gate has a new word, `--times`,** for the times alone.
- **Windows:** the trial there is not done yet.

**Step 6: the change-over, on the branch `tracker-change-over` from 1 January 2027 on**

It is for review only until the owner has decided on the memory (below). What is otherwise than the step says above:

- **Nothing of the Rust Tracker is deleted yet.** Nothing starts it for a player any more. Its source, its book's player and its tests stay until the owner's yes, and then go in a commit of their own. **Criterion 12 is met by that commit,** and with it come the tables above under "Gone" and "Developers' programs", `PACKAGES` of the web app, `what_they_read.rs` and the two tests of `on_and_off.rs`. Until then the developers' programs and tests that play the Rust version start it by themselves, and `leafpeek.wasm` has it only as it is built for its proofs (`proof`).
- **The gate has another base.** Until now the version in Rust ran in every run, without a session. Now two plugins that do nothing ask for what the Tracker reads (`asksFor` in `gate-parts.mjs`), in every run for the times. Else the reading of the inventory and of the messages, some 5 ms a picture, would count as the plugin's. Each asks for half of it, so that LeafPeek still makes the text of each state for the Tracker itself. They are left out of the runs that count only the start and of those for the memory. **The numbers of 1 January 2027 above have the old base and are not to be compared with later ones.**
- **A click counts once the plugin has drawn.** The version in Rust took one as soon as it was on, before it had shown a button. The tests in the browser did that, and wait for the button now. No player can.
- **The reader's small page names the frames of several versions in one rule** (`tools/reader-page.mjs`): a browser passes over a second `frame-src`, so a test with two versions could start no plugin in the second.
- **Files that the step did not name:** `tests/reader_page/broken.mjs`, `both-worker.js` (the plugin's files go to LeafPeek in the same step), and `rust/leafpeek/tests/names_in_logs.rs`.

**Step 7: the whole in a browser and under `leafpeek run`, on 1 January 2027**

- **The states in which files can be left** are in `tests/kept-sessions.json`, eleven of them, each with what must be there afterwards. `rust/leafpeek/tests/old_folder.rs` and `tests/browser/progression-tracker-in-a-page.test.mjs` open the same ones, and the folder of 0.4.0 too.
- **One more than the plan has: a page from before an update.** The site's older files are gone, the Tracker is turned off and on again there, and cannot be loaded. It says so, and the session is there, whole and paused, once the page is loaded anew.
- **A built Tracker that only throws** was put in the place of the right one: all tests of the page, the one beside a stranger's copy, and the three of `old_folder.rs` notice it, those in a browser within 2 seconds.
- `rust/leafpeek/tests/zones.rs` is for a Mac and Linux alone, and was changed without having been run there.

**What the review of steps 6 and 7 changed, on 1 January 2027**

- **A session that 0.4.0 left between its End and its line** could come into the list twice: that version wrote `current.json` at the click and the line up to a minute later, with newer values. A line with the same beginning and the same end is its own now, and `current.json` is set aside (spec, section 5). 42,000 evenings by chance held with it, and a session is there twice in 9 of them, where time was taken back. One thing in their judge was wrong before: the line of an ended session can have more in it than the copy that is shown.
- **The gate's count of the start** had the Tracker in both sides of the difference, so a plugin that starts late was not noticed. With `--plant late` it is now: 579 ms, where 300 are allowed.
- **The memory counts after the browser has cleared up,** as the owner agreed. As it runs it stands beside it. With `--plant large` a plugin that holds 20 MB is noticed in all three rows.
- **New in the browser:** a session that runs as LeafPeek's own program breaks. Large files are compared by their checksum.

**The deletion, on 1 January 2027**

- **The Tracker in Rust went in a commit of its own** on the branch `old-plugins-go`, after the Debugger's. A comment of that day names each test that went and what looks for the same now.
- **Six pictures of the README are not made anew** (`STAY` in `rust/dev/src/making/readme/mod.rs`): they show the Tracker, the Debugger or Party Quester, which the command could start only in Rust.
- **A report from an older version** may still name a place in the package `tracker` (`EARLIER_PACKAGES` in `official-web-app/shared/feedback.ts`).

## What is left

- **A gain that is told within 2 seconds after Pause is not saved** until the session goes on or ends (spec, the table in section 5). The version in Rust has the same. To mend it, a paused session would be saved once more when an event has changed it.
