---
verdict: accepted
judges: 2
---

# Review round 2

**Who reviewed:** the orchestrator, who wrote none of the code, read round 2's change against round 1's points. The independent reviewer of round 1 did not look again.

## Checks run

- Full run at b7a68f72, main included (`tools/test.py`): 8712 passed, 154 skipped;23 passed, 2 skipped; exit 0.
- `leafpeek/platform/` and the dependencies: no difference to main.
- By the worker, not run again here: `npm test`, 481 and 6 passed. `npm run check:next` passed in round 1 and was not run in round 2, which changed no exports or packages.

## Round 1's points

1. **A cancelled capture: answered.** A capture is known by when it was asked for, and the one before is not told of again once a new one is asked for on the page. An error shows as `failed`. A capture from the overlay still shows.
2. **Ctrl+C: answered,** in the spec and the design.
3. **The focus: answered.** It goes to the sentence in the card and stays there.
4. **The tests: answered.** Two of the capture tests pin what already held and were not seen failing; accepted.

## Criteria

- **1 to 22: met,** each by the test the plan names for it, and 1 to 5 also by the reviewer's own requests to the real server in round 1.
- **23: met,** by the checks above, with the note on `check:next`.

**Not checked:** the page in a real browser (the dedicated Claude browser was not connected), Windows, a real second computer, a plugin that hangs, screen readers. The QA plan covers the first three.

**Capabilities:** `tools/web-page-controls` is new and says what the code does; the five changed records name the Controls page. The taxonomy's `web-app` lists it.
