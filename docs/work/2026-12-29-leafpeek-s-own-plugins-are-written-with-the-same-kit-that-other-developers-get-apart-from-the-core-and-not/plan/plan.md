# Plan: one kit for every plugin

The spec beside this says what and why. Here is in which order, in which files, and what proves each step.

**Names used here.** "B 9" is step 9 in the plan of `2026-12-29-players-run-leafpeek-only-in-the-browser-the-overlay-is-the-one-program-on-their-computer`. "O 1a" is step 1a in the plan of `2026-12-29-the-overlay-only-draws-what-a-fixed-checked-description-says-and-tells-the-plugin-what-was-clicked`. "The Python branch" is `rust-next-without-python`, which is finished and waits for the owner's word.

**The numbers are those of the spec's section 14.** Its steps 1 to 5 and 7 are planned here, in parts with letters. Its steps 6 and 8 to 12 are child items, at the end.

**For every step:** a branch of its own, `plugin-kit-<step>`; the tests near it while building, then the project's full run once before its merge, on the Mac and on the Windows PC; `npm test`; `check-rules rust/`; `tcw validate`; and the project's usual review. `web/library/src/share/` is changed by none, and none touches the overlay's connection.

## Order

| Step | What | After | Can begin now? | Merged before Python is gone? |
|---|---|---|---|---|
| T1 | Trial: who is to blame for an end | – | done | never merged |
| T2 | Trial: the budget for files | – | done | never merged |
| 1a | The kit's ground, the function for tests, the first example | O 1a | **yes**, once O 1a is in `main` | yes |
| 1b | `leafpeek run` starts a plugin file with Node | 1a | after 1a | yes |
| 1c | Tables, items, formats and the look | 1a | after 1a | yes |
| 1d | The helpers | 1a | after 1a | yes |
| 2 | A plugin gets only what it reads | – | **yes** | yes |
| 3a | The frame, the guard and the plugin's worker | 1a, T1, T2 | after these | better after |
| 3b | The core speaks to plugins outside of it, and the view waits for them | 3a | after 3a | better after |
| 3c | What happens when a plugin goes wrong | 3b | after 3b | better after |
| 4a | Party Quester in TypeScript, not used yet | 1c | after 1c | yes |
| 4b | The gate | 3c, 4a | after these | – |
| 4c | The official site lets the frames in | 3a | after 3a | better after |
| 4d | Party Quester changes over | 4b, 4c, B 12 | no | no |
| 5a | The kit's files | 1b, 3b | after these | better after |
| 5b | Room, and one store that is full | 5a | after 5a | better after |
| 5c | One LeafPeek for each data folder, also on a disk without locks | – | **yes** | yes |
| 7a | The core keeps, starts and removes plugins from files | 2, 3c, 5b, O 4a | no | no |
| 7a+ | A player soon reads that the browser starts no frame | 4d | no | no |
| 7b | The library's functions and pages | 7a | no | no |
| 7c | The whole in a real browser | 7b, O 4b, and 4d if the gate holds | no | no |

**Nobody has to approve a change to the overlay's connection here,** since none is made. For the owner: 4b's numbers if a limit fails, and before the first deployment with 4d a word as for each deployment.

### Why "better after"

**The Python branch changes nearly every file of `web/library/src/reader/`,** mostly one comment each, and `tools/build-reader.mjs`, `web/local-app/reader/worker.config.ts` and `web/local-app/scripts/`. It also takes away the second reader, `python.ts`. Steps 3 and 5 build on the same files.

So they may be built on top of that branch while it waits, and are merged after it. If the owner does not want it for long, they can be merged first, and that branch has the small merge.

**Steps 1, 2, 4a and 5c do not have this problem.** Mostly they are new files. They share with that branch only `package.json`, `rust/dev/src/main.rs`, `rust/dev/tests/repository/main.rs`, and other sections of `docs/plugins.md`.

**B's plan moves none of the files of steps 1 to 5.** B 1 changes names in the tests of `rust/host/src/plugins/program.rs`, where 1b changes the code.

### Which run side by side

| At the same time | Who | They share |
|---|---|---|
| T1 and T2 | Mac; Windows, then changed over | nothing |
| 2 and 5c, beside O 1a | Mac; Windows; Mac | nothing |
| 1b, 1c and 1d | Windows; Mac; Mac | the list in `web/plugin-kit/src/index.ts`, one line each |
| 4a, beside 3a | Windows; Mac | nothing |
| 4c, beside 3b | any two agents | nothing |
| 4b | Mac and Windows, one after the other for their full runs | nothing |
| 5a, beside 4b | Mac; Windows | nothing: 4b changes no code |
| 3a, 3b, 3c; 5a, 5b; 7a, 7b, 7c | one after the other | they build on each other |

3c and 5a both change `web/plugin-kit/src/guard.ts` and `rust/web/src/shut_in.rs`. Whoever comes second merges `main` first.

## First what was never tried

**Both are done** (29 December 2026, on the Mac; the numbers are a comment on this item).

- **T1:** cases 1 to 3 went as hoped, but an end after 59 seconds was counted wrongly. In case 5 two questions came too early, and more questions alone did not help when only the plugins' process was slowed down. So the spec has a new rule: a new guard decides, and silence turns off none of ours.
- **T2:** the budget holds, and the reader was held up for at most 50 ms. Files no longer count among the 200 messages.
- **Open from T1:** real sleep, Windows, and a page that really records.

What follows is the plan as it was before them.

Both are throwaway pages on 127.0.0.1, on a branch `trial-plugin-frames` that is never merged. They use made-up plugins and nothing of the site. What they found is a comment on this item. Each runs in the whole Chromium, not in the small one without windows, since only the whole one gives the frames a process of their own.

### T1. Who is to blame for an end

**The question:** does the rule of the spec's section 7 ("When all end at once") bring ours back each time, and count none of their ends?

- **The page:** four frames with guards as ours, one as a plugin from a file, and a reader's worker that asks each guard once a second and holds the rule in a few lines of JavaScript.
- **Case 1:** the plugin from a file fills its memory. It is started again five times within 10 minutes of the page's own clock, which the trial can run faster.
- **Case 2:** ours end apart: one is ended by the page, others 5 and 30 seconds after it, while the plugin from a file runs.
- **Case 3:** an end 61 seconds after the last plugin from a file has stopped, and then four more.
- **Case 4:** the computer sleeps for some minutes, on the Mac and on Windows. Nothing is ended.
- **Case 5:** the page lies behind another window for 10 minutes. Browsers slow down hidden pages; nothing is ended.

| Outcome | Then |
|---|---|
| Ours draw again within 10 seconds in 1 and 2, none is counted, and in 3 all five count | 3c is built as the spec says |
| Two questions without an answer come too early in 4 or 5 | More questions, or a longer pause between them, as long as 10 seconds hold. The new number goes into the spec |
| Ours do not come back | Stop, and back to the spec: a second domain is the way out that it names |

### T2. The budget for files

**The question:** does the guard bound what hostile code hands over, without ever ending the Market Analyzer?

- **Case 1:** bytes as large as the plugin's room, announced rightly, again and again without a pause.
- **Case 2:** 1,000 files of 1 KB, again and again.
- **Case 3:** 120 MB every 5 seconds for 10 minutes, with a room of 180 MB.
- **Case 4:** case 3, while the reader is made to stand still for 3 seconds now and then, as when it reads a hard picture.
- **Measured:** how long the reader is held up at most, how much memory each process has at its highest, and how many files arrive.

