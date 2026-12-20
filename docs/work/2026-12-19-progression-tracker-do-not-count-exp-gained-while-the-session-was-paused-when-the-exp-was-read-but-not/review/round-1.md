---
verdict: accepted
judges: 1
decided-by: "orchestrator, 2026-12-19 (autonomous run)"
---
# Review round 1

## How it was checked

- **Who reviewed.** The orchestrator, who read all of the change and did not write it. No second reviewer.
- **What was looked for.** Whether a gain made after the click could now be lost in ordinary play, whether the order of states and events matters, and what happens without `picture_time`.
- **Tests.** One full suite on the Mac on 9a680676, which holds this change, two others and main: 5572 passed, 117 skipped. `check-rules` exit 0, `tcw validate` 0 errors.
- **Not run:** Windows, and the running game.

## Findings

None to fix.

## Acceptance criteria

All met, by implement round 1 and the tests. The request's two sequences give 100 and 10 EXP instead of 5,669 and 410.

## Autonomous decisions

- **The gain counted from the old EXP is left out whole.** The tracker is not told the readings that were not accepted, so it cannot divide the gain at the click. In the first sequence about 600 EXP came after Resume and 100 is counted.
- **One stricter case is accepted.** With the EXP covered for less than a second at the click, the next gain is left out unless the EXP is first read again unchanged. It could have begun before the click.
- **Mesos and items from a pause** got an item of their own.
