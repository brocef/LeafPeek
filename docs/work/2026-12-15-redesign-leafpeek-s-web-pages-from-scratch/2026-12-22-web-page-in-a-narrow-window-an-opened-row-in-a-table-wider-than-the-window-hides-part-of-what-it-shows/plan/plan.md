# Plan: an opened row fits the part of the table in view

1. Measure the fault in a real browser with `tests/data/market-page.json`.
2. A test in `web/library/test/pages/market-page.test.tsx` that fails first.
3. `tests/test_opened_row_in_browser.py`, which measures an opened row in a real browser, also in a place as wide as its content.
4. The styles, then `npm run build:app`.

## Documentation Sync

`docs/release-notes/upcoming/`: a note.

## Verification

The places of every element at three widths, before and after; `npm test`; the Python tests of the built page.
