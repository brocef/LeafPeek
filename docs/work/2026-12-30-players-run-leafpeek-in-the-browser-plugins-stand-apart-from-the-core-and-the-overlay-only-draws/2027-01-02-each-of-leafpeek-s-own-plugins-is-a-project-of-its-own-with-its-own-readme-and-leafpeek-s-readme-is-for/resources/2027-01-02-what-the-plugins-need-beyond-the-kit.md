# What LeafPeek's own plugins need beyond the public plugin kit

**Since this list was made** step 6a of the Market Analyzer's move (`be940070f`) came into main. `plugins/test/market-reader.ts:4-9` and `market-store-damaged.test.ts:4` import six modules of the kit's inside for a database that a test holds. The spec, section 3, has them (`databasesOn`). And `NOTICES` is not the Tracker's alone: its second pattern serves the Market Analyzer's book `market-played.jsonl.gz` too.

Lines are those of commit 290ac815d. "The public kit" is what `web/plugin-kit/package.json:7-20` exports: `@leafpeek/plugin-kit` (types alone), `/testing`, and `/running`, which its own first line says is not for plugins (`web/plugin-kit/src/running.ts:1`).

**How it was searched.** With `git grep` over every tracked file, and not by samples: (1) every `from`, `import` and `import(` with its text in `plugins/` but for `plugins/built/`; (2) every path there that begins with `../` and leads to `web`, `rust`, `leafpeek`, `docs`, `tools`, `tests`, `guides` or `tasks`, and every `new URL(`, `import.meta`, `readFile`, `process.` and `node:`; (3) every path that a helper `read("…")` is given; (4) every comment there that names Rust, Python, the browser, the overlay or a document; (5) outside `plugins/`, without `docs/work/` and the books themselves: `plugins/`, `@leafpeek/plugins`, the names of the four plugins, of their books, and of `bundled-plugins`.

**What becomes of each:** (a) the kit offers it publicly; (b) it belongs to the plugin; (c) it goes; (–) it stays where it is, and the reason stands beside it.

## 1. The plugins' code

**It imports nothing but types of `@leafpeek/plugin-kit`** (30 lines of import) and files of its own folder. `tests/node/plugins-use-the-kit.test.mjs` holds that. What is left are things that the code knows:

| Place | What it needs or knows | |
|---|---|---|
| `plugins/market_analyzer/plugin.waiting.yaml`, `without_game` | a field of the manifest that the kit and the core refuse to anybody else (`web/plugin-kit/src/declared.ts:33`, `docs/plugins.md:77`) | (a) or (c): step 12 of the parent item, `2026-12-29-nothing-in-the-core-knows-…`, decides. The one special field |
| `plugins/market_analyzer/hovers.ts:57-58` | the 24 reasons that a report takes, those of `rust/telling/src/readings_file.rs:16` | (a) as a type |
| `readable` in `plugins/market_analyzer/store/before.ts:37` (branch `market-6b-asks`) | which row of an answer of the database holds a value that the kit cannot give: a whole number beyond 2^53 − 1, a text that is no UTF-8, bytes. The kit refuses the whole answer and names no row (`rust/kit-store/src/answers.rs:59-71`), so the plugin asks again for halves until the row stands alone | (a): the error names the row, or the answer leaves it out and says so. Any plugin with a database has the gap |
| `plugins/debugger/unread.ts:50-90` | words for each part and code of LeafPeek's own readers, those of `leafpeek/reasons.yaml` | words (b), the list of codes (a) |
| `plugins/debugger/areas.ts:10`, `items.ts:20` | which area belongs to which reader | (a): the names are in the kit, the list only inside |
| `plugins/debugger/unread.ts:22,26,41` | LeafPeek's limits of a drawing, written as numbers | there already: `leafpeek.limits` has those of a whole drawing. What a check cannot say stays a number with a test |
| `plugins/debugger/memory.ts:73` | the rule of the kit's `covered.remember`, and four of its own | (b) |
| `plugins/progression_tracker/panel.ts:163`, `index.ts:17`, `tracker.ts:293-294` | that in a page no inventory is read at scale 1; that `data` is asked before `draw`; what an older LeafPeek leaves out | (–) the second and third stand in `docs/plugins.md` or in the kit's types. **The first is knowledge of how the reader works** |
| `plugins/market_analyzer/under-mouse.ts:17,23,41` | how many letters the overlay's panel does not cut; what LeafPeek's own line says of a part that does not read | (–) **knowledge of the core's own words.** The new interface should make it needless |
| `plugins/market_analyzer/spot.ts:1-2` | the kit's two measures of the shop's window, once more as constants, which a test holds to `helpers.shopWindow` | (b) |
| 26 files with a comment "After rust/…", and five that name `docs/design.md`, `docs/compatibility.md`, `docs/game-data.md` or `docs/bundled-plugins.md` | nothing at run time | the first (b) as history; links to LeafPeek's documents become full addresses, `docs/bundled-plugins.md` the plugin's README |