| Outcome | Then |
|---|---|
| 1 and 2 are ended, the reader is held up for at most 100 ms; 3 and 4 are never ended | 5a is built as the spec says |
| 3 or 4 is ended | The count begins when the reader has taken a file and not when the plugin hands it over. If that is not enough, back to the spec for another number |
| The reader is held up longer | Files go over in parts of a fixed size. That changes "one message" in the spec's section 6, so it goes back there |

**What these leave open:** Firefox and Safari. Step 4c looks at them.

## 1. The kit

### 1a. The kit's ground, the function for tests, the first example

- **New, `web/plugin-kit/`,** a workspace of npm with the name `@leafpeek/plugin-kit`:
  - `package.json`, `tsconfig.json` (without the types of the browser and of Node), `vite.config.ts`
  - `src/index.ts`: what a plugin gets
  - `src/kit.ts`: `on`, `draw`, `webPanel`, `overview`, `settings`, `handed`, `report`, `where`, `clock`, `room`, `limits`
  - `src/messages.ts`: the messages of `docs/plugins.md`, "In another language", in and out
  - `src/actions.ts`: an element's id from the function that it calls
  - `src/manifest.ts`: finds the comment at the head of a file. What it says is checked by the core alone
  - `src/testing.ts`: takes a plugin and messages, and gives back what it draws. It reads the form of the answer books
  - `test/kit.test.ts`, `test/testing.test.ts`, `test/plugin-has-no-browser.test.ts`
  - After its review also: `src/running.ts`, the entry for what runs plugins (1b, 3a); `src/check.ts`, by which the function for tests says what LeafPeek would refuse; `src/yaml.ts` and `src/tested.ts`, by which it reads a plugin's file; and `cargo dev kit-states`, which writes what holds the kit's types to the core's messages
- **There already from O 1a:** `src/elements.d.ts`.
- **New, `examples/plugins/`:** `kill-counter.js`, the example of the spec.
- **New:** `tests/node/example-plugins.test.mjs`, which runs each example with the function for tests.
- **Changed:** `package.json` (the workspace; `build:kit`), `package-lock.json`, `docs/plugins.md` (a first section on the kit, whose examples the test takes out of the document and runs).
- **Proof:** the made-up plugin of `tests/plugins/every_part`, written once more in JavaScript in the kit's tests, gives drawings that the core's check accepts. `leafpeek-dev` is asked for that, through a new word `check-drawing` that reads a drawing from standard input (`rust/dev/src/main.rs`, `rust/dev/src/plugins.rs`).
- **Meets:** the first half of criterion 6 (it runs without the browser), criterion 16 for what is there so far, criterion 15.

### 1b. `leafpeek run` starts a plugin file with Node

- **New:** `web/plugin-kit/src/node.ts`, built into `web/plugin-kit/built/node.mjs`, which is committed. It reads messages from standard input, one a line, and writes the answers.
- **Changed:**
  - `rust/host/src/plugins/manifest.rs`: reads the manifest from the comment too, with `name`, `version`, `kit` and `reads` needed there; `find` takes a `.js` file in a folder for plugins
  - `rust/host/src/plugins/program.rs`: starts Node with the kit's program and the file. Without Node 24 the plugin's page says so in one line
  - `rust/leafpeek/src/making.rs`: finds Node as it finds the player's Python today
  - `rust/dev/tests/repository/built.rs`: `node.mjs` is as its sources are
- **Tests:** `rust/host/tests/package.rs` (each wrong manifest and what it says; a file of more than 2 MB; one name twice), `rust/leafpeek/tests/run.rs` (the example draws under `leafpeek run` with made-up pictures).
- **On Windows too,** since programs are started and ended there in another way.
- **Unchanged:** plugins with a `plugin.yaml` and a command of their own.

### 1c. Tables, items, formats and the look

- **New in `web/plugin-kit/src/`:** `items.ts` (by name, several of one name, the price an NPC pays, `lookAlikes`, `straight`), `equipment.ts`, `maps.ts`, `format.ts`, and `look.ts`, which `leafpeek-dev look` writes.
- **The tables are not copied.** The kit gets `items.json`, `shared-icons.json`, `pictures.json`, `equipment.json` and `maps.json` from `leafpeek/tables/` as text, when the manifest names them.
- **Formats:** `web/library/src/read/formats.ts` stays where it is, and `format.ts` takes from it. The spec speaks of moving it to a place for both. That is not needed: the kit is built into one file, and the library may go on without knowing the kit.
- **Changed:** `rust/dev/src/look_files.rs` (writes `look.ts`), `rust/dev/tests/repository/look.rs`.
- **Tests:** `web/plugin-kit/test/items.test.ts` and `equipment.test.ts` with answers that the Rust version gives. They are new cases, written by a new word `kit-answers` of `leafpeek-dev` (`rust/dev/src/kit_answers.rs`) into `web/plugin-kit/test/answers/`. They ask for every item with a look-alike, every name that several items share, and 500 others. `format.test.ts` uses `tests/ui_parts/formats.json`.
- **Meets:** what Party Quester needs of criterion 10.

### 1d. The helpers

- **New in `web/plugin-kit/src/helpers/`:** `rates.ts` (`RateTracker`), `stretches.ts`, `presence.ts`, `remembered-shop.ts`, `shop-slots.ts`, `covered.ts`, `whereabouts.ts`, `shop-window.ts` (places in it), `names.ts` (`same_name`, and the rule for a name seen in part).
- **Tests:** `web/plugin-kit/test/helpers.test.ts` runs all of `rust/books/helpers.jsonl`.
- **Proof that the test sees faults:** one planted fault for each helper makes it fail. They are named in the merge's note.
- **Meets:** criterion 10 for `helpers.jsonl`.

## 2. Only what it reads

- **New:** `rust/host/src/plugins/portion.rs`. It knows for each value and each reader its panel, from `reader::analysis::ALL`, and makes the part of a state for a set of panels.
- **Changed:**
  - `rust/host/src/plugins/running.rs`: today there is one line for all plugins (`OfLooks`, and the same for what is shown). From now on there is one for each different set of panels, made at the first plugin that needs it
  - `rust/types/src/protocol/send.rs`: a state is written with its values and `unread` left out by a rule
  - `rust/host/src/plugins/manifest.rs`: keeps what `reads` names, beside what is read because of it
  - `docs/plugins.md` ("What your plugin reads"), `docs/design.md`
- **What the manifest names counts, and not what its events bring.** `events: [exp_received]` has the gain messages read (`manifest.rs:123`), but the plugin does not get their values. `docs/plugins.md` already tells authors to name what they take.
- **A plugin that says nothing about `reads`** gets everything, as today. That exists only under `leafpeek run`, since a package must say it.
- **`areas` stays whole** for all.
- **Answer books: none changes.** Every state in `host-loop.jsonl` and `host-process.jsonl.gz` was looked at for this plan. Where one has a panel's value or something unread, the plugin says nothing about `reads`. `host-plugins.jsonl.gz` hands over its lines ready made, which do not pass this place.
- **Tests:** `rust/host/tests/only_what_it_reads.rs`: one plugin for each panel that reads it alone, one with `reads: []` beside the Market Analyzer and the Debugger, and events only as named. The Tracker's test on what is bought in a player's shop runs with the state that it really gets.
- **Speed:** the time of a step with all four plugins, before and after, with the recorded evenings. If it grows by more than a tenth of a millisecond on the Mac, the values are written once and put together for each set.
- **Meets:** criterion 9.

