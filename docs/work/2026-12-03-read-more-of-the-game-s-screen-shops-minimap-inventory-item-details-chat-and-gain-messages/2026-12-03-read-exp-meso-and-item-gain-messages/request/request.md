# Read EXP, meso and item gain messages

## What and why

The game lists what you gain at the bottom right of the screen: EXP, party bonus EXP, mesos and items. Programs should be told about each one. The status bar shows
only EXP, and only its total.

## Product changes

- A program can ask to be told about every EXP, meso and item message, once each.

## Out of scope

- Other messages in the same place, such as quest messages, until a recording shows them.
- Window sizes other than 1366 × 768.
- Full names of items: the game shortens long ones ("Horny Mushroo...").

## Constraints

- The rules in CLAUDE.md about the game's Terms of Service and about recorded frames.

## References

- The recording `gameplay-2026-12-03`, in the data folder
- Asked by the project owner on 2026-12-03, who can record other places, amounts and backgrounds.
