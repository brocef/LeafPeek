---
verdict: accepted
judges: 1
---

# QA round 1

Accepted for the owner under their standing rule: it repairs a fault and adds no feature.

**Tests at eeafde08, which holds this change with the web app**
- **Mac, full run:** 10336 passed, 154 skipped; timing 135 passed, 2 skipped.
- **Windows, full run:** 9994 passed, 480 skipped; timing 133 passed, 5 skipped. The run before, at 6bfbf25a, had one failure in code this change does not touch; it has an item of its own.
- **`npm test`:** 539 and 6 passed on both.
