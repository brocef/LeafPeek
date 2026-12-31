# Plan: the prices stand beside the window "To sell" from a browser too

Paths are in `rust/` unless they begin with `docs/`, `tasks/` or `web/`. The numbers come from `resources/measures.md`, where the trial is described.

Every new test is seen to fail first. The **planted faults** of a step are put into the finished code for a moment, to see that a test fails. After each step the near tests: `cargo dev test leafpeek-reader`, `leafpeek-market`. All of steps 1 to 6 can be built without the owner.

## 1. Pictures as a browser sends them, for tests

- Create `picture/src/sent.rs`, and name it in `picture/src/lib.rs`: a function that takes a picture in the game's colours at normal size, the sender (Windows or Mac) and the start (row, column), and gives the doubled picture as Chrome's share gives it. Its two ways are written in `resources/measures.md`, "Made ones". It makes the video's bytes and has `picture::video` turn them back, smoothed.
- It is used by tests alone, and says so. `as_sent` stays as it is: the program uses it, and it gives a halved picture.
- Test there: a picture of one colour comes back within 2 in each channel, but for colours that the narrower range of the video cannot hold; a sharp edge has the brightness of both sides exactly within 1.

The item on "Character Info" (`2026-12-29-the-browser-takes-a-seller-s-whole-name-...`) needs the same file. Whichever is built first makes it.

**Done when** its test passes.

## 2. The window

- `reader/src/to_sell.rs`: the search and the comparison of the words, near in a browser's pictures. The limits stand beside the others as constants, each with what was measured.
- `reader/tests/to_sell.rs`: `it_is_not_looked_for_in_a_browser_s_picture` goes. In its place criterion 1 with drawn windows in all eight ways, and criterion 2 over the stored pictures (`LEAFPEEK_DATA`, asked for).

**Planted faults:** compare the words by the mean, so that the wrong ones fit; take the first of two windows.

**Done when** criteria 1 and 2 hold.

## 3. The item's place in a description

Apart, since it changes what LeafPeek's own capture reads.

- `reader/src/descriptions/mod.rs`: a function that gives the corner of the box farthest left, by its own dot. The panel's place stays the smallest column and row.
- `reader/src/dragged_item.rs`: `described` uses it.
- `reader/tests/dragged_item.rs`: two boxes side by side, the hovered one with a maker's line and the other without, and the other way round (criterion 8, the game's own pictures).

**Planted fault:** the highest row of the two.

**Done when** that test passes, and the tests on the three recordings answer as before.

## 4. The dragged item

- `types/src/dragged_item.rs`: the fields `near` and `at_description`. A value without them, as in the stored books, reads as false and as nothing.
- `reader/src/dragged_item.rs`:
  - the fit by brightness alone, the pixels left out, and the corners, as the spec says;
  - the description's picture through `picture::colours::as_sent`, its column by the sum of squares;
  - the hand looked for in the inventory with a description open, else in the rectangle round shop and inventory;
  - `at_description` by `hovered_points`, for which `reader/src/descriptions/edge.rs` lends its distance `HAND_OFF`.
- `reader/src/descriptions/edge.rs`: `mouse` goes on giving nothing in a browser.
- `reader/tests/dragged_item.rs`: criterion 3; criterion 8 in a browser's pictures; the test that nothing is read from a browser goes.
- `web/plugin-kit/src/values.ts`, `web/plugin-kit/src/fields.ts`: the two fields. `dev/src/kit_states.rs` gets them too, and `cargo dev kit-states` writes `web/plugin-kit/test/answers/states.ts` anew. Then `npm run build:kit`.
- `dev/tests/pace.rs`, `dev/src/played/`: only where they build the value field by field and no longer compile. **No line of a book changes.** `dev/src/newer.rs` takes `dragged_item` out as a whole already.

**Planted faults:** ask single channels too, with a limit of 40; count a slot with a covered corner as ruled out; one place in place of four; look for the hand in the inventory alone during a drag.

**Done when** criteria 3 and 8 hold, and `cargo build -p leafpeek-web --target wasm32-unknown-unknown` passes.

## 5. The rule

- `market/src/to_sell.rs`:
  - `same_item` is told whether the pictures are near, and then compares the mean difference in brightness;
  - `elsewhere` is false too where `at_description` is true, and at the picture's edge where one hand is known.
- `market/tests/to_sell.rs`: criterion 5. The made sequences run a second time with near pictures.
- `market/tests/to_sell_recordings.rs`: the recordings sent in the eight ways (criteria 4 and 6), and the real pictures with their times 0.25 seconds apart (criterion 7). The names that the shop had more afterwards are item names, so they may stand in the test.
- `market/tests/to_sell_lines.rs`: criterion 10.
- `market/src/analyzer/shop.rs:178`: the comment that says the window is not looked for in a browser.

**Planted faults:** compare the largest difference; take every description as standing where the hand is; keep the note over 1 second.

**Done when** criteria 4 to 7, 9 and 10 hold.

## 6. Time

- `reader/tests/dragged_item.rs`: a measuring, asked for, of the 160 real pictures with and without the two readers.
- Run it alone, through the lock for measurements. Then the same pictures in the built reader page, `npm run test:browser`'s way, and write both numbers into `docs/design.md`.

**Done when** criterion 11 holds. **If it does not:** back to the spec, since the way out would be to look at fewer pictures, which changes what a player sees. **In WebAssembly** there is no limit yet. Over 60 ms in half of the pictures would take a quarter of the time between two pictures at 4 a second: then stop and report.

## 7. Documentation

- `docs/design.md`, 6.5: the window and the dragged item from a browser, with the numbers; "Not from a browser" goes in both. The item's row in a description.
- `docs/compatibility.md`: the two rows on "To sell" under Chrome. Windows: "Supported", with the counts of the stored pictures and that no drag was followed in play. Mac: "Untested". The sentence on `dragged_item` in the list for a Mac stays.
- `docs/plugins.md`, the list of values: `near` and `at_description`.
- `docs/bundled-plugins.md`, Market Analyzer: the lines come from a browser too, at double size and 2 pictures a second or more.
- `docs/release-notes/upcoming/<this item>.md`: New, for players; "For plugin authors", the two fields; Fixed, the picture of an item beside a worn one with another height.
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
| 4, 5, 6, 7, 9, 10 | 5 |
| 11 | 6 |
