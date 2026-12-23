# Review round 1 of the spec (22 December 2026)

One skeptical reviewer: one finding blocks, seven should be fixed, two are minor. All were accepted. "Spec 3" is the spec's section 3.

| # | Finding | Decision | Change |
|---|---|---|---|
| 1 | **Blocks.** The page can pass the host's 20,000 letters and is then refused whole: 20,411, 30,964 and 20,980 in three cases. The overlay and the panel count too | A shorter line under closed rows, a margin, and a last step that shortens the newest item | Spec 8: six steps, the margin, a table of sizes; criterion 13; plan, step 5 |
| 2 | What the player set is lost when a second item opens, or when a row is folded | It stays. A button `Clean, average`, a new search and a new start go back | Spec 8, "What is set stays"; criterion 13 |
| 3 | `1 of 2 checked` is missing | The mark and `market ?` stay on both rows until both are checked and in one group | Spec 3 and 6; criterion 7 |
| 4 | "Or change one number" suggests prices; 19 of 58 buttons lead to a seen piece | The table stays; below each button stands the price it leads to | Spec 8; criterion 12 |
| 5 | Plan: step 2's tests need what step 3 makes | Changed places | Plan, steps 2 and 3 |
| 6 | Plan: steps 4 and 5 break tests that step 6 changes | Each test is changed in the step that calls for it | Plan, steps 4 and 5; the old step 6 is gone |
| 7 | "Every row hovered" assumes that each hover makes a check | "Checked", and a sentence that hovering gives fewer: 9 of 22 | Spec 5 |
| 8 | Part 1 is too big | 1a: groups, store, game. 1b: the page | Spec, after section 9; the plan's parts |
| 9 | `clean, uneven` and `0 of 7 left` are not understandable alone | `clean, 2 stats differ`, `0 of 7 enhancements left`; the short form only where room is short | Spec 6, with widths; criterion 6 |
| 10 | A shortened section could be sent stale | What was shortened is part of what a section is built from | Spec 8; criterion 13 |

**Two leans, not yet the owner's decision:** a checked row of "Shop open now" opens on its own stats (spec 8); Accuracy on gloves and Evasion on shoes are primary stats (spec 2).

## Found while correcting

- **The first sizes were too low.** They left out the stats beside the rows of "Shop open now", which the hover item adds. With them the first case is still 18,047 letters with the newest item at 5 lines a table.
  So there are three steps for the newest item and not one: 5 lines, 3 lines, and only a line that says to search for it.
- **`Opening…` alone would leave a row stuck:** one that LeafPeek let go of stays open in the browser. A row that was clicked before therefore says `Fold this row and open it again.`
- **Two alike rows, both checked, in two groups:** `1 of 2 checked` would be untrue there, so they show `2 of 2 checked`.
- **The margin of 2,000 letters:** six rows with two lines each, a verdict, three problems and a hint hold 1,674. The host accepted them together with the largest pages that are sent.

## After the review: the owner's new words (22 December 2026)

> we should still make sure to check for sold items that might not have been sold before. We should not require hovers for any items that were hovered in the prior visit.

So "sold between two visits: no check" no longer holds. A check that a sold row takes over counts as sold for its group; a sold row without one asks for a hover. Which row takes one over is in the hover item's spec.
Changed: spec 4, criterion 8 with both cases, and the plan's step 3.
