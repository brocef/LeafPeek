## Fixed

- When LeafPeek could not read your level, two misreads of your EXP could look like a level-up and add a whole level's EXP
  that you never gained, and then stop counting EXP for the rest of the time you played. The next true readings now take
  that level-up back, the Progression Tracker's EXP falls back to what you really gained, and counting goes on.

## For plugin authors

- After such a correction, `value_changed` can show the level falling, and `exp_progress` gives a negative amount that takes
  back what was counted. The `level_up` that was sent for it is not taken back.
