---
verdict: accepted
judges: 1
---
# QA round 1

This is a bug fix in a developer tool, not a feature. Under the owner's standing rule, a non-feature item at qa is accepted for the owner.

The orchestrator ran both scenarios on the owner's Mac, from the branch's worktree at dcd8b590, with the main tree's `.venv`. It confirmed that `leafpeek` was imported from the worktree. Run from the main tree's folder, Python takes main's `leafpeek` from the current folder, and the first try showed main's traceback for that reason.

1. **Passed.** `leafpeek recording info m0-p2-dell-2-2026-12-03` exits 0. Its `created:` line reads "2026-12-03T12:21:13-05:00 by maplesyrup 0.0.1 (LeafPeek's earlier name) on mac".
2. **Passed (unchanged).** On the newest recording, the `created:` line reads "2026-12-16T15:10:57-05:00 by leafpeek 0.0.1 on mac".

**Not tested:** Windows. The fix touches no code specific to one system.
