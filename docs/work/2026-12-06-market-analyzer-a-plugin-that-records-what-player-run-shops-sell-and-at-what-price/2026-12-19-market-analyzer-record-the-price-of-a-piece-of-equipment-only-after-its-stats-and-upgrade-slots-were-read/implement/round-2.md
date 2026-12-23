# Round 2: part 1a, the price groups on the game

Built in the worktree `rule-build`, branch `rule-build`, commits def4c223 to 08152280. Part 1b, the page (step 6), is not built.

## What was done
- **Text** (def4c223): spec, plan and `spec/review-round-4.md` take the decisions of 2026-12-23.
- **Step 1** (61ea6df6), `later.py`, `store.py`: a check that a later visit had as sold is never given to a row for sale.
- **Step 2** (1a3c247c), `groups.py`, new: the owner's list, a piece's group, its names and their order.
- **Step 3** (1cd6ca8a), `prices.py`: `pieces`, `by_group`, `of_group`, `look_back`; `own_last` gives cosmetic pieces' price.
- **Step 4** (e5cdafbf): tests of sold pieces and later visits.
- **Step 5** (7f727772), `main.py`, `checks.py`, `prices.py`: the labels. One check for each row, from `Checks.held`.
- **Documents** (08152280): design, README, plugins, compatibility, release notes, the settings' descriptions.

## Tests
- `tools/test.py` on 08152280: 12,100 passed and 156 skipped, then 141 timing tests passed and 2 skipped; exit code 0. On the Mac only.
- The tests of steps 1, 2, 3 and 5 were seen failing before the code. Those of step 4 passed at once, since their code was there: the rules behind them were broken, but not every one of these tests was seen failing. About 50 rules were broken once. One broken rule failed no test: `_own_words` leaving out equipment, which `own_last` does too.

## Measured
Six checked rows of equipment, middle of 400 drawings in which nothing changed:

| Records | Before | After | First drawing after a write |
|---|---|---|---|
| 1,100 visits | 0.25 ms | 0.34 ms | 24 ms |
| made-up year, 36,500 visits | 8.76 ms | 8.74 ms | 510 ms |

The last column comes every 10 seconds while a shop is open, before it cost nothing more. Nearly all of it is `Store.sold`, which reads all visits of the item's sellers.

## What the plan or the spec had wrong
- **The wrong check was plainer than round 3 found:** two alike pieces of which one sells, is cleared, and another is put up at its price.
- **`test_an_earlier_visit_is_what_its_slots_showed_and_what_was_hovered_there`** had to change, though the plan said that no test of the later visits would: it compares the whole of what is kept, which has a field more.
- **Between rows of one item the hovered row hid its labels** until 20 pixels down, not 9. The hand's point now says whether the box has its maker's line.
- **`prices.by_group`** took the place of the planned `prices.groups`: the page can count from its lines.
- **`tests/data/market-drawings.json`** did not change: no row in it was hovered.
- **A setting's description** may have 200 letters at most, so three were written anew.
- **`lookback_days`** ends at 30, so "a longer setting goes on counting" has no case today.
- **Room at text size 1:** `clean, average` gives way beside two prices of five figures (`12,000, 2 shops list 15,000-16,000`), and the age beside a percent and a five-figure price.

## Records
- Capability `plugins/market-analyzer`: description and gaps. Terms: `price-group` new, `market-value` changed.
- The item's title is as it was: the spec proposes another.

## Not checked
- Windows, the game itself, and real records with enough checks for a value.
