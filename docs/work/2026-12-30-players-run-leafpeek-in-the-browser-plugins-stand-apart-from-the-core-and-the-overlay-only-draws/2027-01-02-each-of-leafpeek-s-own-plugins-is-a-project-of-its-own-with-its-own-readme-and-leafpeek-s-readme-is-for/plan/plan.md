# Plan: Each of LeafPeek's own plugins is a project of its own with its own README, and LeafPeek's README is for plugin developers

Lines are those of commit 290ac815d. Criteria are those of the [spec](../spec/spec.md).

| Order | What | Criteria |
|---|---|---|
| 1 | The kit's public additions for tests | 5, 6 |
| 2 | The kit's build | 1, 8 |
| 3 | The check, the proof, and Party Quester | 1 to 4, 7, 8 |
| 4 | The Debugger | 1 to 4, 7, 8 |
| 5 | The Progression Tracker, and what leaves the kit | 1 to 4, 7 to 9 |
| 6 | The guide, and the players' guide | 13, 14, 15 |
| 7 | The plugins' READMEs, then LeafPeek's | 11 to 14 |
| 8 | The Market Analyzer's project, once it may | 1 to 4, 7, 8 |

**Rules for each step.** Each commit passes `npm test`, and `cargo dev test` where it touches Rust, a book or a built file. A change in `web/plugin-kit/src/` also changes `web/plugin-kit/built/plugin-kit.js` and `node.mjs`, whose heads hold its checksums: run `npm run build:app` and `npm run build:kit`, commit what they write, and run `cargo dev test` (`rust/dev/tests/repository/built.rs`). Files move with `git mv` in a commit of their own where that passes, so that Git follows them. One step at a time goes to `main`, after a look at what the branch of the Market Analyzer's move changed since. Nothing in steps 1 to 7 changes a file in `plugins/market_analyzer/` or `plugins/test/market-*`, but for the new README. Each step plants the faults that it names, sees them found, and takes them out.

## 1. The kit's public additions for tests

