# Implement round 1

Branch `bar-through-box`, worktree `.claude/worktrees/agent-a425362bd41c6d386`. Steps 1 to 6 and 8 of the plan are done. **Step 7, the check on Windows' recordings, is open and holds the merge.**

## What was done

1. **Pieces for the tests** (`tests/fixtures/shop-bar`, `tests/shop_bar.py`): 52 real bars and 12 real boxes. Each was looked at: none holds a name, a title or chat.
2. **The thumb held by the mouse and with the mouse on it:** two new pictures among the templates.
3. **The rule** (`leafpeek/builtin/shop_bar.py`). Each limit was broken once, and a test failed each time. (Corrected in round 2: `NEAR_THROUGH` was broken only downwards. No test failed when it was loosened from 1.6 to 4 or 10.)
4. **The reader asks it** only where today's rule gives no place.
5. **A sale in the player's own shop** (`visits.py`): what was last read at a place waits until that place is read again. The test failed on the old code. Tests for the hover with a slot, for faults B and C and for a page turned under a box need no other change in a plugin.
6. **The tool** `tools/measure_shop_bar.py`, and the measurements below.
7. (step 8) Documents and records.

## Measured with the built rule

| Pictures | Read before | Read now | Changed or wrong |
|---|---|---|---|
| Older own captures (1,395) | 1,393 | 1,395 | 0 |
| Four-page shop (479) | 194 | 461 | 0 |
| Browser (495) | 418 | 480 | 0 |

- **Made-up bars,** 60,000 each of boxes, boxes with the hand, solid covers, and another window's bar under a box: 0 wrong. In 60,000 with a cover over the whole track one is wrong, and today's rule gives the same one.
- **Time where the rule is asked:** 1 to 2 ms on the owner's Mac, 4.6 to 4.9 ms in Chromium's own Python there.
- **Played through the plugin:** in the four-page shop 7 hovers have a slot (before: 3, and 1 without), 4 checks are stored (before: 3). Visits, listings and sales are the same.

## Test result

The full suite, on the final code: 15,633 passed and 241 skipped; then the timing tests, 141 passed and 4 skipped. None failed. An earlier full run had one failure, `test_showable.py` (below).

`leafpeek check-rules leafpeek/` finds no forbidden names. `tcw validate` has no errors. `tests/test_reader_in_browser.py` ran: 13 passed; two were skipped, one for Windows only, and one since the web library is not built in this worktree.

## What the plan and the spec got wrong

- **One fitting pixel in each side column was not enough.** The letters of a box gave another window's columns such a pixel by chance. Now a column has to fit in more than half of the rows seen there. It costs 23 of the 354 places that the trial added: 461 and 480 are read and not 474 and 481, and 7 hovers have a slot and not 9.
- **A change in the own shop with two answers** (the list moved up, or a row changed) has to wait for the covered rows too.
- **The weakest reading** has 113 pixels and not 62, so only the lead of 20 lies at the edge, and the new share.
- **A test that the spec did not name** changed: `test_showable.py`. A report's picture does not show a thumb under a description, and stays so.

The spec and the plan are corrected.

## Records changed

- Capabilities: `reading/player-shops` and `plugins/market-analyzer`. No taxonomy term.
- `docs/design.md`, `docs/compatibility.md`, the release note, and the docstring of `shop_slots.py`.

## Not verified

- Exact captures from Windows, but for three small pieces that the tests had already (step 7).
- The thumb under the mouse in a real browser's picture, and a shop of five pages: no picture of either exists.
