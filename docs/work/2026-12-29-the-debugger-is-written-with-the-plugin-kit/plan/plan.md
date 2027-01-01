# Plan: the Debugger is written with the plugin kit

"Section" and "criterion" are those of this item's spec. "The parent" is the kit's item.

## The steps at a glance

| Step | What | Needs | Changes what runs? |
|---|---|---|---|
| 1 | The kit's two helpers can be copied | – | the kit only |
| 2 | The book in the new forms, recorded from the Rust version | – | no |
| 3 | The Debugger in TypeScript answers the book | 1, 2 | no, it is built and nobody starts it |
| 4 | What it costs in a browser | 3 | no |
| 5 | The stand-in for the tests in Rust | – | no |
| 6 | The page and `leafpeek run` start the new one | 3, 4, 5 | **yes** |
| 7 | The Rust version goes | 6 | no |
| 8 | Documents and records | 7 | no |

- **One agent can build each step,** and the tests pass after each. Steps 1, 2 and 5 touch no common file and can be built side by side.
- **Step 6 is the one that can go wrong for a player.** It is small, and everything that it relies on stands by then. Until step 7 it can be taken back by one commit.
- **Steps 6 and 7 touch the files that the Progression Tracker's item touches too** (section 6). One of the two items goes through both before the other begins its own.
- **Each step is run on both systems:** `cargo dev test` with the books and `npm test`; from step 3 on the browser suite as well.
- **Nobody has to approve a change to the overlay's connection,** since none is made.

## Steps

### 1. `RememberedShop` and `ShopSlots` can be copied

This is a change for every author, so it stands by itself.

- **`web/plugin-kit/src/helpers/remembered-shop.ts`, `shop-slots.ts`:** `copy()`. It gives an object of the same class with the same `isItem` and every private field. What is a list, a `Map` or an object that the class changes later is copied; what it only replaces is shared. Each field's comment says which it is.
- **`web/plugin-kit/test/helpers.test.ts`:** each run of `rust/books/helpers.jsonl` for these two is played again with a copy made after every step: the copy answers the rest as the book says. Then the copy is told something else, and the original still answers as the book says.
- **`web/plugin-kit/test/strict.test.ts`:** `copy` is refused on something that is no such object, in words as the others.
- **`web/plugin-kit/built/`:** by `npm run build:kit` and `npm run build:shut-in`. The worker, which carries the shut-in file, and the page by `npm run build:app`.
- **`docs/plugins.md`,** "The rows of a player's shop": what `copy()` is for, with the example of a plugin that gets every picture.
- **Proof:** criterion 10. With one field left out of the copy, for each field in turn, a test fails.

### 2. The book in the new forms

- **`rust/dev/src/debugger_book.rs`** (new), two words of `leafpeek-dev`:
  - `debugger-book write`: plays the Rust Debugger and writes `rust/books/debugger-new-forms.jsonl.gz`. Before it writes an answer of part 1, it has compared the old form with the old book, checksum included. Every answer stands whole. It is written the same each time: no date and no name in the packed file.
  - `debugger-book compare <old> <new>`: criterion 2. For each of the 1,676 messages: the same run, the same message, the new answer turned back equals the old one by its fields or by its checksum, and the core's conversion of that gives the new one again.
- **What is written:** parts 1 to 4 of section 1.
  - For part 2, each state becomes `now` with `look: false` and then `look: true`; the first state of a run only the latter. Events, inputs and actions stay between them, where they stood.
  - For part 3, the states of the 12 tests in `rust/debugger/tests/pictures_between.rs`, and of the two in `pace.rs`, as messages in this file. Each has the name of its test as the run's name.
- **`rust/dev/src/testing.rs`:** the new book in `IN_TYPESCRIPT`, and in `BOOKS` with `debugger-book`. The old one stays with `small-plugins` until step 7.
- **`rust/dev/src/main.rs`:** the two words in its help.
- **Proof:** criteria 2, 3 and 4. A test changes one number, one tone, one text and one place in an answer of the new book, one at a time, and `compare` names the line each time.

### 3. The Debugger in TypeScript

- **`plugins/debugger/`** (new):

