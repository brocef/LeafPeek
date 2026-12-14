---
verdict: accepted
judges: 1
---

# Review round 1

The Mac session reviewed the change. It did not write it.

## Checks

- **Mac identity check** (docs/recordings.md, "A new level digit", step 4): passes.
  - Coverage: every built-in extension over all 77 Mac recordings (6,841 frames), base 9d6bc2b against a4b08b9.
  - 97 frames differ, all allowed and all in auto-new-level-digit-20261211-113610: frames 0 to 15 and 19 to 99 go from
    unreadable to 47, and the badge shows 47 by eye. Nothing else changes in any frame.
  - So the 7 built from Windows pictures reads correctly on the Mac. No Mac recording shows an 8, so the 8 is untested on
    Mac pictures; being artwork, it is expected to read there the same way.
- **Whole suites:** Mac 2898 passed, 46 skipped, 0 failed, with check-rules 0. Windows 2656 passed, 271 skipped, 0 failed.

## Criteria

1. **Met.** `level.json` only gains "7" and "8" (13x11), and 0 to 6 are an exact byte prefix of the new file.
2. **Met.** With the old `level.json`, `test_status_bar` fails exactly the 4 new cases.
3. **Met.** Every level read in the ten Windows recordings matches its label (implement round 1).
4. **Met.** The identity check passes, as above.
5. **Met.** Both suites pass, check-rules gives 0, and tcw validate reports 0 errors.
6. **Left to qa:** the Progression Tracker counting EXP in play on Windows.

The fixtures are status-bar crops only, with the name's line identical to level-40's empty one, and no names or chat.
Capabilities: `reading/status-bar` changed, as declared.
