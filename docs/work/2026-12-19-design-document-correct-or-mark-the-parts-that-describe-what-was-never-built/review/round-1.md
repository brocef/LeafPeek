---
verdict: accepted
judges: 1
decided-by: "orchestrator, 2026-12-19 (autonomous run)"
---
# Review round 1

## How it was checked

- **Who reviewed.** The orchestrator, who did not write it, read the table and the new text of the design. No second reviewer.
- **What was looked for.** Whether a rule or a decision was changed by the way, and whether the text takes a side on what only the owner can decide.
- **Checked again by command:** sections 2 and 19 are the same as on main, the four removed names are gone, and 64 places say "planned, not built".
- **Not checked again:** each of the 73 rows against the code. The table names file and line for each, and the builder ran the three rewritten examples.
- **Tests.** None run, since no code changed and no test opens the design document. `tcw validate` 0 errors.

## Findings

None to fix.

## Acceptance criteria

All met, by implement round 1 and the checks above.

## Autonomous decisions

- **The lost permission stays a demand.** The table proposed to describe only what happens today. It is a fault, so the text marks it as not built and it has an item of its own.
- **Extensions from outside, and pictures for plugins, are marked as open.** Goal 6 of the plugin architecture (the owner, 2026-12-08) speaks against both, while milestones 3 and 5 still
  plan the first. The owner was asked.
- **Lines that the branch `covered-bar` changes were left as they are.** A comment on its item names the three places to update when it merges.
