# Implement round 1

Branch `unread-seller`, worktree `.claude/worktrees/unread-seller`. Not merged. Three parts, a commit each: this item, two leftovers of the covered rows (2026-12-23), and one mend in the learned pictures.

## What was built

- **`main.py`:** `_unnamed` shows a shop without a seller. The labels beside the rows and the panel's line moved out of `_shop` into `_beside_rows`, which both kinds of shop use.
- **`page.py`:** "Shop open now" shows such a shop's rows, with the sentence below them.
- **`leafpeek/helpers/remembered.py`:** both leftovers, below.
- **`leafpeek/tables/seen.py`:** `LearnedPictures.named` gives None for a name that was taken away, also where the picture was learned before the tables had its fingerprint.

## The two leftovers

- **The seller covered in the first picture:** mended. The covered rows are marked at once. While at it, a fault of the same kind was found and mended: in a shop whose seller never read, a second shop with the same title showed the first one's
  rows, unmarked, though no row agreed (`AB....`, then `..X...` gave `abX...`). The web page did not show that, since it had no such shop.
- **`leave()` gave up rows that wait:** mended. They wait on, each with those that were certain together with it, so that a newer row does not vouch for older ones. Three limits keep out rows of another shop or page: they come back only
  where the bar names the page, only where the seller had been read with them, and one that reads otherwise still forgets them all.

## Autonomous decisions

The owner was away. All are open to a change.

1. **A covered row of such a shop says "Not read",** and its label goes too. The title and a row can be the same in two shops.
2. **The percent is black, and no deal is counted,** since it can be the player's own shop.
3. **The market value includes the shop's own records,** if it has any, and the page says so.
4. **Equipment shows its price alone,** with "its stats are not kept here" on the page, and asks for no hover.
5. **The player's last own price is shown.** It is true in any shop.
6. **The rows go at once when the shop is out of sight.** The 2 seconds of other shops go by their visit.
7. **One line on the panel,** "Seller's name not read, so nothing is recorded", in place of "A player's shop (seller not read)": two lines would say the same twice.
8. **A row speaks for older ones no more, where they were never read together.** One expectation of `tests/test_remembered.py` turned round for it: after more than a minute F brought back A to C, which were read before F.

## Stored is the same

Main and this branch, side by side:

| | Visits | Listings | Sales | Checks | Slots |
|---|---|---|---|---|---|
| 495 stored pictures | 73 | 556 | 1 | 1 | 563 |
| 120 made-up evenings, 3,266 pictures without a seller | 887 | 6,869 | 361 | 12 | 4,248 |

- **All five tables are equal,** row for row, and so is all that is drawn on the game for shops whose seller reads.
- **On the stored pictures** all 72 rows read in the 16 pictures without a seller are now on the page. The only other difference: two covered rows are marked at once in one picture.
- **In the made-up evenings** 15,935 rows are shown without a seller, none of them another shop's.
- **Covered rows** (`tools/count_remembered.py`): the counts are as before, none wrong.
- **12,000 made-up shops for each kind through the helper:** with every seller read, no wrong row more while the lists stay as they are, and 2 more where they change while another page is open. That is the case accepted on 2026-12-24, and both are marked.
  In shops that all have one title and no seller, 68 wrong rows fewer, and none unmarked. The web page shows no covered rows there.

## Tests

- **New:** `tests/test_market_unread_seller.py` (36), and tests in `test_remembered.py`, `test_market_remembered.py` and `test_shared_pictures.py`. Those of a changed rule failed before the change.
- **Turned round:** those that expected no row and the old line. Of the kept drawings only "a seller not read" changed.
- **Broken one at a time in a copy:** 38 rules, each noticed by a test. Those that were not at first got one, and one line that did nothing any more went.
- **Result:** 7,143 passed and 99 skipped in the test files near the change, with 4 workers. `tests/test_reader_in_browser.py` ran and was not skipped.
- **A trial merge** with `unread-parts` and `page-apart`: 2,281 passed in the plugin's tests. One conflict, in the single line of `docs/capabilities/plugins/market-analyzer/description.md`: both sentences belong in it.
- `check-rules` and `tcw validate` pass. `web/` was not touched. No full run was made, and nothing ran on Windows.

## What the plan or spec got wrong

- The spec's criterion 9 gained two limits, found by comparing the old and the new helper on made-up shops.

## Open

- **The QA plan** stands in the spec, not as a comment: comments are the orchestrator's.
- **Rows go "Not read" under the mouse** in such a shop. Play must tell whether that disturbs.
