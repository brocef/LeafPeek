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

- **1 to 3:** met. The reviewer searched too: no JPEG file is tracked, and test_host.py alone names one, a blank picture it makes itself.

## Autonomous decisions

- **Forbid them in tests, rather than allow them as an extra check.** AGENTS.md and CONTRIBUTING.md already forbid them, and no test used one.
