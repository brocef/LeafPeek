# Plan: a check past the first page is carried only between visits that count the pages alike

`MA` stands for `leafpeek/plugins/market_analyzer`. Criteria are the spec's.

## Step 1: the failing tests

`tests/test_market_number_of_pages.py` (new): criteria 1 to 6, played through the analyzer and a store. **Done when** they fail for the reasons the spec gives.

## Step 2: the number of pages, stored and compared

- `MA/store.py`: the column `visits.pages`, in `SCHEMA` and `ADDED`; `write` fills it from `Checks.pages`; `_saw` reads it, and gives `NOT_STORED` where an older LeafPeek left it out and slots past the first page are certain.
- `MA/later.py`: `Earlier.pages`; `origins` compares only the first page where the numbers differ. `_says`, `taken_over`, `_last_shown`, `seen_then` and `follow` pass on the number of now.
- `MA/checks.py`: `Checks.see` keeps the places where the new, higher number fits them all.
- Old tests that name every column of `visits`, or give a check across a change from three pages to four, are changed.

**Done when** `tests/test_market_*.py` pass.

## Step 3: measure

Made-up shops of 1 to 7 pages, before and after (criterion 7), with a script outside the repository. **Done when** no line has more wrong checks.

## Step 4: Documentation Sync

| File | What changes |
|---|---|
| `docs/design.md` [Design-Decision] | "Checks of equipment": how checks are carried when the number of pages differs, what older visits do, the known limits, and the new column |
| `docs/release-notes/upcoming/<this item's folder>.md` [User-Visible] | `## Fixed`, in plain words |

No other entry fires: nothing new is shown, read or sent, and no command, setting or reader's limit changes. The capability keeps its promise.

## Verification

The full suite once, `leafpeek check-rules leafpeek/` and `tcw validate`. LeafPeek of commit 741b14f4 and the new one take turns at one database, by hand. The game itself is not tried.
