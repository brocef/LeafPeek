# Plan: the prices stand beside the window "To sell" from a browser too

Paths are in `rust/` unless they begin with `docs/`, `tasks/` or `web/`. The numbers come from `resources/measures.md`, where the trial is described.

Every new test is seen to fail first. The **planted faults** of a step are put into the finished code for a moment, to see that a test fails. After each step the near tests: `cargo dev test leafpeek-reader`, `leafpeek-market`. All of steps 1 to 6 can be built without the owner.

**First of all the time** of the hand's search in a web page, with the trial's code, since it decides whether the way holds. If a limit of criterion 11 is missed there, stop and report.

## 1. What both items share: pictures as a browser sends them, and every near place

- Create `picture/src/sent.rs`, and name it in `picture/src/lib.rs`: a function that takes a picture in the game's colours at normal size, the sender (Windows or Mac) and the start (row, column), and gives the doubled picture as Chrome's share gives it. Its two ways are written in `resources/measures.md`, "Made ones". It makes the video's bytes and has `picture::video` turn them back, smoothed.
- It is used by tests alone, and says so. `as_sent` stays as it is: the program uses it, and it gives a halved picture.
- Test there: a picture of one colour comes back within 2 in each channel, but for colours that the narrower range of the video cannot hold; a sharp edge has the brightness of both sides exactly within 1.

The item on "Character Info" (`2026-12-29-the-browser-takes-a-seller-s-whole-name-...`) needs the same file. Whichever is built first makes it.

- `picture/src/find.rs`: a function that gives every near place, from top to bottom, with those that overlap as the best one of them. It says it apart when it gave up because too many places were left. Tests there: none, one, two apart, two that overlap, and a picture full of near colours.

**Planted faults:** give the best place alone; take giving up for none.

**Done when** both tests pass.

## 2. The window

- `reader/src/to_sell.rs`: the search and the comparison of the words, near in a browser's pictures. The limits stand beside the others as constants, each with what was measured.
- `reader/tests/to_sell.rs`: `it_is_not_looked_for_in_a_browser_s_picture` goes. In its place criterion 1 with drawn windows in all eight ways, and criterion 2 over the stored pictures (`LEAFPEEK_DATA`, asked for).

- `reader/src/player_shop.rs`: a function that says whether a shop is another player's, by BUY ITEM or SELLER INFO. In a browser's picture the window is not looked for there. A test with each button.

**Planted faults:** compare the words by the mean, so that the wrong ones fit; take the first of two windows; look for the window in another player's shop.

**Done when** criteria 1 and 2 hold.

## 3. The item's place in a description

**Built and merged by itself,** on the branch `next-item-place`, since it mends LeafPeek's own capture. This item takes it from main.

- `reader/src/descriptions/mod.rs`: a function that gives the corner of the box farthest left, by its own dot. The panel's place stays the smallest column and row.
- `reader/src/dragged_item.rs`: `described` uses it. In step 4 `at_description` uses it too.
- `reader/tests/dragged_item.rs`: two boxes side by side, the hovered one with a maker's line and the other without, and the other way round (criterion 8, the game's own pictures).

**Planted fault:** the highest row of the two.

**Done when** both ways round pass, and the tests on the three recordings answer as before.

## 4. The dragged item

- `types/src/dragged_item.rs`: the fields `near` and `at_description`. A value without them, as in the stored books, reads as false and as nothing.
- `reader/src/dragged_item.rs`:
  - the fit by brightness alone, the pixels left out, and the corners, as the spec says;
  - the description's picture through `picture::colours::as_sent`, its column by the sum of squares;
  - the open tab and an empty slot asked as a browser's picture (lines 98 and 182);
  - the hand looked for as the spec's section "Time" says, for which `reader/src/pointer.rs` gets a search for the closed form alone (over the whole picture, corrected while building);
  - nothing looked for in another player's shop;
  - `at_description` by `hovered_points`, for which `reader/src/descriptions/edge.rs` lends its distance `HAND_OFF`.
- `reader/src/descriptions/edge.rs`: `mouse` goes on giving nothing in a browser.
- `reader/tests/dragged_item.rs`: criterion 3; criterion 8 in a browser's pictures; the test that nothing is read from a browser goes.
- `web/plugin-kit/src/values.ts`, `web/plugin-kit/src/fields.ts`: the two fields. `dev/src/kit_states.rs` gets them too, and `cargo dev kit-states` writes `web/plugin-kit/test/answers/states.ts` anew. Then `npm run build:kit`.
- `dev/tests/pace.rs`, `dev/src/played/`: only where they build the value field by field and no longer compile. **No line of Python's books changes.** *Corrected while building:* `market-played.jsonl.gz` is not Python's. It holds what the host sends now, so it is written anew with the two fields, and has a browser's drags besides. In two comparisons with Python (`dev/src/engine.rs`, `tests/browser/as-python.test.mjs`) a picture from a browser shows the inventory beside a shop, and what is now read there is taken out by name. `dev/src/newer.rs` takes `dragged_item` out as a whole already.

