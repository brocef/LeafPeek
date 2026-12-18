# Implement round 1

Branch `web-host-fixes`, worktree `.claude/worktrees/web-host-fixes`, made from main at 643ae761. Merging is left to whoever moves
the item on.

## What was done

`web/library/src/styles.css`: the rules for a window under 1000 px, as the spec says. The app is built again. `docs/design.md`
says the narrowest width.

## Measured

In a headless Chromium with a temporary profile, on a host from this worktree with a temporary folder and no pictures of the game.
Widths are in pixels. "Description" is the width left for the Data folder setting's description, beside its field.

| Window | Page before | Page after | Description before | Description after |
|---|---|---|---|---|
| 1366 | 1366 | 1366 | 406 | 406 |
| 1000 | not measured | 1000 | not measured | 194 |
| 999 | not measured | 999 | not measured | 502 |
| 800 | 800 | 800 | 0 | 314 |
| 700 | 770 | 700 | 0 | 214 |
| 600 | 770 | 600 | 0 | 114 |

At 700 the Settings of the Debugger, the Market Analyzer and the Progression Tracker were measured too, and are 700 wide. On none of
the four was an element outside the window, or a text wider than its place. The Overview and the pages of the Debugger and the
Market Analyzer are 700 wide as well; their long one-line rows scroll inside their card.

## Test result

- The new test failed without the rules.
- `npm test`: 409 passed in the library, 6 in the local app; the type and import checks passed.
- The full Python suite runs once for the whole branch; its result is in the report to the orchestrator.

## What the plan or spec got wrong

Nothing found.

## Records changed

None. No rejection to answer.
