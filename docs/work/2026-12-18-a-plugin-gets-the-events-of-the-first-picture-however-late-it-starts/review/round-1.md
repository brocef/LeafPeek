---
verdict: accepted
judges: 1
decided-by: "orchestrator, 2026-12-18 (autonomous run)"
---
# Review round 1

## How it was checked

- **Who reviewed.** The orchestrator, who read all of the change and did not write it. No second reviewer.
- **What was looked for.** Every way a subscription can begin and end: on at the start, turned on later, turned off before and after the program runs, a
  crash, a start that fails, too many events waiting, closing before the first step, and closing while a step still goes on. Each ends the
  subscription, and each but the last has a test. In the last case a step may still make a new subscription; `Engine.stop` ends that one.
- **Tests.** Full suite on the Mac on f4c4f02a, with main merged in: 5,304 passed, 117 skipped, none failed. `check-rules` exit 0,
  `tcw validate` 0 errors. On Windows on e384812e, the seven test files that concern it passed (plugins 104 passed and 2 skipped, host 85 and 1, host settings 34, debugger 88 and 1, development 121, UI parts host 230, subscriptions 6); the skips are the usual ones there.

## Findings

None to fix.

## Acceptance criteria

All seven met.

## Autonomous decisions

- The two in implement round 1: the guide promises all events from the first picture on to a plugin that is on at the start, and nothing is sent again
  to one that starts later. No advisor was asked: both follow from the spec's comparison and can be changed later.
