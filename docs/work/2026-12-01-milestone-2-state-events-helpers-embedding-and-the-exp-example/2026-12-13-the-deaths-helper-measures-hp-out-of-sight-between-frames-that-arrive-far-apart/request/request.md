The deaths helper (leafpeek/helpers/deaths.py) counts HP as out of sight only in observations where the snapshot shows it not visible. Two blind spots follow:

- An identity check's length, which decides whether it can hide a death (SHORT_CHECK, 2 seconds, design 8.3), is measured from the frame that starts the check, not from the last frame in which HP was seen. If frames arrive seconds apart without a no_picture observation in between, HP can be hidden for longer than the measured time.
- The older rule has the same blind spot between any two frames: if two frames with HP above 0 arrive several seconds apart and nothing in between says no picture was taken, a death and revival between them counts as HP seen throughout, so the EXP fall is taken as a misread.

A possible fix: treat a gap of more than GAP (1 second, leafpeek/engine/state.py) between two observations as HP out of sight, and measure a check from the last frame in which HP was seen. Found in the code review of 2026-12-06-test-and-decide-how-the-deaths-helper-treats-an-exp-fall-right-after-an-identity-check.