## 2. The plugins' tests

### They import from the kit's inside

| Place | What | |
|---|---|---|
| `plugins/test/books.test.ts:7` | `textForChecksum` of `book.ts:84`: puts another answer into a line of a book | (a) by two public functions, below |
| `plugins/test/books.test.ts:8` | `withoutOldRows` of `old-rows.ts:19`: rows as the plugins in Rust sent them | (a) the same |
| `plugins/test/debugger-book.test.ts:7`, `trackers-book.ts:4` | `changed` of `book.ts:44`: makes whole lines of a book that holds changes | (a) the same |
| `plugins/test/debugger-book.test.ts:8`, `debugger.test.ts:7` | `PANELS_OF_VALUES`, `PANELS_OF_READERS` of `panels.ts`: which values and readers there are | (a) two lists of names |
| `plugins/test/debugger.test.ts:6` | `declared` of `declared.ts`: what a manifest says | (a) |
| `plugins/test/trackers-files.ts:5-9` | `inMemory`, the types `Came`, `Folder`, `Refused`, `Wanted`, `Running`, `Plugin`, `turn`: runs the plugin by hand, so that a file's answer comes late, is refused, or never comes because LeafPeek ended | (a) one public way to run a plugin by hand. Any plugin with files needs it |
| `plugins/test/progression-tracker-files.test.ts:8` | `onDisk` of `files-on-disk.ts`: the same on a real folder | (a) a choice of the same function |

**The two functions for books:** one that reads a book into whole lines (no changes, no old rows), and one that writes lines as a book. With both, nobody needs the first four.

### They read files of the repository

| Place | What | |
|---|---|---|
| `books.test.ts:42`, `debugger-book.test.ts:13`, `debugger.test.ts:69,179`, `market-leafpeek.ts:12`, `party-quester.test.ts:9`, `progression-tracker.test.ts:13`, `trackers-files.ts:12`, `market-listed-rules.test.ts:76`, `market-checks-rules.test.ts:71` | the game's tables, `leafpeek/tables/` | (a) **the kit's package has to hold them.** Another developer's test has the same gap: `docs/plugins.md` tells it to read them in a copy of the repository |
| `market-database.ts:3` and every test with a database | SQLite's program, which `npm run build:store` makes with cargo and a Clang into `web/plugin-kit/built/plugin-store.wasm` (`store-in-node.ts:9`), **outside of what the package holds** (`package.json`, `files: ["dist"]`) | (a) |
| `books.test.ts:44`, `debugger-book.test.ts:47-48`, `progression-tracker-bag.test.ts:21`, `trackers-book.ts:57` | the five books of these plugins in `rust/books/`, 7.3 MB | (b), see 5 |
| `market-book.ts:101`, `market-book.test.ts:229`, `market-new-form.test.ts:195` | the Market Analyzer's ten books in `rust/books/`, 9.0 MB | (b) after step 13 of its move |
| `debugger.test.ts:189` | `leafpeek/reasons.yaml` | (a) the list of codes |
| `market-hovers-rules.test.ts:107` | the text of `rust/telling/src/readings_file.rs` | (a) the list of reasons |
| `debugger.test.ts:109` | the manifests of all four plugins: the Debugger alone asks for every picture | (c) here. It is a rule of the repository, and goes to `tests/node/` |
| `progression-tracker-files.test.ts:1055` | two files of `tests/from_0_4_0/` | (b) a copy |
| `progression-tracker-files.test.ts:1070`, `progression-tracker-waiting.test.ts:380` | the Tracker's cards in `tests/data/overview-cards.json`, which `tests/browser/overview.test.mjs:12` and `rust/dev/tests/repository/shared.rs:137` read too | (b) the Tracker's half moves to the Tracker, and those two read it there |
| `books.test.ts:60,87`, `party-quester.test.ts:9`, `progression-tracker.test.ts:13`, `debugger.test.ts:99`, `market-leafpeek.ts:9` and the built files | the plugin's own files, by paths from the top of the repository | (b) |

