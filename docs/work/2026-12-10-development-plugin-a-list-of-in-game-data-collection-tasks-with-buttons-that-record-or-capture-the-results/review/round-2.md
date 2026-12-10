---
verdict: accepted
judges: 2
---

# Review, round 2

Reviewed by the orchestrator. Round 2 fixes round 1's findings, each with its own test that failed first. Separate
reviewer not spawned.

## The two findings

1. **A result's number is never reused.** `.last` in the task's folder holds the highest number given, and is written
   before Clips is asked. `next_name` takes the larger of it and the highest result present, plus one.
   - A refusal puts `.last` back. Only folders it made are removed, with `rmdir`, which removes nothing that is not
     empty. A results folder can never be deleted this way.
2. **A recording that fails part way** keeps its pictures, and the core's log names the folder. The panel recounts on
   `failed` as well as `saved`. docs/recordings.md tells the agent to check such a result.

## The small fixes

- `capture` and `capture_to` update `_capturing` under the lock, and `close` copies the list under it.
- When the Development plugin ends, the host stops its task recording through `TaskCollector.end`, which never raises.
- An autouse fixture clears LEAFPEEK_DEVELOPMENT for every test.
  - It is named `_without_development_mode` because pytest sets up autouse fixtures in name order, and an earlier name
    broke the `_nothing_refused` check.
  - That depends on the name, but the comment beside it says so, and the guard's own tests would show a break.

## Checks

- The item's test files (collecting, development, clips, tasks) pass.
- The implementer's full suite, with only this item in the tree: 1938 passed, 4 skipped. check-rules exit 0;
  `tcw validate` clean.

Findings: none.
