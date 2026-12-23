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

The last column came every 10 seconds while a shop was open; the fixes below end that. Of the half second for six names `Store.sold` takes about 424 ms, since it reads all visits of the item's sellers,
`checked_listings` about 74 and the sorting by group about 8. The review measured 443 and 154, through a wrapper that counts the queries.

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

## After the code review
Nothing blocked. Six points, each with a test that failed first or, for a rule that no test guarded, that fails when the rule is broken.

- **Time.** A group's prices are kept for one seller's shop and until another seller's shop is written, no longer until any write: the open shop's own prices are left out anyway. The full read stays when a shop is opened,
  once a minute, and after another shop's write.
- **`average, 0 left`** names a piece whose standard one has no primary stat (154 names, Red Headband). `0 left` alone read as stock.
- **The name alone** stands where the few prices have no room. Before, the row went blank.
- **The pointer's hand** is found by x and y: where a word of the description did not read, `descriptions` gives another width. The hovered row then hid its labels, or drew them under the description.
- **Tests** for the slot's own check before a loose one, the seller whose prices are kept, the kind of an uneven Blue Moon, the name beside `market ?`, a sold check that ended, and the gender.
- **A row misread as sold in one picture** marked its check as sold for good. Now the sale is taken back when the next picture that reads the slot has the row for sale (`Checks._take_back`). **Decided:** the sale still counts from its
  first picture, and is not held back until the second. So the own shop's part that is cut at a sale, `sold_here`, `slots` and a sale seen just before the shop closes work as before.

| Drawing after a write of the open shop, middle of 17 | Before | After |
|---|---|---|
| 1,100 visits | 26 ms | 1 ms |
| made-up year | 586 ms | 16 ms |

The words of 680 drawings with each of the two databases are the same as before, with a sale, two shops and the minute among them.

**Made-up markets** (the review's scripts, the same 1,000 worlds before and after): every count is the same, and no value is in a wrong group. With misread pictures added, one in 3 of 10 pages (80 worlds of other players' shops):

| | Before | After | Without misreading |
|---|---|---|---|
| checked pieces counted as sold that were not | 2,368 | 0 | 0 |
| pieces counted twice | 810 | 3 | 3 |
| hovered pieces that ask again | 1,140 | 219 | 219 |

With every sale seen in one picture only, before the page turns or the shop closes, all counts are the same before and after.

**Still open:**
- In another player's shop one misread picture still records a sold row in the listings (`Visit.add` takes each picture). It is in no price group, but it is a sale on the page, and it counts in the sold value of items that need no hover.
- In the player's own shop a row misread as sold in the very last picture before the shop closes leaves its check as sold.
- Two misread pictures in a row still make a sale, as everywhere in the plugin.

**Full run** of `tools/test.py` with all fixes, on the Mac only: 12,133 passed and 156 skipped, then 141 timing tests passed and 2 skipped; exit code 0.
