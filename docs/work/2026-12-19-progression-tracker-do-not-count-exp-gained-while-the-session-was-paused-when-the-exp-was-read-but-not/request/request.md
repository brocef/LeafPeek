# Progression Tracker: do not count EXP gained while the session was paused when the EXP was read but not accepted

On Start and Resume the Progression Tracker notes whether the EXP is up to date, so that a gain which began before the click is left out. It asks
whether the EXP is `visible`. That only says that it was read in the last picture: a reading that is held back, or not judged, leaves the old value in
place and is visible all the same. The gain accepted next is then counted in full, though part of it was made while the session was paused.

It should ask whether the value is current: its `read_at` is at or after `state.picture_time` (design 7.3, "Whether a value is current").

## Two sequences that show it

Made-up readings through the real `GameState`, the EXP helper and the tracker's `Session`:

1. **A level-up with the level covered.** Level 42, 353,364 EXP, 99.00%; pause. The level is covered and the EXP reads 92 (0.02%), then 1,500 (0.38%) for two
   seconds. Resume. The EXP reads 2,000 (0.51%), then 2,100 (0.54%). The session shows 5,669 EXP; about 600 came after Resume.
2. **A jump after the EXP was covered.** 1,000 EXP, 50%; pause. The EXP is covered for two seconds, then reads 1,400 (70%), which is held back. Resume. It
   reads 1,400, then 1,410. The session shows 410 EXP; only 10 came after Resume.

## Where

`leafpeek/plugins/progression_tracker/main.py`: `rows` sets `_exp_visible`, and `Session.resume` and `Session.add` use it. `add` leaves a gain out only when it also
crosses a gap (`across_gap`), so look at both conditions.

## Origin

Found on 2026-12-19 by the work on `2026-12-06-decide-whether-a-value-held-back-as-unusual-should-count-as-visible`, which looked at everything that reads `visible`.