## 3. Shut in

### 3a. The frame, the guard and the plugin's worker

- **New in `web/plugin-kit/src/`:** `frame.ts` (the one script of the frame), `guard.ts` (what passes, how much, and the answers to the reader's questions; it can also be started without a plugin, as the check of 3c needs), `worker.ts` (takes `Worker` away, loads the plugin by `import()`, gives it the kit).
- **New:** `web/plugin-kit/plugin-frame.html`, a form into which the build puts the script. The build makes the policy with the script's checksum beside it.
- **New in `web/library/src/reader/plugins/`:** `frames.ts` (the page's side: makes and ends frames, takes "ready" once and only from that frame's window), `channels.ts` (the reader's side: one channel for each plugin, the questions, and the second check of what arrives).
- **Changed:**
  - `web/library/src/reader/messages.ts`, `reader.ts`, `work.ts`: the page and the worker tell each other to start and end a plugin, and hand the channel over
  - `tools/build-reader.mjs`: puts `plugin-frame.html`, the kit, the built plugins and the tables among the reader's files, which so get their version and checksum
  - `tools/reader-page.mjs`: gives `plugin-frame.html` its own policy, in place of the one for the other files
  - `web/library/reader-rust/worker.js`: built anew
- **Tests:**
  - `web/plugin-kit/test/guard.test.ts` and `frame.test.ts`: kinds, lengths, pace; a guard without a plugin answers; a second message, and one from another window
  - `web/library/test/reader/plugins.test.ts`: "ready" from another window, or twice
  - `tests/browser/plugin-ways-out.test.mjs` with `tests/reader_page/plugin-ways-out.js`: all ways of criterion 1, over http and https. The certificate is made by the test for 127.0.0.1. One server listens for the packets of WebRTC and WebTransport
  - in the same file, the control: a page without the policy, from which packets do arrive. Without it, silence would prove nothing
- **Meets:** criteria 1 and 2 (Chromium), 20 for the library's server, 21.

### 3b. The core speaks to plugins outside of it, and the view waits for them

- **New:** `rust/web/src/shut_in.rs`: a second `Starts` with its `Run` (`rust/host/src/plugins/run.rs`). What the host sends gathers in a list that each call from the page's worker takes along. What a plugin says comes in by a new call, `heard`, with the number of its channel and not its name.
- **Changed:**
  - `rust/web/src/page.rs`: the calls `heard`, `file_heard`, `plugin_gone` and `alive`
  - `rust/web/src/plugins.rs`: chooses between a plugin in the program and one that is shut in. All four of ours are still in the program
  - `rust/host/src/driven/mod.rs`: the view is made when all plugins have answered, or after 50 ms, and once more for those that are late. With no shut-in plugin everything is as today
  - `web/library/src/reader/rust.ts`, `reading.ts`: take the list along and keep the 50 ms
- **Waiting states** are replaced by the newest, events never, as `send_state` does for programs. Only one may wait in the channel: a plugin that stood still answers all of them at once.
- **Tests:** `rust/web/src/page.rs` (its own tests, with a made-up plugin that answers at once, late, or not), `rust/host/tests/handed.rs`, `web/library/test/reader/reading.test.ts`, `tests/browser/plugin-draws.test.mjs` (the example draws in a real browser on the library's page).
- **Proof that nothing else changed:** the reader's answer books and `tests/browser/reader.test.mjs` pass as they are.
- **Meets:** criterion 6.

### 3c. What happens when a plugin goes wrong

Built on what T1 and T2 found.

- **New:** `rust/host/src/plugins/blame.rs`: the rule of the spec, as one function without a clock or a browser: what runs, what ended and when, and why, to what is started, after which pause, stopped and counted. Its times are those of the last answer.
- **Changed:**
  - `rust/host/src/plugins/running.rs`: asks that function, where today it counts to five; keeps how often each was started again, for the plugin's page, and writes the reason of each end into the log
  - `web/library/src/reader/plugins/watch.ts` (new, used by `channels.ts`): asks each guard once a second, counts questions and not seconds, and leaves out a look at which it was itself late; after two without an answer, and after 30 seconds in any case, it has the new guard started and compares. A new guard that does not answer is replaced
  - `web/library/src/reader/plugins/frames.ts`: starts and removes the guard without a plugin
  - `web/plugin-kit/src/shut-in/`: an error of hundreds of millions of letters is cut before it is sent, and `refused` goes to the browser's console. The guard already had the pace, the size, and what is taken before the plugin is ready, since 3b
  - `rust/web/src/shut_in.rs`: when a plugin hangs, a view of its own after a click, one heavy drawing between two steps, and the message `refused`. The limits without trust in the guard are in `channels.ts`, since a text must not reach the core's memory first
  - `docs/design.md` (section on plugins)
- **"From a file"** is known here by the field that exists, `own`, until O 4a brings `from`.
- **Tests:**
  - `rust/host/tests/blame.rs`: the whole table of the spec's section 7; ends 0, 5, 30, 59 and 61 seconds after a plugin from a file; the pauses, and that they go back after five minutes; ten silent ends that do not turn one of ours off; five ends by its guard that do, in spite of a plugin from a file
  - `tests/browser/plugin-goes-wrong.test.mjs`: criterion 3; criterion 4 with ours played by copies of the example; criterion 5 but for the files; the repeatable part of criterion 25, on the Mac, since the test stops a process by a signal that Windows does not have. It looks at what the page tells the test's server
  - `tests/browser/plugin-goes-wrong.test.mjs`, a second time with a guard that lets everything through: criterion 5 without a guard. It is not in the tests of `shut_in.rs`, since the kind and the amount are checked before the core
  - `tests/browser/measure/hidden-under-load.mjs`: the part of criterion 25 under load, by hand
- **The full test of memory** takes a whole Chromium and much memory. It is one test that runs in the full run and not in the quick one, and never twice at the same time.
- **Before this step is accepted:** the part of criterion 25 under load, on the Mac and on Windows, with a plugin from a file running. The result, with the reason for each end, is a comment on this item. The part with a page that really records is a condition of 4d, since no page runs such a plugin before that (decided on 2026-12-31).
- **For 7a and 7b,** from the review of this step, before a player can load a file:
  - A plugin from a file that was stopped comes back without the player when the core is made anew or the page is loaded again (`Running::new` and `Plugins::rest` in `running.rs`), though its page and the documents say that it stays off. So the stop has to be kept.
  - When the player turns such a plugin off and on, it skips the 45 seconds (`turn` in `running.rs`).
- **Left to 7a:** at each start ours come first, and those from files once ours have drawn or after 5 seconds. No page can load a file before that.
- **Meets:** criteria 3, 4, 5 and 25, but for what 5a adds.

## 4. Party Quester, and the gate

### 4a. Party Quester in TypeScript, not used yet

- **New:** `plugins/party_quester/` with `plugin.yaml`, `index.ts`, `party.ts`, `stacks.ts` and `words.ts`, after the files of `rust/quester/src/`; `plugins/built/party_quester.js`, committed; `plugins/tsconfig.json` without the types of the browser and Node; `plugins/package.json`; `plugins/scripts/build.mjs`, which builds each plugin by itself. (A single `vite.config.ts` stood here first. With several plugins in one build Vite would put what they share into a further file, and a plugin is one file.)
- **New tests:**
  - `plugins/test/books.test.ts`: all 4,473 messages of `rust/books/quester.jsonl`
  - `tests/node/plugins-use-the-kit.test.mjs`: a plugin's folder imports from itself and the kit alone, and is checked without `fetch` and `document`. A planted line that breaks each rule makes it fail
- **Changed:** `package.json` (the workspace and `build:plugins`), `rust/dev/tests/repository/built.rs`, and `apart.rs` beside it, which knows the library's workspaces.
- **Changed in the kit:** `leafpeek.data` gets the state, as `draw` does. It is asked before `draw`, so without the state a plugin's data were always those of the state before, and the party would have got old numbers.
- **Nobody uses it yet.** The Rust version stays the one that players have.
- **Meets:** criterion 7, the first two tests, and criterion 10 for `quester.jsonl`.

### 4b. The gate

Measured before the change-over, so that nothing has to be taken back when a limit fails.

- **New:** `tests/browser/measure/gate.mjs`, run by hand. It plays the recorded evenings through the reader with the Rust version, then with the one in TypeScript, then with four copies under different names.
  - Beside it lie what runs in the page, in the reader's worker and around the kit (`gate-page.js`, `gate-worker.js`, `gate-parts.mjs`). Nothing in LeafPeek is made for it. How to run it stands in `CONTRIBUTING.md`, "Measuring the gate".
  - The Rust version is played a second time in each round, which shows how exact a difference is, and once with an empty plugin beside it, which shows how much memory the browser needs for any plugin at all.
- **The item table was made smaller first** (31 December 2026). The first trials showed 42 to 46 MB for one plugin, above the limit of 40, and most of it was left over from reading the whole table into objects.
  - **The kit reads an item only when it is asked for** (`web/plugin-kit/src/items.ts`), and a web page gets the tables' texts in letters of one byte (`oneByte` in `tools/plugin-files.mjs`). Two trials of the gate then gave 35 and 37 MB for one plugin, and 85 and 84 for four. What a plugin asks for and gets is the same.
  - **The table's file now promises one item on each line** (docs/game-data.md). The kit gives the same answers for another form, with the memory of before.
  - **The kit and the tables are handed over as bytes and moved** (`bytesOf` in `web/library/src/reader/plugins/handed.ts`). As texts the frame, the guard and the browser each kept a copy.
- **Measured on the Mac on 31 December 2026:** every limit of time holds, and that for four plugins' memory. **The one for a single plugin's memory did not:** 40.7 MB in the middle of a run, where 40 were allowed. The script counted once after 240 pictures before, which gave 42.06 without the bytes.
  - What lies above some 30 MB is waste that the browser clears up every two or three minutes. It does not grow without end. An empty plugin comes to 34.7 in the middle.
  - What was tried against it and left out, with the reasons and all numbers, stands in the item's comments of that day. A shorter table is not expected to help, since the table is not what fills the memory.
  - **The owner decided on 31 December 2026:** one plugin may take up to 45 MB in the middle of a run, in place of 40. An empty plugin already takes 34.7, and the memory does not go on growing. With that every limit of the gate holds, and 4d can begin.
- **Where:** the Mac and the Windows PC, in Chrome, with the window behind another one.
- **The numbers of the spec's section 11,** with the computers and the date, are a comment on this item.
- **If all hold:** 4d, the trial for the Market Analyzer, and the other plugins can go on.
- **If one fails:** the numbers go to the owner with a proposal. Steps 5 and 7 can go on, since other developers' plugins do not depend on the gate. No plugin of ours is moved.
- **Meets:** criterion 14.

### 4c. The official site lets the frames in

**This comes before 4d and not with the spec's step 8.** Once Party Quester changes over, the site itself needs a frame for it. What waits for step 8 is only the loading of strangers' files.

- **Changed in `official-web-app/`:** `shared/reader-files.ts` (one policy for `plugin-frame.html`, in place of that for the other files), `shared/policy.ts` (`frame-src` with that one file), `Caddyfile` (both, in the same words). Also `proxy.ts`, which knows the version and the address, and `shared/version.ts`, so that open pages learn of a changed policy.
- **Corrected while building:** the header has `'unsafe-inline'` in the place of the checksum, which stands in the file itself (the spec's section 1 says why).
- **Tests there:** `test/plain/reader-files.test.ts`, `test/plain/policy.test.ts`, `test/container/compose.test.ts` and `test/two-builds/site.test.ts` (one policy and not two), and new `test/browser/plugin-ways-out.test.ts`, which runs the hostile plugin of 3a under the site's real policy with a signed-in player.
- **By hand, by an agent:** the same hostile plugin in Firefox and in WebKit, with the result in `docs/compatibility.md`. The spec asks for it before step 8. It is done here, because from 4d on our own plugin needs the frame in every browser that a player uses.
- **If a browser fails to shut it in or to run it:** the site says there that plugins do not run, and this goes to the owner before a deployment.
- **Meets:** criteria 1 (the site's own policy), 2 and 20.

### 4d. Party Quester changes over

- **Changed:**
  - `rust/web/src/plugins.rs`: Party Quester comes from its file and is shut in
  - `rust/leafpeek/src/own_plugins.rs`: `leafpeek run` starts the built file with Node
  - `rust/dev/src/small_plugins.rs`, `rust/dev/src/testing.rs`, `rust/dev/src/plugin_program.rs`: without Party Quester
  - `rust/Cargo.toml`, `rust/web/Cargo.toml`, `rust/leafpeek/Cargo.toml`, `rust/dev/Cargo.toml`: without `quester`
- **Deleted:** `rust/quester/` and `leafpeek/plugins/party_quester/`. The book stays.
- **Tests:** `tests/browser/built-as-a-strangers.test.mjs`: the built file under another name draws the same as the built-in one. `official-web-app/test/browser/party.test.ts` passes unchanged.
- **A page that is older than the site** tells the player when it cannot start a plugin: built in 3c (found in the review of 4c).
- **Before it goes online: criterion 25 on a page that really records,** on the Mac and on Windows (decided on 2026-12-31, when 3c was accepted without it). It needs a person who allows the browser to record a window. The steps are in the comment `20261231T040357Z`.
- **After B 12,** so that no player of a new version runs it outside the browser and would need Node.
- **As it was built** (31 December 2026), beside what stands above:
  - **How the page gets the file:** `tools/plugin-files.mjs` adds it to the reader's files as `own-party_quester.js`. The reader's worker loads it together with `leafpeek.wasm`, by the names in `web/library/src/reader/plugins/own.ts`. When one of the two is missing, nothing of that version starts.
  - **Changed in the host:** what a page hands a plugin that is behind is sent once it has caught up (`rust/host/src/plugins/running.rs`). Only ten messages may wait for a plugin, and more were dropped. Inside the program nothing ever waited.
  - **What can still be lost:** a press, a typed number, or the turn of a table's page is still dropped while ten messages wait for the plugin, or in the moment between its end and its new start. It is rare, since a plugin that does not answer is ended after some seconds, and the player can press again. Only what a page hands over is sent later.
  - **Typed and read numbers are gone** when the browser ends the plugins' process, since Party Quester keeps them in memory alone. 5a says where that ends.
  - **A page in the place of its file:** many web servers answer so where a file is missing. LeafPeek then says so and does not start (`with_files` in `rust/web/src/plugins.rs`).
  - **One more test:** `tests/browser/party-quester-in-a-page.test.mjs`, for every way by which something reaches Party Quester in a page, a new version on the site, a fault of LeafPeek's, and a browser that shows no frame.
  - **The comparison with Python** (`tests/browser/as-python.test.mjs`) still compares whole views. The kit runs Party Quester in the same worker there.
  - **The gate** has no version in Rust to compare with any more. It now compares with LeafPeek without the plugin. The limit of 2 ms for each picture stays.
  - **The README's pictures** of the pages are made without Party Quester from now on, since the program that makes them runs no JavaScript (`rust/dev/src/making/readme/shown.rs`). The pictures that are there stay until somebody makes them anew.
- **Meets:** criterion 7 whole, for Party Quester.

## 5. Files, room and saving

### 5a. The kit's files

- **New:** `web/plugin-kit/src/files.ts` (`read`, `write`, `append`, `remove`, `list`), `examples/plugins/shopping-list.js`, the second example, with a table, settings and a file.
- **Changed:**
  - `web/plugin-kit/src/guard.ts`: bytes only when announced, the budget over 10 seconds, one at a time; files and their announcements are not counted among the 200 messages
  - `web/plugin-kit/src/node.ts`: writes in the plugin's folder itself, a new file first that then takes the old one's place
  - `rust/web/src/shut_in.rs`: names, lengths and the budget once more; a file takes its place only when it is whole
  - `web/library/src/reader/rust.ts`: hands the bytes over beside the text
- **At its end** a plugin has 2 seconds, and then the reader makes its last save (`web/library/src/reader/work.ts`).
- **Tests:** `web/plugin-kit/test/files.test.ts` (the same cases in the browser's form and in Node's), `tests/browser/plugin-files.test.mjs`: the files of criterion 5, the honest plugin with 200 small files among them; a worker ended in the middle of handing over 100 MB; two tabs.
- **After this step: Party Quester keeps its numbers in a file,** so that they are there again when the browser has ended the plugins' process (found in the review of 4d). They still go when the player leaves the quest, changes the character or stops LeafPeek.
- **Meets:** criterion 5 whole, criterion 18 but for the database, criterion 19.
- **As built** (31 December 2026), where it differs from the above:
  - The guard lies in `web/plugin-kit/src/shut-in/guard.ts`, and the budget in `allowed.ts`, which the guard and the reader both use. The core's part is `rust/web/src/shut_in/own_files.rs`.
  - The store of 120 MB is played for the guard's and the reader's check alone, with a clock of the test's own. LeafPeek's program takes no file above 1 MB before the database is there, so the whole way has to be measured in that item.
  - "Ended in the middle" is a plugin that announced 1 MB and was ended before the bytes came. A message of bytes itself arrives whole or not at all.
  - The two tabs are two readers in one page, each with a worker of its own, as in the other test of a data part that goes over.
  - `tests/plugin-files.json` holds the kit and the core to the same names, limits and answers.

### 5b. Room, and one store that is full

- **New:** `rust/host/src/plugins/room.rs`: the order of the spec's section 6 as one function: which file belongs to which of the four rows, what there is, and what may still be written.
- **Changed:**
  - `web/library/src/reader/keeping.ts`: the numbers of the four rows; holds back one store by itself and saves the rest; says which one
  - `web/library/src/reader/messages.ts`: `Keeping` names the store that is full
  - `web/library/src/pages/PluginPage.tsx` and `Banner.tsx`: the line that tells the player
  - `rust/web/src/shut_in.rs`: refuses with `no room`; tells the guard what is left
  - `rust/host/src/in_browser.rs`: no new picture of an item beyond its row
  - `docs/browser-reader.md`, `docs/design.md`
- **The same table in both languages:** `tests/room.json` holds made-up folders and what may be kept. `rust/host/tests/room.rs` and `web/library/test/reader/keeping.test.ts` both use it.
- **Tests in a real browser:** `tests/browser/room.test.mjs`: the folders of criterion 17, but for "not let in", which 7a brings.
- **Meets:** criterion 17 in part.
- **To heed** (from the review of 5a, 31 December 2026): each plugin may keep 200 files so far, so ten plugins together reach the 2,000 files at which nothing at all is saved any more. The order of who gives up room first has to count files as well as bytes, and has to be there before a player can load plugins.
- **As built** (31 December 2026), where it differs from the above:
  - The order stands in two functions, one for each language. `room.rs` judges one write, and `web/library/src/reader/room.ts` decides what a save holds back. The table's test for the page is `web/library/test/reader/room.test.ts`.
  - In a browser a plugin from a file has its folder at `loaded/<name>/data/` from now on, and not at `plugin-data/<name>/`. So its row follows from the path alone, and one that stands in never touches the own plugin's folder. No player has such a plugin yet. Its settings stay where they are until 7a.
  - A plugin's databases are held back together, and so is all that one plugin from a file has.
  - Row 2 has databases alone, by their names. The spec leaves open where a file of LeafPeek's own above 1 MB belongs that is none: it stays in row 4, whatever its size. Else a finished session could be lost once the list of sessions is that long (found in the review).
  - The guard does not refuse by itself, since its number can be old. It asks with the text alone, and hands the bytes over once it may.
  - Rows 1 and 2 have the same 180 MB, as the spec says. So plugins from files can take room, up to 50 MB, that the Market Analyzer's records would have had. **7a changed that.**

### 5c. One LeafPeek for each data folder, also on a disk without locks

- **Changed:** `rust/leafpeek/src/around.rs` (says whether the disk knows locks; today such a disk stops nobody), `rust/leafpeek/src/making.rs` (then no plugin starts that keeps data, and a line says why).
- **Which plugins keep data:** ours, by a list that goes with the field `own`; from 1b on, a package that asks for files or a database in its manifest.
- **Tests:** `rust/leafpeek/tests/run.rs`, with files that refuse a lock, and with a second start on the same folder.
- **The other half of the spec's sentence,** a database with a journal beside it, belongs to the kit's database (child item).
- **Meets:** criterion 22.

## 7. Loading, removing and standing in

### 7a. The core keeps, starts and removes plugins from files

- **New:** `rust/host/src/plugins/loaded.rs`: `loaded/<name>/` with `plugin.js`, `settings.yaml` and `data/`; what is new against the version before; the copy for a stand-in; "Go back".
- **New:** `rust/host/src/plugins/names_of_others.rs`: the one list of fields with other players' names, and the switch in its two positions. **The switch stands at "no" until the owner has answered,** since that position gives a plugin less.
- **To decide before this step:** what plugins from files may take from the room of the records. As 5b built it, by the spec's numbers, their files can stop the Market Analyzer's records up to 50 MB earlier. The player's own records come first.
- **First of all it asks `keepsPluginsApart`** (`web/library/src/reader/plugins/keeps-apart.ts`, there since 3a) whether this browser may load a stranger's plugin. In Safari it may not. It is asked before a file is taken, and before one that is kept is started, since a browser can change. The page then says why, and LeafPeek's own go on.
- **Changed:**
  - `rust/web/src/page.rs`: the calls `look_at_package`, `load`, `remove`, `go_back`
  - `rust/web/src/shut_in.rs`: a channel is tied to one place when it is made
  - `rust/host/src/plugins/room.rs`: whether it is let in, for its code, what it asks to keep, and the copy
  - `rust/host/src/plugins/portion.rs`: leaves out what the switch says
  - `rust/host/src/plugins/running.rs`: ours start first; `from` is `file` for these, by the field of O 4a
- **Two strangers with one title** must be told apart on the page and on the overlay. Today only a title of LeafPeek's own is guarded (found in the review of 4d).
- **Tests:** `rust/host/tests/loaded.rs`: criterion 12 with bytes compared, a save that comes after "Go back", names with `../`, a file that asks for more than before; `rust/host/tests/names_of_others.rs`: both positions of the switch.
- **Meets:** criteria 12 and 23.
- **As it was built** (31 December 2026), where it differs from the above:
  - The plugins are changed while LeafPeek runs. `Host::put`, `go_back` and `take_away` replace one plugin, with its settings, and leave the others alone.
  - The calls are `apart`, `plugins_from_files`, `go_back` and `remove_plugin`, and `page_plugin_file` for a file that is looked at or loaded, since that one takes bytes. The worker's part is `web/library/src/reader/plugins/loading.ts`, with the messages `plugins` in both directions. The functions of `BrowserReader` are left to 7b.
  - The tests with runs that save, go back and are removed are in `rust/web/src/shut_in/tests/loaded.rs`, where runs can be played. `rust/host/tests/loaded.rs` has those of files, names, room and copies.
  - The copy for a stand-in is made at its first start and not at loading, since LeafPeek's own still saves until then.
  - A plugin's settings and its own file count among the 200 files that those from files have together.
  - The manifest has no field for how much a plugin wants to keep. So each needs room for the 5 MB that it may have.
  - What a page hands over (`reader.hand`) does not reach a plugin from a file while the switch stands at "no": the official site hands Party Quester the names of the party. The spec now names this third way. **For the owner,** with the question of the switch.
    - The page learns it: `reader.hand(plugin, data, answered)` calls `answered` with null, "not running" or "names". The plugin's own log says it once.
    - A fourth way was looked for and none is open (the list stands in `names_of_others.rs`). One can come: once Party Quester keeps its numbers in a file, that file must hold nothing of the party that the page handed it, since a stand-in may get a copy.
- **Decided: what plugins from files may take from the room of the records.** Three rules were weighed:
  - **A, taken: nothing.** LeafPeek's own rows count LeafPeek's own files alone. Plugins from files have 50 MB and 200 files, and get nothing new once everything together would pass 180 MB or 1,800 files.
  - **B, not taken: the records keep 50 MB free for them.** It would refuse a plugin, or stop the records at 130 MB, while most of the room is free.
  - **C, not taken: the records push out what plugins from files have.** It would take from a player what was already kept.
  - **The price of A** is that a browser can hold more: 270 MB in 2,400 files in place of 220 in 2,200. That is also the limit of everything together, which holds by itself.
  - **Measured** in Chromium on the Mac on 31 December 2026 (`tests/browser/large-files.test.mjs`, with `LEAFPEEK_MEASURE=1`), with everything kept in two copies: 270 MB in 2,400 files open whole in 2.0 seconds, the program's loading included, and 220 MB in 2,200 files in 1.7. The program's memory is 287 MB then, against 234. One changed setting is saved in 10 ms with either.
  - **What stays true from 5b:** what one step changes in two files lies in one row, and an older store above its row is not cut, only not grown.
- **Mended after the review** (31 December 2026):
  - A copy is offered only while nothing of the stand-in is there. Before, an update could write over its settings and its last save.
  - Data that an earlier plugin left are named by its title, and have to be agreed to (`left_by`, and `data` in `new`). The title lies in `loaded/<name>/title` for as long as the data do.
  - A stand-in that LeafPeek turns off gives its place back, whatever the reason (spec, section 7).
  - What a page hands over while a stand-in runs is kept for LeafPeek's own, and the stand-in hears nothing of it.
  - The 45 seconds of rest belong to the name.
  - At most 200 settings, and at most 10,000 letters in a text among their defaults. A setting's description had its limit of 200 letters already. LeafPeek's own need far less. `tests/plugin-manifests.json` holds the core and the kit to the same numbers and words.
- **A stand-in's copy lies in the strangers' place too,** so it has to fit into the 5 MB of one plugin and the 50 MB of all. The records of most who have played for long are larger. They will meet the missing tick and the line that says why, and their stand-in for the Market Analyzer begins empty, also if the switch is turned to "yes".

### 7a+. A player soon reads that the browser starts no frame

A small step of its own beside 7a, found in the review of 4d. Built on 31 December 2026: see "As it was built" at its end.

**Before this step it took 83 seconds.** Until then the plugin's page is empty and the plugin counts as on. The time is LeafPeek's own patience (`web/library/src/reader/plugins/watch.ts`): after 3 seconds it starts new guards to compare with, five in a row, which get 3, 6, 12, 24 and 30 seconds. A slow computer must not count as an end.

**Measured on 31 December 2026,** in Chromium on the Mac, with the frame refused once by the page's policy and once by its own:

- The frame's `load` came within 2 ms of its making, also when it was refused.
- "ready" came with it only when the frame really ran, and then just after `load`. So `load` alone says nothing.
- When the page's policy refuses, the browser also reports `securitypolicyviolation` at that moment.

**What to build:**

1. The page tells the reader when a frame has loaded and when it has said "ready" (`frames.ts`, and the message to the reader).
2. When a frame has loaded and "ready" has not come after 5 looks that were on time, the plugin's page says: "The browser does not seem to start it. LeafPeek goes on trying." Late looks do not count.
3. The sentence goes when the frame answers. Nothing ends earlier than today, so a wrong guess costs one sentence for a moment.

**Open when this was planned:** Firefox, WebKit, and an extension that blocks frames. In each of them it had to be measured first whether `load` comes at all.

**As it was built** (31 December 2026), where it differs from the above:

- **`load` does not always come.** The table is in `docs/browser-reader.md`, "When a plugin goes wrong".
  - Firefox says `error` in its place when the page's policy refuses the frame. The page takes either for the same.
  - Firefox and WebKit say nothing when the connection breaks, and no browser does while the server does not answer.
- **So there is a second, longer count:** 15 looks on time without a word from the browser. Without it the player would read nothing for 83 seconds in those cases.
- **An answer of the guard counts as "ready" too,** should the page's word come later than that.
- **What the page shows when there is more to say:** the sentence takes the place of the words for the last end ("Party Quester stopped"). Once the plugin could not be loaded, the words for that stay while it is tried again, since they also say what the player can do.
- **A look that the sentence depends on is the reader's own,** the one that asks the guards. The page has no clock for it.
- **Tests:** `watch.test.ts`, `plugins.test.ts` and `work.test.ts` in `web/library/test/reader/`, `rust/web/src/shut_in/tests.rs`, `tests/browser/plugin-unstarted.test.mjs` in three browsers, and the last test of `tests/browser/party-quester-in-a-page.test.mjs`.
- **Still open:**
  - No real extension was tried, since none may be installed for it. In Chromium a request that the browser itself refuses gives `load`.
  - A frame that runs, but whose guard never answers, still takes 83 seconds. No browser was seen to do that.

### 7b. The library's functions and pages

- **Changed:**
  - `web/library/src/reader/reader.ts`, `index.ts`: `look at`, `load`, `load again`, `remove` and `go back` as functions
  - `web/library/src/pages/`: new `LoadPlugin.tsx` (the button, the list before loading, the two sentences) and `LoadedPlugins.tsx`; `PluginPage.tsx` (from a file, the time it takes, "Stopped, because…"), `routes.ts`, `navigation.tsx`
  - `web/local-app/reader/main.tsx`: switches it on for the small page
- **To show, from 7a:** `left_by` in the answer to a look, "LeafPeek keeps data of an earlier plugin with this name: <title>. This one would get them."
- **Before the switch for other players' names may ever stand at "yes":** what the player agreed to has to be kept, and compared at each start. It is not kept today. A plugin that names `player_shop` and was loaded at "no" was never asked about names, and would get them without a word after a turn to "yes".
- **A page of somebody else's** gets the functions, and the button only when it asks for it. So the official site shows nothing new until its own step.
- **Tests:** `web/library/test/pages/load-plugin.test.tsx`: each line of the list, only what is new at an update, the missing tick without room, the line on Party Quester's numbers. `npm run check:next`.
- **As it was built** (31 December 2026), where it differs from the above:
  - The functions are `reader.plugins` (`web/library/src/reader/plugins/from-files.ts`): `list`, `look`, `load`, `start`, `goBack`, `remove`, with `current` and `subscribe`. There is no "load again" among them: the page keeps the browser's handle of the file where it has one (Chrome and Edge), and looks at the file once more.
  - The page is `ManagePlugins.tsx`, with `LoadPlugin.tsx`, `useLoading.ts`, `plugin-words.ts` and `Stranger.tsx`, at `#/plugins`. It is there before a game is shared. An app has it only when it gives `App` the `plugins`.
  - **What was agreed to is kept** in `loaded/<name>/agreed` and compared at each start. One that would get more stays off, and a stand-in then leaves the place to LeafPeek's own. This is not only for the switch: a plugin that reads `all` gets more when LeafPeek learns a new panel.
  - **A new call `start_kept`** starts a kept plugin without its file: after such a question, after "go back", and after a stop.
  - **With the switch at "yes"** a plugin that never asked for names gets none, also not what a page hands over. One that stands in for LeafPeek's own is always asked about names then, since a copy or a page can bring it some. The switch itself was not touched, and both positions are tested.
  - **The time** is measured in `rust/web/src/shut_in.rs`, from a state to its drawing, as an average of ten.
  - **The title of a plugin in one file** was checked only for its length. It is now held to the same rule as one in a folder, in the core and in the kit.
  - The small page keeps its files now (`keep: "small-page"`), and says so when another tab has them or they are damaged.
  - The whole way in a real browser is `tests/browser/manage-plugins.test.mjs` (since 7c `load-plugin.test.mjs`). Left to 7c: two tabs there, a proof that no code ran before "Load", and the rest of criterion 17.
  - **Known, and left:** a copy of LeafPeek's own data that the player wanted, that failed at the first start, and that is refused since (too large, no room), is given up without a word by "Load its file again": the plugin then begins empty. LeafPeek's own data stay as they are.
  - **After two reviews of the step:**
    - "Do not load", "Keep it", "Cancel" and Escape do nothing once the loading or the removal goes on, since they would stop nothing.
    - The first file of a name is turned on when the player loads it, whatever its manifest says under `on`. An update stays as the player has it.
    - The question also names what every plugin gets and no manifest asks for: which of the game's windows are open, and where.
    - The time that a plugin takes stands only on the page of one from a file, so nothing changes for a page that does not ask for "Manage plugins".
    - LeafPeek's words for a fault can quote a manifest or hold what the plugin's code said. That part stands in marks on "Manage plugins", on the plugin's page, on its card in the Overview and in the notice that LeafPeek's own runs again.
    - "Load its file again" asks when the copy of LeafPeek's own data is still to be made, and is not there while LeafPeek's own has its place back. Then "Use this one again" starts the kept one, and a file that is chosen anew is asked about, with the sentence on whose place it takes.
    - A kept file that a newer LeafPeek refuses is explained as a refused file is, and has no "Start it".
    - In a window under 600 pixels the side bar stands above the page, on every page of the library. Beside it the page was up to 21 pixels wider than a window of 390.

### 7c. The whole in a real browser

- **New tests:** `tests/browser/load-plugin.test.mjs`: loading, removing, standing in and going back on the small page; no code has run before "Load"; two tabs; the rest of criterion 17. `tests/browser/plugin-goes-wrong.test.mjs`: criterion 4 once more with a file that was really loaded.
- **Documents:** the sync below.
- **Meets:** criteria 4, 13, 16, 17 and 19 whole.
- **As it was built** (31 December 2026), where it differs from the above:
  - `load-plugin.test.mjs` is the test of 7b under the plan's name, with more in it. There is no second one for the same way.
  - Criterion 17 is shown in `room.test.mjs`, which had its folders already. Its plugins are now loaded through `reader.plugins`, as the library's page does it, and no longer given to the reader at its start.
  - **Mended:** what a plugin logs, and an error in one of its functions, could be read nowhere in a browser, since a page shows no log and the log is not kept. The kit now writes each line into the browser's console too, with the plugin's name before it (`web/plugin-kit/src/shut-in/worker.ts`, tested in `shut-in.test.ts`).
  - `docs/plugins.md` has a new part, "Trying it in a browser". It was followed on the small page with two examples and a plugin written for it, in Chromium without a window, with a made-up picture in place of the game.

| Criterion | The tests that show it |
|---|---|
| 4 | `plugin-goes-wrong.test.mjs`, with plugins that are really loaded: "fills its memory, six times" (started again both from "Manage plugins" and from the plugin's own page), "ends that lie apart", and two with a stand-in that gives its place back. All the pauses and times: `rust/host/tests/blame.rs` |
| 13 | `load-plugin.test.mjs`, "the whole way": only what is new is asked at an update. Before "Load" the page has seen no start of the plugin and heard no sign of its code, by the time at which one of LeafPeek's own had drawn ten times, which is when one from a file would have started too. After "Load" the start is seen, and at the end the same file is run in the page on purpose, and its sign is heard |
| 16 | `tests/node/example-plugins.test.mjs` and `helpers-in-the-guide.test.mjs` run every example in JavaScript of `docs/plugins.md` |
| 17 | `room.test.mjs`: the greedy plugin beside 10 MB and 175 MB, and the folders with 199 MB and with 1,995 files, in both of which a plugin is not let in and the words say what is missing |
| 19 | `load-plugin.test.mjs`, "of two tabs": two real tabs. `plugin-files.test.mjs`: what a plugin saves at its very end is there for the next reader too |

  - **What these do not show:**
    - In `room.test.mjs` "the page is loaded anew" is a new reader in the same page, over what was saved. Whole visits with the browser started anew are in `load-plugin.test.mjs`, without the greedy plugin.
    - Beside more than 175 MB a plugin is no longer let in, since it needs 5 MB free. So the test loads it beside a little less, and lets the records grow after that.
    - In criterion 4 LeafPeek's own plugins are played by copies of the example, since only Party Quester is shut in so far. The child items have to repeat it with the real ones.
  - **Seen and left:** "Manage plugins" says "Runs." of every plugin that is on, also before a game is shared, when none has started yet.

## Documentation Sync

Written with the step that brings the change, and looked through once more at the end with the `documentation-sync` skill.

| Document | What | Step |
|---|---|---|
| `docs/plugins.md` [Public-Plugin-API] | the kit, the package, only what it reads, files and room, what ends a plugin, trying it in the browser and with Node. "In another language" stays, for development | 1a to 7c |
| `examples/` | `examples/plugins/` with a README of a few lines | 1a, 5a |
| `docs/displays.md` [Public-Display-API] | the reader's functions for plugins, the policy that a page needs for the frame | 3a, 7b |
| `docs/browser-reader.md` | the new files, their policy, the four rows of room | 3a, 5b |
| `docs/design.md` [Design-Decision] | where plugins run and what shuts them in; blame; room; what stays of `own`; a dated line in the review history | 2, 3, 5b |
| `docs/privacy.md` | what a plugin from a file can see and cannot do | 7c |
| `docs/compatibility.md` | browsers in which plugins are shut in, with what 4c found | 4c |
| `docs/for-developers.md` | the site's policy for one's own site | 3a |
| `docs/bundled-plugins.md` | Party Quester's place | 4d |
| `README.md` [Public-API] | one sentence on loading a plugin and one on writing one | 7c |
| `CONTRIBUTING.md`, `AGENTS.md` | `web/plugin-kit/`, `plugins/`, what is built and committed | 1a, 4a |
| `docs/screenshots/` | only if a picture shows a changed page | 7b |
| `docs/release-notes/upcoming/<this item>.md` [User-Visible] | one store that is full no longer stops the others; a plugin gets only what it reads; loading from a file on one's own page | 2, 5b, 7c |
| Not touched | `docs/recordings.md`, `docs/game-data.md`, `docs/items.md`, `docs/look.md` | |

**Records,** by the `capabilities-create` and `taxonomy-create` skills: `plugins/write-one` and the terms `plugin-kit`, `plugin-package`, `app/manifest` in 1b; `host/isolation`, `apps/reader-in-browser`, `shut-in-plugin`, `app`, `app/app-protocol` in 3c; `plugins/party-quester` in 4d; `plugins/load-from-file`, `host/manage-apps`, `apps/displays` in 7c. `official-web-app/plugin-pages` and the other two plugins' records go with their child items.

## Verification

What tests cannot check. Each result is a comment on this item.

| | Where | One sentence for the owner |
|---|---|---|
| Q1 | the site in a preview or locally, after 4d | Play a party quest with Party Quester on, and say whether its numbers and your party's are right. |
| Q2 | the same evening | Say whether reading or the overlay felt slower than before. |
| Q3 | the small page, after 7c | Load `examples/plugins/kill-counter.js`, and say whether the list before "Load" tells you in plain words what it may do. |
| Q4 | the small page, after 7c | Load a stand-in for Party Quester and go back to LeafPeek's own, and say whether everything is as it was. |

**By an agent:** Firefox and WebKit (4c); the gate on both computers (4b); the frames on Windows in Edge (3c); criterion 25 under load, on both computers (3c).

**No recording of the game is needed from the owner,** so there is no collection task. For criterion 25 somebody has to allow the browser to record a window, once on the Mac and once on Windows; any window will do.

## Every criterion of the spec

| Criterion | Step |
|---|---|
| 1, 2 | 3a, 4c |
| 3 | 3c |
| 4 | T1, 3c, 7c |
| 5 | T2, 3c, 5a |
| 6 | 1a, 3b |
| 7 | 4a and 4d; for each other plugin in its child item |
| 8 | child item "Nothing in the core knows LeafPeek's own plugins" |
| 9 | 2 |
| 10 | 1d, 4a; the rest in the child items of the Tracker, the Debugger, the database and the Market Analyzer |
| 11 | the folder: O R; opening it: the child items of the Tracker and the Market Analyzer |
| 12, 23 | 7a |
| 13 | 7a, 7c |
| 14 | 4b |
| 15 | every step |
| 16 | 1a, 7c |
| 17 | 5b, 7c |
| 18 | 5a; the database in its child item, the 15 seconds of an open shop in the Market Analyzer's |
| 19 | 5a, 7c |
| 20 | 3a, 4c |
| 21 | 3a |
| 22 | 5c |
| 24 | child item of the trial |
| 25 | 3c |

## The child items

Each has a request with what the spec says. None is planned yet. They lie beside this item and not inside its folder (`--flat`), because paths inside it would be too long for Windows.

| Spec's step | Child item | Waits for, in this item or elsewhere |
|---|---|---|
| 6 | `2026-12-29-trial-for-the-market-analyzer-sqlite-and-a-year-s-records-in-a-shut-in-plugin` | 4b |
| – | `2026-12-29-the-plugin-kit-has-a-database` | the trial, 5b |
| 8 | `2026-12-29-players-load-plugins-from-files-on-the-official-site` | 7c, the texts, the owner |
| 9 | `2026-12-29-the-progression-tracker-is-written-with-the-plugin-kit` | 4b, 5b, its new book |
| 10 | `2026-12-29-the-debugger-is-written-with-the-plugin-kit` | 4b, 4d, O 2 |
| 11 | `2026-12-29-the-market-analyzer-is-written-with-the-plugin-kit`, with a spec of its own | the trial, the database, its new books, O 2 |
| 12 | `2026-12-29-nothing-in-the-core-knows-leafpeek-s-own-plugins` | the three plugins |

**The Debugger's book holds old forms** (step 10): `text`, `box`, and rows without a type. The kit knows only the new ones. So its answers are compared after the core's own conversion: both the book's drawing and the kit's go through what the host does with a drawing before it passes it on (rust/types/src/ui/), and what comes out has to be equal. The book itself stays as it is.

**What is entered as a blocker** is only what has to be finished as a whole. An item that waits for a single step of this one or of the overlay's names that step in its request.

**This item is finished when its children are.** Criteria 7, 8, 10, 11, 18 and 24 are met only there.

**The database comes after the trial,** though the trial needs SQLite. The trial builds it as a throwaway, because its numbers decide how a store is saved.

## Risks that stay

- **The new rule for ends is tried only in part.** The growing pause and the left-out late look are new, and a page that really records was never tried. With only the plugins' process slowed down, 1 to 4 false ends in 10 minutes stayed unexplained. 3c writes down the reason of each, and is not accepted before that trial.
- **From 4d on our own plugins need a frame** in every browser that players use. Firefox and Safari have never been tried with LeafPeek. 4c finds out before a deployment.
- **The gate can fail.** Then the kit is there for others, and ours stay in Rust until the owner has decided.
- **The view can come up to 50 ms later** when a plugin is slow. The gate measures it.
- **Two versions of the helpers** have to stay equal until the last plugin has moved. `helpers.jsonl` holds them together.
- **The owner's answer on other players' names** is open. 7a builds both positions and begins with "no".
- **All plugins share a process in Chromium.** One from a file can still interrupt ours each time that the player starts it.
