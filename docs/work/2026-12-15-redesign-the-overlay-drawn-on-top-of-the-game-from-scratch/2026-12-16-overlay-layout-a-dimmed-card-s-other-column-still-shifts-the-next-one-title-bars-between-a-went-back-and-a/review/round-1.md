---
verdict: accepted
judges: 1
decided-by: "orchestrator, 2026-12-18 (autonomous run)"
---
# Review round 1

## How it was checked

- **Codex,** read-only, on 48b4388a: seven questions, each asking for a concrete failing case. The branch was the same before and after.
- **The orchestrator** read the change and the placement code around it, and checked each finding against the code and the spec.
- **Tests.** Full suite on the Mac on e4fe3d26, which also holds main and the browser shop item: 5,289 passed, 117 skipped, none failed. The Windows run of the overlay change had been asked for, and not yet reported, when this round was written.
  `check-rules` exit 0, `tcw validate` 0 errors.

## Findings

1. **Accepted, fixed:** the two memories this item added outlived a card that was missing or dragged. A dimmed card could come back too tall.
2. **Accepted, fixed:** no test covered a card that goes missing and comes back.
3. **Rejected:** "a title bar whose place is no longer past its column's end must move to an earlier column at once". The spec says the ordinary rule
   then decides, and that rule waits 3 s before a card goes back. The question put to Codex had left that clause out.
4. **No defect found** in the columns made and dropped, the 3 s hold, the height rule, the cards after a dimmed one, or cards this item is not about.

## Acceptance criteria

- **1 to 6:** met. The sweep was made on 48b4388a, before the fix for finding 1. No card goes missing in it, so it was not repeated.

## Follow-ups

- 2026-12-18-overlay-layout-a-card-with-n-more-open-over-the-chat-box-keeps-its-height-while-its-lines-change
- 2026-12-18-overlay-layout-a-card-that-was-hidden-or-dragged-comes-back-without-its-old-column-and-sizes

## Autonomous decisions

- **A title bar may stay over the chat box up to 3 s after a better place opens, also when that place is in a later column.** Before, it moved to a
  later column at once. The request names both directions, and 3 s is the layout's existing wait.
