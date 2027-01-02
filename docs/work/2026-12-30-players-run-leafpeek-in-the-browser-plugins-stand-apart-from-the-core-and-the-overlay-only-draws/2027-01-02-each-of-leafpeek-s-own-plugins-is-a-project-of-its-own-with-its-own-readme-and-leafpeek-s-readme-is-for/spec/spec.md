# Spec: Each of LeafPeek's own plugins is a project of its own with its own README, and LeafPeek's README is for plugin developers

Lines are those of commit 290ac815d. Every place where a plugin needs more than the public kit today stands in the [list](../resources/2027-01-02-what-the-plugins-need-beyond-the-kit.md); this spec says what becomes of them. "The kit" is `@leafpeek/plugin-kit` (`web/plugin-kit/`).

## Capability changes

- **Changed:** `leafpeek.capabilities/plugins/write-one`. A developer can test a plugin with the game's tables and run it by hand against files that fail, both without LeafPeek's sources, and can build a plugin in TypeScript with the kit. There is one guide to begin with.
- **New term:** `leafpeek.taxonomy/plugin-project`, the folder in which a plugin is written, built and tested. **Changed term:** `plugin-kit`, which now also holds the tables for tests and the build.
- **Players:** nothing they can do changes. `plugins/party-quester`, `plugins/progression-tracker` and `plugins/market-analyzer` stay as they are. Only the place changes where they read about it.

## Problem

- **The four plugins are one package.** `plugins/package.json` is `@leafpeek/plugins`, with one build (`plugins/scripts/build.mjs:13-41`), one `tsconfig.json`, one folder `test/` and one folder `built/`. `plugins/test/books.test.ts` plays the books of two plugins.
- **Their code stands apart already, their tests and build do not.** The code imports only types of the kit, which `tests/node/plugins-use-the-kit.test.mjs` holds. The tests import ten modules of the kit's inside, and since step 6a of the Market Analyzer's move (`be940070f`) fourteen, read the game's tables from `leafpeek/tables/`, and play books in `rust/books/`. The build imports `tools/made-of.mjs`.
- **Another developer has the same gaps.** The package holds neither the tables nor SQLite's program (`web/plugin-kit/package.json`, `files: ["dist"]`; `web/plugin-kit/src/store-in-node.ts:9`), and has no build for TypeScript.
- **The README is for players.** Installing, the overlay, systems and limits fill most of it. What the plugins do stands in `docs/bundled-plugins.md`, which has no section on the Debugger.
- **Nobody is told where to begin writing a plugin.** `docs/for-developers.md:176`, `docs/plugins.md:38`, `docs/plugins.md:1129` and `README.md:337` each begin anew; the first and third begin in Python.

## Goals

1. Each of the four plugins is a project: a folder with README, package file, code, tests, book and built file. It is built and tested alone.
2. It can be taken out into a repository of its own without a change in its code, tests and build, and a test shows that. Three things are added there, and section 1 names them.
3. It depends on LeafPeek by the public kit alone, in code, tests and build. A check fails when it reaches for more.
4. LeafPeek's README is for plugin developers. Each plugin's README is for its players. A player finds in one step how to start.
5. There is one place to begin writing a plugin, and a test runs the code in it.
6. **A plugin of LeafPeek's own and one from outside have the same shape** (section 6).

## Non-goals

- **What the kit's interface looks like to a running plugin:** `leafpeek.work/2027-01-02-leafpeek-keeps-what-it-knows-of-the-game-…`. Nothing here depends on it. The parts that it may change are kept in one place each (sections 3 and 7).
- **The core's knowledge of LeafPeek's own plugins** (`KEEP_DATA`, `own.ts`, the special field `without_game`): `leafpeek.work/2026-12-29-nothing-in-the-core-knows-leafpeek-s-own-plugins`. Here only paths change there.
- **Loading plugins on the site and from the command line:** `leafpeek.work/2026-12-29-players-load-plugins-from-files-on-the-official-site`.
- **Publishing.** Nothing goes to npm. All packages stay `"private": true`.
- **The kit says which row and column of a database's answer cannot be given:** `leafpeek.work/2027-01-02-the-plugin-kit-s-database-says-which-row-and-column-it-cannot-give-in-place-of-refusing-the-whole-answer`. It changes what a plugin gets while it runs, and no project needs it to stand alone.
- No change in what a plugin does, draws or saves.

