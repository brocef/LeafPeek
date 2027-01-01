# Plan: the Debugger is written with the plugin kit

"Section" and "criterion" are those of this item's spec. "The parent" is the kit's item.

## The steps at a glance

| Step | What | Needs | Changes what runs? |
|---|---|---|---|
| 1 | The kit's two helpers can be copied | – | the kit only |
| 2 | The book of pictures between, recorded from the Rust version | – | no |
| 3 | The Debugger in TypeScript answers the book | 1, 2 | no, it is built and nobody starts it |
| 4 | What it costs in a browser | 3 | no |
| 5 | The stand-in for the tests in Rust | – | no |
| 6 | The page and `leafpeek run` start the new one | 3, 4, 5 | **yes** |
| 7 | The Rust version's files go | 6 | no |
| 8 | Documents and records | 7 | no |

- **One agent can build each step,** and the tests pass after each. Steps 1, 2 and 5 touch no common file and can be built side by side.
- **Step 6 is the one that can go wrong for a player.** It is small, and everything that it relies on stands by then. Until step 7 it can be taken back by one commit.
- **Steps 6 and 7 touch the files that the Progression Tracker's item touches too** (section 6). One of the two items goes through both before the other begins its own.
- **Each step is run on both systems:** `cargo dev test` with the books and `npm test`; from step 3 on the browser suite as well.
- **Nobody has to approve a change to the overlay's connection,** since none is made.

## Steps

### 1. `RememberedShop` and `ShopSlots` can be copied

This is a change for every author, so it stands by itself.

- **`web/plugin-kit/src/helpers/remembered-shop.ts`, `shop-slots.ts`:** `copy()`. It gives an object of the same class with the same `isItem` and every private field. What is a list, a `Map` or an object that the class changes later is copied; what it only replaces is shared. Each field's comment says which it is. **One object that is held in several places is copied once:** the same `Sheet` can be in `#pages`, `#loose` and `#now`, and rows that were read together are told by the same object. So a map from each old object to its copy goes along.
- **`web/plugin-kit/test/helpers.test.ts`:** each run of `rust/books/helpers.jsonl` for these two is played again with a copy made after every step: the copy answers the rest as the book says. Then the copy is told something else, and the original still answers as the book says.
- **`web/plugin-kit/test/strict.test.ts`:** `copy` is refused on something that is no such object, in words as the others.
- **`web/plugin-kit/built/`:** by `npm run build:kit` and `npm run build:shut-in`. The worker, which carries the shut-in file, and the page by `npm run build:app`.
- **`docs/plugins.md`,** "The rows of a player's shop": what `copy()` is for, with the example of a plugin that gets every picture.
- **Proof:** criterion 10. With one field left out of the copy, for each field in turn, a test fails; so too when `#now` gets a copy of its own.

### 2. The book of pictures between

- **`rust/dev/src/debugger_book.rs`** (new), two words of `leafpeek-dev`:
  - `debugger-book write`: plays the Rust Debugger and writes `rust/books/debugger-pictures.jsonl.gz`, each answer whole, after the core's conversion. It is written the same each time: no date and no name in the packed file. Its first line says how many runs and messages it has, and both who play it refuse one that lacks a part.
  - `debugger-book show <line>`: the Rust version's answer to this line of the old book in the new forms, for whoever finds a difference where only a checksum stands.
- **What is written:** the four parts of section 1. Events, inputs and actions stay between the states, where they stood. The runs of parts 2 and 3 are messages in this file; those of part 3 have the names of their tests.
- **`rust/dev/src/testing.rs`:** the new book in `BOOKS` with `debugger-book`, which plays it with the Rust version and compares, until step 6.
- **`rust/dev/src/main.rs`:** the words in its help.
- **Proof:** the numbers of criterion 4. With `laid_over` switched off in the Rust version the comparison fails in the runs of part 2 for the health and the EXP; so it does with `LASTS` at 0, and with 10 in those after the second. The runs for the three lists do not, and cannot (spec, section 1): they fail when what was not read is drawn as read, which is planted too.
- **The made-up pictures** of `pictures_between.rs` are in `rust/debugger/tests/made/mod.rs`, which the book's maker uses too.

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
- **`web/plugin-kit/src/book.ts`:** `playBook` takes one parameter more, marked as internal: what is done with an answer before it is compared.
- **`plugins/test/debugger-book.test.ts`** (new): criteria 1, 2 and 4, by the sources without the manifest and by the built file without the 35 runs. The function that turns an answer back stands beside it in `plugins/test/old-forms.ts`. The packed book is opened with `node:zlib`.
- **`rust/dev/src/testing.rs`:** both books in `IN_TYPESCRIPT` too, each with this test. The check of the lists allows a book in both until step 6.
- **`plugins/test/debugger.test.ts`** (new): what the book does not ask.
  - Every reader of `PANELS_OF_READERS` has a label or a group, but for `to_sell` and `character_info`. This follows `rust/dev/tests/repository/debugger.rs`.
  - Cutting by halves gives the same as trying each length, for made-up lines in each width.
  - Halves are rounded to the even neighbour: 0.5, 1.5, 2.5 and 1234.5.
- **`plugins/built/debugger.js`** by `npm run build:plugins`.
- **From here until step 6 there are two.** `tools/plugin-files.mjs` hands out every file in `plugins/built/`, so a page's folder has `own-debugger.js` already. Nobody asks for it, since `OWN` in `own.ts` does not name it, and the Debugger of the page is the one in the program.
  - **`tests/node/plugin-files.test.mjs`:** until step 6 it holds that the file is there and that `OWN` does not name it, so that it is neither fetched nor started.
  - **`own_manifests` (`rust/dev/src/process.rs`)** finds the name twice: it takes the one in the program and leaves the built one out without a line in the log. Step 6 takes this out again.
