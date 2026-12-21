# Plan: read a player shop's scroll bar when part of it is covered, and know a list too short to scroll

The spec was accepted on 2026-12-19 with all six decisions as advised. The old fault (two counts of one row in one part) gets its own item.

Every step begins with its tests, seen to fail, and ends with the related test files passing. Each new rule is broken once to see a test fail.

## 1. The own shop's empty places

Files: `leafpeek/plugins/market_analyzer/visits.py`, `tests/test_market_analyzer.py`.

This comes first, so that a short list never reaches the Market Analyzer without it.

- When a picture shows the list's first row **and** its last one, and has fewer than six places, the places after the last row are known to be empty (`PAST_END`). In any other picture nothing is
  said about them, as today.
- `change`: an empty place that now has a row is no change of the list. Any other difference counts as today, so a row that became an empty place means that the list itself changed.
- A change in place that a row taken out explains as well is a change of the list, and is not compared. It matters when the places below are covered: two stacks at 5 and 3, the first
  taken out and the second place covered, look like 2 sold.
- `_rows` leaves the empty places out.

Tests: criteria 7 and 8; a list that grows from six rows to seven and shrinks back; a second stack of the same item put in and then one sold; a row put in while another row sells;
a row taken out of the middle, also with the places below covered.

## 2. The reader

Files: `leafpeek/builtin/player_shop.py`, `leafpeek/builtin/templates/player-shop-arrows.png` and `player-shop-arrows-grey.png`, `tests/test_player_shop.py`, `tests/test_player_shop_browser.py`,
`tests/data/player-shops-from-chrome.json`, `tests/fixtures/windows/covered/crops.json`.

- `_scrolled` gives the thumb's place and whether the list is short, by the spec's table.
- The blue arrows are cut from capture-20261208-123008.
- The grey ones are known only from a browser until the Windows session's pieces arrive. Until then own capture never uses them (`GREY_IS_EXACT`), and its tests swap in a pair of their own.
- The docstring is corrected.

Tests: criteria 3 to 6. The expected values that change are those the spec names.

## 3. The measuring tool

Files: `tools/measure_browser_player_shops.py`, `tests/test_player_shop_browser.py`. It also writes whether the first and the last row show.

## 4. The grey arrows from Windows

Files: `leafpeek/builtin/templates/player-shop-arrows-grey.png`, `leafpeek/builtin/player_shop.py`, `tests/test_player_shop.py`. The exact pieces replace the browser's, and the guard goes. This waits for the
name of the branch that has them.

Done from `origin/shop-bar-arrows` (527ac457): the exact pieces equal, in every pixel, the ones worked out from the browser's, so only the guard went and the pieces became a test's evidence.

## 5. Measure again

With the built code, over all 1,890 pictures: criteria 1 and 2, and the Market Analyzer's records. Also made-up own shops. The reading time waits until the computer is quiet.

## 6. Documentation Sync

- `docs/design.md`: the player shop's scroll bar, and the own shop's empty places.
- `docs/compatibility.md`: player shops and the Market Analyzer, from a browser and on each system.
- `docs/plugins.md`: only if it describes the three values.
- `docs/release-notes/upcoming/<item folder>.md`: what a player notices.
- The two capability records.
- Not needed: README, examples, displays, recordings, items, game data, CONTRIBUTING, AGENTS.

## Verification that tests cannot give

- The Windows session's run over its 279 exact captures (command in the spec).
- The QA plan in the spec, on the game.