## Design

### 1. A project

```
plugins/party_quester/          the folder's name is the plugin's name, as today
  README.md                     for players
  package.json                  @leafpeek/party-quester, private
  plugin.yaml                   the manifest
  tsconfig.json                 for src/, without Node and browser
  tsconfig.test.json            for test/, with Node
  build.mjs                     three lines: calls the kit's build
  .gitignore, .gitattributes    node_modules/; and files that Git must keep byte for byte
  src/index.ts, …
  test/…
  book/quester.jsonl            what it has to answer
  built/party_quester.js        the one file that LeafPeek loads; committed
```

- **Packages:** `@leafpeek/party-quester`, `@leafpeek/debugger`, `@leafpeek/progression-tracker`, `@leafpeek/market-analyzer`. None has `dependencies`. The `devDependencies` are the kit, `vite`, `vitest`, `typescript` and `@types/node`.
- **`package.json` has `"type": "module"`,** which TypeScript's `nodenext` needs.
- **Scripts:** `build`, `test`, `typecheck`, the same in each.
- **What is added when one is taken out:** where the kit comes from, a lock file, and a licence file. In the repository the kit stands as `"*"` and is the workspace. Outside it has to be a packed file (`"file:…tgz"`), since the kit is not on npm: `"*"` would ask npm for a name that nobody has published there. The guide says so to everybody who begins a project. With another lock file Vite can be another one, and the built file differ in form.
- **The root's `workspaces` name each project** in place of `plugins`. While some plugins still lie in the old package, both stand there. npm takes one workspace inside of another: tried on 2027-01-02 with npm's offline cache. `package-lock.json` changes only by the new entry.
- **From the repository's top:** `npm run build:plugins` builds all; `npm test` tests all with everything else; `npm test -w @leafpeek/party-quester` tests one. `cargo dev test` is as it is.
- **The plugin's own fixtures** lie in `test/`: the two files of version 0.4.0 are copied from `tests/from_0_4_0/`, and the cards for the Overview move out of `tests/data/overview-cards.json`, each plugin's to itself.

**The direction:** a project never names a file outside of its folder. The repository may read a project's manifest, README, book, cards and built file. So `rust/dev` (`hidden.rs`, `through_overlay.rs`), `rust/dev/tests/repository/shared.rs` and `tests/browser/overview.test.mjs` read them there.

### 2. The build

The kit gets a fourth entry, `@leafpeek/plugin-kit/build`, for everybody who writes a plugin in TypeScript:

```js
import { buildPlugin } from "@leafpeek/plugin-kit/build";

await buildPlugin(import.meta.dirname);
```

- It reads `plugin.yaml`, refuses a manifest that LeafPeek would refuse, in LeafPeek's words, and writes `built/<name>.js`: manifest, head, code. Vite is an optional peer dependency of the kit, which only this entry needs.
- **The head** names each source with its checksum as today, but by its path in the project (`src/index.ts`), and no longer the builder. `rust/dev/tests/repository/built.rs:241-268` puts the project's folder before the path, and still finds a source that changed, a source that is missing and a built file changed by hand. What the builder itself does is held more strongly than before: the test of section 5 builds each project anew and compares the whole file.
- **The code in the built files stays the same.** Party Quester, built on 2027-01-02 from a folder of its own, differs from the committed file only in Vite's comments that name the sources.
- The old `plugins/scripts/build.mjs` stays for the Market Analyzer until it moves, with its `--waiting`, which the measurements use.

### 3. What the kit offers publicly

All in `@leafpeek/plugin-kit/testing`, described in `docs/plugins.md`, for everybody:

