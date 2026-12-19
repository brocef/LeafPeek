# Implement round 1

Branch `one-picture`, worktree `.claude/worktrees/one-picture`. The code is commit 693aa3c9.

## What was done

1. **`tests/test_market_scroll_overlay.py`**: 15 test cases that give `main`'s own plugin the host's messages through `Plugin.receive`. Two older
   places that drew one picture twice now show two pictures.
2. **`leafpeek/plugins/market_analyzer/main.py`**: `_hover` keeps the pairing and when the description and the shop were read in the first
   picture that made it. The verdict is drawn once both were read again.
3. **Release note** under `## Fixed`.

## Checks

- Before the fix: 12 failed, 31 passed in `tests/test_market_scroll_overlay.py`. After it: 43 passed.
- The Market Analyzer's eight test files (`test_market_analyzer.py`, `test_market_deals.py`, `test_market_scroll_overlay.py`, `test_price_command.py`,
  `test_remembered_on_real_pictures.py`, `test_scroll_price_hover.py`, `test_scroll_verdict.py`, `test_scrolling.py`): 373 passed.
- `check-rules leafpeek/` exits 0. `tcw validate`: 0 errors, 0 warnings.
- The full suite was not run, as the brief asked.

The 3 cases that passed before the fix name what must stay: a picture without the pairing ends the wait. The tests were tried against wrong fixes:

- One new time of the two is enough: the 2 cases where only the shop or only the description is new fail.
- An early return keeps the wait: the cases with no description and with no shop fail.
- Another pairing does not begin the wait again: the late description and the mouse on another row fail.
- Compared with the last drawing's times: 4 cases fail, among them the one that the verdict stays in every drawing.

## What the spec or plan got wrong

Nothing found. They were written after the fix was tried, so this says little.

## Records

No capability or taxonomy term changed.

## Autonomous decisions

- **Both `read_at` times are compared, and not `picture_time`,** for the reasons in the spec.
- **The first picture's times are kept, with no separate mark that the verdict was confirmed.** A first version had such a mark. The tests showed
  that it changed nothing, so it was taken out.
- **The item was moved to implement on this branch**, as the brief asked, though the general rules leave moves to the orchestrator.
- **The QA plan is at the end of the spec** and not posted as a comment.

## Found, not repaired here

- **Values and areas can come from two pictures** (`leafpeek/host/host.py:351`): the host reads the areas just before the values, so one message
  can hold a new picture's values with the last one's areas. The wait now covers a wrong pairing made that way. The row labels have no such
  wait, and could be drawn at the last picture's place for one drawing if the window moved.
