---
verdict: accepted
judges: 1
decided-by: "orchestrator, 2026-12-19 (autonomous run)"
---
# Review round 1

## How it was checked

- **The orchestrator,** who did not write it, read all of the code and test changes. No second reviewer.
- The same run holds the correction of a port test that failed on Windows (16ca8b30), which belongs to no item of its own. It changes one test only.
- **Full test suite** on the Mac at 052d0557, with main and the branch port-test-windows merged in: 6609 passed, 117 skipped, exit code 0.
- Nothing under `leafpeek/platform/` and no dependency changed.

## Findings

None to fix. **Accepted:** the mouse check counts fewer of the hand's pixels when both a row and a column are off; no wrong name came of it in 145,200 made slots. The times were taken without agreeing them with the other
agent, and the spec says so. The code was written before its tests, so each part was broken on purpose to see a test fail.

## Acceptance criteria

All met, by the builder's figures with the built code: 188 recorded names unread of 12,433 at each start that is off, 686 of 700 kept pictures named, at least 3,430 of 3,600 under a band, no wrong name, and 15 names in
the real picture that is a row off.

## Autonomous decisions

- **The limits are 26 and 17, not 30 and 20.** A wrong name is worse than none; a few names partly under the mouse or a band are given up for it.
