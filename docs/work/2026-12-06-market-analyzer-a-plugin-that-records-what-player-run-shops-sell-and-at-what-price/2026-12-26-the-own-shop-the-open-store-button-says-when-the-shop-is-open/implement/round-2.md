# Implement round 2 (26 December 2026)

Branch `open-store-button`, in the worktree `.claude/worktrees/open-store-button`. No review round judged round 1. This round answers the second review of the spec, which arrived after round 1 was written, with the
decisions taken on it. The item went back to implement for it.

## Done

1. **One rule for a button that does not read**, in place of the flag for "grey was read", the overwriting of a stored record and the exception for a shop out of sight. The own shop's pictures give no rows for up to a
   minute, then it is recorded as today. Orange, read twice, is always another shop. A stored record is never written over.
2. **The false sale of 40 Opal** with stacks on two pages is gone: criterion 20, also with the window away for two minutes.
3. **Rows with the number 0** are for sale nowhere: not in the listings, the listed values, the names or the counts. Only "your last price" and `compare` see them. One whose place reads as another item is dropped.
4. `opens` empties `stacks`, `order` and `together`, as round 1 did already. A part that `_at_top` makes by hand takes over `unread` and `orange`: without `unread`, a shop whose button never reads would wait a minute after every sale.
5. Spec, plan, QA plan, design, and the Market Analyzer's gaps are in line.

## Where the build differs from the decision

**When a row with 0 goes.** The decision was: once its own place is read. That does not hold in the very sequence that was found:

1. Opened with the second page in sight: Opal 100 is read, and Opal 60 (row 2) stands there with 0.
2. Scrolled up: row 2 reads, so its 0 row would go. The 60 pass for what is left of the 100, since stock is believed only to fall.
3. A row of the first page sells, the part ends, and 40 Opal are counted.

So the 0 row stays while the part has read fewer rows of the item, price and bundle than the shop opened with. With the rule of the decision, criterion 20 fails in both its forms.

**A visit whose button has not read yet, and then reads orange**, is not another shop but the same one, being stocked: nothing of it is stored, so nothing is written over, and the stats that were hovered stay.

**Two shops that do not wait:** one read while the character's name is not known, since its button is most likely another player's "BUY ITEM", and one from a reader that does not give `own_open`.

## Test results

- `pytest -n 4` over the test files that name the player's shop or the Market Analyzer, without those of the reader itself, the overlay and the tiers, which this round does not touch: 7,041 passed, 6 skipped. No old test
  was changed.
- `tests/test_market_own_opening.py` has 60 tests. 22 parts of the change were broken one at a time. A test fails for each but three: emptying the top view, the stacks and the rows of the picture before at the opening. While a shop
  is stocked nothing fills the first two any more, and for the third see round 1. They are emptied all the same, as decided.
- `leafpeek check-rules leafpeek/` and `tcw validate` pass.
- The reviewer's sequences (`seq2.py`, `seq3.py`), on the real code: the one false sale left is a row changed after more than a minute under a covered button while stocking, which is under Risks.
- The 1,500 played runs of round 1: 26 runs with more sold than true, 706 items too many (41 and 1,405 in round 1; the open shops alone, as before this item, 52 and 1,407).

## Not verified

As in round 1: criterion 19 on the Windows computer, the full run on both computers, a real opening and a real sale with this code, and the own shop from a real browser.
