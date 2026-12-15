# LeafPeek

LeafPeek is an open-source Python framework for building read-only analysis tools for MapleStory Classic
World. It works only from pictures of the game's screen: it never reads the game's memory, never sends input to
the game, never touches its files and never reads its network traffic. The design, including those rules and
the milestones, is in [`docs/design.md`](docs/design.md).

It is early. It can record the game's screen, and read your level, EXP, HP, MP, name and job from the status bar. Capture
works on Mac and Windows, and reading only works when the game draws its interface at normal size (a window up to 768 pixels
tall, or UI Size Ideal). Level digits 7, 8 and 9 are not known yet, and a name containing a capital I or a lowercase l
cannot be read, because the game draws both letters the same.

## Setup

You need Python 3.13 or newer. The label window also needs a Python that includes **Tk**, which not every
Python does:

- Python from the python.org installers, and Pythons installed by [uv](https://docs.astral.sh/uv/)
  (`uv python install 3.14`), include it.
- Homebrew's Python needs `brew install python-tk@<version>`; pyenv needs `tcl-tk` installed before the Python
  is built; on Linux it is usually a separate package such as `python3-tk`.

Using a Python installed by uv for this project leaves any other Python on the machine as it was:

```sh
uv python install 3.14 --no-bin
"$(uv python find 3.14)" -m venv .venv
.venv/bin/pip install -e '.[mac,dev]'
```

(Any Python 3.13 or newer with Tk works the same way: `python3 -m venv .venv`, then the `pip install` line.)

On Mac, capture needs **Screen Recording** permission for the terminal application you run `leafpeek` from
(System Settings → Privacy & Security → Screen Recording). `leafpeek doctor` says whether it is allowed.

### Setup on Windows

Windows 10 version 2004 or newer is needed; capture uses Windows.Graphics.Capture through the `windows` extra (PyWinRT).
The commands below are for Windows PowerShell, Windows' own shell. uv can be installed with `winget install astral-sh.uv`.

```powershell
uv python install 3.14
uv venv --python 3.14 --seed .venv
.venv\Scripts\python -m pip install -e ".[windows,dev]"
```

Commands are then run as `.venv\Scripts\leafpeek`, for example `.venv\Scripts\leafpeek doctor`. Windows asks no
permission for capture. The game is found by its window alone, and is pictured even when other windows cover it.
`.venv\Scripts\leafpeek run` works as on a Mac: it draws over the game in borderless full screen or a window (not in exclusive
full screen), never takes the keyboard from the game, and stops with Ctrl+C or Ctrl+Break in its console. The mouse wheel is
not used over the settings window: on Windows it goes to the game.

## Where recordings go

Whole recorded frames show other players' names and chat, so recordings are kept outside the repository. Never commit them.

- The **LeafPeek folder** is `~/LeafPeekData`, or the folder named by the `LEAFPEEK_DATA` environment variable. It holds the
  settings (`settings/core.yaml` and one file for each plugin in `settings/plugins/`, made with the defaults and explained by
  their comments), the overlay's places (`overlay.json`) and your own plugins (`plugins/`).
- The **data folder** holds what LeafPeek collects: recordings and captures (`recordings/`), debug pictures (`debug/`), learned
  items (`items/`), each plugin's files (`plugin-data/`), and the logs (`logs/`: `core.log` for LeafPeek's core and
  `plugins/<name>.log` for each plugin, each kept to about 1 MB with 3 older parts beside it; `log_file_kb` and
  `log_files_kept` in `settings/core.yaml` change that). Look there first when something went wrong. It is the LeafPeek folder, unless `data_folder` in
  `settings/core.yaml` names another; a change applies the next time LeafPeek starts, and nothing already collected moves.
- `tasks/` in the data folder holds what the Development plugin collected for each collection task, one folder per task
  (docs/recordings.md, "Collection tasks"). It is only for LeafPeek's developers.

`leafpeek run` saves some things by itself: a recording of each level-up, death and unreadable level while the core's
`record_moments` setting is on, and debug pictures when reading fails while `debug_pictures` is on. Both are on unless you turn
them off in `settings/core.yaml`. `leafpeek run --record` records everything whatever `record_moments` says.

