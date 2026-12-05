# Milestone 2 part 1: follow the character

## What and why

`leafpeek read` shows what each picture says. Programs need more: a steady record of the character that filters out one-picture
mistakes, knows when the game could not be seen, notices a change of character, and says what changed. Every plugin builds on this.

## Product changes

- `leafpeek events [RECORDING]` prints what changed, as it happens, from the running game or a recording.

## Out of scope

- The engine that programs embed, with subscriptions (part 2).
- Level-up, EXP progress, death and rate tracking, and the EXP tracker example (part 3).
- Display settings other than those the status bar reader supports.

## Constraints

- The rules in CLAUDE.md about the game's Terms of Service.
- The project owner has one character, at level 41, and keeps a shop open. Deaths, level-ups and character switches are tested with made-up
  readings until they can be recorded.

## References

- `docs/design.md` sections 6.6 and 7.1 to 7.5: the rules this part builds
- Milestone 1 part 1: the readings it uses
- Asked on 2026-12-03: the project owner wants to continue with the main part of the system, without waiting for every display setting.