| New | In place of |
|---|---|
| `tableTexts(["items"])` without a reader takes the tables that the package brings. `npm run build:kit` copies the five files of `leafpeek/tables/` (0.9 MB) into `dist/tables/`, with a file that says whose data they are and under which licence (`docs/game-data.md:25-30`), and that `pictures.json` comes from the owner's recordings (`:153`) | reading `leafpeek/tables/` |
| SQLite's program goes into the package when `npm run build:store` has made it. Without it, a test with a database says so, as today | the git-ignored file beside it |
| `readBook(text)` gives a book's lines, each answer whole; `writeBook(lines)` makes a book of them | `changed`, `textForChecksum`, `withoutOldRows` |
| `byHand(plugin, given)` runs a plugin step by step. The test sends each message, and sees each question for a file and decides when it is answered, or that it is refused. It can say goodbye, or stop without one. With `folder` the files lie on a disk | `Running`, `inMemory`, `onDisk`, `turn` and their types, as `plugins/test/trackers-files.ts` uses them |
| `readManifest(text)`: what a manifest says, or LeafPeek's reason why not. Not `manifestOf`: `/running` has that name for something else (`web/plugin-kit/src/manifest.ts:25`) | `declared` |
| `playBook` and `playBookInTurn` take `notices`: patterns for notices in which the system's own words do not count | the Tracker's own sentence in the kit (`book.ts:145`) |
| `databasesOn(files)`, with the Market Analyzer's project (section 8): what a plugin gets as `leafpeek.database` and `leafpeek.files`, over files that a test holds; and `databaseError(what)`, the error as the kit gives it. A test that wants a fault puts its own object around them | the six modules in `plugins/test/market-reader.ts:4-9`, and `market-store-damaged.test.ts:4` |
| `VALUES`: the names of a state's values; `READERS`: the readers that `unread` can name; `UNREAD`: for each of these its parts, and for each part the codes of its reasons; `REPORT_REASONS`: the reasons that a report takes | `panels.ts`, `leafpeek/reasons.yaml`, the text of `readings_file.rs` |

- `UNREAD` and `REPORT_REASONS` are lists in the kit's sources. A test of the repository holds them to `leafpeek/reasons.yaml` and to `rust/telling/src/readings_file.rs`. So a plugin need not.
- **What `docs/plugins.md` says of `VALUES`, `READERS`, `UNREAD` and `REPORT_REASONS`:** they serve to show and to test. They can grow and change with LeafPeek's readers, also while the kit's number stays, so a plugin decides nothing by them. A code that a plugin does not know is an ordinary case. The Debugger is the exception that shows them all.
- `/running` stays what it is, and no project may use it.
- **What a plugin sees while it runs does not change,** and the kit's number stays `1`.

**What leaves the kit: one sentence.** The list of notices in `book.ts:145` holds "could not save the session", which is the Tracker's. Its test hands that over as `notices`. The second pattern, "could not be opened (…)", stays as long as the Market Analyzer's book needs it (`market-played.jsonl.gz` has nine such notices), and goes with its project.

**`turned` and `leftOut` stay.** `turned` changes the plugin's answer before it is compared, or its checksum is taken. 842 of the 1,676 answers in `debugger.jsonl` are only checksums of the older form, so nothing that reads or writes the book can take its place. It names no plugin and serves everybody whose book is older than their plugin's forms, so `docs/plugins.md` describes it. `leftOut` stands there already (`:827`).

**What stays though one plugin alone uses it:** the helpers. Each is described with an example for everybody, holds knowledge of the game and not of a plugin, and taking one away raises the kit's number. `asks` and `made` of `playBook` stay too, for the same reason. **But the guide and the README do not advertise `covered`, `RememberedShop`, `ShopSlots` and the points of the mouse:** with the new interface they become needless, and go with kit 2. `docs/plugins.md` keeps describing them as long as they are there.

