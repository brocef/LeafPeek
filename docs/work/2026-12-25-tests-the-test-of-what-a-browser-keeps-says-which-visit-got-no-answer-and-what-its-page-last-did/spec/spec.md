# Spec: a browser test that gets no answer says how far its page had come

## Capability changes

None. Only tests change.

## Problem

- `tests/test_kept_in_browser.py` starts a browser twice and waits up to 180 seconds for one word of its page each time (`said.get(timeout=LIMIT)`). When none comes, the error is `_queue.Empty`, and names neither the visit nor the step.
- A browser that ended by itself is noticed only after the 180 seconds, and so is an error that nothing in the page catches: `kept.js` tells of errors in its own two functions, but not of one in a callback, nor of a script that could not be loaded.
- What the browser itself wrote is thrown away.
- The page's own waits end after 60 seconds with a text (`until` in `kept.js`). So a page that says nothing for 180 seconds hangs in something without a limit, such as `finish()`, or never began.

The other browser tests wait in the same way: `played` in `tests/test_reader_page_in_browser.py` (six tests in five other files use it too; it notices a browser that ended, but a page that hangs gives the same `_queue.Empty`), and `a_page_that_saves` in `tests/test_store_in_browser.py`. `tests/test_hold_in_browser.py` waits only through `played`. `tools/browser_reading/chromium.py` already gives a text of its own, and is no test.

## Goals

When no answer comes, the test fails with the visit's number, the last step that the page told and when, whether the browser still ran, and the end of the browser's own error output. A browser that ended, and an error that nobody caught, fail the test at once with the same facts.

## Non-goals

- Finding why no answer came on 2026-12-25.
- Steps told by the pages of the other tests. They get the same message without steps.
- Other limits, or another way of testing what is kept.

## Design

1. **One helper, `tests/page_answers.py`,** gives out the files, collects what the page tells, starts and ends the browser of each visit, and writes the message. The three places above use it in place of a server of their own.
2. **The page tells its steps without waiting for the answer.** `tests/reader_page/tells.js` gives it `step(what)`: a request that nothing awaits. Each step has its number and the visit's, so steps that overtake each other are sorted, and a late one of the visit before is not taken for this one's. The time is the test's, from the start of the browser.
3. **Errors that nobody catches** reach `tells.js`, which is loaded before the page's own script, so that also a script that cannot be loaded or read is told.
4. **The browser's own output** goes into a file beside its profile. The last 2,000 characters are in the message.
5. **The limit is handed in**, so that a broken page can be tried without waiting 180 seconds.

## Acceptance criteria

1. With a page that hangs, one with an error that nobody catches, one whose script is not there, and a browser that is killed, a permanent test sees the visit's number, the last step and its time, the browser's state and its output in the message.
2. The last three of them fail without the limit passing.
3. The same is shown once with copies of `kept.js` broken in three places: hang, error, killed browser.
4. What the kept test asserts of the two visits is unchanged, and its time differs by no more than runs differ among themselves (35.9 s before, on the Mac).
5. All browser tests pass three times in a row, none skipped for a missing build; `tests/test_no_fixed_sleeps.py` passes.

## Risks

- A request more per step could change the order of what is tested. Nothing waits for it, and the reader's own work is in a worker.
- An error that nobody catches, and that went unseen until now, would fail the kept test. That would be a finding.
- `--enable-logging=stderr` is now on for all these browsers. The store tests have had it, on Windows too.
