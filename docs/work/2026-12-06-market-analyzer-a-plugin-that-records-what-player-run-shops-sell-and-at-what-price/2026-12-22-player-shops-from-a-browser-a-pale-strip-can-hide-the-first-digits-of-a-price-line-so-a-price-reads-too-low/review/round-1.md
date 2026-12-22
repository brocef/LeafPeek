---
verdict: accepted
judges: 1
---

# Review round 1

**Who reviewed:** the orchestrator, who wrote none of the code, read the whole change against the spec: one constant and two checks. No second reviewer read it.

## Checks run

- Full run at d0551c91, main included (`tools/test.py`): 8752 passed, 154 skipped;23 passed, 2 skipped; exit 0.
- `leafpeek/platform/` and the dependencies: no difference to main.
- **LeafPeek's own capture on Windows, the condition for merging: met.** Measured on the owner's PC by the Windows session, with main (33d68f3c) and with this branch. No line began anywhere but at column 4, and the checksums of the rows are the same in both.

| Pictures from Windows | Frames with a shop | Name lines | Price lines | Rows read, before and after |
|---|---|---|---|---|
| 28 recordings and 535 single captures | 758 | 3,862 | 3,841 | 3,657 of 4,317 |
| Captures of the collection tasks | 151 | 873 | 884 | 870 of 905 |

  A line counts only where the script could measure it. One picture could not be opened, in either tree. That the 535 are LeafPeek's own captures was told from their names.
- By the worker, not run again here: 495 browser pictures and 7,028 recorded frames read as before.

## Criteria

All eight are met: 1 to 4 by the new tests, which failed before; 5 by the comparison; 6 by the full run; 7 and 8 by reading. The helpers that draw rows still test what they did (`implement/round-1.md`).

**Left open, as the spec says:** an 8 that becomes a 3, and a name whose last word is hidden. A chosen row in a player's shop was never seen.

**Capabilities:** the gaps of `reading/player-shops` say what the code does.
