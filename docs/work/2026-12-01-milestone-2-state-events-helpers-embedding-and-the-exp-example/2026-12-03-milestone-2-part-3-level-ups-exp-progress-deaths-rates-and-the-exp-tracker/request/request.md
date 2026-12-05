# Milestone 2 part 3: level-ups, EXP progress, deaths, rates and the EXP tracker

## What and why

Programs are told that EXP changed from one number to another. Many of them want to know something further: how much was gained, whether the character
levelled up or died, and how fast it goes. LeafPeek should work that out once, for all of them, and let others add analyses of the same kind.

## Product changes

- A program can ask to be told about level-ups, EXP gained and lost, and deaths.
- A program can turn any growing number into a rate per hour.
- People can write their own analyses of this kind.
- An example program, the EXP tracker, shows all this in a small window beside the game.

## Out of scope

- A table of the EXP each level needs, and the percentage-only EXP bar.
- Running these analyses in a separate process (milestone 3).
- The labelled hour of play that the milestone's "done when" asks for.

## Constraints

- The rules in CLAUDE.md about the game's Terms of Service.

## References

- `docs/design.md` sections 8 and 12.4
- Blocked by milestone 2 part 2: these analyses run in its engine.
