# Plan: the button "Open Store" says when the player's own shop is open

Each step ends with its own tests passing. The near tests run while building; the full run comes once, before the merge.

## 1. The pictures of the button

- Create `leafpeek/builtin/templates/own-shop-open-store.png`: the orange button's face (75 columns, 14 rows), cut from
  `tests/fixtures/windows/own-shop/open-store-button-855.png` at column 6, row 5.
- Create `leafpeek/builtin/templates/own-shop-open-store-grey.png`: the same area of the grey button, cut from a picture of the Mac's recording
  `m0-p2-1366-sharp-2026-12-03` at window column 144, row 93.
- Create `leafpeek/builtin/templates/player-shop-buy-item.png`: the same area of "BUY ITEM", cut from `capture-20261208-123000`. It is only there to work out the
  telling pixels.
- Create `tests/fixtures/player-shop-buttons-grey.png`, `player-shop-buttons-buy.png` and `player-shop-buttons-buy-lit.png` in the same folder: 88 by 42 pixels at window
  column 138, row 88, from the grey recording above, `capture-20261208-123000` and `capture-20261208-132232`.

**Done when** each picture was looked at, holds nothing but the two buttons, and the templates equal the fixtures' faces. The recordings are only read.

## 2. The reader

- Change `leafpeek/builtin/player_shop.py`:
  - the constant `OPEN_STORE = (144, 93, 75, 14)`, and the limits for a browser's pictures (40 in a channel, 8 in brightness), with the measurements from the spec;
  - a function `_own_open(window)`: the share of telling pixels that are equal for orange and for grey, and `False`, `True` or `None`. A part cut off by the
    picture's edge gives `None`;
  - the field `own_open: bool | None = None` at the end of `PlayerShop`, filled in `read_window`. It reads the window as it came, not the copy with restored text;
  - the module's description: the button, its looks, and the new field in the value's form.
- Change `tests/test_player_shop.py` (criteria 1, 2 and 4) and `tests/test_player_shop_browser.py` (criterion 3).
- Change `tests/test_reading_privacy.py`: the new field in the list of the value's fields, as one that says nothing of another player.

**Done when** those three files pass, with `tests/test_shop_row_covered.py`, `tests/test_shop_empty_slots.py` and `tests/test_debugger.py`, and
`tests/test_reader_in_browser.py` ran without being skipped (`-rs`).

## 3. The Windows recording

Ask the Windows computer to run the reader of step 2 over `own-shop-stocking-20261226` and to report counts only: `own_open` for pictures 165 to 855, 856 to 869, and
870 on; how many have a seller read; and whether the button lies at column 138, row 88. Ask it for a cut of the grey button too, 88 by 42 pixels, as
`tests/fixtures/windows/own-shop/open-store-button-870.png`.

**Done when** criterion 15 holds, the Windows cut reads `True` in the test of criterion 1, and the sellers read. If the seller does not read while stocking, stop: step 4 would never act, and
the spec has to change.

## 4. Visits

The riskiest step. It comes after the reader is proven and touches one file and its tests.

- First add the tests of criteria 5 to 13 to `tests/test_market_analyzer.py`. Its helper `shop` gets an argument `own_open`, left out of the value when not given.
- Change `leafpeek/plugins/market_analyzer/visits.py`:
  - `Visit` gets `stocking: bool = False` and `opened: bool = False` (its first part after an opening);
  - `Visits` gets `_said`: the reading that differs from the visit and waits for a second one, with its time. It is cleared by a reading that agrees with the visit,
    and whenever another visit becomes the open one. "Not known" leaves it;
  - in `see`, after the visit is found or made: ignore the button where `visit.own` is `False`. A new visit takes `stocking` from its first picture. For any other, the
    first differing reading only marks the shop as seen, and gathers no rows;
  - the second one to grey opens the shop, in a method `_opens`: `stocking` False, `opened` True, `compared` True, `started` the time of the first, `written` so that it is
    stored at once, `rows`, `stacks`, `order` and `together` begun again from the top view, `held` and `earlier` dropped. The checks object stays the same one;
  - the second one to orange ends the visit through `_end`, takes it out of `ended`, and makes a new one with `stocking` True;
  - nothing of a visit being stocked is put in the list to write: not at the regular write, not in `_at_top`, not in `_end`. A part cut in `_at_top` takes over
    `stocking`; `opened` stays with the finished part;
  - the rule `LONGEST` does not apply to a visit being stocked when its window is seen again;
  - the module's description.
- Change `leafpeek/plugins/market_analyzer/main.py`: `_write` drops the sales of a visit with `opened` and keeps the earlier prices; `close` leaves out a visit being stocked.

**Done when** the new tests pass with all of `tests/test_market_analyzer.py`, `tests/test_market_checks.py`, `tests/test_market_deals.py` and
`tests/test_market_row_values.py`, none of whose old tests was changed. Criterion 11 is a test of its own, with the table's cases.

## 5. The panel's line

- Change `leafpeek/plugins/market_analyzer/main.py`, `_shop`: the line is "Your shop, not open yet" while the open visit is being stocked. It has 23 letters; a line has room for 47.
- Add the test of criterion 14 to `tests/test_market_analyzer.py`.

**Done when** that test and `tests/test_market_card_width.py` pass.

## 6. Capabilities and Documentation Sync

- `docs/capabilities/reading/player-shops/`: whether the own shop is open is read; its limits.
- `docs/capabilities/plugins/market-analyzer/`: recorded from the opening on; the first record counts no sales against the shop before. In its Gaps: LeafPeek not running at the opening, and
  false sales recorded earlier.
- `docs/plugins.md` [Public-Plugin-API]: `own_open` beside `price_end_covered`, with "missing from an older LeafPeek".
- `docs/bundled-plugins.md` [Bundled-Plugins]: two sentences in the Market Analyzer's section.
- `docs/design.md` [Design-Decision]: a paragraph beside "Empty places and rows taken out in the player's own shop", with the reason for each side of "twice" and "not known".
- `docs/compatibility.md` [Compatibility]: from a browser the button was read in imitated pictures only.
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

Criteria and steps: 1 to 4 in step 2; 15 in step 3; 5 to 13 in step 4; 14 in step 5.
