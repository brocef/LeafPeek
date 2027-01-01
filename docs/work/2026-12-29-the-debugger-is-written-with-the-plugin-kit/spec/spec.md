# Spec: the Debugger is written with the plugin kit

"The parent" is `2026-12-29-leafpeek-s-own-plugins-are-written-with-the-same-kit-that-other-developers-get-apart-from-the-core-and-not`. File names and lines are those of `main` at f3eac636b.

## Capability changes

**Players see the same Debugger.** What it draws, when, and that it is off until somebody turns it on, all stay.

| Capability | What changes |
|---|---|
| `leafpeek.capabilities/tools/overlay` | Under `leafpeek run` the Debugger needs Node 24, as Party Quester does. Without it the plugin is off, and its page says why |
| `leafpeek.capabilities/plugins/write-one` | `RememberedShop` and `ShopSlots` can be copied |

No capability is new or goes, and no taxonomy term changes. The Debugger has no record of its own; `tools/overlay` tells of it.

## Problem

The Debugger is 1,984 lines of Rust (`rust/debugger/`) inside LeafPeek's program. Three things follow from that:

- It does not show that the kit is enough for a plugin that reads everything.
- The core names it: `rust/web/src/plugins.rs:18` and `:199`, `rust/leafpeek/src/own_plugins.rs:25` and `:120`.
- The parent's last item, "Nothing in the core knows LeafPeek's own plugins", waits for it.

**One thing in the request is otherwise in the code.** It says that the Debugger uses shapes that follow. It does not: no file in `rust/debugger/src` has `follows`. It is given each picture and draws the places anew. So nothing is needed for that, and the goals stay as they are.

## Goals

1. `plugins/debugger/`, in TypeScript, with the kit alone, and its built file `plugins/built/debugger.js`.
2. It answers every message of the answer book as the Rust version does, and every message of a second book that is recorded from the Rust version before that goes. The second one holds what the first lacks: pictures between two looks.
3. In a page it runs shut in, and under `leafpeek run` with Node.
4. The Rust version is gone, with what served it alone.

## Non-goals

