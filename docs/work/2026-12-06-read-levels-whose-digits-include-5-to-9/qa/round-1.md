---
verdict: accepted
judges: 1
decided-by: Brian Cefali
---

# QA round 1

Decided by the project owner at the game on 2026-12-06, after seeing the evidence below. The character is level 45.

1. **Level 45 through the browser share.** With the game shared once through `leafpeek browser-share`,
   `leafpeek browser-check --shared --seconds 5` read `level: 45` (before this change: `not read: unreadable`).
   `leafpeek browser-app`, restarted with the new template, ran a new progression tracker session: after 49 seconds,
   "EXP gained 10", "EXP per hour 513", and a time to level, where before it stayed at 0.
2. **The Mac's own capture.** Not run live: `leafpeek run` draws its overlay over the game, which earlier today made the
   browser share send black pictures. Covered instead by the Mac's own lossless recording
   `auto-new-level-digit-20261206-003202`: every frame showing the badge reads 44 before the level-up and 45 after it
   (`test_the_level_reads_44_then_45_through_the_level_up`). The owner accepted that.

Not tested: digits 6 to 9, not yet seen.

## Verdict

Accepted by the owner.
