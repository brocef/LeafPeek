# Review round 2: part A, after implement round 2 (25 December 2026)

**The verdict is still open.** The orchestrator decides it, and puts it at the top of this file with `judges: 1`. A fresh reviewer who did not write the code read c8152c48. This lists the findings as the orchestrator passed them on, and what implement round 3 did with each. It was written by
the agent that made the changes, so it is no review of them.

| # | Finding | Checked | What was done |
|---|---|---|---|
| 1 | Minimizing the game on a Mac loses the world: one picture of an odd size forgets everything | Right: with a world set, `m0-interruptions-3-2026-12-02` lost it at 9.68 s | Such a picture counts as none. More than 1.25 seconds of them end the world, also in play |
| 2 | The 5 seconds in play start at the last picture, also a black one | Right, by reading and by a test | They start at the last picture of the game. Black pictures end nothing while none are missing, so a map change keeps the world |
| 3 | A picture sent again counts as a picture, so no limit runs while a share stalls | Right: 410 of 200,000 made-up evenings with many stalls gave a wrong world | A known limit in the spec's section 9. See below |
| 4 | The tests pass with `EVEN` at 95 | Right | A test with paper 50 and 70 darker: 45 and 95 both fail now |
| 5 | A line that changes nothing when dropped | Right: a change of character set `_at_characters`, and the next picture of the characters did the same without it | Taken out |
| 6 | At 1 picture a second, one dropped picture at a switch loses the world | Right: 2 seconds are more than 1.25 | A known limit in the spec's section 9 |

## Why finding 3 stays a limit

- **The page cannot tell.** `browser_share.html` sends its last picture again when a second passes without a new one from the browser, and marks it `again`. `R` means the same (docs/displays.md, "The same picture again"). Neither says why nothing new came.
- **A game that stands still looks the same.** In the recordings play mostly moves: in most of them no two pictures in a row were equal. But it stood still for 3.2 seconds in `m0-interruptions-3-2026-12-02`. A minimized window gives a share nothing new either (docs/compatibility.md), for as long as it
  lasts.
- **A smaller cure was tried,** not kept: a picture sent again tells nothing from the characters until the game is seen. It left 183 of 221 wrong worlds in 100,000 evenings with stalls, and 16,938 instead of 10,643 of them lost the world.