### They mix plugins

`books.test.ts` plays Party Quester's book and the Tracker's. `trackers-book.ts`, `-evenings.ts` and `-files.ts` are the Tracker's alone, `old-forms.ts` the Debugger's. So only the one file has to be cut.

## 3. The build

| Place | What | |
|---|---|---|
| `plugins/scripts/build.mjs:9` | `tools/made-of.mjs`, which writes at the head of the file what it is made of | (a) **the kit needs a public build:** manifest, one file, head. Another developer in TypeScript has none today |
| `plugins/scripts/build.mjs:13-41` | one script for all four; builds what it finds in `plugins/` | the same |
| `plugins/package.json`, `tsconfig.json`, `tsconfig.test.json` | shared | (b) one of each in each project |
| `package.json:19`, `package-lock.json:673,3314` | the workspace `plugins` and `build:plugins` | changes |

## 4. The core, the library and the tools name the plugins' files

| Place | What | |
|---|---|---|
| `rust/leafpeek/src/own_plugins.rs:24-30,50,194-199`, `rust/web/src/page.rs:666-668`, `rust/web/src/plugins.rs:17,237`, `rust/web/src/shut_in/tests.rs:958-960`, `rust/dev/src/process.rs:82` | the built files, by their paths | (–) LeafPeek brings them along. The paths change |
| `tools/plugin-files.mjs:8,42`, `tests/node/plugin-files.test.mjs:44`, `tests/browser/measure/gate.mjs:166-184` | `plugins/built/` and the build script | (–) the paths change |
| `rust/dev/tests/repository/built.rs:241-268` | built files are as their sources, `plugins/tsconfig.json`, `plugins/scripts/build.mjs`, `tools/made-of.mjs` | (–) changes with the build, and holds the same |
| `rust/dev/tests/repository/apart.rs:25` | of the root's workspaces only `web/…` and `plugins` | (–) |
| `tests/node/plugins-use-the-kit.test.mjs:21-28`, `web/plugin-kit/test/testing.test.ts:626` | where the plugins' folders are | (–) |
| `rust/dev/src/market_questions.rs:801-803`, `tools/market-year.mjs:54-57` | write into and run `plugins/test/market-*` | (c) with step 13 of the Market Analyzer's move. **So its tests cannot move before without changing these** |
| `web/library/src/reader/plugins/own.ts:4`, `web/library/src/pages/LoadPlugin.tsx:99`, `rust/leafpeek/src/own_plugins.rs:36` (`KEEP_DATA`) | names of LeafPeek's own plugins | (–) the other direction: `2026-12-29-nothing-in-the-core-knows-…` |
| `official-web-app/shared/party.ts:5`, `app/(player)/Shell.tsx:46`, `shared/feedback.ts:43` | the site hands Party Quester a party, links to the Market Analyzer's page, sorts reports | (–) the site chooses its plugins by name, and takes none of their files |
| `web/local-app/` | nothing but a made-up path in `test/question.test.ts:10` | (–) |
| `tests/browser/` (21 files), `tests/reader_page/` (15 files) | LeafPeek as a whole with its plugins in a browser | (–) they test LeafPeek |

## 5. The books