## Commands

- `leafpeek read`: prints what it reads from the running game, whenever it changes, until Ctrl+C. `leafpeek read NAME` does
  the same for a recording. A value it cannot read with certainty is shown as "unknown".
- `leafpeek events`: prints what changes in the running game, such as HP or EXP, until Ctrl+C. `leafpeek events NAME` does the
  same for a recording.
- `leafpeek doctor`: checks permissions, finds the game window, checks its drawing size and takes one picture,
  with its timing. `--save NAME` keeps that picture as a recording.
- `leafpeek record NAME`: records the game window losslessly until Ctrl+C (`--duration`, `--rate`, `--note`).
  Type a line and press Return while recording to store it as a note.
- `leafpeek collect GUIDE`: guided data collection from a collection guide such as
  `guides/example.yaml`, step by step, producing one recording with sampled, pre-labelled frames.
- `leafpeek recording info NAME`: a summary of a recording.
- `leafpeek recording list`, `moments`, `cut` and `describe` (see `docs/recordings.md`): list recordings by category, make a recording of the part worth keeping, and say what each is for. A part stays whole when the
  recording it came from is deleted, and takes no extra space until then.
- `leafpeek label NAME`: a window for viewing a recording's frames and writing or checking their labels.
- `leafpeek build-templates RECORDING:FRAME ...`: builds the status bar's templates from labelled frames.
- `leafpeek check-rules FOLDER`: scans Python files for system functions, packages and commands the project's rules forbid.

## Using LeafPeek in your own program

```python
import leafpeek

engine = leafpeek.Engine()                      # the running game; Engine(frames=leafpeek.Replay("NAME")) replays a recording


@engine.on("value_changed:exp")                   # called whenever your EXP changes
def exp_changed(event):
    print(event.data["new"]["exp"])


engine.start()                                    # runs in the background
engine.state.snapshot()["hp"].value               # the current value of anything that has been read
engine.stop()
```

**Only one program at a time can take pictures of the game on a Mac.** While one is running, a second one (including `leafpeek record`) gets none,
and the first may stop getting them until the second ends. Several engines inside one program work.

`Engine(helpers=["exp_progress", "level_ups", "deaths"])` adds events for EXP gained and lost (`exp_progress`), level-ups (`level_up`) and deaths (`died`,
`revived`). `examples/exp_tracker.py` uses them to show your EXP per hour in a small window. You can write your own; see `leafpeek/helpers/`.

LeafPeek knows every item and map in the game, by the game's own IDs. `leafpeek items --find <text>` looks them up, `leafpeek items` says where the tables come from,
and `leafpeek tables update` brings them up to date after a patch (`docs/game-data.md`). `leafpeek price "Blue Avenger" --stats LUK+10 DEX+3 --asking 3999999`
says what a scrolled piece of equipment costs on average to make from a clean one, from the Market Analyzer's scans. Item and map data from OSMS Data Explorer (https://osmsdataexplorer.com), CC BY 4.0;
the game's names are © Nexon.

`leafpeek browser-check` shows what LeafPeek reads from your browser's screen sharing of the game (`docs/displays.md`).
`leafpeek browser-share` keeps one such share running, for `leafpeek browser-check --shared` and `leafpeek browser-app` to read as
often as needed while LeafPeek is changed (`docs/displays.md`).

`Engine(helpers=["gains"])` adds an event for each EXP, meso and item message at the bottom right of the game (`exp_received`, `mesos_gained`, `item_gained`). An item name that is not in the game's item table is a misreading and is told as `item_not_in_table` instead.
`examples/gains.py` prints them.

LeafPeek reads the game at every window size and in full screen when the game's **UI Size is Ideal**. (800 × 600 has not been tried.) Under Default, most sizes enlarge the interface with smoothing, which is not supported yet.

