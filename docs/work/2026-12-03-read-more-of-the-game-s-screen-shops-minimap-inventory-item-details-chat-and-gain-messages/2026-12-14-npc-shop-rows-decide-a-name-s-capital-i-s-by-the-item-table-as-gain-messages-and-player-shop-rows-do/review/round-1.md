---
verdict: accepted
judges: 1
decided-by: "orchestrator, on Codex's read-only review and its own reading, 2026-12-18 (autonomous run)"
---
# Review round 1

## How it was checked

- **Who reviewed.** Codex, read-only, on the whole branch (9d71678f), with six numbered questions; and the orchestrator, who read all of the change
  and did not write it.
- **Tests.** Full suite on 1976bfc5, with main merged in: 5232 passed, 117 skipped, none failed. `check-rules` exit 0, `tcw validate`
  0 errors.
- **Recorded pictures.** The builder compared 195,716 readings on all 7,028 recorded frames with main's: none differed.

## Findings

- **Codex:** no defect in how a name is decided, nor in how it is then looked up.
- **The orchestrator's question, settled:** the table is asked again for each row of each picture. Measured on six usual rows, it adds about 0.2 ms a
  picture while a shop is open.

## Acceptance criteria

- **1 to 4:** met, by the tests and the comparison above. No recording shows one of the affected names, so the new readings rest on drawn rows.
