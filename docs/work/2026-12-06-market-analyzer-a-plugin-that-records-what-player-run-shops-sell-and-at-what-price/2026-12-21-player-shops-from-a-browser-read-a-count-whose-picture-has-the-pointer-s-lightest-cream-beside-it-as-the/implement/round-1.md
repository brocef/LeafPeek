# Implement round 1

Branch `browser-cream`, worktree `.claude/worktrees/browser-cream`. It answers no rejection.

## What was done

1. **Measured.** The committed crops, passed through `tests/chrome_like.py`, lose every in-stock row lined up, from both systems. None of
   the 545 real browser pictures shows these items, and none lost a count to `hand_hides` alone.
2. **Tests first,** in `tests/test_shop_in_stock_rows.py`. Before the rule, 14 of the new row tests failed, each with in-stock rows unread.
   - With the rule switched off again (`HAND_LEFT` 0): 12 failed. (By then the start that is off both ways from Windows allowed
     unread rows, which are 2 fewer.)
   - With the rule made too loose (`TOO_BLUE` 40, `HAND_LEFT` 20): the tests of the hand over the icon failed too, 16 in all.
3. **The rule,** in `leafpeek/builtin/slots.py`: `TOO_BLUE`, `HAND_LEFT`, `_beside_blue`, and `hand_hides(..., beside_count=True)`, which only
   `count` asks for. The branch for the game's own pictures is unchanged. The comment on `BESIDE_HAND` said the icon's neighbours are
   yellow; they are blue, and it now says so.
4. **Real pictures, before and after:** 545 pictures, 3,149 counts, 2,020 plain-view answers and every value of the three readers. No difference.
5. **Processed Cloth and White Dye:** the rule changes nothing. Of the counts 1 to 999, 123 or 124 and 18 stay unread, none wrong.

## Test results (run just now, in the worktree)

- The 20 files that use `slots`, with two workers: 2016 passed, 79 skipped.
- `check-rules`: exit 0. `tcw validate`: 0 errors.
- The full suite was not run; that is left to the orchestrator.

## What the plan or spec got wrong

- **The rule first applied to `in_plain_view` too.** `test_an_item_under_a_hand_of_a_form_never_recorded_is_not_said_to_be_in_plain_view`
  failed (lined up and a row off): a patch of the hand's colour over an item with a strong blue was taken for the item's own. The
  rule is now asked for only beside a count. The spec and plan are corrected; the test is as it was.
- The sweeps that compare the rules were run on a copy of the rule outside the repository. The code was then compared with that copy at
  21,920 places: no difference.

## What rests on imitated pictures only

Everything about these two icons from a browser. A start a row and a column off from Windows can still leave some rows unread.

## Records changed

The gap sentence of `reading/inventory`, `reading/shops` and `reading/player-shops`. No taxonomy change. The QA plan is not posted yet:
this worker may not run `tcw work comment`.
