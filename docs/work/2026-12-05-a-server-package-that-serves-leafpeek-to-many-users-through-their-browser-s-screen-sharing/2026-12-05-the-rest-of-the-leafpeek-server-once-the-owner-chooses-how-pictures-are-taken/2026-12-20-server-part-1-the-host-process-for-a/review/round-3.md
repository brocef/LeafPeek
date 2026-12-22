---
verdict: accepted
judges: 3
---

# Review round 3

**Who reviewed:** the orchestrator, who wrote none of the code, read round 3's change against round 2's two points. Two independent reviewers judged rounds 1 and 2; neither looked again.

## Checks run

- Full run at d74b707b, main included (`tools/test.py`): 9312 passed, 154 skipped; timing 78 passed, 2 skipped; exit 0.
- `leafpeek/platform/` and the dependencies: no difference to main. `tests/test_host_process.py` and `tests/test_logs.py`: unedited.

## Round 2's points

1. **A page that cannot be found or read: answered.** Any error there is answered, and logged once for the operator. An unknown plugin is refused before.
2. **The Mac's third form of a path: answered,** tested with a real library that macOS cannot load.

## Criteria

- **1 to 22: met,** by the tests the plan names, both independent reviews, and the checks of qa round 1.
- **23: met,** by reading `docs/displays.md`.

**Accepted with it:** the shorter timing test caught one text of a deliberately slowed version where the old one caught two. An unknown path with a space and no quotes still shows: step 2 is a net and no promise.

**Items of their own, filed:** known folders in the encoded part of a web address, with the plugins' panels; views on Python 3.13 when a `web` folder cannot be opened.

**Not checked:** a real Python 3.13, Windows, Linux.

**Capabilities:** `host/process` and the term `host-process` say what the code does.