| Book | MB | Who reads it besides the plugin's tests | |
|---|---|---|---|
| `quester.jsonl` | 2.0 | nobody | (b) |
| `debugger.jsonl`, `debugger-pictures.jsonl.gz` | 2.4 | `rust/dev/src/hidden.rs:22,164,166` | (b), Rust reads them there |
| `tracker.jsonl` | 2.0 | `rust/dev/src/through_overlay.rs`, by `testing.rs:82` (91 of its lines; the other 375 are the plugin's) | (b), Rust reads it there |
| `tracker-played.jsonl.gz` | 0.9 | nobody | (b) |
| `market*.jsonl.gz`, ten | 9.0 | `evenings`, `played`, `market-now`, `market-store`, `together`, `visits` (`testing.rs:63-71`) | (b), once Rust plays them no more: step 13 |

`rust/dev/src/testing.rs:31-37,42-85,208-216,375-380` lists every file in `rust/books/` with who plays it.

## 6. What is in the kit for one plugin alone

| Place in `web/plugin-kit/src/` | For | |
|---|---|---|
| `book.ts:145-176`, `NOTICES`: **the Tracker's own words, "could not save the session: "**, and `leftOut` | the Tracker's book | (b): the Tracker changes those lines of its book in memory |
| `book.ts:131-132`, `turned` ("Only LeafPeek's own tests use it") | the Debugger's first book | (b): the Debugger changes the lines before it plays them |
| `old-rows.ts` | books from Rust: the Tracker's in the kit, the Debugger's by `old-forms.ts` | stays inside, used by the function that reads a book |
| `book-database.ts`, `asks` and `made` | so far the Market Analyzer's books | stays: described for everybody (`docs/plugins.md:828-831`) |
| `helpers.RateTracker`, `Stretches`, `Presence` | so far the Tracker alone | stays: no knowledge of the Tracker's in them |
| `helpers.RememberedShop`, `ShopSlots`, `slotOf`, `covered`, `shopWindow`, `hoveredPoints`, `sameName`, `compareLetters` | the Debugger; the Market Analyzer uses or will use most of them (`rust/market/src/analyzer/shop.rs:7-10`) | stays: what LeafPeek knows of the game's windows |
| `helpers.whereaboutsInWords` | the Debugger alone | the one that could go. Taking it out raises the kit's number (`docs/plugins.md`, "What stays as it is") |

## 7. Documents

| Place | What | |
|---|---|---|
| `docs/bundled-plugins.md` | how three plugins are used, and nothing on the Debugger | (b) each plugin's README |
| `README.md:296-345`, `docs/plugins.md:9-25` | the plugins once more, and `leafpeek price` | (b), and short here |
| `official-web-app/test/plain/party-sentences.test.ts:16,27,35` | reads sentences of `README.md` and `docs/bundled-plugins.md` | follows the sentences to their new places |
| `rust/dev/src/making/readme/tests.rs:117-150` | every picture in `docs/screenshots/` is shown in `README.md`, and no other | has to know more than one document |
| `.tcw/tcw-config.yaml:19,57`, `AGENTS.md:63,83`, `CONTRIBUTING.md:135-143,243-260` | what to update, where the tests and books lie | change |
| `docs/displays.md:11`, `docs/for-developers.md:17,111,174,384`, `docs/privacy.md:146,219` | links to headings of the README | follow them |
| `docs/release-notes/v0.2.0.md:114`, `v0.4.0.md:81` | the address of `docs/bundled-plugins.md#market-analyzer`, which is out in the world | the file stays as a page of links, with that heading |

## In short

1. **The code is clean.** Nothing has to be taken out of it to cut the projects.
2. **The kit lacks seven things for tests and the build:** the game's tables, SQLite's program in its package, books as whole lines, a plugin run by hand, the lists of values, readers, codes and reasons, what a manifest says, and a build. For the code it lacks one: which row of a database's answer cannot be given.
3. **Three places know how the core works inside:** the Tracker knows when a page reads no inventory, the Market Analyzer knows what the overlay's own line says and how much fits into it, and `without_game` is a field for LeafPeek's plugins alone.
4. **The kit knows one plugin's words:** the Tracker's notice in `book.ts:145`.
