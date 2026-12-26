---
verdict: accepted
judges: 1
---

# Review round 1 (25 December 2026)

A fresh reviewer, an agent that did not write the code, read dcf3f80e. This lists what it found and what was done. It was written by the session that made the change, so it is no review of it. The verdict is the orchestrator's.

| # | Finding | What was done |
|---|---|---|
| 1 | `read_values` believed an empty core file at one look, so the usual data folder could take the place of the chosen one for a whole run. It did so before this change | A second look, with a test |
| 2 | No test noticed when the look before the first try was left out, and `check` has only that one | A test |
| 3 | When the player saves between the last tries at the stop, the display's change is lost, and the player is told | Named in the spec |
| 4 | Two messages said the wrong thing, or the same thing twice | Mended, with tests |
| 5 | A file of an older version, whose mending at the start is refused once and which the player then saves with another edit, turns its plugin on | Left: very narrow, and it follows the rule that a saved file is the player's word |

The reviewer let an editor and LeafPeek write one file at the same time, 400 times, on Windows. One edit was lost, in the instant between the look and the replacing that the spec names.

**Not checked by the reviewer:** a Mac, real editors, a running host with a page, and the full suite. The mends were not read by it again.

## The orchestrator's verdict

The orchestrator read all of the code at 1e17171c, the mends too, and accepts it. They wrote none of it.

## The full runs at bea97095, together with the two other changes of that evening

- **Mac:** 17,623 passed, 257 skipped; timing 152 passed, 2 skipped.
- **Windows:** 17,235 passed, 629 skipped; timing 150 passed, 5 skipped.