**1a. The tables and SQLite's program in the package.**
- **Changed:** `web/plugin-kit/package.json` (`files`, `build`), new `web/plugin-kit/scripts/tables.mjs` (copies the files that `TABLE_FILES` names, and writes `dist/tables/LICENSE.md` with the credit of `docs/game-data.md:25-30`, and where `pictures.json` is from, `:153`), `web/plugin-kit/src/tables.ts:22` (`read` may be left out; read with `process.getBuiltinModule`, as `store-in-node.ts` does), `docs/plugins.md` ("Trying it without the game").
- **Tests first:** `tests/node/plugin-kit-package.test.mjs`, new: copies what `npm pack --dry-run --json` names into an empty folder, by a helper that step 3b uses too, and there a plain JavaScript test calls `tableTexts(["items", "equipment", "maps"])`, plays a plugin with a table, and one with a database (left out with the reason where SQLite's program could not be made, as the other tests do). The credit is there. The texts equal `leafpeek/tables/`.
- **Planted faults:** a table left out of the copy; the credit left out; `built/plugin-store.wasm` left out of `files`.

**1b. Books.**
- **Changed:** `web/plugin-kit/src/book.ts` (`readBook`, `writeBook`, from `changed`, `textForChecksum`, `withoutOldRows`; the option `notices`, which adds to the kit's own two for now), `src/testing.ts`, `docs/plugins.md`.
- **Tests first:** in `web/plugin-kit/test/`: reading and writing the kit's own sample books (`test/answers/`) gives books that play the same; a line with changes, one with a checksum, one with old rows. What cannot be made whole, since only a checksum is kept, is said and not made up.
- **Proof on the real books:** a script run once, whose result stands in the implement round: each of the five books, read and written, plays with the same exceptions.

**1c. By hand.**
- **Changed:** new `web/plugin-kit/src/by-hand.ts`, out of `Running`, `turn`, `files-in-memory.ts` and `files-on-disk.ts`, which keep their names and exports (`plugins/test/market-reader.ts` imports them); `src/testing.ts`; `docs/plugins.md`.
- **Tests first:** an answer that comes late; one that is refused with each word of "When a file fails"; the plugin ended without a goodbye and started again on the same files; the same on a real folder.
- **Done when** `Player` and `Disk` of `plugins/test/trackers-files.ts` can be written with it. Try that here on a copy, before the interface is settled.

**1d. Names and manifests.**
- **Changed:** `src/testing.ts` (`readManifest`, `VALUES`, `READERS`, `UNREAD`, `REPORT_REASONS`), new `src/reasons.ts`, `docs/plugins.md`.
- **Tests first:** new `tests/node/plugin-kit-names.test.mjs`: `UNREAD` is `leafpeek/reasons.yaml`, `REPORT_REASONS` is the list in `rust/telling/src/readings_file.rs:16`. The cases of `tests/plugin-manifests.json` go through `readManifest`. `UNREAD` has reader, part and codes, as `plugins/test/debugger.test.ts:188-205` needs them.
- **Planted faults:** a code added to the one and not to the other, for both.

**The records** of step 1: `leafpeek.taxonomy/plugin-kit`, `leafpeek.capabilities/plugins/write-one` with its gaps.

## 2. The kit's build

- **Changed:** new `web/plugin-kit/src/build.ts` with the entry `./build` (`package.json`, `vite.config.ts` and `scripts/types.mjs`; Vite stays outside of it, as an optional peer dependency), `docs/plugins.md` (a short part on TypeScript).
- **Tests first:** in `web/plugin-kit/test/`: a made-up project of two sources and one file of types alone is built; the file plays; the head names all sources and `tsconfig.json`; a manifest that LeafPeek refuses stops the build with LeafPeek's words; the same build twice gives the same bytes, also with CRLF in the sources.
- **Nothing uses it yet.** `plugins/scripts/build.mjs` is as it was.

## 3. The check, the proof, and Party Quester

**3a. The project.**
- **Moved:** `plugins/party_quester/*.ts` to `src/`; `rust/books/quester.jsonl` to `book/`; `plugins/built/party_quester.js` to `built/`; `plugins/test/party-quester.test.ts`, `quester-otherwise.json` and Party Quester's part of `plugins/test/books.test.ts` to `test/`.
- **New:** `package.json`, `tsconfig.json`, `tsconfig.test.json`, `build.mjs`, `.gitignore`, `.gitattributes` (`built/*.js text eol=lf`), and a `README.md` of a few lines that step 7 fills.
- **Changed for its paths:** the root's `package.json` (`workspaces`, `build:plugins`) and `package-lock.json` (`npm install --offline --package-lock-only`, and the difference looked at); there `build:plugins` runs `build:kit` first, since a project's build needs it; `plugins/package.json`, whose `test` becomes `vitest run --dir test` (else it runs the tests of the projects below it too: tried on 2027-01-02); `plugins/scripts/build.mjs`, which passes over a folder with a `package.json`; `plugins/tsconfig.json`; `rust/leafpeek/src/own_plugins.rs:28-30,50,195-198`; `rust/web/src/page.rs:666-668`, `plugins.rs:17,237`, `shut_in/tests.rs:958-960`; `rust/dev/src/process.rs:82`, `testing.rs:31-37,208-216,375-400` (`books()` looks into `plugins/*/book/` too, and `a_book_without_a_case_is_not_equal` takes the books from there); `rust/dev/tests/repository/built.rs:241-268`, `apart.rs:25,67`; `tools/plugin-files.mjs:8,42` and `tests/node/plugin-files.test.mjs:43-47`; `tests/browser/measure/gate.mjs:166-184`; `web/plugin-kit/test/testing.test.ts:626`; `CONTRIBUTING.md:135-143`. Each of these gets a function or a list that knows both places, the old and the new, so that steps 4 and 5 change one line each.
- **Look for more:** `git grep -n "plugins/built\|party_quester/\|quester.jsonl\|plugins/test/books"` (the last is in `rust/dev/src/played/mod.rs:3,233`), without `docs/work/` and release notes, finds only the new paths.

**3b. The check and the proof.**
- **Changed:** `tests/node/plugins-use-the-kit.test.mjs` (spec, section 5). **New:** `tests/node/plugins-stand-alone.test.mjs`, which takes every `plugins/<name>/` with a `package.json`. It lists the files with `git ls-files --cached --others --exclude-standard`, so that one works before it is committed too. It links the four outside packages as junctions, which needs no rights on Windows.
- **Each test of a book has to name its known lines one by one,** as `books.test.ts` does today: `playBook` tells only the first difference of each run.
- **Tried on 2027-01-02:** with the repository's `node_modules/.bin` on the `PATH`, Party Quester's own scripts run in the folder outside.
- **Planted faults:** those of criteria 2 and 3, each by itself; `join(import.meta.dirname, "..", "..")`; a test that is left out when a file is missing.

**Proof:** the tests counted before and after, in the commit. The built file before and after, without head and path comments, is equal.

## 4. The Debugger

- **Moved,** as in 3a: its nine sources, `debugger.jsonl`, `debugger-pictures.jsonl.gz`, `built/debugger.js`, `debugger.test.ts`, `debugger-book.test.ts`, `old-forms.ts`.
- **Changed:** its tests, to the public kit: `readBook` and `writeBook` in place of `changed`; `turned` with `old-forms.ts` stays; `READERS`, `VALUES`, `UNREAD`, `readManifest`. The test that the Debugger alone asks for every picture (`debugger.test.ts:109`) goes to `tests/node/`. `rust/dev/src/hidden.rs:22,164,166` and `rust/dev/tests/pace.rs:423` take the new paths.
- **Described:** `turned`, in `docs/plugins.md`.
- **Planted faults:** a reason's code in `UNREAD` for which the Debugger has no words; one letter in a book's answer.
- **Proof:** as in step 3, and `cargo dev test` plays `hidden`.

## 5. The Progression Tracker, and what leaves the kit

- **Moved,** as in 3a: its sources with `bag/`, `tracker.jsonl`, `tracker-played.jsonl.gz`, `built/progression_tracker.js`, `progression-tracker*.test.ts`, `trackers-*.ts`, `tracker-otherwise.json`, the Tracker's part of `books.test.ts`. Then `books.test.ts` is gone.
- **Copied:** `current.json` and `sessions.jsonl` from `tests/from_0_4_0/folder/plugin-data/progression_tracker/`, with their lines in the project's own `.gitattributes` (`-text`), and a test in `tests/node/` that both copies are the same.
- **Cut:** `tests/data/overview-cards.json`: the Tracker's cards to its `test/`, the Market Analyzer's stay. `rust/dev/tests/repository/shared.rs:137` and `tests/browser/overview.test.mjs:12` read both.
- **Changed:** `trackers-files.ts` stands on `byHand`; the Tracker's test hands its sentence over as `notices`. `rust/dev/src/testing.rs:82` takes the book for `through-overlay` at its new place.
- **Out of the kit:** the Tracker's sentence in `NOTICES` (`book.ts:145`). The other pattern stays until step 8. `web/plugin-kit/test/testing.test.ts:138-203` hands its own over.
- **Planted faults:** a file whose answer comes too late; a notice that the book does not expect; a session of 0.4.0 read with one field less.
- **Proof:** the 543 tests of today (`npx vitest run progression trackers` in `plugins/`, 2 left out) are there, and criterion 9's pass unchanged.

## 6. The guide, and the players' guide

In one commit each, in this order, so that nothing is missing in between:

**6a. `docs/build-a-plugin.md`** after the spec's outline.
- **Changed:** `docs/plugins.md` (what moves leaves a link; "Writing one", `:1129`, begins with a line that sends who begins to the guide; `leafpeek price`, `:19-25`, goes to `docs/for-developers.md:145`), `docs/for-developers.md:176-212`, `examples/plugins/README.md`, and the guide's finished plugin as a file there.
- **Tests first:** `tests/node/example-plugins.test.mjs` reads the guide; a `js` block that no test knows fails. Then `helpers-in-the-guide.test.mjs` still passes unchanged.
- **Planted faults:** a wrong line in a block of the guide; a block more.

**6b. `docs/for-players.md`** takes over what the README has for players, before the README loses it.
- **Changed:** `official-web-app/test/plain/party-sentences.test.ts:16` (the sentences move with their new file), links in `docs/displays.md:11`, `docs/privacy.md:146,219`, `docs/for-developers.md:17,111,174,384`.

- **The pictures:** `rust/dev/src/making/readme/tests.rs:117-150` takes a picture that is shown in `README.md`, `docs/for-players.md` or a plugin's README, in one or several, and refuses one that none shows. Each has its text. `docs/screenshots/README.md` says so.
- **Tests first:** new `tests/node/links-in-the-documents.test.mjs`: every link in the documents of steps 6 and 7, to a file or a heading, leads somewhere, also one that is a whole address into LeafPeek's own repository.

## 7. The plugins' READMEs, then LeafPeek's

**7a. The four READMEs.**

- **New:** the four, from `docs/bundled-plugins.md`, with the Debugger's out of `docs/plugins.md:14` and its manifest. Then the table there goes (`:12-17`).
- **Changed:** `docs/bundled-plugins.md` (the links and the three headings), `docs/game-data.md:76`, `official-web-app/test/plain/party-sentences.test.ts:27,35` (now Party Quester's README), `tests/browser/as-python.test.mjs:31`, `plugins/party_quester/src/party.ts:1` and `stacks.ts:1`, `.tcw/tcw-config.yaml:19-60`, `AGENTS.md`, `tests/node/plugins-use-the-kit.test.mjs` (a README may lie in the Market Analyzer's folder).
- **Changed comments** in Party Quester's sources change its built file's head: `npm run build:plugins`.
- **Tests:** the check's rule on README links; `apart.rs` (no name of the site's app in words); links as in 6b.

**7b. `README.md`** after the outline, last, since it links to the four.
- **Changed:** `README.md`, `tests/node/example-plugins.test.mjs`, which reads it.
- **For the review:** the table of criterion 11, each old section and its new place.

## 8. The Market Analyzer's project

**Waits for** step 13 of `leafpeek.work/2026-12-29-the-market-analyzer-is-written-with-the-plugin-kit`, and for what `leafpeek.work/2026-12-29-nothing-in-the-core-knows-leafpeek-s-own-plugins` decides on `without_game`.

- **Moved,** as in 3a: its sources with `store/`, its tests and cases, the books that are still played, its cards.
- **Changed:** `market-leafpeek.ts` (the package's tables, `readManifest`), `market-hovers-rules.test.ts:107` (`REPORT_REASONS`), `market-listed-rules.test.ts:76`, `market-checks-rules.test.ts:71`.
- **First, in the kit:** `databasesOn` and `databaseError` (spec, section 3), with a test that refuses a hand-over and lets a statement fail, and `market-reader.ts` written on them. Then the kit's last pattern for notices goes to this project's test.
- **Without SQLite's program** (no Clang) this project's tests with a database are left out and say why, as `web/plugin-kit/test/` does it. `plugins/test/market-database.ts` has no such way out yet.
- **Gone:** `plugins/package.json`, both `tsconfig` files, `plugins/scripts/`, `plugins/test/`, `plugins/built/`, and in the files of 3a the old place.
- Before it begins, this step is written out anew against what is there then.
- **If the rest should not wait for it,** it becomes a child item, and this one goes to review after step 7.

## Documentation Sync

| Entry | |
|---|---|
| `README.md` (Public-API, Public-CLI-API) | 7b. Its two triggers then lead to `docs/for-players.md`, and the README gets one of its own for plugin developers |
| `docs/for-developers.md` (Developer-CLI) | no command of `leafpeek` changes; `leafpeek price` is described there, 6a |
| `docs/for-developers.md` (Building-On-LeafPeek) | 6a |
| `docs/plugins.md` | 1, 2, 6a |
| `docs/displays.md` | a link, 6b; nothing else changes |
| `docs/privacy.md` | links, 6b; what is read, kept and sent does not change |
| `docs/bundled-plugins.md` | 7. The entry names the four READMEs from then on |
| `docs/screenshots/` | no new picture; where they are shown changes, 6b and 7 |
| `docs/design.md` | the layout of the repository, and the decision with its date: 3 |
| `CONTRIBUTING.md` | 3 (plugins, books, `build:plugins` needs the kit built), 7b (documents) |
| `AGENTS.md` | 3 (`npm run build:plugins`, where tests and books lie), 7 |
| `docs/recordings.md` | nothing |
| `docs/game-data.md` | 1a (the kit's package holds the tables), 7 |
| `docs/items.md` | nothing |
| `docs/compatibility.md` | nothing: no limit changes |
| `docs/release-notes/upcoming/` | one note for who writes plugins (1, 2, 6), one line for players on where they read now (7) |
| **New entry** `docs/build-a-plugin.md` | 6a: fires when a step of the guide changes |
| **New entry** `docs/for-players.md` | 6b |

## Verification

- **Each step:** `npm test`; `cargo dev test`; `npm test` in `official-web-app/` for 6 and 7; `leafpeek check-rules`; `tcw validate`. One full run at a time on this computer.
- **After 3, 4, 5 and 8:** `npm run test:browser`, since the page loads the built files from their new places, and the program built as it is given out (`npm run test:program`), since it carries them.
- **Coverage:** criteria 1 to 4, 7 and 8 in 3, 4, 5 and 8; 5 and 6 in 1; 9 in 5; 10 in each; 13, 14, 15 in 6; 11, 12, 14 in 7.

**What a person has to look at:**

1. The interface of `readBook`, `writeBook`, `byHand` and `buildPlugin`, before step 3 builds on it. It is public from then on.
2. Party Quester's project as the model, before the Debugger follows.
3. The README's first screen, the players' guide and the four READMEs: the owner, since players read them.
4. The guide, by somebody who has written no plugin (criterion 15).
