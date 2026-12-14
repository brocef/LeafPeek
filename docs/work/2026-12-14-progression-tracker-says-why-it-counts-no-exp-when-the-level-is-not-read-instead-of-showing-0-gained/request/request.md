# Progression Tracker says why it counts no EXP when the level is not read

On the Windows PC on 2026-12-14 the owner saw the Progression Tracker show no EXP gained while playing, although the EXP
itself read correctly (257,321 rising to 297,903). The cause: `leafpeek/helpers/exp.py` (`ExpProgress`) uses only accepted
changes that include the level, so it can tell a level-up from EXP lost, and the level never read, because
`leafpeek/builtin/templates/level.json` has the digits 0 to 6 only and the character is level 48.

Counting EXP without the level is not safe: a level-up that cannot be seen looks like EXP lost (both sessions agreed,
2026-12-14). The real fix is the missing digits (docs/recordings.md, "A new level digit"), handled separately with labels
the owner confirms. This item is the small honest part: while the level is not read, the tracker says so, for example
"EXP gained: level not read (a digit is not learned yet)", rather than a 0 that looks like nothing was gained.

## Origin

The owner, 2026-12-14, in play on Windows. The Mac session suggested the wording.

## References

- leafpeek/plugins/progression_tracker/main.py `rows`: where the EXP lines are drawn.
- leafpeek/helpers/exp.py: why EXP needs the level.
- docs/recordings.md, "A new level digit": the fix for the cause.
