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

- **1 to 4:** met.
- The reviewer checked the claim that nothing new needs withholding. An item description's owner line is only used to measure a distance and is
  never read (`leafpeek/builtin/descriptions.py`), and a gain message holds an item's name. A player shop's title and seller are the only
  words of other players that a reader returns.

## Limit, accepted

- Which dataclasses a value holds is named by hand, since readers declare no type. A reader that starts to return another one is not caught.
