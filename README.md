<p align="center"><img src="docs/brand/leafpeek-banner.png" alt="LeafPeek: An Open Source Ecosystem. Play smarter." width="100%"></p>

# LeafPeek

LeafPeek is an open-source Python framework for building read-only analysis tools for MapleStory Classic World. It works only
from pictures of the game's screen. It never reads the game's memory, never sends keystrokes or clicks to the game, never
touches its files and never reads its network traffic ([design, section 2](docs/design.md#2-rules-that-cannot-be-broken)).

It is an unofficial fan project, not made or endorsed by Nexon ([Disclaimer](#disclaimer)).

## Features

- **Reads the screen**: the status bar (level, EXP, HP, MP, name, job), the map, the EXP, meso and item messages, NPC and
  player shops, the inventory, and the description of the item under the mouse.
- **A Python library** for your own tools, with events for changes, level-ups, deaths and gains.
- **An overlay** drawn on top of the game, and three **plugins** that use it.
- **Complete tables** of the game's items and maps, by the game's own IDs.
- **Recordings**: record the game losslessly, replay it through the same readers, and keep only the parts you need.

## Status and limitations

LeafPeek is early: this is version 0.1.0 ([release notes](docs/release-notes/v0.1.0.md)). While the number starts with 0,
the interfaces for plugins, displays and Python programs may change between versions. `leafpeek --version` prints the version
you have. Each feature's known gaps are listed under [docs/capabilities/](docs/capabilities/).

### Systems and screen size

- **Supported:** macOS 26 with the game under CrossOver, and Windows 11 with the game in its own full screen. Other macOS
  versions, Windows 10, and the game in a window on Windows are untested.
- **UI Size Ideal** on a Mac in a window of 1024 × 768, 1280 × 720, 1366 × 768, 1920 × 1080, 1920 × 1200 or 2560 × 1440,
  and in full screen at 1024 × 768, 1280 × 720 or 1366 × 768; on Windows only full screen at 2560 × 1440 (a window there
  is untested). 800 × 600 and anything taller than 1440 are untested. **UI Size Default** only on a Mac in a window of
  1024 × 768, 1280 × 720 or 1366 × 768: taller windows and full screen smooth the interface, which is not supported yet.
- **Not supported:** capturing the game on Linux (reading pictures pushed to LeafPeek on Linux is untested), Windows older
  than 10 version 2004, and the overlay over exclusive full screen.
- **On a Mac only one program at a time can take pictures of the game.** A second one (`leafpeek record` included) gets
  none, and the first may get none until the second ends. Several engines inside one program work.
- A browser's screen sharing is supported only from Chrome, on a Mac or Windows, and fewer readers work from it. Other
  browsers are untested.

[docs/compatibility.md](docs/compatibility.md) lists every setup tested so far and what is still untested, with the
evidence for each.

### Not read yet

- Levels 1 to 9 and levels of 100 or more. EXP is counted without the level, wherever the game shows the EXP as a number.
- The EXP bar from about level 57, where the game shows only a percentage. EXP is not counted there.
- Names with a capital I or a lowercase l, which the game draws the same.
- Equipment stats in most item descriptions on Windows: only a few are read so far.

Inventory items are named by their picture, so LeafPeek must first see each one with its name, in a shop or a description
([docs/items.md](docs/items.md)). A map whose title letters were never recorded gives no map, never a wrong one.

## How it works

```mermaid
flowchart TB
    Game["The game's window"]

    subgraph Live["Live pictures"]
        Mac["Mac capture (ScreenCaptureKit)"]
        Win["Windows capture (Windows.Graphics.Capture)"]
        Browser["Browser screen sharing"]
    end

    Saved["Recordings saved earlier"]
    Rec["A recording, replayed (leafpeek.Replay)"]

    Tables["Tables of the game's items and maps"]

    subgraph Engine["The engine (leafpeek.Engine)"]
        Readers["Readers: status bar, gain messages, NPC shop, player shop, inventory, minimap, item descriptions"]
        State["Game state: accepted values and events"]
        Helpers["Helpers: level_ups, exp_progress, deaths, gains"]
    end

    Program["Your own program"]
    Plugins["The host's plugins: Debugger, Progression Tracker, Market Analyzer, your own"]

    subgraph Displays["Displays"]
        Overlay["The overlay: drawings on top of the game"]
        Page["Web page"]
    end

    Game -->|"pictures of the screen, nothing else"| Live
    Saved --> Rec
    Live --> Readers
    Rec --> Readers
    Tables --> Readers
    Readers --> State
    State --> Helpers
    State --> Program
    Helpers --> Program
    State --> Plugins
    Helpers --> Plugins
    Plugins <-->|"views, and clicks and settings back"| Overlay
    Plugins <-->|"views, and clicks and settings back"| Page
```

Pictures come live from the game's screen or from a saved recording. The readers turn each picture into values, checked
against the item and map tables; the game state accepts them and announces changes as events. Your program or the plugins
use those, and the plugins are shown by displays. Nothing is ever sent back to the game.

### Where each part must run

`leafpeek run` puts every part on the player's computer. Only the game, its screen sharing and the overlay have to be there:

```mermaid
flowchart LR
    subgraph Player["Player's computer"]
        Game["The game"]
        Tab["A browser tab sharing the game's screen"]
        View["The web pages, in the player's browser"]
        Overlay["The overlay (only for drawings on top of the game)"]
    end

    subgraph Server["Web server"]
        Host["The host: engine and readers, plugins, item tables, saved data"]
        Page["The web pages, served from here"]
    end

    Game -->|"the screen"| Tab
    Tab -->|"screen pictures"| Host
    Host <-->|"views, and clicks and settings back"| Overlay
    Host <-->|"views, and clicks and settings back"| Page
    Page <-->|"shown in, and clicks back"| View
```

There are two ways to use LeafPeek:

- **Easiest:** use a web app that somebody hosts, through your browser, with nothing installed; install the overlay only if
  you want drawings on top of the game. None is available yet. Developers can build one of their own with the pieces in
  [docs/displays.md](docs/displays.md).
- **Local (optional):** run everything on your own computer, to share no data with a web server or to develop LeafPeek.
  This is what [Install](#install) sets up today.

**The official LeafPeek web app** will be LeafPeek's own site for the first way. It is built with the library and is no part of it,
and it is not open yet: [official-web-app/](official-web-app/README.md) says more.

## Install

You need [git](https://git-scm.com/) and Python 3.13 or newer. The steps use [uv](https://docs.astral.sh/uv/), which installs
a Python for this project alone. The `mac` or `windows` in square brackets in the `pip install` line is an **extra**, an
optional set of packages, here for capture on that system. The steps get the newest code, which may already hold changes made
since the version named above.

### Mac

In Terminal, after installing uv (for example `brew install uv`):

```sh
git clone https://github.com/brocef/LeafPeek.git
cd LeafPeek
uv python install 3.14 --no-bin
"$(uv python find 3.14)" -m venv .venv
.venv/bin/pip install -e '.[mac]'
source .venv/bin/activate        # in each new Terminal window, so that `leafpeek` is found
```

Capture needs **Screen Recording** permission for your terminal application (System Settings → Privacy & Security →
Screen Recording). `leafpeek doctor` says whether it has it.

### Windows: allow long file paths first

Some of the repository's paths are longer than Windows' usual limit of 260 characters, so `git clone` fails unless both of
these are set first.

1. **Windows**, once per computer, in a PowerShell opened with **Run as administrator** (or in Group Policy: Computer
   Configuration > Administrative Templates > System > Filesystem > "Enable Win32 long paths"). Then sign out and in, or
   restart.

   ```powershell
   New-ItemProperty -Path "HKLM:\SYSTEM\CurrentControlSet\Control\FileSystem" -Name "LongPathsEnabled" -Value 1 -PropertyType DWORD -Force
   ```

2. **Git**, which has its own setting: `git config --global core.longpaths true`

To check: `Get-ItemProperty -Path "HKLM:\SYSTEM\CurrentControlSet\Control\FileSystem" -Name LongPathsEnabled` shows
`LongPathsEnabled : 1`, and `git config --global core.longpaths` prints `true`.

### Windows: install

In PowerShell, after installing uv (`winget install astral-sh.uv`):

```powershell
git clone https://github.com/brocef/LeafPeek.git
cd LeafPeek
uv python install 3.14
uv venv --python 3.14 --seed .venv
.venv\Scripts\python -m pip install -e ".[windows]"
.venv\Scripts\Activate.ps1      # in each new PowerShell window, so that `leafpeek` is found
```

If PowerShell refuses to run `Activate.ps1`, give each command its full path instead, such as `.venv\Scripts\leafpeek doctor`.

### Without uv

Any Python 3.13 or newer works: `python3 -m venv .venv` (on Windows `py -m venv .venv`), then the `pip install` line. On Windows,
`py` finds only a Python installed from [python.org](https://www.python.org/downloads/) or registered in the same way, not one
that uv installed.

### Updating

Stop LeafPeek. In the `LeafPeek` folder run `git pull`, then the `pip install` line for your system again. Your settings and
saved sessions are kept in another folder and stay as they are.

### Tk, for two extras

The label window (`leafpeek label`, a developer tool) and [`examples/exp_tracker.py`](examples/exp_tracker.py) also need Tk,
Python's window toolkit. Pythons from python.org and uv include it; Homebrew's needs `brew install python-tk@<version>`.

## Quick start

With the game open:

```sh
leafpeek doctor     # checks permission, finds the game's window, checks its interface size, takes one picture
leafpeek run        # reads the game and starts the plugins, shown at http://127.0.0.1:8770; Ctrl+C stops it
```

`leafpeek run` shows the plugins on a web page on this computer and prints its address; nothing is drawn on the game. The
page has a sidebar with each plugin and whether it is on, off or has a problem; an Overview; a page for each plugin; and Settings, where the core's and each plugin's settings can be changed. **Pictures per second** there
says how many pictures of the game LeafPeek reads each second at most (1 to 5, usually 4): fewer leaves more of the computer to the game, but at 1 many short messages are missed.
The Overview is for a look while you play. First come the cards of the Market Analyzer and the Progression Tracker, then your character's name, job, level, EXP, HP and MP
and what LeafPeek is reading, then the other plugins, and last those you turned off. When something in the game does not read, a line beside the heading says so.
Each plugin can be turned on and off there, and its buttons work. `--port` picks another port. LeafPeek does not start on a port that another program, or another LeafPeek, already serves; it says so in one line.

`leafpeek run --overlay` also draws the plugins on top of the game, with **Settings** and **Hide** buttons at its top. The
settings window starts, stops, shows and hides each plugin, saves the picture on screen (**Capture**), opens the web page (**Open web UI**) and shuts LeafPeek down
([docs/plugins.md](docs/plugins.md)).

### On Windows

- The game is pictured even when other windows cover it.
- With `--overlay`, the overlay works in a window or borderless full screen, not exclusive full screen, and never takes the
  keyboard.
- Stop LeafPeek with Ctrl+C or Ctrl+Break in its console.
- With `--overlay`, the mouse wheel does not scroll the settings window; it goes to the game.

## Plugins

Three plugins come with LeafPeek.

### Debugger

Shows everything that is read and where, outlined on the game, and each part that does not read, with the reason.

### Progression Tracker

Counts EXP, mesos and items in sessions you start, pause and end.
Its card on the web page's Overview has the session's buttons, the EXP and mesos you gained, and both per hour: over the last 10 minutes, and below that over the whole session.

**Items** are counted from the game's messages, of which many are missed, most of all in a party. So the tracker also counts them from your inventory, when you show it:

- **At the start** it asks you to open the inventory and show equip, use and etc. Scroll each tab from its top to its end. `Not now` hides the line, and it goes by itself after five minutes.
  If you click it and never show a tab, you are not asked again in that session.
- **While you play,** each message counts at once. Whenever a tab is open, its items are set to what is in the bag.
- **After a shop, a pause or another character** it asks again, since what you bought, sold or stored is no gain and no loss. Show the bag before you sell, too.
- **At End** you have a minute to show the same tabs once more, or click `Finish`.

What the rows say, once a tab was seen:

- `Horny Mushroom Cap: 20 (checked in your bag)`: your bag has 20 more than at the start. This is only for etc, and only if you showed the tab soon after Start, before the first drop. What came and
  went between two looks cannot be told apart, and what you took out of the storage or got in a trade looks like a drop. It never stands while something in the tab has no name here.
- `at least 21`: the messages told of so many, or the bag shows them, and there can be more. A piece of equipment that you took off while its tab was closed counts here too, since nothing on the screen tells it from a drop.
- `Leaf (etc)`: a name that is a thing in two tabs says which one it is.
- `Blue Potion: at least 12 gained, at least 50 used or gone`: in the use tab nobody can tell a potion that you drank from one that you threw away or traded. Arrows count in the same way.
- `etc: 4 things have no name here, so their drops count only from messages`: LeafPeek does not know their pictures.

If you never show the inventory, everything is as before: `20 × Horny Mushroom Cap`, from the messages alone.

### Market Analyzer

Records what player shops sell and for how much. Beside a row of another player's shop it shows how far the price is from
what the item sold for, green for a good deal and red for a bad one, once it has seen that item sold in 3 or more other shops. Until then `-` stands there.
After it stand the price it read in the row and the item's market value, both for one item: `1,050, market sold 1,190`. "Sold" is what the item sold for in those shops in the last days,
and `market -` means that too few were seen sold. What other shops ask is shown in your own shop and on the web page.
On a line below stands the last price you listed that item for in your own shop, and how long ago.
A sold row has its price and market value too, light on dark, with no percent and without your last price.
Your own shop shows the percent and the price too, and below them both market values, `market sold 1,190, listed 1,300`. Where one is not known it says `-`, as in `market sold -, listed 450`. The percent compares with the sold one there too. It is in black there, since cheap is good for a buyer and not for you; the last price you listed is not repeated there.
While the game asks you for a price, the labels go so that they do not cover its window; beside items with a short name and a price below 10,000 they can stay.
Equipment that can be scrolled has `hover to check` first, for sale or sold, in your own shop too: hold the mouse on the row for a moment and LeafPeek
keeps the piece's stats and remaining enhancements with its price. Two pieces alike in item and price each need their own hover, and `could not read` means to try again.
When you visit the shop again within 7 days, a piece you hovered before does not ask again, also when it has sold, unless LeafPeek cannot tell it from another one.
While something is missing, the panel says what, and what to do, such as `Move the mouse off the list to read the row`. Prices are recorded with or without this.
A piece you hovered is compared only with others that were hovered and have the same main stats (for a weapon its attack, for a hat its STR, DEX, INT, LUK, critical stats and accuracy) and the same enhancements left, seen in the last 30 days.
Once 3 other shops had sold such a piece, its row shows the percent and the market value as above, with the age of the newest price: `880K, market sold 1.00M, 12d ago`. Until then it says what the piece is and the few prices
it sold for: `DEX 6, 7 left` and `2 shops sold 320K-410K`. `clean, average` is a piece with the usual main stats and all its enhancements left; below any other piece stands what that one goes for: `clean, average: sold 15,000`. In your own shop, what shops ask for such pieces is shown too: `DEX 7, 7 left` and `880K, market listed 1.00M`.
Equipment that takes no scrolls is priced by its name, like other items. A name that different items share, such as Leaf, gets only the recorded price and `market -`, and so does equipment you did not hover. What is shown beside a row needs `--overlay`.

Each of these can be hidden: open Settings on the game, choose the Market Analyzer, and turn off Deals, Values, Own prices or Checks. Its web page and its records stay the same.

Its card on the web page's Overview lists the rows of the open shop that are in sight, in the shop's order, each with its percent and its price for one. Only a price that reaches your good or bad deal setting is green or red there,
`hover` stands where a row still waits for your mouse, and a violet row is covered now and shown as it was last read.

On its page on `leafpeek run`'s web page, "Under the mouse" shows the name and stats read of the item you hold the mouse on, and says whether they are kept for its row or what to do. "Shop open now" shows the same for each row of the shop open in the game, your own shop too, with how many shops a market value rests on, or why there is none. A row that something covers stays there as it was last read, in violet, and says how long ago that was.

Where the seller's name does not read, mostly because the seller's own character stands over it, the rows that read are shown all the same, on the game and on the page, but nothing of the shop is recorded, and no deal is marked: it can be your own shop.
Under the name of equipment that can be scrolled stand the stats and enhancements left that your hover read, or `not checked`.
Below that it lists every item it has recorded, with its icon, what it sold for and what it is listed for, the lowest price now and how the price went over
the last 7 days. Click an item in any of these lists, or search for it, to see its price history, your own last price and who lists it now. 
For equipment that can be scrolled the list has the prices of a `clean, average` piece, from the pieces you hovered in the last 30 days, and `none checked: hover one` where there are none. Click it to see the prices of pieces with other
stats: `Show` picks a piece that was seen, and buttons such as `DEX 6` or `0 left` change one number. The figures, the history and the lists of what is for sale and what was sold then show only pieces with those stats.
Rows that you did not hover stand apart, under "Not checked", and count for no price.

Below the list are the newest listings.

### Your own

Put them in `plugins/` in the LeafPeek folder, which is `~/LeafPeekData` and not the folder you cloned (below); [docs/plugins.md](docs/plugins.md) shows how to write one, in any
language. LeafPeek cannot stop a plugin from breaking the rules, so use only plugins you trust; `leafpeek check-rules
<folder>` scans one's Python files.

## Where LeafPeek keeps its files

| Folder | Where | What it holds |
|---|---|---|
| The LeafPeek folder | `~/LeafPeekData` (on Windows `%USERPROFILE%\LeafPeekData`), or the `LEAFPEEK_DATA` environment variable's folder | Settings (`settings/core.yaml`, and `settings/plugins/`, explained by their comments), what you chose on the overlay, such as its text size, and where you put things (`overlay.json`), your plugins (`plugins/`) |
| The data folder | The LeafPeek folder, unless the `data_folder` setting names another | Recordings and captures (`recordings/`), debug pictures (`debug/`), learned items (`items/`), items' icons (`item-icons/`), plugins' files (`plugin-data/`), logs (`logs/`) |

When something goes wrong, look in the logs first ([docs/plugins.md](docs/plugins.md#logs)).

### Saved by itself

Unless turned off in `settings/core.yaml`, `leafpeek run` saves:

- a recording of each level-up, death and unreadable level, from 10 seconds before to 15 seconds after (`record_moments`).
  **Each can take more than 100 MB, and none is ever deleted by itself:** delete those you do not want from `recordings/`;
- a picture when something cannot be read for 5 seconds or a new item's name is shown shortened, and one of the message area
  alone when a message cannot be read (`debug_pictures`; the newest 100 are kept, or `debug_pictures_kept`).

Both show other players' names and chat, so do not share them ([docs/recordings.md](docs/recordings.md)). The Market Analyzer
keeps the names and shop titles of the players whose shops you open, with no limit, in `plugin-data/`.

## What LeafPeek contacts

LeafPeek itself contacts one web site while it runs: osmsdataexplorer.com, for the icons of items that its tables show. It downloads an icon when it is first
shown, keeps it, and may renew it after 30 days. That site can see your internet address and which icons were asked for. LeafPeek sends it
nothing else: no picture of your game, no character name, nothing it has read. To stop this, turn off `item_icons` under Settings; tables then
show names alone. The `leafpeek tables` commands, for developers, also download files.

## Commands

`leafpeek --help` lists every command, and `leafpeek <command> --help` explains one. The everyday ones follow.

### Starting and checking

| Command | |
|---|---|
| `leafpeek run` | Reads the game, starts the plugins and shows them on a web page. `--overlay` also draws on the game; `--port` picks the page's port; `--record` records everything. `--page`, once needed for the page, is still accepted and changes nothing. |
| `leafpeek doctor` | Checks that LeafPeek can see the game. |
| `leafpeek browser-check` | Shows what LeafPeek reads from a browser's screen sharing ([docs/displays.md](docs/displays.md)). |
| `leafpeek check-rules FOLDER` | Scans Python files for what the rules forbid. |

### Reading and recording

| Command | |
|---|---|
| `leafpeek read [NAME]` | Prints the status bar's values as they change, from the game (as many pictures a second as chosen in the settings) or a recording. |
| `leafpeek events [NAME]` | Prints every change, from the game (as many pictures a second as chosen in the settings) or a recording. |
| `leafpeek record NAME` | Records until Ctrl+C. Type a line and press Return to add a note. |
| `leafpeek recording ...` | `info`, `list`, `moments`, `cut`, `describe` ([docs/recordings.md](docs/recordings.md)). |

### Items and prices

| Command | |
|---|---|
| `leafpeek items --find TEXT` | Looks up items and maps by name. |
| `leafpeek tables update` | Updates the item and map tables after a patch ([docs/game-data.md](docs/game-data.md)). |
| `leafpeek tables icons` | Lists again, after a patch, which names that several items share have one icon ([docs/game-data.md](docs/game-data.md#the-items-icons)). |
| `leafpeek price NAME --stats ...` | The average cost of making a scrolled piece of equipment from a clean one ([docs/plugins.md](docs/plugins.md)). |

### The others

`overlay`, `host-process`, `browser-share`, `browser-app`, `collect`, `label`, `build-templates`, `minimap-font` and
`description-font` run parts of LeafPeek elsewhere ([docs/displays.md](docs/displays.md)) or teach it new pictures.

## Using LeafPeek from Python

### An example

This prints your EXP whenever it changes, each level-up, and your HP every 5 seconds, until Ctrl+C:

```python
import leafpeek

# The running game. To replay a recording instead: leafpeek.Engine(frames=leafpeek.Replay("NAME"), ...)
# A replay runs as fast as it can, so a short one can end before the first HP line; Replay("NAME", paced=True) keeps its pace.
engine = leafpeek.Engine(helpers=["level_ups"])


@engine.on("value_changed:exp")  # called whenever your EXP changes
def exp_changed(event):
    new = event.data["new"]
    print(f"EXP {new['exp']:,} ({new['exp_percent']}%)")


@engine.on("level_up")  # from the level_ups helper
def level_up(event):
    # A level is None when LeafPeek counted the level-up from the EXP without reading the level.
    old, new = ("?" if level is None else level for level in (event.data["old"], event.data["new"]))
    print(f"Level up: {old} to {new}")


engine.start()  # reads in the background and returns at once
try:
    while not engine.wait(5):  # wait() is true once reading has stopped: a replay ended, stop(), or an error
        hp = engine.state.snapshot().get("hp")  # the newest accepted value, or None before the first
        print("HP not read yet" if hp is None else f"HP {hp.value}")
except KeyboardInterrupt:
    pass
finally:
    engine.stop()
```

`engine.on()` calls its function on a thread of its own; a program with a window can use `engine.subscribe([...])` and its
`poll()` instead.

`engine.state.reading` says how reading goes: its `state` is `waiting`, `reading` or `no_picture`, its `reason` says why
there is no picture (a `CaptureReason`, or `None`), and its `per_second` is how many pictures a second were read over the
last 5 seconds (`None` until pictures have arrived for that long). One picture that times out or fails changes nothing until
the engine says, 3 seconds later, that no pictures are arriving.

### Values

`engine.state.snapshot()` maps each value's name to its newest reading, with `.value`, `.read_at` and `.visible`. A value is
current, accepted from the newest picture, when its `.read_at` is at or after `engine.state.picture_time` (`None` when no
picture arrives). Read `picture_time` first and `snapshot()` after it; in the other order, a new value can look old.

| Value | |
|---|---|
| `level`, `exp`, `exp_percent`, `hp`, `hp_max`, `mp`, `mp_max`, `job`, `character_name` | The status bar. |
| `character_name_folded` | The name with every capital I written as l; read even where `character_name` is not. It is what tells characters apart. Not announced. |
| `map` | From the minimap: the map's game ID, name and street. |
| `minimap_edge` | From the minimap: its real right edge, from the WORLD button, so that the overlay sits beside it. Not announced. |
| `shop` | An open NPC shop's visible rows (a covered row is None), your own rows and your mesos. |
| `player_shop` | An open player shop's title, seller and visible rows. |
| `inventory` | The open inventory's tab, mesos and visible slots. A filled slot without a name says in `covered` whether the mouse covers it (`None`: not certain). |
| `inventory_part` | From the open inventory's scroll bar: which part of the tab is in sight. `"whole"` when all of it is, else a number that grows as the list is scrolled down: 15 at the top, 166 at the end. Not announced. |
| `descriptions` | The description under the mouse, then the worn item's if shown beside it. |
| `equipment_numbers` | For the same descriptions, a piece of equipment's stats and remaining enhancements, given also when its name, Type or Attack Speed does not read. Not announced. |

### Events

The events ([design, section 7.5](docs/design.md#75-events)) include:

| Event | |
|---|---|
| `value_changed`, `value_changed:NAME` | Any value, or the one named, changed; `event.data` has `old` and `new`. |
| `stint_started`, `stint_ended` | One character's continuous stretch in one game window began or ended. |
| `problem` | Something is wrong, in plain words, such as a missing permission. |
| `level_up`, `exp_progress`, `died`, `revived` | With `helpers=["level_ups", "exp_progress", "deaths"]`. |
| `exp_received`, `mesos_gained`, `item_gained` | Gain messages, with `helpers=["gains"]`. An item the item table lacks is a misreading, given as `item_not_in_table`. |

### More

- [`examples/`](examples/) has complete programs: [`changes.py`](examples/changes.py),
  [`exp_tracker.py`](examples/exp_tracker.py) (EXP per hour in a small window), [`gains.py`](examples/gains.py),
  [`shop.py`](examples/shop.py), [`inventory.py`](examples/inventory.py), [`descriptions.py`](examples/descriptions.py)
  and [`web_page.py`](examples/web_page.py). All run with the game open; all but `changes.py` and `web_page.py` can
  instead replay a recording you name.
- Any program can draw on top of the game with `leafpeek.Overlay`
  ([design, section 12.8](docs/design.md#128-drawing-on-top-of-the-game)).
- You can write your own helpers ([`leafpeek/helpers/`](leafpeek/helpers/)) and readers
  ([design, section 12](docs/design.md#12-developer-interface)).

## Documentation

- [docs/design.md](docs/design.md): the design, the rules, and every interface in full.
- [docs/compatibility.md](docs/compatibility.md): what LeafPeek is known to work with — systems, browsers, window sizes and
  UI Size — and what is untested.
- [docs/plugins.md](docs/plugins.md): the overlay and settings window, settings, logs, and writing plugins.
- [docs/displays.md](docs/displays.md): running without an overlay, web pages, and browser screen sharing.
- [docs/recordings.md](docs/recordings.md): recordings, captures and debug pictures.
- [docs/game-data.md](docs/game-data.md) and [docs/items.md](docs/items.md): the game's items and maps, and how items are
  recognised.

## Contributing

LeafPeek's whole development process is run with [TCW](https://github.com/brocef/TCW), and using it is required for every
contribution. [CONTRIBUTING.md](CONTRIBUTING.md) explains how to get TCW, the development setup, the tests and the rules every
change must keep. Report problems and ideas in [GitHub issues](https://github.com/brocef/LeafPeek/issues).

## Disclaimer

LeafPeek is an unofficial fan project, not affiliated with, made by or endorsed by Nexon. MapleStory, MapleStory Classic World
and the names of the game's content are trademarks or copyright of Nexon.

LeafPeek is designed to only look at pictures of the screen, but that is no guarantee that the game's owners permit its use.
Read the game's Terms of Service, and use LeafPeek at your own risk.

## License

[MIT](LICENSE).

## Credits

- Item and map data: [OSMS Data Explorer](https://osmsdataexplorer.com), under
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/); what was kept and changed is in
  [docs/game-data.md](docs/game-data.md#source-and-credit). This licence does not cover the item icons.
- Item icons: the game's artwork, © Nexon.
- [Maple-Classic-Exp-Overlay](https://github.com/beanguri/Maple-Classic-Exp-Overlay) (MIT licensed), the source of much of
  LeafPeek's knowledge of the game's screen; no code is copied from it
  ([design, section 16](docs/design.md#16-knowledge-taken-from-the-reference-project)).
- The icon and banner in [docs/brand/](docs/brand/) were made with ChatGPT's image generation for LeafPeek; the SVG
  icon is a copy of the picture that ChatGPT wrote as SVG code.
