---
verdict: accepted
judges: 1
---

# Review round 1

The orchestrator, who did not build it, read the whole difference (`672d2ad4...1fbc9237`) and the fixes after it (`6b0c806f`).

- The code does what D1 to D5 say. The engine and app tests read a gain message that only the Windows letters read, with `auto`,
  and no line with `crossover` (build instruction 2).
- **Asked for and done in `6b0c806f`:** a test with a fixed sleep now waits until the broken picture was tried, and the builder saw it
  fail with the rule taken out; `system_of` moved below the constants.
- **Accepted:** decoding a picture before it is handed on makes its time later by the decoding time and adds one copy.
- **Moved to the gain-messages item:** making the "Chrome | Windows" row and the browser-share capability agree with the "Read from
  Chrome on Windows" table, which that item adds.
- **Mac, whole suite on main (`2d256648`), with the web status values and learned-items items:** 4,750 passed, 112 skipped, 0 failed;
  check-rules exit 0; tcw validate clean.

## Open

- The owner's QA (comment 20261218T150943Z).
- The whole suite on Windows, when the owner stops playing.

## Decision

Accepted.
