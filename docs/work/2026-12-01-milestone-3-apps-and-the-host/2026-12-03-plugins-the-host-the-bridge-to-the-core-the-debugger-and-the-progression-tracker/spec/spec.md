# Spec: plugins

## Capability changes

- `host/manage-apps`, `host/isolation`, `apps/connect`, `apps/overlay` (changed: a first part exists).
- `tools/overlay` (changed: it is the debugger plugin now).
- `plugins/progression-tracker` (new).

## Problem

What is drawn on the game, and what is counted, is fixed in one command. Nobody can add to it without changing LeafPeek, and a mistake in it stops everything.

## Goals

1. A plugin is a program in its own process. It gets values and events from the core, and draws through one shared overlay.
2. A plugin that crashes, hangs or sends nonsense never stops the core, the overlay or another plugin.
3. Plugins can be turned on and off from the overlay while playing.
4. The debugger and the progression tracker are ordinary plugins: they use nothing that another plugin could not.

## Non-goals, for now

- Installing plugins from packages into their own Python environments, settings screens, and frames for plugins.
- Plugins on another computer, over a WebSocket (design 12.3). The messages are made so that they can travel over one later.

## Design

**The host**, `leafpeek run`, replaces `leafpeek overlay`. It runs the engine, the overlay and the plugins. It keeps what needs pictures: `--record`, recordings of level-ups and deaths, debug pictures, and the list of
items to look up.

**A plugin** is a folder with a `plugin.yaml` (title, command, and the events it needs) and its program. Two are in the package; others are in the data folder's `plugins` folder.

**The bridge** is one JSON object per line on the plugin's standard input and output. This needs no new dependency, opens no port, works in any language, and ends with the host. Standard error goes to the plugin's own log.

| From the host | |
|---|---|
| `hello` | the protocol's version, and a folder for the plugin's own data |
| `event` | one of the events it asked for |
| `state` | the values, where each was read, the time, and the size of the game's picture and interface; several times a second |
| `click` | the id of one of its buttons |
| `goodbye` | save and end, within 2 seconds |

| From the plugin | |
|---|---|
| `draw` | everything it wants to show; it replaces what it sent before |

A `draw` has **shapes**, placed on the game's picture, and a **panel**: rows of text and buttons that the host places, so that plugins do not cover one another and the player's text size applies to all.

**Isolation.** Each plugin has its own threads for reading and writing, and is a process group of its own, so Ctrl+C reaches only the host. Only the newest `state` waits; events wait under the rules of design 7.6. A plugin that
crashes, or reads nothing for 10 seconds, is started again after 1, 2, 4 and 8 seconds, and turned off at the fifth time in 10 minutes. Its drawing goes away at once, and the overlay says so. The host refuses anything that
the operating system might not be able to draw. The host always runs all built-in helpers.

**The overlay's own buttons:** hide or show everything, text size, and one to turn each plugin on or off.

**The Python kit**, `leafpeek.plugin`, wraps the messages: `@plugin.on(kind)`, `@plugin.draw`, `plugin.run()`.

**The progression tracker.** A session is started, paused, resumed and ended with buttons. Paused time, time without the game, and what is gained in a pause do not count. An ended session stays on screen until the next one
starts, and is added to a file in the plugin's data folder. A session that is not ended is kept, paused, when the plugin or the host stops. It goes on when the character changes. EXP comes from the status bar, which also counts
what the messages miss. EXP lost in deaths is shown apart.

## Acceptance criteria

1. Both plugins work over the running game, and together show what `leafpeek overlay` showed.
2. With a plugin that crashes, one that never reads, one that never ends and one that sends nonsense, the others go on working.
3. A session's totals leave out the paused time, and survive stopping the host.
4. The core has no code for either plugin.

## Risks

- A plugin that prints to its standard output would damage the messages. The kit sends prints to the log instead.
- The overlay is one step (about a tenth of a second) behind a plugin's values.

## Changes after the spec review (2026-12-03)

A separate read-only agent reviewed this spec while the first version was being built. Its first five findings (stopping, bad plugin files, nonsense drawings, slow plugins, and wrong totals) and the sixth (buttons that move) are answered
above. The rest, about recordings that are made without asking and about names, is a work item of its own.
