# Milestone 2 part 2: the engine that programs connect to

## What and why

`leafpeek events` shows changes to a person. Other programs need the same changes while they do their own work, and one program must not be able to
hold up or break another.

## Product changes

- A Python program can start LeafPeek in the background, be told about the changes it asks for, and look up the current values at any time.
- It can run several engines at once, each with its own game window or recording.

## Out of scope

- Programs in a separate process (milestone 3), frames sent from another computer (milestone 4), and replaying missed events after a reconnection.
- EXP progress, deaths, rates and the EXP tracker (part 3).

## Constraints

- The rules in CLAUDE.md about the game's Terms of Service.

## References

- `docs/design.md` sections 6.1, 7.6 and 12.2
- Milestone 2 part 1: the state this part runs
- Asked on 2026-12-03: the project owner wants to continue with the main part of the system.
