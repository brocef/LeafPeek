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

1. **Codex, accepted, fixed in round 2:** a level-up confirmed by a reading of the level could still be undone by two misreads of the old level.
2. **Codex, accepted, fixed in round 2:** taking back the EXP of a false level-up could be announced as a death while HP was out of sight.
3. **Codex, no defect:** the amount taken back is right after several gains, a loss or a second level-up.
4. **Codex, not taken up here:** a new event for plugins when a level-up is withdrawn. Filed as
   2026-12-18-tell-plugins-when-a-level-up-already-announced-is-withdrawn.

## Acceptance criteria

- **1 to 7:** met, by the tests.

## Autonomous decisions

- **The `level_up` already sent stays.** The question was whether plugins get a new event, a new field, or only documentation. Codex argued for a new
  event, so that no plugin repeats LeafPeek's reasoning. The orchestrator chose documentation: an event adds to the plugin interface, which is the
  owner's choice, and nothing that ships with LeafPeek keeps a count from `level_up`.
