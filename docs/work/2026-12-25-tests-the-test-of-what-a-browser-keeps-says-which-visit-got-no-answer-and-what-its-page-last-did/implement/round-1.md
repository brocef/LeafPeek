# Implement, round 1

Branch `kept-test-says-more`, code commit f494bd1d. Not pushed and not merged.

## What was done

1. `tests/page_answers.py` and `tests/reader_page/tells.js`, with `tests/test_page_answers.py` (7 tests), which failed to load before the helper was there.
2. `played` and `a_page_that_saves` use the helper in place of servers of their own. Their tests are unchanged. `tests/test_hold_in_browser.py` gets it through `played`.
3. `kept.js` tells its steps, and the two visits are a function that takes the page's script and the limit.

## Copies of kept.js broken on purpose

| Broken | Limit | Failed after | What the test says |
|---|---|---|---|
| Hangs, visit 1 | 15 s | 15.2 s | "Visit 1: the page gave no answer within 15 seconds." Last step: number 8, waits for the session's "Pause", 4.2 s after the browser's start. "The browser: still ran" |
| Endless loop, visit 1 | 15 s | 15.2 s | The same. Last step: number 4, "a reader that keeps nothing: loops", 2.1 s |
| Error that nobody catches, visit 2 | 180 s | 19.5 s, both visits | "Visit 2: nobody in the page caught this: Error: broken on purpose", with the line. Last step: number 18, 6.5 s |
| Browser killed, visit 2 | 180 s | 24.4 s, both visits | "Visit 2: the browser ended before the page's answer." Last step: number 43, "the Debugger's old settings", 11.7 s. "The browser: ended with exit code -9" |

Each also shows the end of the browser's own output. Since then only the list of the steps before the last one has changed: one on each line, and no more than ten.

## Tests, on the Mac

- The seven files of browser tests, three times: 37 passed and 1 skipped each time. The skipped one is for Windows only.
- `tests/test_no_fixed_sleeps.py`: 39 passed. `leafpeek check-rules leafpeek/`: exit code 0.
- The time of the kept test, old and new in turn: 32.9, 35.7 and 34.5 s before; 34.1, 35.7 and 36.3 s now. That is one second more on average, within what runs differ among themselves.
- No full suite, since only tests changed.

## What the plan or spec got wrong

Nothing in the design. The check of fixed sleeps refused the first form of the wait after `terminate()`, which was mended before the three runs above.

## Records and documents

No capability or term changed, and no documentation entry fires.

## Not verified

Windows. The cause of the missing answer of 2026-12-25 was not looked for.
