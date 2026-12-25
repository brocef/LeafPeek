# Implement round 1

Branch `narrow-tables`.

## What was done

Three styles in `web/library/src/styles.css`, as the spec says, and the local app built anew.

## What was measured

Chromium without a window, scroll bars that take up room (15 pixels), the nine drawings of `tests/data/market-page.json`, windows 360, 700 and 1280 wide, one row opened in each.

| Window | Out of view on the right, before | After |
|---|---|---|
| 360 | 180 to 292 pixels, all nine | none |
| 700 | 29 to 83 pixels, five of nine | none |
| 1280 | none | none |

- After the change the room on the right is the cell's padding, 12 pixels (13 once), at both ends of the scroll.
- No element moved in any of the 27 while no row was open, nor at 1280 with one open.

## Test result

- The new test failed without the styles and passes with them. jsdom measures no container, so it reads the width from the rule.
- The counts of the whole runs are in the message to the reviewer.

## What the plan or spec got wrong

Nothing found.
