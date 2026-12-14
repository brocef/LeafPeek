---
verdict: rejected
judges: 2
---

# Review round 2: a time limit for the Development plugin's waiting states

**Who reviewed:** Codex, read-only, on implement round 2 (branch `fix-dev`, commit 5087ba0 before it was rebased on main).
**Verdict: REJECT**, on two points. The orchestrator checked both against the code: the first is accepted as a defect, the
second as a limit with no code change. This is the last round for this item: later findings go to a follow-up item unless
they lose a result or leave the panel stuck past its limit.

## Point 1, accepted as a defect: a genuine `failed` before `started` is ignored until the 30-second limit

Implement round 2 made only a `refused` end a recording's wait before its `started`, on the belief that only an unexpected
error in the host gives a `failed` there. But `TaskCollector.ask` (leafpeek/host/collecting.py, about lines 384-393) answers
`failed` with no `started` before it whenever `_keep()` raises, for example when the result's number cannot be written, so
the panel kept showing `starting the recording` for 30 seconds after the host had already said the recording failed.

To be fixed in implement round 3 (leafpeek/devtools/development/tasks.py): the panel remembers, for the whole run, the names
of the recordings it gave up on; a `record` answer whose name is in that set never ends the current wait. Before `started`, a
`refused` or `failed` for the task ends the wait unless its name is in that set; after `started`, only an answer with the
recording's own name does, as now. Tests: a `failed` before `started` ends the wait at once; a late `failed` or `saved` with a
given-up recording's name does not end the next recording's wait, before or after its `started`. Each test is to be checked
against the current code in a scratch copy.

## Point 2, accepted as a limit with no code change: a delayed `started` from an earlier run

Answers carry no request id and no run id, so a `started` delayed from an earlier run of the plugin can claim a new run's
wait for the same task. `started` is the first statement of the host's writer thread, so this needs the plugin to be
restarted, and Start Recording pressed for the same task, within that moment. The wait still ends at its limit. To be
recorded in spec decision 3 beside the other accepted limits.

## Autonomous decisions

- The verdict: rejected, because point 1 is a real defect in this item's code (the panel ignores a failure the host
  reported, for up to 30 seconds). Point 2 is accepted as a limit, since fixing it needs a request or run id in the protocol,
  which spec decision 3 left out, and it needs a restart within a moment.
- After this round, only findings that lose a result or leave the panel stuck past its limit come back to this item.