**Special treatment:** `report` and `without_game` are open to LeafPeek's own plugins alone (`docs/plugins.md:77`, `:1892`, `:2040`). That is a difference in shape. `leafpeek.work/2026-12-29-nothing-in-the-core-knows-leafpeek-s-own-plugins` opens the fields of the manifest to every plugin. Only the Market Analyzer's manifest has `without_game`, and the kit refuses the field to everybody today (`tests/plugin-manifests.json:85`), so that project is cut after that item has changed it.

### 4. The books

- **They move to their plugins, byte for byte:** `quester.jsonl`, `debugger.jsonl`, `debugger-pictures.jsonl.gz`, `tracker.jsonl`, `tracker-played.jsonl.gz`.
- `rust/dev/src/testing.rs` takes its list of a plugin's books with their new paths, and still refuses a book that nobody plays.
- **The Market Analyzer's ten stay in `rust/books/`** until its move's step 13, since Rust writes and plays them.
- What Rust's books are for otherwise (reader, helpers, overlay) stays in `rust/books/`.

### 5. The check, and the proof

**The check** grows out of `tests/node/plugins-use-the-kit.test.mjs`, and looks at each project:

- `src/`: as today. Only files of its own and the kit's types; no browser, no Node, no way around TypeScript.
- `test/`, `build.mjs`: every import is a file inside of the project, `node:…`, `@leafpeek/plugin-kit` for types alone, its entries `/testing` and `/build` and no other, or another package of its `package.json`. No `require`, `createRequire`, `process.getBuiltinModule`, and no `import()` of anything but a plain text.
- No text in a project's code or settings leads out of its folder: no `../` that ends above it, in an import, a `new URL`, a `tsconfig` or a script, and no `".."` as a part by itself, as in `join(folder, "..")`.
- A link in its README leads inside of the project, or is a whole address that begins with `https://`. One into LeafPeek's own repository has to lead to a file and a heading that are there.
- `package.json` has no `dependencies`, and nothing but the five `devDependencies`.

Each rule has planted breaks beside it, as the test has them now.

**The proof** is a second test, `tests/node/plugins-stand-alone.test.mjs`. For each project it

1. copies the files that Git knows of it, and nothing else, into an empty folder outside of the repository;
2. asks `npm pack --dry-run --json` what the kit's package holds, and copies just that to `node_modules/@leafpeek/plugin-kit`, so that no `tar` is needed; the other four packages are links to those that are installed;
3. runs the project's `typecheck`, `build` and `test` there, with the repository's `node_modules/.bin` on the `PATH`, since links bring no programs. As many tests pass as in the repository, and no more are left out: a test that passes over a file that is missing is noticed so;
4. compares the built file with the committed one, without regard to CR and LF.

