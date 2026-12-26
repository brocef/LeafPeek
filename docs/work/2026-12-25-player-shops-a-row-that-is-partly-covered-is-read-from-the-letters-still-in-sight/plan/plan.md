# Plan: a partly covered shop row is read from the letters still in sight

Two parts. Part 1 is steps 1 to 5, and is merged by itself. Part 2 is step 6. Tests pass after each step.

## Part 1

### Step 1: the names as the game draws them

- **New file** `leafpeek/builtin/shop_names.py`: every name of the table drawn at `ROW_PEN`, one 16-bit number for each column; the rule for shortening (150 columns); where each letter begins. Made once for each font set (`per_set`), when the first covered row needs it.
- A sign that the font lacks is like no other letter.
- **New test** `tests/test_shop_names.py`: the shown text of made examples on both sides of the limit, and of the names in `tests/fixtures`.
- **Done when** each name that the font can draw reads back as itself through `_row_text`.

### Step 2: the rules for a name and a price

- `leafpeek/builtin/shop_names.py`: `begins(ink, edge, icon)` gives the one name, by rules 1 to 5 of the spec. `price_begins(ink, edge)` gives bundle and price once the "m" is whole.
- **New test** `tests/test_shop_covered_letters.py`: the named cases of criterion 4, and the made-up covers of criterion 3. In the ordinary run a fixed sample of about 5 seconds.
- **New tool** `tools/measure_covered_rows.py`: the whole sweep, the stored pictures before and after (criteria 1 and 2), and the missing items. It prints numbers only, never a player's name.
- **Done when** the whole sweep has no wrong reading.

### Step 3: the reader uses them

- `leafpeek/builtin/player_shop.py`: `_row` asks the new rules only for a line that `_row_text` gives as None and that something covers. `PlayerShopRow` gets `completed: bool = False`, which the value passes on. The docstring says the rule.
- The reasons for an unread row stay as they are.
- `tests/test_player_shop.py`, `tests/test_player_shop_browser.py`, `tests/test_shop_row_covered.py`: covered rows that now read, and some that must not.
- **Until step 4** everything that takes rows treats a completed one as unread. So this step has a small function `whole_rows(value)` in `leafpeek/helpers/shop_slots.py`, used by `ShopSlots`, `RememberedShop` and the Market Analyzer's `row_of` (`visits.py`).
- `leafpeek/plugins/debugger/main.py`: draws completed rows like read ones.
- **Done when** criteria 1, 2 and 5 hold and the Market Analyzer's tests pass unchanged.

### Step 4: the Market Analyzer

The riskiest step, so it comes alone.

- `visits.py`: `Visit` keeps completed rows by slot, apart from `rows`, and drops them by the four conditions of the spec. The own shop keeps none.
- `store.py`: column `completed` in `listings`, through `ADDED`; such rows are left out where sales are compared.
- `main.py`: labels and the page show completed rows. The row under the mouse counts as read when the description's whole name is the same (`hovers.py`, `under_mouse.py`).
- `checks.py` and `later.py` stay as they are: they get None for a completed row.
- **New test** `tests/test_market_completed_rows.py`: criterion 6, one test for each harm in the spec's list, and an old database without the column.
- **Done when** criterion 6 holds.

### Step 5: time, documents, records

- Time criterion 8 with `tools/measure_covered_rows.py`, on the Mac, and the browser reader with `tests/test_reader_in_browser.py`, which must run and not be skipped.

**Documentation Sync** (one block, at the end of each part):

- `docs/plugins.md`: `completed` in the rows of `player_shop`, and what a plugin should not do with such a row.
- `docs/design.md`: the player shop's reader, the covered rows, and the Market Analyzer's records; a dated line for each review.
- `docs/bundled-plugins.md`: when the Market Analyzer records such a row.
- `docs/compatibility.md`: the player shop's lines, for what was measured and what was only made up.
- `docs/release-notes/upcoming/2026-12-25-player-shops-a-row-that-is-partly-covered-is-read-from-the-letters-still-in-sight.md`.
- `docs/capabilities/reading/player-shops`, `docs/capabilities/plugins/market-analyzer`.
- Not touched: README.md, docs/items.md, docs/game-data.md, docs/privacy.md, docs/screenshots.

## Part 2

### Step 6: through the description's box

- `leafpeek/builtin/shop_names.py`: `through(line, ...)`, by the five rules of the spec. The shares of the box come from `shop_bar.GROUND` and `shop_bar.PANEL`, which stay in one place.
- It runs only where part 1 gave nothing and enough pixels have a colour seen through the box.
- **For the time:** names packed as bits and compared by counting bits. Prices are searched only at places where a digit fits.
- `leafpeek/builtin/player_shop.py`: `_row` asks it last.
- **Fixtures:** cropped, blurred strips of real boxes with no player's name (design section 14.5), so that the test has their text and pictures.
- `tests/test_shop_covered_letters.py`: criterion 7, and a count of two digits with the box beginning at each column.
- **Done when** criteria 7 and 8 hold. If the time cannot be reached, part 2 stops here and the owner is told.

## Verification

- `tools/test.py` once before each merge, on the Mac and on the Windows computer.
- `check-rules`, `tcw validate`, and the browser reader's build if its file list changes.
- A review of the code for each part, and one of steps 3 and 4 together: the mark is made in one and used in the other.
- **Tests cannot show:** whether covers in play look like the stored ones. The owner opens three shops, moves the mouse over the rows, and compares the page with the shop.
- **Reading by eye:** the 60 names and 40 prices of Chrome's pictures that no whole reading confirms are looked at once in the pictures.

## Which step covers which criterion

| Criterion | Step |
|---|---|
| 1, 2, 5 | 3 |
| 3, 4 | 2 |
| 6 | 4 |
| 7 | 6 |
| 8 | 5 and 6 |
