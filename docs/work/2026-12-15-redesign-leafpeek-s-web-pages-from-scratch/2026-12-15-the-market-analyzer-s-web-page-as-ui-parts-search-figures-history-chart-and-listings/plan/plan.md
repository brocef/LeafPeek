# Plan: the Market Analyzer's web page, made of UI parts

Spec: `../spec/spec.md`. `MA` stands for `leafpeek/plugins/market_analyzer`. Tests pass after each step, and each new test is seen failing first.

**Order with `row-values`:** steps 1 to 4 can start now. Step 5 starts once `row-values` is merged into main and main into this branch. (On 2026-12-22 it
merges into `item-icons` without a conflict.)

## Step 1. `web_panel` in the host and the kit

- **Files:** `leafpeek/host/plugins.py` (`Drawing`: the field, the check, the shared `Count`, `items`, `to_json`; hiding folders in `_check_once`),
  `leafpeek/host/ui_parts.py` (`check_panel` takes the word its places begin with; `read` gives `web_panel`), `leafpeek/plugin.py` (`Plugin.web_panel`; `drawing`
  collects its parts and actions, with an error of its own), `tests/ui_parts/valid.json`, `refused.json`, `display.json`, `tests/test_host.py`
  (the view's keys), and a new `tests/test_web_panel.py`.
- **Proof:** criterion 4; an error in the function leaves the panel and shapes; a plugin that sends none has `null`.

## Step 2. The web library draws it

- **Files:** `web/library/src/read/types.ts`, `read.ts` and `view.ts` (`webPanel`, or null), `web/library/src/pages/PluginPage.tsx` (`webPanel ?? panel`),
  `web/library/test/view.test.ts`, `web/library/test/pages/plugin-page.test.tsx` and `overview.test.tsx`; then `npm run build:app`, which writes
  `leafpeek/host/web/app/`.
- **Proof:** criterion 3; `npm test`, `npm run check:next`, `tests/test_built_app.py`.

## Step 3. What the page needs from the store

- **Files:** `MA/store.py` (`items`: every name with its ID, category, last sight and listings since a time; `last_seen`; `listings` takes an `offset`; `listing_count`),
  `MA/prices.py` (`days`: the middle price of each day; `lowest_now`), `tests/test_market_page.py` (new).
- **Proof:** worked-out examples for each, on a store opened for reading only too. `prices.item` is unchanged.

## Step 4. The page without the open shop

- **Files:** new `MA/page.py` (a class `Page`: what the player chose, and `parts()`), `MA/main.py` (makes it, gives it to `plugin.web_panel`, and gives it the panel's
  problems), `tests/test_market_page.py`, `tests/test_market_deals.py` (criterion 2: shapes and panel compared with ones kept from before).
- **Holds:** the search, the pairs, "Items recorded", "Newest listings", the item in full, opening a row, cutting texts, sections built apart, and keeping what was built. In
  this step "Shop open now" is left out, and the old page still shows below in its frame.
- **Proof:** criteria 2, 5, 8 to 11.

## Step 5. The open shop, and the old page goes

Riskiest, so last and by itself. After `row-values` is merged.

- **Files:** `MA/main.py` (`_page_shop` gives rows, `Usual` prices and reasons, not words; `data`, `clicked` and `SEARCH` go), `MA/page.py` ("Shop open now"),
  `MA/prices.py` (`search`, `stream` and `_own_on_page` go when nothing uses them), `MA/web/index.html` deleted, `web/library/test/market-shop-page.test.ts` deleted, and
  the tests that read the file or `data()`: `tests/test_market_analyzer.py`, `test_market_deals.py`, `test_market_own_price.py`, `test_market_row_values.py`,
  `test_curly_apostrophe.py`. Each keeps what it proves, asked of the page's parts. Then `npm run build:app`, since the build's record lists the library's tests.
- **Proof:** criteria 1, 2, 6, 8, 9.

## Step 6. In a browser

- **Files:** `web/library/test/pages/market-page.test.tsx` (new), with drawings that `tests/test_market_page.py` writes and compares, so that both sides use the same.
- **Proof:** criterion 7. Criterion 12 is measured by hand with headless Chromium at 1200 and 700 pixels, as for the spec's picture, and written in the implement round: the
  library's tests have no layout.

## Documentation Sync

- `docs/plugins.md` [Public-Plugin-API]: `web_panel` in "UI parts", "On a web page" and "In another language"; the Market Analyzer's row in the first table.
- `docs/displays.md` [Public-Display-API]: `web_panel` in "The view and the messages"; that a display for a page draws it in place of `panel`.
- `docs/design.md` [Design-Decision], 12.5: parts for web pages alone, and why; the Market Analyzer brings no HTML any more.
- `README.md` [Public-API]: the Market Analyzer's paragraph.
- `examples/web_page.py` [Public-Display-API]: draws `web_panel` if it draws parts itself; otherwise unchanged. It must still run.
- `docs/release-notes/upcoming/<this item's folder name>.md` [User-Visible]: New, Changed, and For plugin authors (`web_panel`; the Market Analyzer's `data` is gone).
- `docs/compatibility.md`: no trigger fires, since nothing changes in what is read.
- The records in `../capabilities.yaml`.

## Verification

- By the owner, in QA: the spec's QA plan. The spec's picture is shown to the owner before step 4.
- Before each report: the changed test files, `npm test`, `check-rules`, `tcw validate`.
- No file under `leafpeek/platform/` and no dependency changes.
