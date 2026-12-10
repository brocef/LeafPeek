---
verdict: accepted
judges: 1
---

# Review, round 1

Reviewed by the orchestrator. One function is split in two, with the Progression Tracker's rules, so a separate
reviewer was not spawned.

- `_read`: only FileNotFoundError means no places yet. Any other OSError sets `_writes = False`, logs and shows the
  message.
- A damaged file (not UTF-8, not JSON, the wrong shape, a place too large, nesting too deep) is moved aside with
  `set_aside`. If that move fails, `_writes` is set False.
- `_save` does nothing while `_writes` is False.
- `_reports` (line 87) and `_writes` (line 96) are both set before `_read` runs (line 97).
- Before the change, the tests gave 9 failed and 2 passed; the 2 that passed are the guards the plan names. That
  includes the write-only file, the case that loses data today.
- tests/test_host.py: 57 passed. The implementer's full suite, with only this item in the tree: 1816 passed,
  4 skipped. check-rules exit 0; `tcw validate` clean.

Findings: none.
