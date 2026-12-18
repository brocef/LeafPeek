---
verdict: accepted
judges: 2
decided-by: "orchestrator, on Codex's read-only review and its own reading, 2026-12-18 (autonomous run)"
---
# Review round 1

## How it was checked

- **Who reviewed.** Codex, read-only, on the whole branch (9d71678f), with six numbered questions; and the orchestrator, who read all of the change
  and did not write it.
- **Tests.** Full suite on 1976bfc5, with main merged in: 5232 passed, 117 skipped, none failed. `check-rules` exit 0, `tcw validate`
  0 errors.
- **Recorded pictures.** The builder compared 195,716 readings on all 7,028 recorded frames with main's: none differed.

## Findings, all settled in round 2

1. **Codex, accepted: `descriptions.candidates` did not find "Zelya's Bronze...".** Reproduced by the orchestrator.
2. **The orchestrator, accepted: the tool that learns letters could learn a second apostrophe.** The branch gave it the table's curly spelling. With
   two letters of the same ink, names with an apostrophe would have two readings and stay unread. The builder showed it with "Fire Boar's Tooth".
   Letters are now learned in the straight form only.
3. **The orchestrator, accepted: the same comparison elsewhere.** `leafpeek items --find`, the Market Analyzer's search, learned pictures and
   `tools/learn_pictures.py` are fixed.
4. **Left as it is, accepted:** the Market Analyzer's match of a row and a description. It is for equipment, and no equipment has such a name. A test
   fails if a table refresh brings one.

## Acceptance criteria

- **1 to 4:** met, by the tests. Round 2 changed no code that reads a picture, so the comparison of recorded frames still holds.

## Autonomous decisions

- **The five items got the same fix as the two maps.** The fault and its place are the same.
