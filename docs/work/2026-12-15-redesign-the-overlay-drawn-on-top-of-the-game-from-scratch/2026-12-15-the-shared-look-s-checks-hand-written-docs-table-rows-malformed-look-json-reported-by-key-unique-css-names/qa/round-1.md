---
verdict: accepted
judges: 1
decided-by: "Brian Cefali (standing rule, 2026-12-13)"
---
# QA round 1

Accepted under the owner's standing rule for items that are not features. The owner did not run anything.

- **What must look as before (the QA plan of 2026-12-16):** not looked at on the game. The look's build, run in the branch's worktree by the
  orchestrator, left every file it writes as committed: look.css, mark.svg, docs/look.md and the web library's copies. Nothing else that is drawn
  changed.
- **The build outside the repository:** passed. It said why, wrote nothing and ended with 2.
- **Broken files:** passed. Nine were tried (text for a number, true for a weight, a missing hex, NaN, two tones naming each other, a CSS name given
  twice, a key written twice, a list as the whole file, a number as a theme). Each was refused with its key named.
