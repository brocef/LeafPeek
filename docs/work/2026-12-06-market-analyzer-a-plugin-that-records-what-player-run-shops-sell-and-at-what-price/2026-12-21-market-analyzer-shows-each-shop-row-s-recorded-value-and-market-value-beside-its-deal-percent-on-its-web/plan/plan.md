# Plan: each shop row's recorded value and market value

`MA` stands for `leafpeek/plugins/market_analyzer`. "Criterion N" is the spec's.

Each step begins with a test that fails, and all the Market Analyzer's tests pass after it:
`/Users/brian/Projects/LeafPeek/.venv/bin/pytest tests/test_market_row_values.py tests/test_market_analyzer.py tests/test_market_deals.py tests/test_market_own_price.py tests/test_market_own_rows.py tests/test_market_scroll_overlay.py`

New tests go in `tests/test_market_row_values.py`, using `Game`, `row`, `shop` and `listed` from `tests/test_market_analyzer.py`. Sellers are invented.

## Steps

### 1. How a price is written

- **Test:** `prices.brief` gives the six forms of criterion 6, and `<0.01` for 0.001.
- **Change:** `MA/prices.py`. `brief(n)`: `money(n)` while n rounds to less than 100,000, otherwise `short_price(n)` from `leafpeek.host.ui_parts`.
- **Done:** the test passes; `money` is unchanged.

### 2. The words beside a row

- **Test:** `prices.value_words(each, market, bundled)` gives the forms, the fullest first:
  - `("1.05M, market 1.20M", "market 1.20M")`;
  - for a bundle `("429 each, market 435", "market 435 each")`;
  - with market None `("1,050, market ?",)`, and `("429 each, market ?",)` for a bundle.
- **Change:** `MA/prices.py`.
- **Done:** criteria 4 and 5's words.

### 3. Widths that hold what is drawn

- **Tests:**
  - On the Mac only (skipped elsewhere): for every text of criteria 1 to 8, `main.wide(text, percent)` times the size is at least the width of the first shape that `overlay_layout._label` makes of it, with `leafpeek.platform.mac.overlay.measure`.
  - The own price's box begins right of the percent's box. This fails today.
- **Change:** `MA/main.py`.
  - `wide(text, percent=False)`: 0.73 a letter plus 1.1 for a percent, 0.62 plus 1.0 for words.
  - `_fits` uses it, and 15/11 of the size for the height. `_own_label` starts at the percent's width plus a gap of 0.6 of the size.
  - `LETTER` and `LINE` stay for the verdict's lines.
- **Existing tests that change:** in `tests/test_market_own_price.py`, the own price's x and the widths at which it gives way; in `tests/test_market_deals.py`, the edge at which a percent no longer fits. Only these numbers change, not what they check.
- **Done:** criterion 10.

### 4. One function places a row's labels

This only moves code; nothing drawn changes. It comes before the riskiest step, so that step 5 changes one place.

- **Test first:** a table of today's drawings (percent alone, own alone, both, neither; text sizes 1 and 2.5) as fixed values. To see that it guards, break the order once and watch it fail.
- **Change:** `MA/main.py`. `_label` and `_own_label` give words and colours; a new `_beside_row(place, percent, values, own, area, state)` places them and gives the `Text`s.
- **Done:** the table and the older tests pass without a change.

### 5. The values on the game

- **Tests:** criteria 1 to 5, 7, 8 and 9: the two lines, one line above text size 1.32, the order in which texts give way, equipment with its recorded value and `market ?`, and the rows that get none.
- **Change:** `MA/main.py`, `_beside_row` and the loop in `rows`.
  - Two lines when `2 * 15 / 11 * size <= height * scale`, the row's height from its `place`.
  - No values for a sold row or where the row is None.
  - Equipment (`category == "Equip"`) and a name of different items get None as their market value, so their words end in `market ?`.
- **Existing tests that change:** those that list every label in a shop now also find the values. Pass `show_values: False` in their settings where the values are not their subject, and move the own price to its second line in the three tests that check its place.
- **Done:** the criteria above, and the panel's counts as before.

### 6. The setting

- **Tests:** the eight combinations of criterion 12; the declared default equals `main.DEFAULTS`.
- **Change:** `MA/plugin.yaml` (`show_values`, after `show_deals`), `DEFAULTS` in `MA/main.py`, and the early return in `rows`, which now needs all three off.
- **Done:** criterion 12.

### 7. Keeping clear of a description

