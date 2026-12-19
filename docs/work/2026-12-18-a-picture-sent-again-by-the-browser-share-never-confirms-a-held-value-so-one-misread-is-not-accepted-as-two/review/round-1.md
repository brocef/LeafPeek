---
verdict: accepted
judges: 2
decided-by: "orchestrator, on Codex's read-only review and its own reading, 2026-12-18 (autonomous run)"
---
# Review round 1

## How it was checked

- **Who reviewed.** Codex, read-only, on the whole change at f240ab06, with six numbered questions; and the orchestrator, who read all of the change
  and did not write it.
- **Tests.** Full suite on the Mac on 27e1765e, with main merged in: 5,259 passed, 117 skipped, none failed. On Windows on 021e3054:
  5,030 passed, 321 skipped. `check-rules` exit 0, `tcw validate` 0 errors.
- **Recorded play.** Main (afd81604) and this branch (b24b7404, the same program code) gave exactly the same 3,289 events on 42 recordings, 7,213 pictures, each with the level as read and with it hidden. No recording has a false level-up or a picture sent again, so this shows that nothing else changed; the new behaviour rests on the tests.

## Findings

1. **Codex and the orchestrator, accepted, fixed in round 2:** a new picture could be replaced by its own resend before the engine read it, and then
   reached the engine marked as a repeat. Reproduced by the orchestrator. The engine now treats a picture as a repeat only when it took that picture.
2. **Codex, no defect:** nothing stays held for ever while new pictures come, and no check or share is wrongly lost while only repeats come.

## Acceptance criteria

- **1 to 7:** met, by the tests.
