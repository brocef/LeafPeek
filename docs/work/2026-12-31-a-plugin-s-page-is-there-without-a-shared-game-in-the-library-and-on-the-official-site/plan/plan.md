# Plan: a plugin's page without a shared game

Seven steps, and the tests pass after each. Steps 1 to 4 change nothing that a player sees. Step 5 is the riskiest, since it touches the way to Start. It comes once all below it is tested, and once step 4 has measured what it costs. Numbers in brackets are the spec's criteria.

No new package. Nothing under `web/library/src/share/` or `rust/link/`.

## Step 1: the program can look at what is kept

**How:** a looking reader is made like one that checks, with every plugin held back. In the place of `begin`, `look` is called. It lets go only of the plugins that say `without_game` and come with LeafPeek. `Plugins::held` says from then on whom it holds (`Held`), and is asked for each plugin that takes a place later. So one from a file that gets its place only once the browser has said that it keeps such plugins apart is held too, and no plugin from a file is started (`may_strangers_start`). Where LeafPeek's own Market Analyzer gets its place back from such a file, it runs.

| File | Change |
|---|---|
| `leafpeek/plugins/market_analyzer/plugin.yaml` | `without_game: true`, with a comment that says what it means |
| `rust/host/src/plugins/manifest.rs` | `Manifest::without_game()`: `own`, and the key is true. Read as `every_picture()` is |
| `rust/host/src/plugins/running.rs` | `Plugins::look()` lets go of those plugins, and `Held` holds all others |
| `rust/host/src/core/sent.rs`, `rust/host/src/core/mod.rs` | The message `Look` beside `Begin`, and `Host::look()`. After either, both are refused: the host is not checking any more. After `look`, `Host::send` refuses `Turn` and `Setting` for a plugin without `without_game()`, with a reason, before anything is written (`Host::change`). |
| `rust/host/src/core/view.rs` | The plugin's entry gets `without_game: true`, only after `look` |
| `rust/host/src/in_browser.rs` | `BrowserReader::look()`, as `begin()`. After it, looking at a plugin's file, loading it, starting a kept one, going back to LeafPeek's own and removing one are refused with the sentence of the spec, section 9, before anything is written |
| `rust/web/src/page.rs` | The call `look` |

**Tests:**

- `rust/host/src/plugins/running/tests.rs`: after `look` only the marked plugin of LeafPeek's own starts; one from a file does not, also in the place of LeafPeek's own; a click for a held plugin reaches nothing (1, 4).
- `tests/plugin-manifests.json`, which the host and the plugin kit are both asked: a plugin from a file that says `without_game` is refused (4). `FIELDS` does not change.
- `rust/web/src/page.rs`, its tests: with LeafPeek's real plugins and the files of `tests/from_0_4_0/folder`, the Market Analyzer draws and has the key. Each plugin that is held back gets its clicks, `turn` and a changed setting, and then comes `close`: all files of theirs stay the same to the last byte, also with a `current.json` that has `ended` (1, 2). A second opening changes no file (7). A reader that began has the key nowhere (5).
- **What these cannot show:** outside a browser the Market Analyzer's records do not lie in memory, and it cannot open them there. So what it draws of them, and that a second opening leaves them alone, is asked of the compiled program in step 2 (`tests/browser/looking.test.mjs`).
- `rust/web/src/shut_in/tests/loaded.rs`: with one plugin from a file beside LeafPeek's own, one in the place of LeafPeek's own and one that has given its place back, a new file, a replacement, a start, a way back and each removal are refused, and all kept files stay the same (4).
- `rust/web/src/shut_in/tests.rs`: a plugin of LeafPeek's own named `progression_tracker` that the page shuts in is never started after `look`. This is what the Tracker in TypeScript will be (3).

**Done when** `cargo dev test` passes with the answer books unchanged (5), and the program builds for `wasm32-unknown-unknown`.

