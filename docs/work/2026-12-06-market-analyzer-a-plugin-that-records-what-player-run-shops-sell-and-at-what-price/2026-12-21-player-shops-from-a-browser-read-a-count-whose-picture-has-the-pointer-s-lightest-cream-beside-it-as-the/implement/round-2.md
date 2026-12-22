# Implement round 2

Branch `browser-cream`, worktree `.claude/worktrees/browser-cream`. It answers `review/round-1.md`, points 2 and 3. The rule itself is unchanged.

## What was done

1. **The sweep as a test,** `test_a_browser_s_hand_over_the_whole_icon_is_refused_wherever_its_colours_alone_say_so` in
   `tests/test_shop_in_stock_rows.py`.
   - The hand is put over the whole Auto HP icon and its count "11", then the picture is made as Chrome sends it. The reader is not
     told where the hand is.
   - It covers 1,260 places for each system and start: 10,080 in all. The old rule refuses 2,155 of them, and each must stay refused.
   - It also requires that no area of the hand's pixels joins one of the icon's, and that the icon's "1" with no hand reads. From
     Windows, a row and a column off, that "1" may stay unread.
   - All 8 cases together take about 8 seconds.
2. **The comments** in `slots.py` now say what is measured, not what is certain. The docstring of `hand_hides` and the sentence in
   `docs/design.md` made the same claim and are corrected too.
3. **The spec** gains the wider sweep and criterion 4; the later criteria move down by one, and the plan's reference follows.

## Seen failing

| The rule changed to | Cases failing, of 8 | Why |
|---|---|---|
| `HAND_LEFT` 0 | 4 | the icon's "1" stays unread |
| Rule 2 of the spec | 6 | 1 to 15 refusals lost in each |
| Never refusing beside a count (`HAND_LEFT` very large) | 8 | every refusal lost |

With the hand's outline taken away, all 8 fail because the areas join. So the check for joined areas does see them.

These changes were made only while the test ran, from a script outside the repository. The code was not edited for them.

## The wider sweep, outside the repository

Both icons, seven counts, every form, both systems and all four starts, at every place where the hand reaches the count's rows:

- 1,643,264 places; the old rule refused 89,744.
- The new rule refused all of them, so none reads a number where the old rule refused.
- Rule 2 lost 3,819.
- The hand's area joined the icon's at none.

## What the review or the spec got wrong

- **`HAND_LEFT` 0 does not drop every joined area.** It switches the exception off, which is the old rule, so it cannot lose a refusal.
  The test fails with it only because it also requires the icon's "1" to read.
- **There are no places where the two areas join,** so the test cannot include any. The hand's black outline keeps them apart, also
  after the blur. The test checks this instead. What rule 2 loses are places where the icon's own areas are dropped and fewer than 20
  of the hand's pixels are left.

## Test results (run just now, in the worktree)

- The 36 test files that mention `slots`, with two workers: 3030 passed, 79 skipped. 3 timing tests were left out of that run.
- `check-rules`: exit 0. `tcw validate`: 0 errors.
- The full suite was not run; that is left to the orchestrator.

## Records changed

None: what a player sees is the same as after round 1. Real Chrome is still not checked.
