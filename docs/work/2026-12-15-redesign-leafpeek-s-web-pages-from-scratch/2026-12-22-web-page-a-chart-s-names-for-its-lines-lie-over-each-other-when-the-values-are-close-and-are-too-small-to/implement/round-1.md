# Implement round 1

Branch `chart-names`, worktree `.claude/worktrees/chart-names`, made from main at 5222988b. Merging is left to whoever moves the item on.

## What was done

As the plan says. Also:

- **The focus ring** goes round the names as well as the plot; round the plot alone it crossed the last point.
- **The names can be read by a screen reader** now. They were inside the plot, which counts as one picture.

## Measured

Names' heights in pixels, in a headless Chromium, with `tests/data/market-page.json` drawn by the library.

| Window | Before | After |
|---|---|---|
| 1200 | 20 | 19 |
| 700 | 7 and 11 | 19 |
| 400 | 7 and 11 | 19 |

The chart of close prices was made for the pictures (1,000, 1,006 and 1,500), since the test data has none. In the app at 400 pixels
the sidebar leaves little room, so the 400 pixel picture shows the library alone in another site's page.

Hover and Tab were tried in that browser too, and show the right point. Firefox and Safari were not run.

## Test result

- Ten of the new or changed tests failed against the old way of placing names. Two passed at once, and were seen failing when the code
  was broken on purpose.
- `npm test`: 539 passed in the library, 6 in the local app. `npm run check:next` passed.
- Python tests of the built app, the web library, the UI parts, the look, the Market Analyzer's page and the web page: 768 passed.

## What the plan or spec got wrong

- The names were first 12 pixels, the look's caption. Beside the chart's other words they looked small, so they are 13, its small type.

## For QA

Open an item seen at one price on the Market Analyzer's page: its chart has one name, "Highest and Lowest" and the price. Make the window
narrower: the words keep their size. The QA plan is not posted as a comment, since this agent may not comment on items.

## Records changed

None. No rejection to answer.
