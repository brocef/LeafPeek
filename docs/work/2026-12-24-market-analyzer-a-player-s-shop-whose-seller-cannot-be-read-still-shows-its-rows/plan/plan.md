# Plan: a shop whose seller does not read still shows its rows

Each step is a commit, and each new test is seen failing first.

## Step 1: the rows of such a shop

- **`leafpeek/plugins/market_analyzer/main.py`:** `_shop` hands such a shop to `_unnamed`. The labels beside the rows and the panel's line, the end of `_shop`, become `_beside_rows`, which both use. `_page_shop` takes a shop without a seller.
- **`leafpeek/plugins/market_analyzer/page.py`:** `shop_section` shows it, with the sentence and without deals. "Under the mouse" goes by `why`.
- **Tests:** `tests/test_market_unread_seller.py` (new), criteria 1 to 7. Turned round: the tests that expect no row and the old line, and one drawing in `tests/data/market-drawings.json`.

## Step 2: the covered rows' two leftovers

- **`leafpeek/helpers/remembered.py`:** the page is left with the first covered seller, and after each picture without one. Rows that wait keep apart by when their page was left, so that none vouches for another's.
- **Tests:** `tests/test_remembered.py`, criterion 9.

## Step 3: the learned pictures

- **`leafpeek/tables/seen.py`:** `_hold` gives no name for what `_taken` gives. **Test:** `tests/test_shared_pictures.py`.

## Documentation Sync

| Document | What |
|---|---|
| `README.md` [Public-API] | The Market Analyzer's "Shop open now" |
| `docs/plugins.md` [Public-Plugin-API] | When a row is `left` |
| `docs/design.md` [Design-Decision] | The covered rows (8.4) and what stands beside a row (12.5) |
| `docs/compatibility.md` [Compatibility] | The row on the record of player shops |
| `docs/release-notes/upcoming/<item>.md` [User-Visible] | For players and for plugin authors |
| `docs/capabilities/` | As `capabilities.yaml` says |

## Verification

The stored pictures, played before and after: the five tables and the drawings of every shop whose seller reads are the same. Only counts are printed.