- No new features, no other words, colours or places. A fault that is found is filed as an item of its own.
- `rust/books/debugger.jsonl` does not change.
- The field `own`, `driven/direct.rs` and the crate `plugin` stay. They go with the parent's last item.
- `TURNED_OFF_ONCE` (`rust/host/src/settings/mod.rs:21`) keeps the name `debugger`, since old settings files need it (the parent's criterion 8 allows it).
- Nothing in the overlay's connection, in `rust/windows` or in `web/library/src/share/` is touched.
- The Progression Tracker and the Market Analyzer stay in Rust here.

## Design

### 1. The comparison with the answer book

**What the book holds.** 1,676 messages in 387 runs: 25 events without an answer, and 1,651 drawings. Of these, 809 stand there as changes of the one before. **842 stand there only as a checksum of the old form.**

**So the book cannot be converted into the new forms:** a checksum cannot be turned into a drawing. The parent's plan (line 567) did not see this. The other way round works: a new drawing can be turned into the old form, and its checksum compared.

**What the core's conversion does** (`rust/types/src/ui/check/`):

| Old | New | Where |
|---|---|---|
| `box` with a colour | `outline`, with the tone of that colour | `shapes.rs:27` |
| `text` with `right` | `label` with `mark: none`, and `anchor: top-right` where `right` is true | `shapes.rs:105` |
| a row without a type | `row` with `pieces`, `mono: true`, `mark: none` | `parts.rs:117` |
| a colour that has a tone | that tone | `fields.rs:191` |

All five colours of the Debugger have a tone: `good`, `bad`, `remembered`, `info`, `unknown`.

**The decision: the plugin's answer is turned back into the old form, and the old book is played as it is.** `plugins/test/debugger-book.test.ts` has a small function that knows the three forms and the five tones. It compares the fields where the book has them, and the checksum where it has only that.

- **Tried for this spec, in JavaScript alone:** each of the 842 drawings that the book holds as a checksum, in the new forms, was turned back. All 842 checksums were the book's. The new forms came from the Rust version and the core's conversion, which takes all 1,651 drawings.
- **The function refuses what it does not know:** another field, another tone, another `mark` or `anchor`. So a drawing with something more in it cannot pass as the old one.
- **Rows on parts that do not read stay as they are.** The Debugger writes them with a type and `wrap` already today (`rust/debugger/src/lib.rs:91`), and so they stand in the book.
- **The kit's `playBook` compares by itself,** so it gets one parameter more: what is done with an answer before it is compared. It is marked as internal, as `textForChecksum` is, and is no part of what authors are told.
- **Where only a checksum stands,** a failure shows the plugin's drawing and not the expected one. The book of pictures between two looks plays the same runs and has every drawing whole, so it shows what is missing there. (Until step 6 the Rust version could tell it too, by `cargo dev debugger-book show <line>`.)
- **Weighed against it:** the first version of this spec had a second book with all answers in the new forms, and a comparison of the two books in Rust. It is not needed, and would be two things more that have to be right.

**A second book for the pictures between two looks.** The old one has no message `now` at all, so `between.rs` is not covered by it. `rust/books/debugger-pictures.jsonl.gz`, of the same format 1, with every answer whole and in the new forms, recorded while the Rust version still runs:

1. **The 387 runs of the old book as pictures and looks.** Every state comes first as a picture between (`now`, `look: false`), then as a look (`look: true`). A run's first state comes as a look alone.
2. **Runs in which the look lacks what the picture between had.** In the first kind both are the same state, so `laid_over` (`between.rs:54`) never has anything to do there. Here a picture between reads a value anew and the look after it does not: for the health, the EXP, an item in the inventory, a row of an NPC's shop and one of a player's shop. Each once before and once after the second in which it is still shown (`LASTS`). **Only the health and the EXP show `laid_over` itself.** In a list that the look did not read, every place is a mark, and marks go by looks alone, so the newer list changes nothing that is drawn. Those six runs hold exactly that: nothing of the newer list may appear. (Found while the book was made; the spec first expected all five to fail without `laid_over`.)
3. **The runs of `rust/debugger/tests/pictures_between.rs`,** and what the Debugger is told in the two tests of `rust/dev/tests/pace.rs` that look at its drawings (lines 77 and 418).
4. **The scene "the debugger"** of `rust/books/hidden.jsonl.gz`.

The first kind was made once for this spec with stand-in answers, together with the old runs: 0.8 MB packed.

**States with readers that LeafPeek does not have.** 149 messages in 35 runs name one, such as `somebodys_reader`. The core hands over no such thing to a plugin that says what it reads, and neither does the kit's function for tests when it knows the manifest (`portion` in `web/plugin-kit/src/stage.ts`). The Rust comparison gives them to the plugin whole (`rust/dev/src/small_plugins.rs`, `has_a_strange_name`). So by the sources the book is played without the manifest, and every run counts. By the built file these 35 runs are left out, and the test holds their number.

**Two places where JavaScript cannot tell 100.0 from 100.** `JSON.parse` makes 100 of both, and the Debugger writes "100.0%".

- **The percent of EXP** is always a fraction in the core. So the plugin writes ".0" behind a whole one. The answers have 88 of them.
- **`capture_resumed`** has the seconds of the pause, which the core makes as a fraction (`rust/engine/src/state.rs:234`). The plugin writes each number of this event with one decimal. No other event that it lists has a fraction.

The checksums take 100 and 100.0 for the same number, as tried above, so only these texts matter. With both, no answer should have to be named as different. If one is found that JavaScript cannot give, it is named with its line, as in the parent's section 13, and no general rule is made.

### 2. What the kit lacks

**One thing: a copy of `RememberedShop` and of `ShopSlots`.** From a picture between two looks the Debugger draws with a copy of what it remembers, so that a wrong picture leaves nothing behind (`rust/debugger/src/lib.rs`, `draw_now`: `self.seen.clone()`). In the kit both classes keep everything in private fields, so a plugin cannot copy them.

- **Both get `copy()`.** It gives another one that knows the same and goes its own way from then on. **What is one object inside stays one object in the copy:** `#now`, `#loose` and `#pages` can hold the same page (`remembered-shop.ts`), what belongs together is told by being the same object, and some of it is changed in place. This is a change for every author: a plugin with `every_picture` needs it as soon as it shows a shop. `docs/plugins.md` and the types tell of it.
- **Ruled out:** a second memory that is fed with every picture (it would remember what only a picture between showed), and keeping all states since a look (it would have to begin at the shop's opening).

**What was looked at and is there:**

| Needed | Where |
|---|---|
| Every picture | `every_picture` in the manifest, for anybody (`package.rs:316`). The message `now` reaches `draw`, with `state.look` |
| Every panel | `reads: all` |
| Off at first | `on: false` in the manifest |
| Groups | `when` |
| "I tell what does not read" | `explains`, which takes the entries of `state.unread` as they are |
| Lists under the mouse | `helpers.covered.remember`, which gives a new memory and changes none |
| Rows' places, the event of the world, equal names | `shopWindow`, `whereaboutsInWords`, `sameName` |

**What is the Debugger's own and stays so:** how wide each letter is, where a line has room, the words for each code, and numbers written as Python writes them. Rounding goes to the even neighbour there, which `toFixed` does not do.

### 3. What a picture costs

**Measured on 31 December 2026** on the Windows PC (16 threads), in Node 24, which has the same kind of engine as Chrome. The state has 480 parts that do not read, 44,591 letters. The drawing is the book's largest: 609 shapes and 24 rows, of which 480 parts are told in `explains`.

| | Median | 95 of 100 | 99 of 100 |
|---|---|---|---|
| The kit's part: reading the state, looking at the drawing, writing it | 1.1 ms | 1.4 ms | 1.7 ms |
| The same for a small state | 0.02 ms | 0.02 ms | 0.03 ms |

- **In Rust the slowest state of the book is another one:** 4.8 ms with one single unread part. A long line is made shorter letter by letter, and its width is counted anew each time (`fitting` in `unread.rs`). **So the TypeScript version searches by halves.** Tried on one line of 480 letters in 300 widths: the same cut each time, 0.03 ms in place of 2.3.

**The plugin's own part, in a real browser.** Measured on 31 December 2026: Edge 159 without a window, the same PC (AMD Ryzen 7 9800X3D), the kit as it is, and a plugin that is thrown away again. It draws the boxes and the parts that do not read, and nothing else. Its drawings for both states were exactly the book's. It ran shut in, as a plugin does, but without LeafPeek's reader beside it. 5 states a second, 200 for each run after 30 to warm up. The time is from a message's arrival in the worker until all is done, so **the kit's part is in it**.

| State | Other plugins on | Middle | 95 of 100 | 99 of 100 | Longest |
|---|---|---|---|---|---|
| 480 unread parts, three runs | none | 3.4 to 3.5 ms | 4.8 to 5.0 ms | 6.8 to 8.1 ms | 9.2 ms |
| The same, one run | 3 copies of itself, each with the same state | 4.2 ms | 5.3 ms | 8.6 ms | 8.7 ms |
| One unread part with a long line, three runs | none | 0.4 ms | 0.8 to 0.9 ms | 1.4 to 1.6 ms | 2.1 ms |
| The same, one run | 3 copies of itself | 0.5 ms | 0.8 ms | 1.2 ms | 2.0 ms |
| 480 unread parts, with the drawing ready beforehand | none | 1.7 ms | 2.4 ms | 3.0 ms | 4.1 ms |
| 480 unread parts, all worked out twice | none | 5.1 ms | 6.8 ms | 10.2 ms | 12.1 ms |

- **About half is the kit's:** reading the state, looking at the drawing, writing it.
- **The last row stands for a look right after a picture between,** when the Debugger has to work out a second drawing.
- **The first message of a run** took 12 to 17 ms for the heavy state, since nothing is warm yet.
- **What is not in these numbers:** the inventory, the shops and the memory of them. The heavy state has none. Step 4 of the plan measures the finished plugin.
- **The core's look at the drawing** took 0.7 ms in Rust on the computer itself. It is done today as well, for a plugin inside the program.

**The limits.** The parent's 5 ms at 95 of 100 holds for the recorded evenings. For the heaviest state, with 480 unread parts, this item sets 10 ms at 95 of 100 in the plugin's worker, **with the kit's part in it, and with every other plugin that LeafPeek has turned on.** The same limit holds for the state with one long line. Measured are 5.3 and 0.9 ms. This PC is a quick one; the view waits for 50 ms at most, so there is room on a computer that is several times as slow.

**Can one drawing pass the size that the guard takes?** No. The guard takes 1,000,000 letters in one text (`web/library/src/reader/plugins/allowed.ts`, `LONGEST`), and the core as many bytes.

- The largest of the book has 63,081 letters as the kit writes it, and 77,281 as the core does, with a space behind each comma and colon.
- The Debugger stops by itself at 400 outlines and 9,000 letters of lines on unread parts (`MOST_DRAWN`, `MOST_LETTERS` in `unread.rs`).
- The core refuses more than 2,000 shapes, 1,500 entries and 20,000 letters in any drawing. A shape of the Debugger has some 150 letters beside its text and a row some 120. So a drawing that the core takes stays near 500,000, and one that is larger is refused by the core for its number and not by the guard.

**The pace:** a browser asks 5 times a second. The guard leaves room for 26 drawings a second beside a full log, and for 2.4 million letters of them (`allowed.ts:30` to `:33`). The heaviest state needs 400,000.

**Memory:** the Debugger asks for the item table, as Party Quester does: a row of a player's shop that the mouse covers is forgotten when the description names another item there, and a name that no item has can be misread. (Until 31 December 2026 this said that it asks for no table. That was wrong, and the two books did not show it; the second one has runs for it now.) So its memory is measured with the table. It uses it only while it is on.

### 4. What changes over, and what goes

**In a page** the Debugger is a file beside Party Quester's, `own-debugger.js`, by one more name in `OWN` (`web/library/src/reader/plugins/own.ts`). It is fetched with the others at the start. A frame is made only when the player turns it on.

**Under `leafpeek run`** it is one more entry of `WITH_THE_KIT` (`own_plugins.rs:33`).

**What goes:** `rust/debugger/`, `leafpeek/plugins/debugger/`, the package in `Cargo.toml` of `rust`, `rust/dev`, `rust/leafpeek` and `rust/web`, `"debugger"` in the site's list of Rust packages (`official-web-app/shared/feedback.ts:41`, held by a test to the folders that exist).

**Where the core names it, and what is left there:**

| Place | After |
|---|---|
| `rust/web/src/plugins.rs:18`, `:199`, and the tests at `:219` and `:246` | gone; the tests take the Market Analyzer, or a made-up manifest with `every_picture` |
| `rust/web/src/page.rs:458` | the test's list without it |
| `rust/leafpeek/src/own_plugins.rs:25`, `:120`, `:195` | one line in `WITH_THE_KIT` |
| `rust/host/src/settings/mod.rs:21` | stays, for old settings files |
| `rust/host/tests/` | stay: made-up plugins that only carry the name |
| `rust/web/src/shut_in/tests.rs:918`, `tests/loaded.rs:301`, `:579`, `:932` | they use the one inside the program: they take the Market Analyzer, or hand the Debugger over as a file as Party Quester |
| `rust/dev/src/through_overlay.rs:35` (`Way::new`) and `rust/web/src/plugins.rs:110` (`as_it_gets`) | both know only what is in the program. `Way` takes all of LeafPeek's own plugins (`own_manifests`); no Rust comparison asks `as_it_gets` for the Debugger any more |

**Tests that use it as "some plugin".** These use the Debugger because it reads everything, wants every picture or is off at first. They must go on, and none of them may lose what it looks for:

| Test | Instead |
|---|---|
| `rust/dev/tests/hosted`, `pace.rs`, `pictures_between.rs` with `made.rs` | a stand-in in the tests, in Rust: reads everything, wants every picture, draws an outline at each area and each row, and the values as text. What `pace.rs` says of the Debugger itself is in the second book |
| `rust/dev/src/on_and_off.rs` | the same stand-in |
| `rust/leafpeek/tests/closing.rs`, `run.rs` | the Progression Tracker, turned off in the settings first where the test needs that |
| `rust/dev/src/hidden.rs` | takes the scene's drawing from the new book |
| `rust/dev/tests/repository/debugger.rs`, which finds a new reader that the Debugger does not know | a test in `plugins/test/`, by the kit's list of readers (`PANELS_OF_READERS`, written from the core) |

### 5. The stranger's copy

The parent's third test loads the built file under another name and compares the drawings. A plugin from a file does not get other players' names (`names_of_others.rs`): a shop's seller and title are missing, and the window "Character Info" is not told. So for the Debugger:

**What is the same:** an inventory, an NPC's shop, a description, and another player's shop of which every row is in sight, but for its first line in the card. The test compares these drawings whole.

**What differs, each with a check of its own:**

| Difference | Why |
|---|---|
| The card's line on the shop says "? by ?" in place of title and seller | both are missing (`items.rs`, `player_shop`) |
| The player's own shop is "player shop" in place of "your shop", and its line, outlines and rows are green in place of blue | without the seller nobody knows whose it is (`items.rs:186`) |
| Rows of a player's shop that the mouse covers are not remembered: they are red and "covered", with no violet and no age | neither title nor seller says that it is the same shop (`remembered-shop.ts`, `#sameShop`) |
| When one player's shop follows another without a picture between them, the rows can have the numbers of the first one's pages for a while | nothing says that it is another shop (`shop-slots.ts:142`) |
| Parts of the window "Character Info" that do not read are not listed | they are left out of the state (`names_of_others.rs`, `keep_out_of_a_state`) |

This is no loss for a player: LeafPeek's own Debugger gets everything. It holds for a copy from a file alone.

### 6. Beside the Progression Tracker

Another agent plans the same for it. **Both touch these files:**

- **One line or one entry each:** `own.ts`, `own_plugins.rs`, `rust/web/src/plugins.rs`, `rust/web/src/page.rs`, the four `Cargo.toml` with `Cargo.lock`, `rust/dev/src/plugin_program.rs`, `rust/dev/src/testing.rs`, `rust/dev/src/replay_live.rs`, `rust/dev/src/main.rs`, `official-web-app/shared/feedback.ts`, `tests/browser/built-as-a-strangers.test.mjs`.
- **More than a line:** `rust/dev/src/on_and_off.rs` (plays both together), `rust/dev/tests/hosted/mod.rs`, `rust/dev/tests/pace.rs`, `rust/dev/tests/what_they_read.rs`, `rust/dev/tests/pictures_between/made.rs`, `rust/leafpeek/tests/run.rs` and `closing.rs`, `rust/web/src/shut_in/tests.rs` with `tests/loaded.rs`, `rust/dev/src/through_overlay.rs`, `tests/browser/as-python.test.mjs`, `tests/browser/party-quester-in-a-page.test.mjs`, `tests/browser/measure/gate.mjs`.
- **Made anew by a command, so never merged by hand:** `web/library/reader/worker.js`, `leafpeek/host/web/app/`, `plugins/built/`, `web/plugin-kit/built/`.
- **Documents:** `docs/design.md`, `docs/plugins.md`, `docs/browser-reader.md`, `docs/bundled-plugins.md`, `CONTRIBUTING.md`, `README.md`.

**The Tracker cannot be the stand-in in `closing.rs` and `run.rs` once it has moved.** Whoever comes second takes the Market Analyzer there.

### 7. Files that only carry the name

`git grep -il debugger` was gone through. What the tables above and the plan do not name are made-up plugins with that name in tests, examples, old release notes, recorded views and comments on the past. They stay as they are.

## Acceptance criteria

1. `npm test` plays every run of `rust/books/debugger.jsonl` with `plugins/debugger/` by its sources, each answer turned back into the old form, and no answer differs: 1,676 messages in 387 runs. By the built file the same holds without the 35 runs of section 1, whose number the test checks. Any answer that is named as different has its line and its reason in a file beside the test.
2. The function that turns back refuses an unknown field, tone, `mark` and `anchor`: each is tried in a test.
3. `git diff f3eac636b -- rust/books/debugger.jsonl` is empty.
4. `npm test` plays every run of `rust/books/debugger-pictures.jsonl.gz` in the same two ways, and no answer differs. It holds at least 1,650 messages with `look: true` and at least 1,200 with `look: false`, and has at most 1.5 MB. With `laid_over` left out of the plugin the runs of its second part for the health and the EXP fail. With a newer value drawn as if the look had read it, all ten runs of that part fail.
5. Twenty faults, planted in `plugins/debugger/` one at a time, are each noticed by `npm test`: at least two in each of its files that decide something. The list with what noticed each stands in the implement notes.
6. The parent's three tests hold for the Debugger: it imports from itself and the kit alone; `fetch` and `document` are unknown there; and in a real browser a copy of its built file under another name draws the same where section 5 says so, and differs as its table says, each row by itself. The first two fail when a line that breaks them is put in.
7. `rust/host/tests/only_what_it_reads.rs` passes unchanged, and `tests/browser/` shows it with the real one: while the Debugger and the Market Analyzer are on, the state of a plugin with `reads: []` names nothing but the status bar, the map, the world and the channel.
8. In a real browser: the Debugger is off at the first start and no frame is made for it; after Run on its page its drawing holds what the picture shows; after a new load it is still on; turned off, its frame is gone.
9. `leafpeek run` starts it with Node, it gets `now` for each picture, and without Node 24 it is off and its page says why.
10. `RememberedShop.copy()` and `ShopSlots.copy()`: for every run of `rust/books/helpers.jsonl` that asks these two, a copy made in the middle answers the rest as the original does, and what the copy is told changes nothing in the original.
11. Measured in Chrome or Edge with the gate's script, and written into this item with computer and date: 5 ms at 95 of 100 for the plugin's own time over recorded evenings; 10 ms at 95 of 100 for the state with 480 unread parts and for the one with one long line, the kit's part in it and all of LeafPeek's other plugins on; 45 MB in the middle of a run. To the reader's own work at most 2 ms are added for each picture at 95 of 100, against the Rust version, and so before that goes.
12. `rust/debugger/` and `leafpeek/plugins/debugger/` are gone. `git grep -n debugger rust/host/src rust/web/src ':!*tests*'` gives `TURNED_OFF_ONCE` and doc comments alone.
13. No test is gone without its successor: the implement notes have a table of every test in `rust/debugger` and of every test in section 4's table, with what looks for the same now.
14. `packages.json`, `package-lock.json` and `rust/approved.toml` name no new package from outside.
15. The project's full run, `npm test`, the browser suite, the site's tests, `check-rules rust/` and `tcw validate` pass on Windows and on the Mac.

**What was run today against the code:** the counts of section 1; the 842 checksums of criterion 1, with the Rust version's drawings; the numbers of section 3; and that `git grep` of criterion 12 finds `plugins.rs` and `page.rs` besides. The others need what is built here.

## Risks

- **The second book can carry a fault of the Rust version.** That is meant: the new version has to do the same. It is tied to nothing older, so the number of its looks and pictures is checked, and planted faults show that it notices something.
- **Sums of fractions.** Python, and so the Rust version, adds widths in a way that loses less than `+`. A line that just fits could be cut elsewhere with plain sums. The same way of adding is written in TypeScript, and the book decides.
- **The Debugger is slower in JavaScript than thought.** Criterion 11 is measured before the Rust version goes. If a limit fails, the numbers go to the owner and the Rust version stays.
- **Python's way of writing lists and texts** is needed for the events' data. Only what the listed events can hold is written, and the book has odd cases.
- **Two plugins move at once.** Section 6 names the files. The change-over of one should be merged before that of the other begins.
- **The plugins share one process in Chromium.** When another plugin fills it, the Debugger ends too and comes back without its last five events and what it remembered. Inside the program only LeafPeek's own end did that. Party Quester has the same.
