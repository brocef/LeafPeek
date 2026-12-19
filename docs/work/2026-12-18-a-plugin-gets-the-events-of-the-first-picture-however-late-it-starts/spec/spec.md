# Spec: a plugin gets the events of the first picture

## Capability changes

`leafpeek.capabilities/apps/connect` (changed): a plugin that starts with LeafPeek gets every event it asked for from the first picture
on; one started later gets those from its start on.

## Problem

A plugin's subscription (its own queue of the events it asked for) is made too late.

- `Host.start` starts the engine (`leafpeek/host/host.py:174`) and then the host's own thread (line 175). That thread's first step
  starts the plugins one after another, each with a new process (`leafpeek/host/plugins.py:689`), and subscribes each one only after
  its process has been started (line 692).
- `Subscriptions.publish` offers an event only to the subscriptions that exist then (`leafpeek/engine/subscriptions.py:113-118`).
- `stint_started` and `game_window_found` are made once, at the first picture (`leafpeek/engine/state.py:153-155` and `205`).

So a first picture read before line 692 is lost to that plugin. The later a plugin comes in the list, the longer the time, since it
waits for the ones before it to be started. The host's own subscription does not have this fault: it is made in `Host.__init__`
(`host.py:109`).

### Who is affected, and what each gets today

| When the plugin starts | Events it gets today | State it gets |
|---|---|---|
| With LeafPeek | from its subscription on; the first picture's may be missing, by chance | all of it, at once |
| Turned on later | from its subscription on; never the first picture's | all of it, at once |
| Again after a crash | from its new subscription on; those between the crash and the new start (1 second or more, `plugins.py:736`) are lost | all of it, at once |

Only the first row depends on chance. The other two are the same every time.

### What the documents promise

- `docs/plugins.md` says nothing about which events a starting plugin gets. Line 40 says only that `events` is "what it is told about".
- Design 7.6 gives every plugin a subscription of its own and says that "nothing is ever dropped silently". A plugin that misses the
  first picture is not told so.
- Design 7.6, "Reconnecting", promises missed events to a plugin that reconnects, and otherwise a fresh state. That is for plugins
  on another connection and is not built. It never promises events made again.

## Goals

- A plugin that is on when LeafPeek starts gets every event it asked for, from the first picture on, however long its process takes.
- `docs/plugins.md` says what a plugin can rely on, also when it is turned on later or started again.
- Reading the game never waits for a plugin.

## Non-goals

- Events from before a plugin was turned on, or from between a crash and the new start (choice B below).
- Keeping recent events in the engine, and resuming from a sequence number (design 7.6, not built).
- The stint number in the `state` message. A plugin learns it from its next event.
- Removing ended subscriptions from the engine's list. They take no events (`subscriptions.py:42`).
- Any change to the list of events or to a message's form.

## Choices

### A: subscribe before the engine can read (recommended)

A subscription needs no process, only the list in `plugin.yaml`. For a plugin that is on, it is made when the host is made, which is
always before `Engine.start`. The process still starts later, and the events wait for it.

- Cost: one queue per plugin for the time until its process starts. A few lines in `leafpeek/host/plugins.py`.
- What can go wrong: a subscription left behind when the process never starts. The design below ends it.
- The events are the original ones, each once, with their own `time` and `sequence`.

### B: a plugin that joins late is first told where things stand

There are two ways, and each costs more than it gives.

- **The original events, kept by the engine.** A plugin started again after a crash gets the same `stint_started` twice, in two runs.
  One that counts stints in a file counts one too many, unless it also saves the `sequence`.
- **Events made again.** Each needs a new `sequence`, from a count that only the engine's thread may move on
  (`leafpeek/engine/state.py:189-192`), and a `time` that is either old or untrue. A plugin could not tell them from a real new
  stint without a new field.

A late plugin already gets the whole state at once, and a `picture_time` that is not `None` says that the game is being read.
B would also not replace A: the first values' events would still be missing.

### C: change nothing and document it

It costs nothing, but a plugin author would have to handle a case that comes by chance, and mostly on slow computers.

### Not taken: the first picture waits for the plugins

This is the request's first idea. A needs no waiting, and a plugin that cannot start would hold up reading.

## Design

1. **On at the start.** A plugin whose `started` setting is true is subscribed as `Running` is made, so within `Host.__init__`.
2. **Started later.** `Running.step` subscribes just before it starts the process, if there is no subscription yet. The events that
   come while the process is being started are then kept too.
3. **The subscription ends with the run.** It ends when the plugin is turned off and at every crash, also when no process was ever
   started: the command could not run, or the plugin was turned off before the first step. Today `turn` and `crashed` end it only
   when there is a process (`plugins.py:627` and `728`).
4. **After a failed start** the next try subscribes anew. One rule then covers every later start: events from the moment LeafPeek
   begins to start the plugin.

The order of messages stays: `hello`, the waiting events, then the state (`plugins.py:312-320`). So a plugin handles the first
picture's events before it first draws.

### Limits on waiting events

No new limit is needed. The queue is an ordinary subscription, with the rules of design 7.6:

