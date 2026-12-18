## Fixed

- The Progression Tracker counts the EXP you gain even when LeafPeek cannot read your level: at levels 1 to 9, at a
  level with a digit it has not learned yet, or while the mouse pointer rests on the level. Level-ups are counted too. From
  about level 57 the game shows only a percentage, which LeafPeek does not read yet, so EXP is still not counted there.
- The red line "EXP not counted: level not read" is gone. "EXP waits: level not read" can still show for a moment, for
  example just after a level-up while the bar is below 0.5%, and the EXP is then counted in one go.

## Changed

- A level-up that happened while LeafPeek was not watching (for example with the game minimised), after which your EXP is
  higher than before, is no longer counted as an estimate when your level is not read after it. Its EXP is left out of the
  total instead, and counting goes on from there. An estimate there could be wrong by a whole level's EXP, because nobody
  saw the level-up happen.

## For plugin authors

- `level_up` events can carry `None` for the old or new level, or both, when the level-up was told from the EXP without
  reading the level.
- `exp_progress` has a new reason, `level_unknown`, for a change that cannot be counted without the level. Its `amount` is
  `None`.
- The snapshot, and the `values` a display gets, can hold `exp` and `exp_percent` with no `level`: while the level has never
  been read, and after a change that LeafPeek could not explain from the EXP was accepted, until the level is read again.
- A group check's `resolve` may answer `"ignore"`: the later reading tells nothing about the held change, so it is not
  judged and does not count towards throwing the held change away.