| File | From | What |
|---|---|---|
| `plugin.yaml` | `leafpeek/plugins/debugger/plugin.yaml` | with `kit: 1` and in place of `command` nothing; `reads: all`, `every_picture: true`, `on: false`, the same groups |
| `index.ts` | `lib.rs` | the plugin: `draw`, the events, labels |
| `between.ts` | `between.rs` | what a picture between draws, and what the look before it leaves |
| `memory.ts` | `memory.rs` | with the kit's `covered.remember` |
| `items.ts` | `items.rs` | inventory, shops, description |
| `rows.ts` | `rows.rs` | the rows of the card |
| `unread.ts` | `unread.rs` | the parts that do not read, where their lines have room; a line is cut by halves |
| `geometry.ts` | `geometry.rs`, `shapes.rs` | widths, places, shapes in the new forms |
| `words.ts` | `words.rs` | numbers and values as Python writes them |

- **Names and comments are written anew** for a reader who knows the kit and no Rust. The faults that the Rust version has are kept and filed.
- **`plugins/test/debugger-book.test.ts`** (new): criterion 1, by the sources without the manifest and by the built file without the 35 runs. The packed book is opened with `node:zlib`.
- **`plugins/test/debugger.test.ts`** (new): what the book does not ask.
  - Every reader of `PANELS_OF_READERS` has a label or a group, but for `to_sell` and `character_info`. This follows `rust/dev/tests/repository/debugger.rs`.
  - Cutting by halves gives the same as trying each length, for made-up lines in each width.
  - Halves are rounded to the even neighbour: 0.5, 1.5, 2.5 and 1234.5.
- **`plugins/built/debugger.js`** by `npm run build:plugins`.
- **`tests/node/plugin-files.test.mjs`:** holds until step 6 that `debugger.js` is built and is not handed out yet.
- **`plugins-use-the-kit.test.mjs`** finds the new folder by itself.
- **Proof:** criteria 1, 5 and the first two tests of criterion 6.

### 4. What it costs in a browser

Before anything changes over, since a limit that fails means that the Rust version stays.

- **`tests/browser/measure/gate.mjs`, `gate-parts.mjs`:** take the plugin's name as a word, with Party Quester as before when none is given. For the Debugger the recorded evenings are played with it turned on.
- **One more measurement:** the state with 480 unread parts from the book, 300 times in the plugin's worker, after 30 to warm up.
- **Three runs on each system** with nothing else running. The numbers of criterion 11, with the computer, the browser and the date, go into this item's implement notes.
- **For the reader's own work** the Rust version is measured in the same run, as the one to compare with.
- **If a limit fails:** first the plugin is made faster. If it still fails, this step stops, and the numbers go to the owner.
- **Proof:** the numbers themselves. No test holds them, since a busy computer would fail it.

### 5. The stand-in for the tests in Rust

- **`rust/dev/src/shows_everything.rs`** (new): a plugin in Rust for tests and tools alone. It reads everything, wants every picture and is off at first. It draws an outline at each area, one at each row, and each value as text. It keeps nothing.
- **Takes the Debugger's place in:** `rust/dev/tests/hosted/mod.rs`, `pace.rs`, `pictures_between.rs`, `pictures_between/made.rs`, `rust/dev/src/on_and_off.rs`.
- **In `pace.rs`** the two tests at lines 77 and 418 look at what the Debugger itself draws. The host's half of them stays with the stand-in: which looks come, in which order. The Debugger's half is in the new book since step 2.
- **Proof:** criterion 13's table for these files. For each test that changes, the fault that it was written for is planted once more in the host, and it still fails.

### 6. The page and `leafpeek run` start the new one

- **`web/library/src/reader/plugins/own.ts`:** `"debugger"` in `OWN`. `tools/plugin-files.mjs` needs no change: it reads the whole folder.
- **`rust/web/src/plugins.rs`:** the Debugger leaves `MANIFESTS` and `made`. The tests at `:219` and `:246` take a made-up manifest with `every_picture`.
- **`rust/web/src/page.rs:458`:** the list without it.
- **`rust/leafpeek/src/own_plugins.rs`:** from `OWN` to `WITH_THE_KIT`, with its tests.
- **`rust/leafpeek/tests/closing.rs`, `run.rs`:** the Progression Tracker in its place, or the Market Analyzer when the Tracker has moved by then. Both are on at first, so a test that turns a plugin on first writes `started: false` into its settings.
- **`rust/leafpeek/tests/with_node.rs`:** the Debugger starts with Node, and gets `now` for each picture. Without Node its page says why (criterion 9).
- **`rust/leafpeek/tests/names.rs`, `names_in_logs.rs`, `old_folder.rs`, `overlay.rs`:** each is looked at for what it uses the name for, and changed only where it starts the plugin.
- **`web/library/reader/worker.js`, `leafpeek/host/web/app/`:** by `npm run build:app`.
- **Tests in a browser:**
  - `tests/browser/built-as-a-strangers.test.mjs`: the Debugger in the list, with the one line that differs (section 5).
  - `tests/browser/debugger-in-a-page.test.mjs` with `tests/reader_page/debugger.js` (new): criterion 8, and the real one in criterion 7.
  - `tests/browser/as-python.test.mjs`, `party-quester-in-a-page.test.mjs`, `reader.test.mjs`, `plugin-draws.test.mjs`, `tests/reader_page/kept.js`, `try.js`, `load-plugin.js`, `both-worker.js`, `chain-worker.js`: where they expect the Debugger inside the program.
  - In `as-python.test.mjs` the Debugger's answer may come a step later, since it is in a worker of its own now. The test waits for the drawing of that step and compares the same things as before.
