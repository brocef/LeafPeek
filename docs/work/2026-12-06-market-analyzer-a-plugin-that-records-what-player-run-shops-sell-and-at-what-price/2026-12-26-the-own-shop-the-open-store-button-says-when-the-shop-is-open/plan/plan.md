# Plan: the button "Open Store" says when the player's own shop is open

Each step ends with its own tests passing. The near tests run while building; the full run comes once, before the merge.

## 1. The pictures of the button

- Create `leafpeek/builtin/templates/own-shop-open-store.png` and `own-shop-open-store-grey.png`: the button's face (75 columns, 14 rows), cut from the cuts 855 and 870 in
  `tests/fixtures/windows/own-shop/` at column 6, row 5.
- Create `leafpeek/builtin/templates/player-shop-buy-item.png`: the same area of "BUY ITEM", cut from `capture-20261208-123000`. It is only there to work out the
  telling pixels.
- Create `tests/fixtures/player-shop-buttons-buy.png` and `player-shop-buttons-buy-lit.png`: 88 by 42 pixels at window column 138, row 88, from `capture-20261208-123000` and
  `capture-20261208-132232`.
- Add the templates to Git before the browser reader's test of step 2 runs: it packs only tracked files.

**Done when** each picture was looked at and holds nothing but the two buttons. The recordings are only read.

## 2. The reader

- Change `leafpeek/builtin/player_shop.py`:
  - the constant `OPEN_STORE = (144, 93, 75, 14)`, and the limits for a browser's pictures (40 in a channel, 8 in brightness), with the measurements from the spec;
  - a function `_own_open(window)`: the share of telling pixels that are equal for orange and for grey, and `False`, `True` or `None`. A part cut off by the
    picture's edge gives `None`;
  - the field `own_open: bool | None = None` at the end of `PlayerShop`, filled in `read_window`. It reads the window as it came, not the copy with restored text;
  - the module's description: the button, its looks, and the new field in the value's form.
  - The change stays apart from the rows' code, which two other branches change.
- Create `tests/test_own_shop_button.py` (criteria 1 to 4), a file of its own: the tests of `tests/test_player_shop.py` run only with the owner's data, and other branches change both files of the
  player shop's tests.
- Change `tests/test_reading_privacy.py`: the new field in the list of the value's fields, as one that says nothing of another player.

**Done when** those three files pass, with `tests/test_shop_row_covered.py`, `tests/test_shop_empty_slots.py` and `tests/test_debugger.py`, and
`tests/test_reader_in_browser.py` ran without being skipped (`-rs`).

## 3. The Windows recording

What this step was to find out is known: the seller reads while stocking (646 of 691 pictures), the place is right, and the grey cuts are in the repository. What is left is criterion 19: the Windows computer runs
the reader of step 2 over `own-shop-stocking-20261226` and reports counts of `own_open` only, for pictures 165 to 855, 856 to 869, and 870 on. The test
`test_the_opening_that_was_recorded` in `tests/test_own_shop_button.py` does it, and is skipped where the recording is not.

**Done when** criterion 19 holds. It blocks the merge, not the steps below.

## 4. Visits

The riskiest step. It comes after the reader is proven and touches one file and its tests.

- First add the tests of criteria 5 to 17 to a new file, `tests/test_market_own_opening.py`, with the helpers of `tests/test_market_analyzer.py`.
- Change `leafpeek/plugins/market_analyzer/visits.py`:
  - `UNREAD = 60.0`, the seconds of "not known" after which a shop being stocked is taken to be open;
  - `Visit` gets `stocking`, `opened` (its first part after an opening), `grey` (its button read so), `orange` (when it first read so in a visit not being stocked), `unread` (since when the button does not
    read while stocking) and `stocked` (the rows of the list at the opening);
  - `Visit.opens(now)`: the opening, as the spec lists it;
  - `Visits._button`: the spec's table. `see` calls it before it takes the picture's title and rows;
  - a visit being stocked gathers only which rows were seen, and is not cut into parts;
  - the rule `LONGEST` does not apply to a visit being stocked when its window is seen again;
  - the rows of `stocked` whose item was not read since are in `Visit.rows` with the number 0;
  - the module's description.
- Change `leafpeek/plugins/market_analyzer/main.py`: `_write_all` leaves out every visit being stocked, also one that waits for a locked database, and so covers `close` too. `_write` drops the sales of a visit
  with `opened`, keeps the earlier prices, and writes it as finished.
- Change `leafpeek/plugins/market_analyzer/store.py`: only a comment at the column `rows`, that it can be 0.

**Done when** the new tests pass with all of `tests/test_market_*.py`, none of whose old tests was changed.

## 5. The panel's line

- Change `leafpeek/plugins/market_analyzer/main.py`, `_shop`: the line is "Your shop, not open yet" while the open visit is being stocked. It has 23 letters; a line has room for 47.
- Add the test of criterion 18 to `tests/test_market_own_opening.py`.

**Done when** that test and `tests/test_market_card_width.py` pass.

## 6. Capabilities and Documentation Sync

- `docs/capabilities/reading/player-shops/`: whether the own shop is open is read; its limits.
- `docs/capabilities/plugins/market-analyzer/`: recorded from the opening on; the first record counts no sales against the shop before. In its Gaps: LeafPeek not running at the opening, and
  false sales recorded earlier.
- `docs/plugins.md` [Public-Plugin-API]: `own_open` beside `price_end_covered`: it means something only in the player's own shop, and is missing from an older LeafPeek.
- `docs/bundled-plugins.md` [Bundled-Plugins]: two sentences in the Market Analyzer's section.
- `docs/design.md` [Design-Decision]: a paragraph beside "Empty places and rows taken out in the player's own shop", with the reason for each side of "twice" and "not known".
- `docs/compatibility.md` [Compatibility]: from a browser the button was read in imitated pictures only. In the lines of player shops and of the Market Analyzer's record, for Chrome on a Mac and on Windows.
- `docs/release-notes/upcoming/2026-12-26-the-own-shop-the-open-store-button-says-when-the-shop-is-open.md` [User-Visible]: the change for players, and the new field under the plugin interface's
  heading.

Looked at, and not touched: README.md (no feature, command or exported name changes), `docs/privacy.md` (nothing new about a person is read, kept or sent), `docs/displays.md`,
`docs/for-developers.md`, `docs/screenshots/`, `docs/recordings.md`, `docs/game-data.md`, `docs/items.md`, `CONTRIBUTING.md`, `AGENTS.md`, `examples/`.

**Done when** `tcw validate` and `leafpeek check-rules leafpeek/` pass.

## 7. Before the merge

One full run on the Mac with `tools/test.py`, taking its turn with the other sessions, and one on the Windows computer.

## Order and other work

Two items are being built that can change the same files: the item dragged over the own shop's list, and the hovers below an unread row. Steps 2 and 4 begin from `main` with those
merged, or the combined difference is reviewed as well. Neither blocks this item.

## Verification

What no test can show, and the QA plan asks of the owner: the panel's line while stocking and after the opening, a smaller stack put up the next time, and a real sale. No recording has a sale in the
own shop.

Criteria and steps: 1 to 4 in step 2; 19 in step 3; 5 to 17 in step 4; 18 in step 5.