- **Tests:** criterion 11: a description over two rows' labels, for equipment (230 wide) and for another item (282 wide), at scale 1 and 2; one that ends just before a label; and a description without a place. Also the verdict's lines below a description: the values beside the rows they cover are left out.
- **Change:** `MA/main.py`. The boxes come from every entry of `descriptions` with a `place`, from its left and the name's top, with the width of its kind. The height that `place` gives is what was read: for an item that is no equipment, its name alone (14 rows). So the box is taken from 13 rows above the name (37 for equipment, whose maker's line is not read) to 6 below the last stat, or 170 below the name where only that was read (265 for equipment). These were measured on the recorded descriptions. The verdict's lines are worked out before the rows' labels, and are boxes too; what is drawn keeps its order. `_beside_row` leaves out values and own price that meet a box.
- **Done:** criterion 11.

### 8. The open shop in the page's data

- **Tests:** criteria 13 to 16 and 18, with `picture_time` set in the state. Since `data` is asked before `draw`, each test draws, then asks.
- **Change:** `MA/plugin.yaml`: the description of `lookback_days` no longer says that the page always uses 7 days; the page's search does. `MA/main.py`:
  - The memory of covered rows is worked out for every shop with a known seller, before the returns for the own shop and for the settings. The verdict's use of it stays as it is.
  - `_page_shop(...)` builds `{"open", "why", "seller", "title", "own", "days", "rows"}`. Each row has `name`, `recorded`, `bundle`, `market`, `how`, `why`, `percent`, `sold`, or is null where not read. Prices are sent as text from `prices.money`.
  - It is kept while the shop is out of sight and a visit is open, and dropped when `state.picture_time` is None.
  - `data()` adds it as `shop` beside what it caches today, which stays cached.
- **Done:** those criteria. `stream` and `search` are as before.

### 9. The page

- **Tests:** criterion 17, on the HTML's text: the sentences, the four column titles, and no `innerHTML`.
- **Change:** `MA/web/index.html`.
  - A `<div id="shop">` above `found`, and `drawShop()`, using the page's own `table` and `el`.
  - It is drawn only when `data.shop` changed. The search's result and the listings are drawn only when theirs did, so a changing shop does not redraw the chart.
- **Done:** the test, and the check under Verification.

### 10. Documentation Sync

One block, after the code. Invoke the `documentation-sync` skill.

- `README.md` **[Public-API]**, "Market Analyzer": the two values, `market ?`, the page's part, `show_values`.
- `docs/plugins.md`, the Market Analyzer's line in the table of plugins. No [Public-Plugin-API] change.
- `docs/design.md` **[Design-Decision]**, after "The last price the player listed an item for": a dated paragraph with the two lines and why, the width rule, no values on a description, how prices are written, and why the page's part is not in the panel.
- `docs/release-notes/upcoming/2026-12-21-market-analyzer-shows-each-shop-row-s-recorded-value-and-market-value-beside-its-deal-percent-on-its-web.md` **[User-Visible]**: Added, and under Fixed the own price that covered the end of the percent.
- `docs/capabilities/plugins/market-analyzer/description.md`, with the `capabilities-create` skill.
- `MA/main.py`'s module text, which describes the labels.
- Not fired: commands, engine, display messages, workflow, agent rules, recordings, tables, item pictures. `docs/compatibility.md` stays, since no reader's or plugin's limit changes.

## Verification

What the tests cannot show:

- **The look.** Draw a made shop's labels with `leafpeek.platform.mac.overlay.sample_picture` at text sizes 1, 1.5 and 2.5, and look at the pictures. They hold invented names only.
- **The page.** Open `MA/web/index.html` in a small test page that posts it a `view` message with each kind of row, in the Claude Chrome profile. If that is not possible, say so in the implement round.
- **On the game:** the owner, by the QA plan.

Before the report: the test files above, `tests/test_overlay.py` and `tests/test_built_app.py`; `check-rules leafpeek/`; `tcw validate`; `git diff --stat fb31068f -- leafpeek/platform pyproject.toml` empty.

## Which step covers which criterion

| Criteria | Step |
|---|---|
| 6 | 1 |
| 1 to 5 | 2, 5 |
| 10 | 3 |
| 2 | 4, 5 |
| 7, 8, 9 | 5 |
| 12 | 6 |
| 11 | 7 |
| 13 to 16, 18 | 8 |
| 17 | 9 |
| 19 | the check before the report |