**Faults to plant:** let go of every plugin in `look`; leave out `own` in `without_game()`; write the key in every view; take the refusal out of `send`; take it from loading, going back and removing.

## Step 2: the library's reader

| File | Change |
|---|---|
| `web/library/src/reader/messages.ts` | `looking?: true` in `load` |
| `web/library/src/reader/work.ts`, `rust.ts` | A looking program is made as a checking one. `look` in `Called` and in `Core` |
| `web/library/src/reader/reading.ts` | `start` calls `look` in a looking reader. One that is made anew after a fault calls it again |
| `web/library/src/reader/reader.ts` | The option `looking`. `read()` stops the share and refuses. `begin()` throws. The connection says `not_shared`, with the view once the reader is ready. `looking` together with `checking` or `waits` throws in the constructor. A timer takes the sentence after a fault away |
| `web/library/src/connection/connection.ts` | The comment on `not_shared`: a view beside it is drawn only for plugins that say `without_game` |

**Tests:** `web/library/test/reader/reader.test.ts` (8, 12; also `looking` with `checking` and with `waits`, and that the view's notices and a failed save are still told once the sentence after a fault has gone), `reading.test.ts` (6) and `rust.test.ts` (the call). `work.test.ts`: the program is made as one that checks. `tests/browser/after-a-fault.test.mjs` gets one case with the real program in Chromium: after a fault the Tracker is still held, and a change of it is refused (6).

`tests/browser/looking.test.mjs` is new, and runs the compiled program in Node on `tests/from_0_4_0/folder`: the records are drawn and can be searched and unfolded (1), a second opening changes no file (7), and a program that begins has the key nowhere (5).

Then `npm run build:app`, since the worker's file is given out with the repository.

**Done when** `npm test` passes.

**Faults to plant:** do not call `look` after a fault; set no timer.

## Step 3: the library's pages

| File | Change |
|---|---|
| `web/library/src/read/view.ts` | `without_game` in `ViewPlugin`, false when it is missing |
| `web/library/src/pages/App.tsx` | With `not_shared`: the plugins with the mark go to the side bar. The page of one is drawn with the card and the view's notices above it, not dimmed, and can send. It stands in `ItemIconsProvider` as with a game (line 133). All else is as today |
| `web/library/src/pages/NotShared.tsx` | The card becomes a part of its own, used in both places. For a plugin that the view names but that does not run, the title and the line of section 4 |
| `web/library/src/pages/Sidebar.tsx` | "None while no game is shared" stands only where no plugin is listed: `App` gives it the list, so nothing but a comment changes there |
| `web/library/src/reader/reader.ts` | Once a reader that looks has ended, its connection has no view any more. Its state is `lost` then, with which `App` would draw the pages of all plugins from the last view |

**Tests:** `web/library/test/pages/not-shared.test.tsx` (9, 10, 11). Its test "a view from before is not drawn" stays as it is. `web/library/test/server-render.test.tsx` stays green.

Then `npm run build:app`, and commit what it writes.

**Done when** `npm test`, `npm run check:next` and `cargo dev test repository` pass.

**Faults to plant:** draw every plugin of such a view; give the page no way to send.

## Step 4: measure, before the site is changed

`tests/browser/measure/looking.mjs`, with its page `looking-page.js`, by hand like the others there. It makes a store of 199 MB as `tests/browser/room.test.mjs` does, and has two real readers in one page, the first with `looking`.

- **Memory of the tab's process:** at the first opening of records from 0.4.0, and while it looks, in each of five rounds of looking and sharing.
- **Time:** until the page is there, and from the window to the check's first look, with and without looking before.

Write the numbers into the spec, section 7, in place of those of the trial. **Stop and report** when a round needs more than 1.5 GB, or the way to the check takes more than 2 seconds longer than without looking.

**As it was built:**

- It also plays five shares without looking, once with a new reader for each and once with the same reader, and counts the memory afterwards: at once, after a minute, and after the browser was told to clear up. So it shows what comes from looking and what does not.
- The memory is counted as `gate.mjs` counts it. That part moved from there to `tests/browser/measure/devtools.mjs`, and what makes a full store moved from `room.test.mjs` to `tests/browser/records.mjs`.

## Step 5: the official site

| File | Change |
|---|---|
| `official-web-app/app/(player)/sharing.ts` | `lookUp()` makes a looking reader. `current().looks` is `null`, `"loading"` or `"open"`. The rest stands below |
| `official-web-app/app/(player)/ShareCard.tsx` | The second button, where a game can be shared and LeafPeek runs in no other tab. While the page looks: the short card, with `Deleted` (22). `LeaveCard` gets the button "Go on without saving" |
| `official-web-app/app/(player)/Shell.tsx` | The press calls `lookUp()` and goes to the Market Analyzer's page |
| `official-web-app/app/(player)/sharing-words.ts` | The new words, "LeafPeek is loading" while `looks` is `"loading"`, and the two sentences of the spec, section 8 |
| `official-web-app/test/made-up-reader.ts` | A made-up reader that looks, and one whose last save the test holds back or has fail |

**In `sharing.ts`:**

- **The looking reader has a place of its own, `#looking`,** beside `#run`, which stays the share's. "Does this page have a reader" (`#runs`) asks for both. Another tab's asking, leaving and a failure go the ways that are there, for whichever of the two has the data. The stage is `before` while it looks (20, 21).
- **`connection`** hands on the looking reader's connection until `take()`.
- **`share()`** while it looks makes the share's reader with `waits` and opens the chooser, as for another tab. A closed chooser ends that one alone. With a window chosen it gets the share and then `take()`. A looking reader that still loads is ended in the press, and the share's reader is made without `waits`.
- **The last save** goes through `save()`, with its limit of 10 seconds (`PATIENCE`) and its questions. It asks the looking reader for `finish()`, which gives the answer of the save that `take()` began. A new mark, `startsShare`, says what it is for. `handsOver` stays false, since the party ends by it (`party.ts:298`).
- **`leaveNow()`** then ends the looking reader alone, and the share's goes on by itself.
- **The share's reader says `asking` and `unanswered`** meanwhile. `waitsFor` stays null then, so that no word of another tab appears.
- **When the looking reader is `leaving` without a `take()` of ours, or the share's reader says `elsewhere`,** another tab asks. Then the share and its reader end.
- **When the share's reader fails or the share ends after `take()`,** only these two go. `#looking` stays, with `save()` and its question, until `finish()` has answered null or `leaveNow()` was pressed. Only then comes the first card, and no share begins.
- **`leave()` and `drop()`** end the share's reader at once. `leave()` then saves the looking one, and `drop()` ends it too.
- **`again()`** after damaged data calls `lookUp()` when the reader that could not read was a looking one.
- **`forFeedback()`** gives no view and no look for a looking reader.

**Tests:** `official-web-app/test/plain/sharing.test.ts` with its made-up clock: 13, 15, 16, 19, 21, 22, and one test for each row of the two tables in the spec, section 6 (17, 18). Sharing ended, signing out, deleting and another tab each come while the last save is held back.

These cases are tried together, each of the first with each of the second and each of the third:

| The share's side, after `take()` | The last save | What the player does |
|---|---|---|
| The share's reader fails; the share ends | It fails; it gives no answer for 10 seconds by the test's clock | "Try again", which then works; "Go on without saving" |

In each, the question and the looking reader are there until the third, the first card comes after it, the window was stopped, and no share begins. One more case: a save without an answer finishes by itself after the share has ended.

Also: `test/plain/overlay.test.ts` and `test/plain/party.test.ts` get a case each with a reader that looks (20). The tests of the press that stand there stay unchanged: they show that sharing without looking is as before.

**As it was built:**

- **`LeaveCard` and `SharingState` have the mark `startsShare`,** and the button says "Go on without saving" by it.
- **The share's reader can still say `asking` or `unanswered` for a moment after the looking one is gone,** since the two workers' messages come in no fixed order. So nothing of another tab is said for 3 seconds after that. If another tab stood in line and does not answer, the player reads it then.
- **The 5 seconds until the check says that it cannot see the game** begin once the share's own reader has loaded, however long the last save of the looking one took.
- **The log and a problem report** take their lines from whichever of the two readers was made or failed last. A log of a reader that only looked says "No game was shared." in the place of the time until the first values.
- **The overlay is held back twice:** by the stage, and by the library's link, which sends nothing of a connection that says `not_shared`.

**Done when** `npm run library` and then `npm test` pass in `official-web-app/`.

**Faults to plant:** call `take()` before a window is chosen; make the share's reader without `checking`; end the looking reader when the chooser is closed; end it by itself after 10 seconds; end it, or hide its question, when the share ends during the save; drop the reason of a failed save; give the stage `reading` while it looks.

## Step 6: in a real browser

`official-web-app/test/browser/share.test.ts`:

- A player with kept records presses the button, searches an item and finds it, and shares the game from there. Until Start the pages show nothing of the window. The Tracker's session is the same afterwards (14, 15, 16).
- All requests of that visit are compared with a list: before the press no file of the reader, after it only those files, and never `/party` (13, 20). `party.test.ts` stays as it is.
- Two tabs: one looks, and the other brings LeafPeek over with "Use it here" (19).

**Done when** `npm run test:full` in `official-web-app/` and `npm run test:browser` at the root pass, with nothing skipped.

## Step 7: Documentation Sync

| Document | Change |
|---|---|
| `official-web-app/docs/design.md` | The sentence of the spec, section 3; "The reader is made in the press", now of a share; the table "The way of the player"; "Two tabs"; "Leaving", whose "Nothing ends a reader without that press" stays true |
| `docs/design.md` | "An app in which a game first has to be shared", with the date and the reason for a reader of its own |
| `docs/displays.md` [Public-Display-API] | The option `looking`, the key `without_game` in the view, what `App` does with both, and that an app with a stand-in for the Market Analyzer should not offer to look |
| `docs/plugins.md` [Public-Plugin-API] | `without_game` in a manifest is for LeafPeek's own plugins, and a file that says it is refused |
| `docs/bundled-plugins.md` [Bundled-Plugins] | Market Analyzer: its page without a game |
| `docs/privacy.md` [Privacy] | Only if a sentence there says that nothing is opened before a game is shared. Nothing new is read, kept or sent |
| `docs/release-notes/upcoming/2026-12-31-a-plugin-s-page-is-there-without-a-shared-game-in-the-library-and-on-the-official-site.md` [User-Visible] | `## New`: look up prices with the game closed. `## For plugin authors`: the option of the reader |
| The four capabilities of `capabilities.yaml` | By `tcw capabilities procedure create` |

**Looked at and not fired:** `README.md` (it names no such limit; look once more at the end), the commands, compatibility (no way of pictures changes), recordings, game data, items. The screenshots show a shared game.

**Done when** `tcw validate` is clean (23), and the checks before a commit in `AGENTS.md` pass.

## Verification

Tests cannot show these. They are in the QA plan or are done by hand:

- whether the button's words tell a player what they get;
- whether anybody takes the page for one that reads the game;
- the measurements of step 4;
- on Windows, the same tests before the merge.

## Order with other items

- **The scrolling planner** is blocked by nothing here. Its page is part of the Market Analyzer's, so it is there without a game as soon as both are in.
- **The Market Analyzer in TypeScript,** when its item comes, has to allow `without_game` at the head of LeafPeek's own plugin files, and still refuse it in others (`FIELDS` in `rust/host/src/plugins/package.rs`). The test of criterion 1 with LeafPeek's real plugins fails until it does.