While an NPC shop is open, `engine.state.snapshot()["shop"]` holds its visible rows (names, prices and counts), the player's rows and mesos, wherever the window is. Its `visible` is false when no
shop is open, or the mouse is on the coin beside the mesos. Rows under the mouse or a description are None. `examples/shop.py` prints them.

While the inventory is open, `snapshot()["inventory"]` holds its tab, mesos and visible slots: the item, how many, and its game ID (None when several items share the name). LeafPeek recognises an item by its picture, so
it must have seen it once, with its name, in a shop or a description (`docs/items.md`). `examples/inventory.py` prints it.

`snapshot()["map"]` holds the map the player is on, from the minimap's title, with its game ID, name and street; it is
`value_changed:map` when that changes. The minimap must show its title, full or minimized. The full title's letters are learned
from recordings (`leafpeek minimap-font`), so a map whose letters were never recorded gives None, never a wrong map.
On Windows the bold letters of descriptions' names are learned the same way, from pictures that name their own item
(`leafpeek description-font --font-set windows`, docs/recordings.md).

While the mouse is on an item, `snapshot()["descriptions"]` holds its description: the name, the N of an item improved to +N, and for equipment the requirements and stats. If the game shows what you wear beside it, that comes second.
`examples/descriptions.py` prints them.

`leafpeek run` reads the running game and starts the plugins, which draw on top of it (`docs/plugins.md`). The core and plugins also run without an overlay, for example on a server (`docs/displays.md`). Three come with LeafPeek: the Debugger shows what is read and where, the
Progression Tracker counts EXP, mesos and items in sessions, and the Market Analyzer records what player shops sell and at what price, shows
beside each row of another player's shop how far its price is from the market price, green for good deals and red for bad ones, and has a web page for looking an item up (`leafpeek run --page`; it waits for the player-shop reader, which is not built yet). A Settings button at the top of the game opens a settings window that starts, stops, shows or hides each plugin, opens its settings file and its log, changes the text size, saves the picture on screen (Capture, at once or after a delay counted down on the game; the newest 1000 captures without a category are kept unless the `screenshots_kept` setting says otherwise), opens the captures, and shuts LeafPeek down; a Hide button beside it hides everything at once.
When something cannot be read for 5 seconds, it saves a picture of the game in `~/LeafPeekData/debug`, with a file that says what failed. For a message at the bottom right that cannot be read, or that names an item the table does not have, it saves a picture of the message area alone. Only the newest 100 debug pictures are kept, unless the `debug_pictures_kept` setting says otherwise; the oldest are deleted, at most 10 at a time.
It saves a recording of each level-up, death and unknown level number, starting 10 seconds before. `--record` records everything. A program that is not a plugin can draw there too:

```python
from leafpeek.overlay import Overlay, Text

Overlay(lambda: [Text(470, 8, "Hello")]).run()
```

`examples/changes.py` is a complete program. Programs with windows can use `engine.subscribe([...])` and its `poll()` instead of `on()`.

## Development

`.venv/bin/pytest` runs the tests; tests that need the running game are skipped unless `LEAFPEEK_LIVE=1` is
set. The tests never write in the home folder outside the repository; on Windows, where the system's temporary folder is inside
it, they write in `C:\Temp\leafpeek-tests` instead, which they make and clear themselves. One test compiles every file with the
oldest Python LeafPeek supports (3.13), found with uv, so install it once with `uv python install 3.13`; without it the test
fails and says so (it is skipped, with a warning, only where uv itself is missing):

```powershell
.venv\Scripts\pytest
$env:LEAFPEEK_LIVE = "1"; .venv\Scripts\pytest tests\platform_contract
```
 Work is tracked with TCW; see `AGENTS.md`. `LEAFPEEK_DEVELOPMENT=1 .venv/bin/leafpeek run` adds the Development plugin,
which lists the collection tasks in `tasks/` and records or captures for them (docs/recordings.md, "Collection tasks"), and
has a Report menu that saves the game's picture with what LeafPeek read from it, for something it failed to recognize
(docs/recordings.md, "Reports"). The project owner starts it this way whenever they play, on both computers, so the menu is
there when a miss is seen; a packaged release does not have it.
