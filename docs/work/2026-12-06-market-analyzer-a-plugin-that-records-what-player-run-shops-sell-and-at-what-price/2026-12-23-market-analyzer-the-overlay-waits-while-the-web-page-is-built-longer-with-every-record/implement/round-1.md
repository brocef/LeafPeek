# Implement round 1

Branch `page-apart`, from `main`. Built as the spec says; its last table has the times. No thread, no new package, and the page is the same letter for letter.

## What was built

1. `names.py`: what is kept of all visits, the older ones summed up by item and the newest 100 each by itself.
2. `store.py`: `_all` reads them once, and again after another program's write; three indexes in place of one; `items`, `counts` and `listing_count` from memory; `listings`, `_had`, the week's rows and the newest listings begin at the visits
   that count.
3. `main.py`: one line, so that the visits are read before the first drawing.

## After the review of the code

The reviewer compared 3,000 random steps with `main`, two stores on one file, locks, full files and clocks set back among them, and found no other answer. Mended:

- With no room for a temporary file nothing could be read. Large sorts are made in memory now. Reproduced and tried again on Windows, with a folder for temporary files that does not exist: before, 294,400 listings were refused by both ways
  of opening; now 883,200 are read by both.
- The old index goes as soon as its replacement is there, and not last.
- Tests for two rules that could be broken unnoticed: a refusal at the start, and an older file without `own` opened for reading only.
- The spec says how much the file grows, and what that means in the browser.

## Two older faults, in a commit of their own

- **`Store.sold` never ended** for a newest visit without a title that was last seen more than 7 days before it began, by its dates, as when the clock is set back while the shop is open. It was taken for the end of its own shop, so nothing was
  ever taken from the list. A shop now goes back from the earlier of the two dates.
- **A store opened for reading only raised `AttributeError`** where the database refused it, in place of saying so.

## Tests

`tests/test_market_names.py`, 25 cases. Each rule was broken once, and a test failed each time. Two older tests changed: `test_market_two_values.py` compares tables and columns, and no indexes; `test_market_analyzer.py` says that it fills the
database behind the store's back.
