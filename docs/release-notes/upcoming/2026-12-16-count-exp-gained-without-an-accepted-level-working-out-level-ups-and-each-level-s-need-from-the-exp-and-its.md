## Fixed

- The Progression Tracker counts the EXP you gain even when LeafPeek cannot read your level: at levels 1 to 9, at a
  level with a digit it has not learned yet, or while the mouse pointer rests on the level. Level-ups are counted too,
  though at levels 1 to 9 some may be missed. From about level 57 the game shows only a percentage, which LeafPeek does not
  read yet, so EXP is still not counted there.
- The red line "EXP not counted: level not read" is gone. "EXP waits: level not read" can still show for a moment, for
  example just after a level-up while the bar is below 0.5%, and the EXP is then counted in one go.

## Changed

- After a level-up that happened while LeafPeek was not watching (for example with the game minimised), and that left you with
  more EXP than before, EXP now waits until your new level is read. The level-up is then counted as an estimate, as before.
  LeafPeek used to tell such a level-up from the EXP alone, and a misread percentage could look the same and add a whole
  level's EXP that you never gained.

## For plugin authors

- `level_up` events can carry `None` for the old or new level, or both, when the level-up was told from the EXP without
  reading the level.
- `exp_progress` has a new reason, `level_unknown`, for a change that cannot be counted without the level. Its `amount` is
  `None`.
- The snapshot, and the `values` a display gets, can hold `exp` and `exp_percent` with no `level`, when LeafPeek
  began counting this character's EXP without it. The level is there once it has been read twice.
