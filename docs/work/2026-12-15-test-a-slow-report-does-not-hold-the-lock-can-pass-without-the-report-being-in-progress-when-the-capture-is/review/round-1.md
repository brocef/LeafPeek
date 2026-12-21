---
verdict: accepted
judges: 1
decided-by: "orchestrator, 2026-12-18 (autonomous run)"
---
# Review round 1

## How it was checked

- **Who reviewed.** The orchestrator, who read all of the change and did not write it. No second reviewer: only two tests and their helpers change.
- **Tests.** `tools/test.py` on the Mac on 786b1f11, with `test-speed-mac` at e293c413 merged in: 5,516 passed, 115 skipped, then 20 passed, 2 skipped, exit
  code 0. `check-rules` exit 0, `tcw validate` 0 errors. Not run on Windows.

## Findings

None to fix. One point was looked at closely: `assert not lock.waited.is_set()` would fail by chance if the capture's own thread ever met the lock while
`ask` holds it. It cannot: `ask` takes the lock twice, both times before `capture_to` starts that thread (`leafpeek/host/collecting.py`).

## Acceptance criteria

All five met, by the evidence table of implement round 1.

## Autonomous decisions

- **Built on the test speed-up's branch,** because that branch already changed the waits in the same file. It can be merged only after the owner has
  approved the speed-up.
