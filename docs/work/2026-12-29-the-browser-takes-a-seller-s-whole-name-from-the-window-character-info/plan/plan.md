# Plan: a seller's whole name from the window Character Info, from a browser too

Paths are in `rust/` unless they begin with `docs/`, `tasks/` or `web/`. The numbers come from `resources/measures.md`.

Every new test is seen to fail first. The **planted faults** of a step are put into the finished code for a moment, to see that a test fails. After each step the near tests: `cargo dev test leafpeek-reader`, `leafpeek-market`.

**Nothing is built before the two recordings are there.** They can change the limits, and without them players get nothing of this. When one is in, it is measured first, by hand and against the spec's limits. Then steps 1 to 5 are built, and step 6 for the system whose recording is there.

## 1. Pictures as a browser sends them, for tests

`picture/src/sent.rs` and the function in `picture/src/find.rs` that gives every near place, as step 1 of the plan of `2026-12-29-the-browser-reads-the-window-to-sell-and-tells-its-item-...` describes it. That item is built first, so both are there. If not, they are made here.

## 2. The switch, and SELLER INFO

- `reader/src/character_info.rs`: `is_read` says yes for the game's own pictures, and for a browser's where the system is in a list of two that is empty at first. The system comes from `context.letters`. `proof` gets a way to read past the switch, for the tests.
- `reader/src/player_shop.rs:311`: SELLER INFO is compared as the kind of picture it is, `context.browser`.
- `reader/tests/character_info.rs`: criteria 6 and 7. `it_is_read_from_the_game_s_own_pictures_alone` becomes the test of the switch.

**Planted faults:** one switch for both systems; the button compared exactly.

**Done when** criteria 6 and 7 hold.

## 3. Finding the window

- `reader/src/character_info.rs`: `Seen::of` gets a near way beside the exact one. The title by the function that gives every near place, and "in_part" where it gave up; the corners and the left edge at the frame's two pixels, compared by the rule of `near_places`, which is taken out of its loop into a function that both use. The right edge is left empty. `own` leaves out the lower right corner in a browser's picture.
- **The window is searched once for a picture.** `locate` and `read` each search today. The answer is kept in `Context` (`reader/src/panels.rs`), as `ShopPlaces` keeps the shop's. This is the "small thing" of the item on white of a cover; it is noted there as done.
- `reader/tests/character_info.rs`: criteria 4 and 5, and the measuring of criterion 10, in the reader built for the web.

**Planted faults:** say "not_open" where the search gave up; take the best of two titles; count the lower right corner alone; take a window from one corner without a title; 60 in place of 30 for the two pixels.

**Done when** criteria 4, 5 and 10 hold, and `a_picture_for_somebody_else_shows_no_pixel_of_the_window` passes unchanged.

## 4. The name

- `reader/src/character_info.rs`: `name_line` takes white and ground by brightness in a browser's picture, as the spec says.
- `reader/tests/character_info.rs`: criteria 1, 2 and 3 over `sent` pictures. The covers of criterion 2 have white, pale colours and greys near the ground in them, inside the line. The three kinds of pairs that are made alike are each counted by themselves. Those that only touch its first or last row are left to the item named in the spec's non-goals, and are counted and written down here.

**Planted faults:** white from 230 on; white by brightness alone, with a pale yellow cover; ground by brightness alone, with a coloured cover of the same brightness; two whole letters in place of three.

**Done when** criteria 1, 2, 3 and 9 hold, and `cargo build -p leafpeek-web --target wasm32-unknown-unknown` passes.

## 5. The Market Analyzer

No code is expected to change: it goes by `seller_info` and by the value.

- `market/tests/character_info.rs`: `from_a_browser_no_name_is_taken_and_no_advice_given` stays for a system that is off. Beside it criterion 8, with the scenes sent as a browser would and read past the switch.

**Done when** criterion 8 holds.

## 6. The real pictures, and the switch

For each of the two tasks below, as soon as its result is in, and apart from the other:

- **First** `2026-12-29-a-seller-s-name-white-of-a-cover-at-the-first-or-last-row-of-the-line-does-not-count-as-ink` has to be done.
- Read its pictures past the switch. Write into `resources/measures.md`, without a name: found or not, the answer, how far white and ground were off, and whether SELLER INFO was seen.
- **The spec's three points met:** the system goes into the list of step 2 by a reviewed change, the marks in `docs/compatibility.md` change, and the task is finished as `docs/recordings.md` says.
- **Not read, or "not enough":** back to the spec with the numbers. The switch stays off.
- **A wrong name:** the same, and a test with a made picture that shows the fault.

**Done when** criterion 11 holds for that system. The item is finished with Windows; if the Mac's picture takes longer, it becomes an item of its own.

## 7. Documentation

With steps 2 to 5, while the switch is off, only `docs/design.md`, 6.5: how the window is found near, the limits, the switch and why. Players see nothing, so no release note.

With step 6, for the system that is switched on:

- `docs/compatibility.md`: the row "A seller's name from the window Character Info" under Chrome.
- `docs/plugins.md`: `seller_info` ("always `False` from a browser") and `character_info` ("not in a browser's pictures").
- `docs/bundled-plugins.md`, Market Analyzer: the sentence "on Windows and on a Mac" says from a browser too.
- `docs/privacy.md`: the sentence "From its own pictures of the game, and not from a browser's, it also reads the name". A browser reads it then too, on the player's computer.
- `docs/release-notes/upcoming/<this item>.md`: New.
- `docs/capabilities/reading/player-shops`, `plugins/market-analyzer`: by `tcw capabilities procedure create`.
- Not touched, with the reason: `README.md`, which does not name this window; `AGENTS.md`, `CONTRIBUTING.md`, `docs/recordings.md`, `docs/items.md`, `docs/game-data.md`, `docs/displays.md`, `docs/for-developers.md` and the screenshots, since nothing in them changes.

## 8. The checks before each merge

`cargo fmt --all --check`, `cargo clippy --workspace --all-targets`, `cargo run -q -p leafpeek -- check-rules .`, `cargo dev test`, the build for the web, `npm run build:reader-page`, `npm test`, `npm run test:browser`, `tcw validate`. The same on Windows.

## The owner's part

Two collection tasks, added with this plan: `tasks/seller-info-browser-windows.yaml` and `tasks/seller-info-browser-mac.yaml`. Each is one click on SELLER INFO while Chrome shares the game. The Mac's can be taken in the same share as `tasks/to-sell-browser-mac.yaml`.

## Verification

What no test can show:

- **A seller whose name is really cut off, from a browser:** step 2 of the QA plan. The tasks take any seller, so they need not show one.
- **The time in a web page on a slower computer:** the page's own line for each minute, with a shop open, before and after.

## Which step shows which criterion

| Criterion | Step |
|---|---|
| 6, 7 | 2 |
| 4, 5, 10 | 3 |
| 1, 2, 3, 9 | 4 |
| 8 | 5 |
| 11 | 6 |
