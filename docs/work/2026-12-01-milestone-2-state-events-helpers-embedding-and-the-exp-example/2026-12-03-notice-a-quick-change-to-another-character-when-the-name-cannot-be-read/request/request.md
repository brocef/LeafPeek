# Notice a quick change to another character when the name cannot be read

Design section 7.4 allows two situations that can report wrong or missing changes, for characters whose name cannot be read (a name with a capital
I or a lowercase l, or a name that is covered):

- Switching to a character with a higher level in under 10 seconds starts no identity check, so the new character's values enter the old session.
- One misread lower level silences every value for 30 seconds.

The design's rules need to change before the code does.

## Origin

Review round 1 of milestone 2 part 1, 2026-12-03.

## References

- `docs/design.md` section 7.4
- `leafpeek/engine/state.py`

## Added 2026-12-04

From the review of "EXP goes on when only the level cannot be read": when neither the name nor the level can be read (a name with I or l, and a level with a digit that was never seen) and the status bar was away for 12 seconds,
the session ends as `character_unknown` after 30 seconds, and nothing is accepted until a level can be read.
