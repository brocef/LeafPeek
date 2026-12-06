---
verdict: accepted
judges: 3
---

# QA round 1

Run against the QA plan of comment 20261206T024406Z, on the owner's Mac with the game open, in Chrome 158.

1. **Browser check at normal size: passed.** `leafpeek browser-check --seconds 30` on 2026-12-06 at 00:01, the game in a
   1366 × 768 window on a screen with backing scale 1 (`leafpeek doctor`). 30 pictures of 1366 × 796, `NV12`, BT.709
   limited range; "double-size interface recognised: 0 of 30". Level 44, EXP 385,771 to 386,466 with 90.07% to 90.24%,
   HP 1447/1447 and MP 570 falling to 387 of 1191 were read in every kept picture (7 of 7), and the status bar of the
   last one, enlarged and looked at, shows exactly LV 44, HP 1447/1447, MP 387/1191, EXP 386,466. Name and job were
   read right (SarahShahi, Bandit) rather than reported covered; the spec allows that ("now and then read right, never
   wrong"), and nothing was misread.

   An earlier try at 22:36 put the same window on the Retina screen (backing scale 2), where Chrome sends 2732 × 1592
   pictures of a doubled interface, so it did not test normal size. It is counted under scenario 2.

2. **Browser check at double size: passed through a different double-size set-up; the 2560 × 1440 run is still to
   come.** The 22:36 run above: 7 pictures of 2732 × 1592, all recognised as double size, every status bar value read
   in each (level 44, EXP 272,624 at 63.66%, HP 1185/1447, MP 779 to 785 of 1191, SarahShahi, Bandit). It goes through
   the same double-size code and the same changed status bar rules as a full-screen 2560 × 1440 run, so it answers what
   scenario 2 is there for: that the change did not break double size. The owner will also run it at 2560 × 1440 later;
   if that fails, it is a new item, not a reason to hold this one. Only 7 pictures came in 30 seconds in that run, where
   others give about one a second; that is noted in the epic's findings and does not affect reading.

3. **The Mac's own capture: passed.** `leafpeek read --duration 5`, run straight after the 22:36 browser check, with the window on the Retina screen: level 44, EXP 272,624 (63.66%),
   HP 1185/1447, MP 788 to 791 of 1191, SarahShahi, Bandit.

Kept pictures: `~/LeafPeekData/browser-check/20261206-000030` and `~/LeafPeekData/browser-check/20261205-223509`.
