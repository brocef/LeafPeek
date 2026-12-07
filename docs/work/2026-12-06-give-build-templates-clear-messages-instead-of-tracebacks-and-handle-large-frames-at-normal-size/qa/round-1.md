---
verdict: accepted
judges: 2
decided-by: Brian Cefali
---

# QA round 1

Decided by the project owner on 2026-12-06, after reading the findings comment posted on the item.

1. `leafpeek build-templates --levels-only nothing-here`, run just now, printed one line and exited 1: "build-templates:
   nothing-here: name each frame as RECORDING:FRAME, for example auto-session-20261204-105026:000123; nothing was written".
2. A frame with no label: covered by the tests, which pass just now, including the check that no template's modification
   time changes.
3. A large display at normal size: not run, as there is no such recording; the tall-frame tests on generated pictures pass.

## Verdict

Accepted by the owner.