- At most 1,000 frequent events wait (`MOST_FREQUENT`). The oldest is dropped, and `events_dropped` says so.
- With more than 10,000 in all (`MOST`), the subscription closes. The step then counts `subscription_closed` as a crash, "is too slow
  for its events" (`plugins.py:700-702`), and the plugin is started again as after any crash.
- Once the process runs, a step passes on events only while at most 100 messages wait for it (`MOST_WAITING`).

Reading is not held up. The engine's thread only adds to a queue under a short lock (`subscriptions.py:40-61`), and never waits for a
process, a pipe or the host's step.

### The plugins that come with LeafPeek

| Plugin | Asks for | What changes |
|---|---|---|
| Debugger | `stint_started`, `game_window_found` and others | Its list always shows the first picture's events. They are kept in a list of five and shown once each. |
| Progression Tracker | `game_window_found`, `exp_progress` and others | Nothing. `game_window_found` acts only after the game was away (`main.py:80`), and no event counts until a session is resumed (`main.py:90`). |
| Market Analyzer | no events | Nothing. |
| Development | no events | Nothing. |

No event is handled twice: a run has one subscription, and `poll` empties it.

### The same fault elsewhere

Every other subscriber was checked. None has it:

- the host's own (`host.py:109`) and the Watcher's (`leafpeek/host/diagnostics.py:105`, made in `leafpeek/tools/run.py:116` before
  `host.start()` in line 121);
- the examples and the README, which subscribe before `engine.start()`;
- `leafpeek events` and `leafpeek/tools/moments.py`, which use what `Engine.process` returns.

## The click before the first state

**A player cannot cause it in practice, so it is left as it is.**

- While a plugin is not running, a click to it is dropped (`plugins.py:659-662`), and the view holds no drawing of it
  (`plugins.py:557-560`).
- The step that starts a plugin sends the first state in that same step (`plugins.py:705`). A click is handled at a later step at the
  earliest, since a step handles clicks before it starts plugins (`host.py:337` and `357`).
- The click could overtake the state only if the state was still unwritten, because waiting messages are written first
  (`plugins.py:317-320`). Writing it does not need the plugin to read, unless the events before it fill the pipe.
- So an old drawing would have to be clicked in the moment between two steps and the write. After a crash, the drawing has then been
  gone from the view for at least 1 second.

If it did happen, nothing would break: the id goes to the plugin's `on_click` function, if it has one (`leafpeek/plugin.py:255-260`).
The click of a plugin's own page works that way on purpose.

## Acceptance criteria

Each is checked by a test that waits for a result, never for a fixed time.

1. An event published after `Plugins` is made and before its first step reaches a plugin that is on. The plugin's first accepted
   drawing already shows it.
2. A `Host` whose engine handles a picture before the host starts: the Debugger's panel lists `stint_started` and `game_window_found`,
   each once.
3. A plugin that is off at the start has no subscription. Once turned on, it gets an event published after its start and none from
   before.
4. A plugin turned off and on again gets no event published while it was off, also when it was turned off before the first step.
5. After a start that fails, the subscription takes no more events. The next try makes a new one.
6. With more than `MOST` events published before the first step, the publishing returns without a step. The first step then reports "is
   too slow for its events", and the plugin runs again after its wait.
7. `docs/plugins.md` says which events a plugin gets in the three cases of the table above.

## Risks

- **A burst at the start.** The first step may send the events of several pictures at once. These are few, and the limits above hold.
- **A start that fails once** loses the first picture's events, though the second try works. The plugin still gets the state. Keeping
  them would let events wait through every retry for a plugin that may never start.
- **Events older than the plugin.** An event's `time` can be earlier than the plugin's start. That is true, and the guide will say so.

## Records to change

- `docs/plugins.md`: a short section, "Which events a plugin gets".
- `docs/design.md`, section 7.6: when a plugin's subscription is made and ended, and why nothing is sent again to a late plugin.
- `docs/capabilities/apps/connect`: one sentence.
- `docs/release-notes/upcoming/`: a note under "For plugin authors". A player sees only the Debugger's list, which needs no note.

## Open questions

Both change what plugins are promised, so the orchestrator decides.

1. **May the guide promise every event from the first picture to a plugin that is on when LeafPeek starts?** Recommended: yes (choice A).
2. **Does a plugin that is turned on later, or started again, get `stint_started` and `game_window_found`?** Recommended: no. The guide
   tells authors to read the state instead. If an author needs the stint's number at once, a field in `state` would serve better than an
   event sent again, as an item of its own.

**Decided by the orchestrator on 2026-12-18 (autonomous run): yes to 1, no to 2,** for the reasons given under choices A and B. The plan follows
this.

## QA plan (for the orchestrator to post)

Environment: LeafPeek on the owner's Mac, with the game open and the Debugger on.

- Start LeafPeek while the game is open. Expected: the Debugger's list of recent events holds `stint_started` and `game_window_found`,
  each once.
- Turn the Debugger off and on in the settings. Expected: it draws again, and the list starts empty until something happens.
- Start LeafPeek with the Progression Tracker on. Expected: its saved session is there, paused, with the same numbers as before.
- Not tested: a plugin by another author, and the start on Windows.
