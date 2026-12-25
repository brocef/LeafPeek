# Implement, round 1

Branch `market-lines`, worktree `.claude/worktrees/market-lines`.

## What was done

- **The test first.** `tests/test_market_card_width.py` takes the longest case through the plugin, the host's check and the overlay's layout, with this
  system's own measure. All 18 cases failed with the old words. With " on screen" put back in the second line alone, its 12 cases failed.
- **The words** in `leafpeek/plugins/market_analyzer/main.py`:
  - `123456 shop visits, 654321 listings kept`
  - `Until it stops: 123456 visits, 654321 listings`, where the records' file cannot be opened
  - `WWWWWWWWWWWW's shop: 10 good and 10 bad deals`
- **`LETTERS` in `under_mouse.py`** is 47 and no longer 48. A line of 48 letters was cut by one on the Mac. In the tests this changes two lines about a
  hovered item, which now leave out its name: `2 lines of its stats do not add up` and `“Knockback Chance” does not add up`.
- **The saved drawings** (`tests/data/market-drawings.json`, `tests/fixtures/hidden_drawings.json`) had their old words replaced and nothing else.
- **Documents:** `docs/bundled-plugins.md` and a release note. No capability or taxonomy record changed.

## Tests

- The near test files: 2,674 passed, 3 skipped. 3 timing tests were left out, as in every run with workers. The full suite was not run.
- `check-rules`: no forbidden names. `tcw validate`: 0 errors.
- **Not run on Windows.** `tests/test_market_card_width.py` measures Windows' font when it runs there.

## What the plan or spec got wrong

- The plan did not foresee that a narrower card moves the others in `tests/test_overlay_layout.py`. Three cases there failed on which card folds
  and where one moves to; their checks that nothing covers what is read passed. Their shop now has a seller's name that fills the card, so the scenes are as before.

## Open

- `docs/screenshots/overlay.png` shows the old lines.

## After the review (2026-12-24)

A fresh reviewer found nothing wrong in the code. Two small points were mended:

- In `docs/bundled-plugins.md` "Each of these can be hidden" stood below the new paragraph about the card, as if the card's lines could be hidden. It stands above it again.
- One visit is "1 shop visit", and one listing "1 listing", on the card and on the plugin's web page. That was wrong before this item too.