**Planted faults:** ask single channels too, with a limit of 40; count a slot with a covered corner as ruled out; one place in place of four; look for the hand in the inventory alone during a drag; take an open hand for a closed one.

**Done when** criteria 3 and 8 hold, and `cargo build -p leafpeek-web --target wasm32-unknown-unknown` passes.

## 5. The rule

- `market/src/to_sell.rs`:
  - `same_item` is told whether the pictures are near, and then compares the mean difference in brightness and the mean of each channel;
  - in near pictures the item is known only where the note is `sure`, so at the edge by two pictures in a row;
  - a closed hand with a description in sight ends the item of an open window, in both kinds of pictures;
  - `elsewhere` is false too where `at_description` is true, and at the picture's edge where one hand is known.
- Its own tests: criterion 12, the two vials at the edge, and the made sequences a second time with near pictures.
- `market/tests/to_sell.rs`: criterion 5. The owner's learned pictures (`items/` in the data folder) are read only, and that part is left out where they are missing.
- `market/tests/to_sell_recordings.rs`: the recordings sent in the eight ways (criteria 4 and 6), and the real pictures with their times 0.25 seconds apart (criterion 7). The names that the shop had more afterwards are item names, so they may stand in the test.
- `market/tests/to_sell_lines.rs`: criterion 10.
- `market/src/analyzer/shop.rs:178`: the comment that says the window is not looked for in a browser.

**Planted faults:** leave out the channels; let one picture at the edge count; end the item only by a slot that fits; take every description as standing where the hand is; keep the note over 1 second.

**Done when** criteria 4 to 7, 9, 10 and 12 hold.

## 6. Time

- Measure in the reader built for the web, in a browser without a window, over the 160 and the 334 real pictures, with and without the two readers, in the lane for measurements. Nothing of that is committed but the numbers: they go into `resources/measures.md` and `docs/design.md`.

**Done when** criterion 11 holds. **If it does not,** stop and report the numbers.

## 7. Documentation

- `docs/design.md`, 6.5: the window and the dragged item from a browser, with the numbers; "Not from a browser" goes in both. The item's row in a description.
- `docs/compatibility.md`: the two rows on "To sell" under Chrome. Windows: "Supported", with the counts of the stored pictures and that no drag was followed in play. Mac: "Untested". The sentence on `dragged_item` in the list for a Mac stays.
- `docs/plugins.md`, the list of values: `near` and `at_description`.
- `docs/bundled-plugins.md`, Market Analyzer: the lines come from a browser too, at double size. At 4 pictures a second nearly each time, at 2 about every second time or less.
- `docs/release-notes/upcoming/<this item>.md`: New, for players, with the same words on pictures a second; Fixed, an item's prices beside the next item's window; "For plugin authors", the two fields. The item's place has its own note.
- `docs/capabilities/plugins/market-analyzer`, `reading/player-shops`, `reading/inventory`: by `tcw capabilities procedure create`.
- Not touched, with the reason: `docs/privacy.md`, since the same is read as before and nothing more is kept; `README.md`, which names the lines already; `AGENTS.md`, `CONTRIBUTING.md`, `docs/recordings.md`, `docs/items.md`, `docs/game-data.md`, `docs/displays.md`, `docs/for-developers.md` and the screenshots, since nothing in them changes.

## 8. The checks before the merge

`cargo fmt --all --check`, `cargo clippy --workspace --all-targets`, `cargo run -q -p leafpeek -- check-rules .`, `cargo dev test`, the build for the web, `npm run build:reader-page`, `npm test`, `npm run test:browser`, `tcw validate`. The same on Windows.

## The owner's part

**A collection task,** `tasks/to-sell-browser-mac.yaml`, added with this plan: a drag from Chrome on the Mac. Nothing waits for it. When it is in:

- both windows' readers are run on its pictures, and the numbers go into `resources/measures.md`;
- if they read: "Supported" for the Mac in `docs/compatibility.md`, and the task goes;
- if they do not: an item of its own, with those pictures.

**No task for Windows.** The 49 stored pictures are enough for the readers. What they cannot show, a drag at the pace of play, is steps 1 to 4 of the QA plan.

## Verification

What no test can show:

- **A drag as it really comes,** at 2 and at 4 pictures a second: the QA plan, on Windows, with the site or the local page and the overlay.
- **The time on a slower computer:** the page's own line for each minute, during that QA round. Its looks a second must not fall below what they were without a shop open.

## Which step shows which criterion

| Criterion | Step |
|---|---|
| 1, 2 | 2 |
| 3, 8 | 3 and 4 |
| 4, 5, 6, 7, 9, 10, 12 | 5 |
| 11 | 6 |
