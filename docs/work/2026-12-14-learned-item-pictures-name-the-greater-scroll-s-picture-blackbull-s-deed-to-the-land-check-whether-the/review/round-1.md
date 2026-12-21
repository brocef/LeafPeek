---
verdict: accepted
judges: 1
decided-by: "orchestrator, 2026-12-19 (autonomous run)"
---
# Review round 1

## How it was checked

- **Who reviewed.** The orchestrator, who read all of the change and did not write it. No second reviewer.
- **What was looked for.** Every way a name reaches a learned picture: first kept, seen again, read from the player's file, and read by `browser-app`, which may
  not write the file. Each refuses a scroll's picture. The player's file is changed only in the entries of the four scroll pictures.
- **Tests.** Full suite on the Mac on 11f50c8a, with main and the minimap letter-gap fix merged in: 5,343 passed, 117 skipped, none failed. `check-rules`
  exit 0, `tcw validate` 0 errors. Not run on Windows.

## Findings

None to fix. That the deed really has the scrolls' picture is worked out, not seen. The fix does not depend on it.

## Acceptance criteria

All seven met, by implement round 1 and the tests.

## Autonomous decisions

- **The deed loses its name too,** also in the Etc tab, where no scroll can be. No name is better than a wrong one (design 6.4).
- **The four shipped pictures decide, not a second name.** Otherwise a player who never points at a scroll would keep the wrong name.
