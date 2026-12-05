# Spec: follow the character

## Capability changes

- `tools/events` (new, Supported): as a player or developer, I can see what changes in the game, as it happens or from a recording.
- `state/values` and `state/sessions` (Missing to Partial): they work inside one process, for the status bar's values.
- `state/events` (Missing to Partial): events come in a fixed order. Subscriptions and catching up come in part 2.

## Problem

`analyse()` (`leafpeek/engine/analysis.py`) describes one frame and remembers nothing. A one-frame mistake, a covered status bar, or a
different character would reach programs as if it were a real change.

## Goals

1. Keep an accepted value for everything read, with when it was read and whether it is visible now (design 7.2, 7.3).
2. Hold unusual changes until later readings confirm them, using rules that the extensions supply (design 7.1, 7.2).
3. Follow sessions and gaps, and never mix two characters' values (design 7.3, 7.4).
4. Report changes as numbered events in the order of design 7.5.
5. `leafpeek events [RECORDING]` prints them.

## Non-goals

- The engine's background thread, `on()`, `subscribe()`, and several engines in one process (part 2).
- Level-ups, EXP progress, deaths and rates (part 3).
- Display-mode and panel events, `value_added` and `helper_restarted`: what they report does not exist yet.
- The EXP table. Without it, the level and EXP check of design 6.6 is skipped, as that section says.

## Design

- `GameState` takes one observation at a time: either a frame's readings, or the reason there was no picture. It returns the events. It
  uses no clock, thread or picture of its own, so made-up readings can test every rule.
- Rules come from the extension, as design 7.1 and 6.6 say: `ValueDefinition` for single values, and `GroupCheck` for values accepted
  together. The status bar supplies the built-in rules in the table of design 7.2.
- A group is judged only when all its values were read in the same frame.
- `leafpeek events` feeds `GameState` from a recording, or from the running game through the same capture code as `leafpeek read`.

## Acceptance criteria

Each is a test with made-up readings unless it says otherwise.

1. An ordinary change is accepted at once, with `old` and `new`. The first value in a session has `first = True` and no `old`.
2. Every row of the table in design 7.2 is tested for both outcomes: confirmed, and thrown away with nothing announced.
3. A held change is thrown away after 3 undecided observations. A group is never half-updated.
4. A covered value keeps its last accepted value and is marked not visible. A change after a gap has `across_gap = True`.
5. Failed captures pause and resume the session without ending it. A lost window, or a window with another identifier, ends it.
6. Each of the four causes in design 7.4 starts an identity check. During it nothing is announced. The same name continues the session, a
   different confirmed name starts a new one, and after 30 seconds without a name the continuity rule decides.
7. No value event compares values from two sessions.
8. Events are numbered without gaps and ordered as in design 7.5.
9. `leafpeek events m0-smoke-2026-12-01` ends with the same values as the last frame `leafpeek read` prints, and prints no change that
   is not in the frames.
10. `leafpeek events` prints changes from the running game.

## Risks

- **Level digits.** Only 0, 1 and 4 are known. At level 42 the level is unknown, so the whole level and EXP group stops updating until
  a frame with a 2 has been recorded and the templates rebuilt.
- **Rare situations are not recorded.** Deaths, level-ups and character switches are tested only with made-up readings.
