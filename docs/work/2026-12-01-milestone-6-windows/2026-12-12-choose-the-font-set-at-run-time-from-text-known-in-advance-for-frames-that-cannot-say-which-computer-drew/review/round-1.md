---
verdict: accepted
judges: 1
---

# Review round 1

**Who reviewed:** the orchestrator, who wrote none of the code, read the whole product change against the spec and the item's last comment. No second reviewer read it.

## Checks run

- **Corrected on 2026-12-22, after the merge: the full run at 4a3a23ad failed.** 1 failed, 9516 passed, 154 skipped; timing 80 passed, 2 skipped; exit 1. The failure is `tests/test_clips.py::test_the_pictures_come_from_the_computer_of_the_input`.
  This round first said that the run had passed. The orchestrator wrote that without reading the result, and accepted and merged the change with a failing test.
  The item of 2026-12-22 on a picture source that names its own computer repairs it.
- `leafpeek/platform/`, the dependencies and `tests/test_host_process.py`: no difference to main.

## What was looked at

- **`B`** is as settled: keys optional, unknown ones ignored, each replaces the last whole, `ask` answered by part 1's own function, wrong content refused with nothing changed. The browser's text is quoted nowhere.
- **A picture said again keeps its letters.** Without this, one EXP message counted three times in a test. It stands in `Engine.process`, so it holds for every source of pictures.
- **`system_of`** moved next to the inputs, and one function still holds the rule.

**Only D1 to D3 are built.** The detection of letters from the pictures stays unbuilt, as decided on 2026-12-19, until a player reports a game that runs elsewhere than the browser. Its rule is kept in the spec.

**Not checked:** a real browser share, since no server sends `B` yet.

**Capabilities:** `frames/push` and `host/process`, and the term `host-process`, say what the code does.
