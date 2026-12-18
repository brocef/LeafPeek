---
verdict: accepted
judges: 1
decided-by: "orchestrator, 2026-12-18 (autonomous run)"
---
# Review round 1

## How it was checked

- **Who reviewed.** The orchestrator, who read all of the change and did not write it. No second reviewer: the branch changes two test files
  and one design section, and no code that runs.
- **Tests.** Full suite on Windows on 3025fc3e, the last code commit: 4,738 passed, 310 skipped. On the Mac, with main merged in (2c575958):
  test_os_boundary.py, test_reading_privacy.py and test_host.py, 105 passed. `check-rules` exit 0, `tcw validate` 0 errors.

## Acceptance criteria

- **1 to 4:** met. Each form has a case, and the builder saw each give nothing on main's finder, but for the one main already found.

## Autonomous decisions

- **A `:=` in a comprehension that surely runs is now reported too, when the name held a command before.** Accepted. The finder cannot tell
  whether a comprehension runs, and a needless report costs less than a missed command.