- **The site:** `official-web-app/test/real-reader.ts`, `test/browser/share.test.ts` and `overlay` tests, where they look at the Debugger.
- **Proof:** criteria 6, 7, 8 and 9, the browser suite and the site's whole run on both systems.

### 7. The Rust version goes

- **Deleted:** `rust/debugger/`, `leafpeek/plugins/debugger/`, `rust/dev/tests/repository/debugger.rs` with its line in the folder's `mod.rs`.
- **`rust/Cargo.toml`, `rust/Cargo.lock`, `rust/dev/Cargo.toml`, `rust/leafpeek/Cargo.toml`, `rust/web/Cargo.toml`** (with its feature `page`): without the package.
- **`rust/dev/src/debugger_book.rs`:** `write` goes, `compare` stays. It needs only the core's conversion.
- **`rust/dev/src/testing.rs`:** `debugger.jsonl` is compared by `debugger-book` alone.
- **`rust/dev/src/small_plugins.rs`:** without the Debugger. `changed`, `plain` and `difference`, which others use, stay.
- **`rust/dev/src/hidden.rs`:** takes the scene "the debugger" from the new book.
- **`rust/dev/src/plugin_program.rs`, `replay_live.rs`, `main.rs`, `host/screen.rs`, `rust/dev/tests/what_they_read.rs`:** without it, or with the stand-in where a plugin with every picture is needed.
- **`official-web-app/shared/feedback.ts`:** `"debugger"` leaves `PACKAGES`. An older report that names a place in it is shown without that place.
- **Proof:** criteria 12, 13, 14 and 15.

### 8. Documents and records

The block below, and then the ledger: `tools/overlay` and `plugins/write-one`, and whatever else the implement stage finds untrue.

## Documentation Sync

| Document | Fires | What |
|---|---|---|
| `docs/plugins.md` | Public-Plugin-API | `copy()` (with step 1); the places that name the Debugger as the one with every picture, and the one that is off at first |
| `docs/bundled-plugins.md` | Bundled-Plugins | the Debugger is a file, and needs Node 24 under `leafpeek run` |
| `docs/design.md` | Design-Decision | where the Debugger is written (1123 to 1132, 2565 to 2618, 3426, 4155), and a dated line on the book in the new forms |
| `CONTRIBUTING.md` | Development-Workflow | the lists at 130 and 332 |
| `docs/browser-reader.md` | (names it at line 13) | its place |
| `README.md` | Public-API | only if it says that a plugin needs Node, or where the Debugger runs |
| `docs/for-developers.md` | Developer-CLI | which plugins need Node 24 under `leafpeek run` |
| `docs/privacy.md` | Privacy | looked at: nothing else is read, kept or sent |
| `docs/compatibility.md` | Compatibility | looked at: no new system and no new way for pictures |
| `docs/release-notes/upcoming/` | User-Visible | one file for this item: `copy()` for plugin authors; the Debugger needs Node 24 under `leafpeek run` |
| `docs/screenshots/` | Screenshots | looked at: the overlay's settings window lists the plugins. The pictures are made without plugins in JavaScript (`shown.rs`), so the Debugger would be missing there, as Party Quester is. If that shows, a manifest without a program is given to the list |

## Verification

What no test can show:

- **On the real game** (the item's QA plan): that the outlines follow the windows as quickly as before. The owner plays with it; it is not asked for specially.
- **The numbers of step 4,** read by whoever reviews.
- **That the words and comments in `plugins/debugger/` can be understood by an author who knows only the guide.** The review reads them for that, since this is the example that uses the most of the kit.

## Each criterion and its step

| Criterion | Step |
|---|---|
| 1, 5 | 3 |
| 2, 3, 4 | 2, and again in 7 |
| 6 | 3 and 6 |
| 7, 8, 9 | 6 |
| 10 | 1 |
| 11 | 4 |
| 12, 14, 15 | 7 |
| 13 | 5 and 7 |
