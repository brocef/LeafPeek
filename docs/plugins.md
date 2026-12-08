# Plugins

LeafPeek's core reads the game. Everything that does something with it is a plugin: a program of its own that gets values and events from the core, and draws on the game through one shared overlay.

`.venv/bin/leafpeek run` starts the core and every plugin. Buttons at the top of the game hide everything, change the text size, turn each plugin on and off, save the game's picture as it is now (Capture: a recording of one picture, `capture-` and the time, in the recordings folder; see `docs/recordings.md`; ▾ and ▴ beside it set a delay of up to 30 seconds, counted down on the game, so that the mouse can be put on an item first), and shut LeafPeek down (after a second click). Drag the handle (⠿) to the left of these buttons, or of a plugin's panel, to move it. LeafPeek remembers the text size, the Capture delay, and the places for each resolution of the game.

| Comes with LeafPeek | |
|---|---|
| Debugger | everything that is read and where, with each item outlined and described, and what was noticed last |
| Progression Tracker | EXP, mesos and items in sessions that you start, pause and end |
| Market Analyzer | what player shops offer and sell, and at what price; items cheaper than usual marked on the game; a web page to look an item up (its usual price, history and current listings). It waits for the player-shop reader, which is not built yet |

Your own plugins go in `~/LeafPeekData/plugins`. Each plugin's files are in `~/LeafPeekData/plugin-data/<name>`, with its log in `log.txt`.

## The rules

They come from the game's Terms of Service, and hold for every plugin (design section 2). A plugin never:

- reads, writes or attaches to the game process's memory;
- sends keystrokes, mouse clicks or any other input to the game;
- changes, adds, removes or, while running, reads the game's files;
- reads the game's network traffic, or asks the operating system about its connections.

`.venv/bin/leafpeek check-rules <your plugin's folder>` finds system functions that break them. LeafPeek cannot stop a plugin that does, so only use plugins that you trust.

## Writing one

A folder with two files. `plugin.yaml`:

```yaml
title: Kill Counter
command: [python, main.py]       # "python" is the one LeafPeek runs with; any other program works too
events: [exp_received]           # what it is told about (docs/design.md, sections 7.5 and 8)
on: true                         # whether it starts with LeafPeek; this is the default
```

`main.py`:

```python
from leafpeek.plugin import Box, Button, Plugin, Row

plugin, kills = Plugin(), []

@plugin.on("exp_received")
def gained(event):
    kills.append(event.data["amount"])

@plugin.draw                     # several times a second
def draw(state):
    place = state.areas.get("exp_text")
    return [Row(f"{len(kills)} kills"), Row(Button("Reset", kills.clear)), *([Box(place.x, place.y, place.width, place.height)] if place else [])]

plugin.run()
```

- **Rows** are the plugin's panel. The host decides where it goes, and the player can move it. No two buttons of a plugin may have the same text, and it can have 30.
- **`Box`, `Line` and `Text`** are placed on the game's picture, in its pixels.
- `state.values["level"].value` is a value, and `state.areas` says where each is read. `plugin.data_folder` is for the plugin's own files, and `@plugin.on_start` and `@plugin.on_end` are for reading and saving them.

## On a web page, and for other programs

A plugin does not know who shows it. Its panel also works on a web page without extra work (docs/displays.md). Two things are optional:

```python
@plugin.data                     # for programs and pages that want more than the panel
def data():
    return {"kills": len(kills)}
```

`web/index.html` in the plugin's folder replaces the page that shows its panel. It gets `data`, `panel` and the rest with `postMessage`, and sends clicks back (docs/displays.md has the messages). A page can send clicks of its own, such as `search Opal`; `@plugin.on_click` gets the ids that are not buttons (a button always wins). The page runs without an address of its own, so its
scripts and styles belong in the file itself, and it cannot use `fetch`. `leafpeek run --page` shows the plugins on a web page at http://127.0.0.1:8770.

A plugin that crashes, or reads nothing for 10 seconds, is started again, and is turned off after 5 crashes in 10 minutes. It never stops the core or another plugin.

## In another language

One JSON object per line. The plugin reads them on standard input and answers on standard output. Standard error goes to its log.

| From the host | Holds |
|---|---|
| `hello` | `protocol` (1), `data_folder` |
| `event` | `event`: `kind`, `session`, `time`, `sequence`, `data` |
| `state` | `time`, `values`, `areas`, `scale`, `text_size` |
| `click` | `id` of a button |
| `goodbye` | nothing; save and end within 2 seconds |

The only answer is `draw`, which replaces the one before. `data` is optional, and can be any JSON value:

```json
{"type": "draw", "shapes": [{"shape": "box", "x": 1, "y": 2, "width": 3, "height": 4, "colour": "#00ff00"}],
 "panel": [{"colour": "#ffe060", "parts": [{"text": "12 kills"}, {"button": "Reset", "id": "reset"}]}],
 "data": {"kills": 12}}
```
