# Spec: level-ups, EXP progress, deaths, rates and the EXP tracker

## Capability changes

- `helpers/exp-progress`, `helpers/deaths`, `helpers/rates` (Missing to Supported).
- `extensions/helpers` (Missing to Partial): helpers of one's own run inside the engine; a separate process comes in milestone 3.

## Problem

`value_changed` (`leafpeek/engine/state.py`) gives old and new values only. Every program would have to work out gains across level-ups, and tell a death
from a misread, by itself.

## Goals

1. The `Helper` interface of design section 8, run by the engine after each observation's events.
2. The helpers `level_ups`, `exp_progress` and `deaths`, asked for with `Engine(helpers=[...])`.
3. `RateTracker`, which programs use themselves.
4. `examples/exp_tracker.py`.

## Non-goals

- Turning helpers on while the engine runs.
- Time limits for helpers (milestone 3).

## Design

- `on_observation(events, state, emit)`: `emit(kind, **data)` makes the event; the engine adds its number, time and session. This is simpler than design 8, which
  has helpers build whole events.
- **EXP across a level-up without a table.** Design 11 gives no amount then. The last reading before the level-up shows both the EXP and its percentage, so
  the level's total is known to about 0.01% when the bar is nearly full. The amount is worked out from that and marked `estimated`. Over more than one level, or
  from 0%, it stays `None` with the reason `table_missing`.
- **Deaths.** `died` waits for the EXP fall for at most 3 observations, without looking at held changes as design 8.3 says. That costs under a second.

## Acceptance criteria

1. A gain within a level gives `exp_progress` with the exact amount. A loss gives a negative one. First values give none.
2. A level-up gives `level_up`, then `exp_progress` with an estimated amount within 0.1% of the old level's total, from a reading above 10%.
3. The totals `gained`, `lost` and `net` add up and start again with a new session.
4. HP 0 followed by an EXP fall gives one `died` with the loss. Two deaths with a revival between them give two. A character already dead at the start gives none.
5. Helper events are numbered after the value events of the same observation, and `deaths` turns on `exp_progress`, in whatever order they are asked for.
6. A helper that raises an error is reported with one `problem` event, and the other helpers carry on.
7. `RateTracker` gives the rate over its window, also before the window is full, and leaves out time it is told to skip.
8. The EXP tracker shows level, EXP, EXP per hour and time to the next level, from a recording and from the running game.

## Risks

- **No recording of a death or a level-up exists.** The tests use made values, so the death rules are unproven on the real game.
