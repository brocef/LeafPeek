# Implement, round 2

Branch `row-values`, worktree `.claude/worktrees/row-values`. It answers three small points of the code review, passed on by the orchestrator. It answers no rejection.

## What was done

1. **A test of what the page draws:** `web/library/test/market-shop-page.test.ts`, 12 tests. It runs the page's real file in a frame, sends it `view` messages and checks the table.
   - It covers the signs and colours, the own shop without colour, a bundle, a sold row, an unread row, each reason for a missing market value, no shop in sight, a seller not read, and names with HTML in them.
   - It is in the web library's tests because jsdom, the browser-like environment, is already a dependency there. No dependency changed.
   - Test files are inputs of the built app, so `built-from.json` has one more line. The built files themselves are the same.
2. **The comment on `LETTER`** in `main.py` now also names the placing of one line beside a row.
3. **What is stored:** the spec's risk now says that a price can be shown and never stored, and when. Its definition of the recorded value and its sentence on when a row is written are corrected too, and `docs/design.md` says the same. The README, `docs/plugins.md`, the release note, the capability and the top of `main.py` now say "the price read" there.

The page's column "Recorded" and the setting's "recorded price" stay: that is the owner's name for the value.

## Test results

- `npm test`: 426 passed in the library and 6 in the local app, with the type checks.
- The six `tests/test_market_*.py` files and `tests/test_built_app.py`, with `-n 2`: 400 passed. The full suite was not run.
- `check-rules leafpeek/`: no forbidden names. `tcw validate`: 0 errors.
- The new tests were seen failing with the page broken in eight ways, one at a time: colours reversed, the own shop coloured, no "+", names put in as HTML, a sold row not marked, an unread row left out, two reasons swapped, and the two no-shop sentences swapped. The page was then restored; it is unchanged.

## What the plan or spec got wrong

The risk "Rows read wrongly", as point 3 says.

## Records changed

The wording of `leafpeek.capabilities/plugins/market-analyzer`. No taxonomy term.