- **`plugins-use-the-kit.test.mjs`** finds the new folder by itself.
- **Proof:** criteria 1, 5 and the first two tests of criterion 6.

### 4. What it costs in a browser

Before anything changes over, since a limit that fails means that the Rust version stays.

- **`tests/browser/measure/gate.mjs`, `gate-parts.mjs`:** take the plugin's name as a word, with Party Quester as before when none is given. For the Debugger the recorded evenings are played with it turned on.
- **One more measurement:** two states of the book, in the plugin's worker, 200 times each after 30 to warm up, 5 a second: line 813 with 480 unread parts, and line 821 with one long line. Alone, and with all of LeafPeek's other plugins on. So did the spec with a plugin that was thrown away (section 3), and its numbers are the ones to compare with.
- **What a copy costs:** `RememberedShop.copy()` goes through all pages that are remembered, for every picture between two looks. Measured on 31 December 2026 in Edge 159 on the Windows PC (Ryzen 7 9800X3D), with a full shop of three pages, all seen, and with a copy of its `ShopSlots`: 200 copies of both took 0.6 ms more than none, in the middle of 200 states, so one takes about 0.003 ms.
- **Three runs on each system** with nothing else running. The numbers of criterion 11, with the computer, the browser and the date, go into this item's implement notes.
- **For the reader's own work** the Rust version is measured in the same run, as the one to compare with.
- **If a limit fails:** first the plugin is made faster. If it still fails, this step stops, and the numbers go to the owner.
- **Proof:** the numbers themselves. No test holds them, since a busy computer would fail it.

### 5. The stand-in for the tests in Rust

- **`rust/dev/src/shows_everything.rs`** (new): a plugin in Rust for tests and tools alone. It reads everything, wants every picture and is off at first. It draws an outline at each area, one at each row, and each value as text. It keeps nothing.
- **Takes the Debugger's place in:** `rust/dev/tests/hosted/mod.rs`, `pace.rs`, `pictures_between.rs`, `pictures_between/made.rs`, `rust/dev/src/on_and_off.rs`.
- **What `pictures_between.rs` compares grows:** it left out the Debugger's shapes, since the Debugger can lay what it was shown before over a look. The stand-in remembers nothing, so all that it sends is compared.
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
  - `tests/browser/built-as-a-strangers.test.mjs`: the Debugger in the list with the four pictures of section 5 that have to be the same, and one test for each row of its table.
  - `tests/browser/debugger-in-a-page.test.mjs` with `tests/reader_page/debugger.js` (new): criterion 8, and the real one in criterion 7.
  - `tests/browser/as-python.test.mjs`, `party-quester-in-a-page.test.mjs`, `reader.test.mjs`, `plugin-draws.test.mjs`, `tests/reader_page/kept.js`, `try.js`, `load-plugin.js`, `both-worker.js`, `chain-worker.js`: where they expect the Debugger inside the program.
  - **In `as-python.test.mjs`** nothing has to be waited for: `both-worker.js` runs every plugin of `OWN` in its own worker, at once. Line 51 allows `takes` for the Debugger besides Party Quester. The drawings are compared without the order of their fields, which is another one in the kit's.
- **`rust/web/src/shut_in/tests.rs:918`, `tests/loaded.rs:301`, `:579`, `:932`:** these expect the Debugger inside the program. They get it as a file, as Party Quester, or take the Market Analyzer.
- **What compares the Rust Debugger goes here and not in step 7,** since `as_it_gets` and `Way` no longer find it in the program and `small-plugins`, `hidden` and the test at `through_overlay.rs:164` would fail:
  - `rust/dev/src/through_overlay.rs`: `Way` is made of `own_manifests`, so it knows the built files as well.
  - `rust/dev/src/small_plugins.rs`: without the Debugger. `changed`, `plain` and `difference`, which others use, stay.
  - `rust/dev/src/hidden.rs`: takes the scene "the debugger" from the new book.
  - `rust/dev/src/testing.rs`: both books in `IN_TYPESCRIPT` alone. `rust/dev/src/debugger_book.rs` goes, with its words in `main.rs`.
  - `rust/dev/src/process.rs`: the rule for the time with two goes.
- **The dependency on `rust/debugger`** leaves `rust/web/Cargo.toml` (with its feature `page`) and `rust/leafpeek/Cargo.toml`.
- **The site:** `official-web-app/test/real-reader.ts`, `test/browser/share.test.ts` and `overlay` tests, where they look at the Debugger.
- **Proof:** criteria 6, 7, 8 and 9, the whole Rust run with all books, the browser suite and the site's whole run on both systems. The Mac has this step reviewed before it goes into main.

### 7. The Rust version's files go

- **Deleted:** `rust/debugger/`, `leafpeek/plugins/debugger/`, `rust/dev/tests/repository/debugger.rs` with its line in `rust/dev/tests/repository/main.rs`.
- **`rust/Cargo.toml`, `rust/Cargo.lock`, `rust/dev/Cargo.toml`:** without the package.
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
| `docs/design.md` | Design-Decision | where the Debugger is written (1123 to 1132, 2565 to 2618, 3426, 4155), and a dated line on the book of pictures between |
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
| 2, 4 | 2 and 3 |
| 3 | every step |
| 6 | 3 and 6 |
| 7, 8, 9 | 6 |
| 10 | 1 |
| 11 | 4 |
| 12, 14, 15 | 7 |
| 13 | 5 and 7 |