It installs nothing and needs no network, so it does not show that `npm install` works outside (section 1). It needs the kit built, which `npm test` does first. **Tried on 2027-01-02 with Party Quester,** tables put into the package by hand: its five tests, both type checks and the build passed there, and its book of 4,473 messages was played, all in about a second. The book has three lines that are known to differ (`plugins/test/quester-otherwise.json`: 1754, 1763, 2333). `playBook` names only the first difference of each run (`web/plugin-kit/src/book.ts:213`), and 1754 and 1763 are of one run, so it told of two. With a fraction in the place of the three whole numbers, as the repository's own test has it, the whole book agreed there. The plugins' tests take about 29 s of a whole `npm test` today (Party Quester with the Tracker's second book 17, the Debugger 5, the Tracker 8). They run twice then, once in place and once alone, and the projects one after the other. That is the price of the simplest form; if it hurts, the run in place leaves `test:within`, and nothing else changes.

### 6. One shape for LeafPeek's plugins and for others

- **The same project.** The guide (section 7) leads somebody from outside to exactly the layout of section 1. A plugin in plain JavaScript needs none of it: its one file is source and built file at once.
- **The same built file,** the same manifest, the same kit.
- **Where the two still differ, for the item on loading plugins to know:**
  1. **LeafPeek does not take a project's folder.** In a folder for plugins it takes `*.js` files, and folders whose `plugin.yaml` has a `command` (`rust/host/src/plugins/manifest.rs:110-114,296-322`). A project's `plugin.yaml` has none, and is refused with "its command must be a list of words". So one loads `built/<name>.js`. If `--plugins <folder>` shall take a project, it has to look for `built/<name>.js` there, or at least say so.
  2. **LeafPeek's own are built into the program** (`rust/leafpeek/src/own_plugins.rs:24-30`) and are on from the start; others are loaded.
  3. `report` and `without_game`, above.
  4. **The kit comes from npm to nobody.** Somebody from outside makes its package in a copy of the repository: `npm ci`, `npm run build:kit`, `npm pack -w @leafpeek/plugin-kit`, as `docs/for-developers.md` has it for `@leafpeek/web`. LeafPeek's own get it as a workspace. It is the same package.

### 7. The documents

| Document | For | What becomes of it |
|---|---|---|
| `README.md` | plugin developers | written anew, outline below |
| `docs/for-players.md` **(new)** | players | how to start; takes the README's parts for players |
| `plugins/<name>/README.md` **(new, four)** | that plugin's players | take `docs/bundled-plugins.md` apart |
| `docs/build-a-plugin.md` **(new)** | who writes a first plugin | **the one place to begin** |
| `docs/plugins.md` | who writes a plugin and looks something up | stays, as the reference. Its beginning, "Trying it in a browser", "Trying it with LeafPeek" and the first test move into the guide, and a link stays. Its table of LeafPeek's plugins goes (`:12-17`) once their READMEs are there, and what it says of `leafpeek price` (`:19-25`) goes to `docs/for-developers.md:145`. "Writing one" (`:1129`) begins with a line that sends who begins to the guide |
| `examples/plugins/` | the same | stays. The guide's finished plugin is one of them |
| `guides/` | contributors | stays. It holds the steps of a collection task for recordings (`docs/recordings.md:134`), nothing on plugins |
| `docs/for-developers.md` | who builds something else on LeafPeek | stays. "As a plugin" becomes three lines with a link |
| `docs/bundled-plugins.md` | old links | becomes a page of four links. It keeps the headings "Progression Tracker", "Market Analyzer" and "Party Quester", since the release notes of 0.2.0 and 0.4.0 link to one of them by its whole address |

**Each thing stands once.** The README shows, the guide explains, `docs/plugins.md` lists, the examples are whole files. The only code that stands twice is the first plugin, and a test holds it to its file.

**Outline of `README.md`:**

1. What LeafPeek is, in three sentences; **"Want to use it? Start here"** with a link to `docs/for-players.md`.
2. Your game stays with you: the four things that LeafPeek never does, and what leaves the computer, short.
3. Build a plugin: `kill-counter.js` whole, how to test it with Node alone, how to see it run (three commands, and what they need: a copy of the repository, Node 24, Rust with a Clang, some minutes), and the link to the guide. **A plugin of somebody else's:** in a browser it is shut in, in the developers' program it is not, so use only those there that you trust (today `README.md:337-344`).
4. What a plugin can read: the tables of values and events, as today.
5. How it works: the picture, and where each part runs.
6. The plugins that come with LeafPeek: a line and a link each, as plugins to learn from and to use. One picture.
7. Other ways to build on it: a link to `docs/for-developers.md`.
8. Status: the version, and what can still change (`rust/dev/tests/repository/version.rs` reads the version there).
9. Documents, contributing, disclaimer, licence, credits.

"Install" and "Systems and screen size" stay as two short headings with a link to the players' guide: the release notes of 0.1.0 to 0.4.0 link to them.

**Outline of `docs/for-players.md`:** what you need (systems, sizes, UI Size); start on the site; the overlay; what you see and the four plugins with links; what is not read yet; plugins of others and the same warning; updating; removing; coming from 0.4.0; what is kept and sent, with a link to `docs/privacy.md`; the disclaimer's link.

**Outline of a plugin's README:** what it shows, with a picture where there is one; what you have to do; its settings; what it keeps and where; its limits. At the end two lines for developers: how it is built and tested. The Debugger's is new; its content comes from `docs/plugins.md:14` and its manifest. `leafpeek price` is a command of the developers' program and stays out of the players' README. No file below `plugins/` may use the site's name in words (`rust/dev/tests/repository/apart.rs:11-13`); its address is allowed.

**Outline of `docs/build-a-plugin.md`:**

1. What you need, and what a plugin may never do.
2. The first plugin, one file, and how to see it in a browser.
3. Reading a value and showing it. **The one section that the new interface for plugins will change,** so it keeps to single values whose shape changes least, such as level, EXP and HP.
4. Marking something on the game.
5. A setting, and something that is kept for the next time.
6. Testing it without the game.
7. What a player is asked, and what happens when it goes wrong.
8. When it grows: TypeScript, and the project of section 1, with the kit as a packed file. **The best way to work on one:** `leafpeek run --plugins <the project's folder> --alone` in one terminal and `npm run build` in another. LeafPeek loads the built file anew after each build. This sentence is written by whichever of this item and the one on players' own plugins comes second. Party Quester as the example to read.
9. Where to look things up.

Sections 2 to 6 grow one plugin, and its last form is a file in `examples/plugins/`.

**The code in them is run:** `tests/node/example-plugins.test.mjs` already takes every plugin and test out of a part of `docs/plugins.md`, runs it, and holds the examples shown there to their files. It takes the README and the guide too. A `js` block that no test knows fails it, so a new one cannot be forgotten.

**What follows the texts:** `official-web-app/test/plain/party-sentences.test.ts:16,27,35`, the headings that `docs/privacy.md`, `docs/displays.md`, `docs/for-developers.md` and `docs/game-data.md` link to, `rust/dev/src/making/readme/` (each picture is shown in one of the documents that it may be in, and no picture is left over), `.tcw/tcw-config.yaml`, `AGENTS.md`, `CONTRIBUTING.md`, and "Repository layout" in `docs/design.md`.

### 8. The order

1. The kit's additions, with their tests.
2. The check and the proof, and **Party Quester** as the model: the smallest, 4 files and one book.
3. The Debugger.
4. The Progression Tracker.
5. The guide, the players' guide, all four plugins' READMEs, and LeafPeek's README last, since it links to all of them. The Market Analyzer's README is a new file that its move does not touch. `plugins-use-the-kit` allows it there.
6. **The Market Analyzer's project, after step 13 of its move** and the decision on `without_game` (section 3). Until then Rust writes its books, `rust/dev/src/market_questions.rs:801-803` and `tools/market-year.mjs:54-57` work in `plugins/test/`, and every step changes these files. After step 13 none of that is there. Then `plugins/package.json`, `plugins/scripts/`, `plugins/test/` and `plugins/built/` go.

Steps 1 to 5 need nothing from the Market Analyzer's move and do not touch its files, but for the lines in `plugins/test/market-leafpeek.ts` that step 1 could make shorter, which are left alone until 6. `files-in-memory.ts`, `files-on-disk.ts`, `files.ts` and the other modules that `plugins/test/market-*` imports keep their names and exports until then. They share four files with that branch at most: `CONTRIBUTING.md`, `package.json`, `package-lock.json`, `rust/dev/src/testing.rs`.

### 9. What must not change

- **What players have saved:** the names `debugger`, `market_analyzer`, `party_quester`, `progression_tracker`, and with them `settings/plugins/<name>.yaml`, `plugin-data/<name>/` and the same in the browser; the manifests; the forms of files and database.
- **What the built files do:** the code in them stays letter for letter in steps 2 to 4, but for the comments with paths.
- **The checks:** each built file is as its sources; the list in `web/library/src/reader/plugins/own.ts` is that of the built files; the library does not name the site's app; the root's workspaces hold only the library's own packages (`apart.rs:25`, which learns the form `plugins/<name>`).
- **The line between `official-web-app/` and the library:** its package is not in the root's workspaces, and it takes no file of a plugin.

## Acceptance criteria

1. Each of `plugins/party_quester`, `plugins/debugger`, `plugins/progression_tracker` and, at the end, `plugins/market_analyzer` has the files of section 1, and `npm test -w <its package>` and `npm run build -w <its package>` pass.
2. `tests/node/plugins-stand-alone.test.mjs` copies each project out, and there its type check, build and tests pass, as many as in the repository, and the built file is the committed one. Planted: a test that reads `../../leafpeek/tables/items.json`, and one that imports `../../../web/plugin-kit/src/book.js`, each make it fail.
3. The check of section 5 finds none in the projects and finds each planted break: in `src/`, in `test/`, in `build.mjs`, in `tsconfig.json`, in `package.json`, and a README link that leads out.
4. At the end `git grep` finds no `plugin-kit/src` and no `plugin-kit/running` below `plugins/` (until the Market Analyzer's project is cut: none in the other three), and no plugin's name or words in `web/plugin-kit/src/` but for comments and examples.
5. With the kit's package alone, unpacked in an empty folder, a test in plain JavaScript gets the items by `tableTexts(["items"])`, plays a plugin with a database, reads and writes a book, and runs a plugin by hand whose file is refused. The package has the tables' credit and licence.
6. `UNREAD` and `REPORT_REASONS` are those of `leafpeek/reasons.yaml` and `readings_file.rs`; a reason planted in either makes a test fail.
7. Every book gives the same answers as before, with the same exceptions, and no test is lost: the number of tests of each plugin before and after stands in the commit. `cargo dev test` plays the books that Rust plays at their new places, and fails for a book that nobody plays.
8. The built files of the first three plugins differ from those before only in their heads and in comments with paths. `built.rs` fails for a changed source, a missing one and a file changed by hand.
9. A folder with data of version 0.4.0, and one of today, open with the same sessions, settings and prices (the tests that do so today pass unchanged).
10. `npm test`, `cargo dev test`, `npm test` in `official-web-app/`, and `leafpeek check-rules` pass from the repository's top, each by the one command of today.
11. `README.md` follows its outline. Its first screen links to `docs/for-players.md` and says what LeafPeek never does. Nothing that it said to players is lost: a table in the implement round names each old section and its new place.
12. Each plugin has a README after the outline; `docs/bundled-plugins.md` has the three old headings and four links.
13. Every `js` block in `README.md` and `docs/build-a-plugin.md` is run by a test, and a block that no test knows fails it.
14. Every link between the documents leads to a file and a heading that are there; a test checks it for the documents that this item touches.
15. Somebody who did not write it follows `docs/build-a-plugin.md` from a fresh copy and has a plugin with a passing test, without a question. What they stumbled over stands in the review.

## Risks

- **A test gets lost while the files are cut.** Criterion 7 counts them.
- **The package with the tables goes out of step with `leafpeek/tables/`.** It is built each time and never committed.
- **The kit gets more to promise.** `readBook`, `writeBook` and `byHand` are for tests only, and `docs/plugins.md` says that the functions for tests may change while LeafPeek's number begins with 0.
- **`npm test` gets longer** by about 29 s of work (section 5).
- **Links from outside to the README's old headings** lead to its top. The top links to the players' guide.
- **Two big branches at once.** The Market Analyzer's move goes on in the same folder. Section 8 keeps the two apart.
- **The guide is written before the new interface.** Only its section 3, the values in the README, and the lines of its plugin that read a value change with it.

## Open, for the owner

1. **Players' guide:** `docs/for-players.md`, linked in the README's first lines? Recommended: yes.
2. **`docs/bundled-plugins.md`** stays as a short page of links, since old release notes lead there? Recommended: yes.
3. **The Market Analyzer's files** move last, after the Rust version is gone? Recommended: yes. Its README comes with the others.
4. **The README shows one picture** of the overlay, and the others go to the players' guide and the plugins' READMEs? Recommended: yes.

The package names are seen by nobody outside while nothing is published, and can still change before it is.
