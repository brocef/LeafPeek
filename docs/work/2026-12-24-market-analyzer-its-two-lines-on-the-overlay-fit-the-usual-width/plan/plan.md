# Plan

1. **The test first:** `tests/test_market_card_width.py` takes the longest case through the plugin, the host's check and the overlay's layout, with the
   canvas's own measure. It fails with the old words.
2. **The words:** `leafpeek/plugins/market_analyzer/main.py`, and `LETTERS` in `under_mouse.py`.
3. **The old words elsewhere:** the tests that name them, `tests/data/market-drawings.json` and `tests/fixtures/hidden_drawings.json`, by exact
   replacement and not by writing them again, so that every other part of those drawings is still compared.

## Documentation Sync

- `docs/bundled-plugins.md` [Bundled-Plugins]: what the card's two lines say, and that only the rows on screen are counted.
- `docs/release-notes/upcoming/` [User-Visible]: one note.
- `docs/screenshots/overlay.png` [Screenshots]: shows the old lines. Not made again in this item; the orchestrator decides when.

## Verification

- The near tests, `check-rules` and `tcw validate`.
- On Windows: `tests/test_market_card_width.py`, which measures Windows' font.

## QA plan

- **With the overlay on, open another player's shop.** The Market Analyzer's card says how many shop visits and listings are kept, and
  `<seller>'s shop: N good and N bad deals`. Neither line ends in "…".
- **Scroll the shop's list.** The two numbers follow the rows on screen.
- **Open your own shop.** The card says `Your shop`, as before.
- **Not tested by hand:** the line shown while the records' file cannot be opened.
