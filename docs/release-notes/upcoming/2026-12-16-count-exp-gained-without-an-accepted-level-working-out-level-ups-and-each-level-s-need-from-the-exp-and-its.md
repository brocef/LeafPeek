## Fixed

- The Progression Tracker counts the EXP you gain even when LeafPeek cannot read your level: at levels 1 to 9 and 100 and
  up, at a level with a digit it has not learned yet, or while the mouse pointer rests on the level. Level-ups are counted
  too. The red line "EXP not counted: level not read" is gone. "EXP waits: level not read" can still show for a moment, for example
  just after a level-up while the bar is below 0.5%, and the EXP is then counted in one go.

## For plugin authors

- `level_up` events can carry `None` for the old or new level, or both, when the level-up was told from the EXP without
  reading the level.
- `exp_progress` has a new reason, `level_unknown`, for a change that cannot be counted without the level. Its `amount` is
  `None`.
- The snapshot can hold `exp` and `exp_percent` with no `level`: while the level has never been read, and after a change
  that LeafPeek could not explain from the EXP was accepted, until the level is read again.
- A group check's `resolve` may answer `"ignore"`: the later reading tells nothing about the held change, so it is not
  judged and does not count towards throwing the held change away.
