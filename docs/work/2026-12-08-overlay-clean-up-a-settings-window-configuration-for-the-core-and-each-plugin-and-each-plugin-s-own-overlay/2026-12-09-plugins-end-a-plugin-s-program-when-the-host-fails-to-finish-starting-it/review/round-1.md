---
verdict: accepted
judges: 1
---

# Review, round 1

Reviewed by the orchestrator. The fix is seven lines in `_Process.__init__`, and plan review 1 had already checked its
safety in detail, so a separate reviewer was not spawned.

## Checks

- The diff of leafpeek/host/plugins.py wraps only what follows Popen (`started()`, the hello message, and starting
  the three threads) in `try` / `except BaseException`, which calls `self.end(0.0)` and raises the error again. The
  rest of the diff is the `end` docstring.
- Plan review 1 found that every attribute `end`, `running` and `_end_group` use is set before Popen, that the group
  exists before Popen returns, and that `end(0.0)` cannot hang there. So `end` is safe on a half-built run, and it
  signals through `_end_group`'s safeguards.
- In a git worktree at 77903c0 with only this item's code patch applied (leafpeek imported from the worktree),
  test_plugins.py and test_logs.py gave 75 passed, twice in a row.
- With plugins.py put back to HEAD in that worktree, the new test failed in both cases, with a teardown error for the
  leftover thread in case 3.
- No orphans program was left running afterwards.
- The implementer's full run gave 1651 passed and 4 skipped; check-rules exit 0; `tcw validate` clean.
- All three plan review fixes are made. The departure is sound: the test's cleanup signals an id only while its group
  is still the run's own.
- docs/plugins.md and the host/manage-apps description add "LeafPeek failing to finish starting it" to the ways a
  plugin ends.

## Findings

None.
