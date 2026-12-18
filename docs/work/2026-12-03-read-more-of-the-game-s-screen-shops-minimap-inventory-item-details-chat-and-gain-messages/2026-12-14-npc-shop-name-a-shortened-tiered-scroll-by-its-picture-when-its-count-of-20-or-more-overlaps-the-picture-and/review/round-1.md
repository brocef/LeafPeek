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

- **Codex:** no defect. It was asked for a way to name a wrong tier: a misread count, the pointer over the picture, and a picture that is no scroll.
- **A count misread as shorter, or not read:** the whole part is then compared, the count's own pixels do not fit, and no tier is named.

## Acceptance criteria

- **1 to 4:** met, by the tests and the comparison above.

## Autonomous decisions

- **An older test that said a count of 20 names no tier now expects the tier.** That is what the item asks for.
- **Part 2 was built though it changes nothing with today's table.** Accepted: it made the rule simpler, and a later table could need it.
