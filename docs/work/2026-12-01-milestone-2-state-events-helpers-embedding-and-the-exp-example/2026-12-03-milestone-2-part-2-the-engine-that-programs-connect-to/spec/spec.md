# Spec: the engine that programs connect to

## Capability changes

- `apps/embed` (Missing to Partial): engines run inside a Python program, from local capture or a recording.
- `state/events` (stays Partial): subscriptions are added; catching up after a lost connection comes with milestone 3.

## Problem

`leafpeek/tools/read.py` and `leafpeek/tools/events.py` each have their own loop over the running game, and only they can use it. `GameState`
(`leafpeek/engine/state.py`) has no thread, so a program would have to write that loop itself.

## Goals

1. `leafpeek.Engine(frames=...)` with `start()`, `stop()`, `on()`, `subscribe()` and `state.snapshot()`, as design 12.2 shows.
2. Inputs: `LocalCapture()` for the running game and `Replay(path)` for a recording.
3. Subscriptions as design 7.6 says: each has its own queue, a slow or failing program affects only itself, and nothing is dropped silently.
4. `leafpeek read` and `leafpeek events` use the engine, and their own loops go.

## Non-goals

- `serve_apps`, `StreamInput`, `PushInput`, engine names, run identifiers and `resume` (milestones 3 and 4).
- Worker processes and time limits for extensions (milestone 3).
- Slow readers on their own thread: there are none yet.

## Design

- An input gives the engine one observation at a time: a frame, or the reason there is none. The engine's thread reads it, updates the
  state and hands the events to every subscription.
- `on(kind)` delivers on a thread of its own. `subscribe(kinds)` returns an object with `poll()`, for programs with windows.
- A kind is an event's kind, or `value_changed:hp` for the events that hold that value.
- Frequent events are HP, MP, and the level and EXP group. `GroupCheck` and `ValueDefinition` get a `frequent` mark.
- `snapshot()` can be called from any thread.

## Acceptance criteria

1. The example in design 12.2, without `serve_apps`, runs against a recording and prints its changes.
2. An `on()` function that never returns does not delay another subscription or the engine. One that raises is logged and is called again.
3. Two subscriptions to the same kind each get every event, in order of their numbers.
4. With 1,001 frequent events waiting, the oldest is dropped and one `events_dropped` event gives the kinds and the number. Other events are kept.
5. With more than 10,000 events waiting, the subscription closes, and its next `poll()` returns `subscription_closed` with the reason.
6. Two engines replaying different recordings at once give the same events as each alone.
7. `stop()` returns within 2 seconds, also while a capture is waiting or an `on()` function never returns. No thread keeps the program from ending.
8. An error inside the engine's loop gives a `problem` event, and the engine carries on with the next observation.
9. `leafpeek read` and `leafpeek events` print the same as before on `m0-smoke-2026-12-01`, and work on the running game.

## Risks

- **Threads.** Faults in timing are hard to reproduce. The state is used only by the engine's thread; programs get unchangeable copies.
- **Interfaces that change later.** Design 17 freezes them only in milestone 5.
