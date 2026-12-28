<p align="center"><img src="https://raw.githubusercontent.com/brocef/LeafPeek/main/docs/brand/leafpeek-banner.png" alt="LeafPeek: An Open Source Ecosystem. Play smarter." width="100%"></p>

# LeafPeek

LeafPeek is an open-source framework, written in Rust, for building read-only analysis tools for MapleStory Classic World. It works only
from pictures of the game's screen. It never reads the game's memory, never sends keystrokes or clicks to the game, never
touches its files and never reads its network traffic ([design, section 2](docs/design.md#2-rules-that-cannot-be-broken)).

It is an unofficial fan project, not made or endorsed by Nexon ([Disclaimer](#disclaimer)).

## Your game stays with you

- **Read on your own computer.** `leafpeek run` reads the game there and keeps what it saves there. You need
  no account. It contacts one web site, for the icons of items, and you can turn that off. Of the game's windows it reads
  only what a plugin that is on needs ([Privacy](docs/privacy.md#what-is-read-and-when)).
- **Or in your own browser.** At https://leafpeek.app, [the official web app](official-web-app/README.md), there is nothing to
  install. It is in an early state, and asks you to sign in with Discord. LeafPeek itself runs inside the page, compiled to
  WebAssembly, a form of program that browsers can run. No picture of the game is sent to the site, and nothing that is read
  from it, except the details that go along when you report a problem, and a picture if you add one to that report. If you join
  a party there, the party gets the name you choose and how many of the quest's items you hold.
- **What that site does keep:** who you are at Discord, your sign-ins, your reports, and your party while it goes on. The companies that run it for
  LeafPeek log the requests that reach them. An AI assistant from Anthropic may read the problems that you report.

<details>
<summary>Pictures of leafpeek.app: signing in, and the page while the game is read</summary>

<p align="center"><img src="https://raw.githubusercontent.com/brocef/LeafPeek/main/official-web-app/docs/pictures/sign-in.png" alt="The sign-in page of leafpeek.app: one button, Sign in with Discord, and links to the Terms of Service and the Privacy Policy." width="480"></p>

<p align="center"><img src="https://raw.githubusercontent.com/brocef/LeafPeek/main/official-web-app/docs/pictures/reading.png" alt="The Overview of leafpeek.app while the game is shared. The side bar says Reading, 2 a second. The Market Analyzer's card lists the six items of the open shop with their prices, the Progression Tracker's card shows a session that has just begun, and below stand the character's values and which parts of the game are read." width="800"></p>

*Made on a test copy of the site. The player, the shop and the numbers are invented.*

</details>

On a server that somebody else runs, the pictures go to that server. [docs/privacy.md](docs/privacy.md) says for each way to run
LeafPeek what is read, what is kept, where, and who can see it.

## Build on it

- **The reading is done for you:** level, EXP, HP, MP, map, messages, shops, inventory and item descriptions, as values and
  events, with tables of 5,386 items and 397 maps by the game's own IDs.
- **Use it where your tool lives:** as a plugin in any language, behind a program or a server of your own, or in a web page of
  yours that reads the game in the player's browser.
- **Work without the game:** record it once, and replay the recording through the same readers as often as you like.
- **MIT licence.** While the version begins with 0, the interfaces may still change.

[docs/for-developers.md](docs/for-developers.md) has a small example for each way, what it needs, its limits, and how to move a tool over.

## Features

- **Shows what it reads** on a web page, and with `--overlay` on top of the game.
- **Four plugins:** the Progression Tracker counts EXP, mesos and items, the Market Analyzer records prices in player shops,
  and Party Quester counts a party quest's items. The Debugger shows everything that is read, and is off until you turn it on.
- **Recordings** without loss, of which you keep only the parts you need.

<p align="center"><img src="https://raw.githubusercontent.com/brocef/LeafPeek/main/docs/screenshots/overlay.png" alt="LeafPeek's overlay on the game, with a player's shop open. Beside each of the shop's six rows a label says how far the price is from what the item sold for, such as -20% in green or +25% in red, with the price and the market value; the last one has a dash, since nothing is known of that item. At the left are the cards of the Market Analyzer and the Progression Tracker, and at the top the buttons of the overlay. Players' names, shop titles and chat are covered with black." width="800"></p>

*The overlay on the game: how far each price in a shop is from what the item sold for. In the pictures here, players' names and chat are covered, and the sellers, the market's history and the session are invented.*

## Status and limitations

LeafPeek is early: this is version 0.4.0 ([release notes](docs/release-notes/v0.4.0.md)). While the number starts with 0,
the interfaces for plugins, displays and web pages may change between versions. `leafpeek --version` prints the version
you have. Each feature's known gaps are listed under [docs/capabilities/](docs/capabilities/).

### Systems and screen size

- **Supported:** macOS 26 with the game under CrossOver, on a Mac with an M1 processor or later, and Windows 11 on a PC with an
  Intel or AMD processor and the game in its own full screen. Other macOS versions, Windows 10, Windows on Arm, and the game in a
  window on Windows are untested. There is no program for a Mac with an Intel processor.
- **UI Size Ideal** on a Mac in a window of 1024 × 768, 1280 × 720, 1366 × 768, 1920 × 1080, 1920 × 1200 or 2560 × 1440,
  and in full screen at 1024 × 768, 1280 × 720 or 1366 × 768; on Windows only full screen at 2560 × 1440 (a window there
  is untested). 800 × 600 and anything taller than 1440 are untested. **UI Size Default** only on a Mac in a window of
  1024 × 768, 1280 × 720 or 1366 × 768: taller windows and full screen smooth the interface, which is not supported yet. In most of
  these LeafPeek says after 5 seconds that the UI Size does not read, and to try Ideal.
- **Not supported:** capturing the game on Linux (reading pictures pushed to LeafPeek on Linux is untested), Windows older
  than 10 version 2004, and the overlay over exclusive full screen.
- **On a Mac only one program at a time can take pictures of the game.** A second one (`leafpeek record` included) gets
  none, and the first may get none until the second ends.
- A browser's screen sharing is supported only from Chrome, on a Mac or Windows, and fewer readers work from it. Other
  browsers are untested.

[docs/compatibility.md](docs/compatibility.md) lists every setup tested so far and what is still untested, with the
evidence for each.

### Not read yet

- Levels 1 to 9 and levels of 100 or more. EXP is counted without the level, wherever the game shows the EXP as a number.
- The EXP bar from about level 57, where the game shows only a percentage. EXP is not counted there.
- Names with a capital I or a lowercase l, which the game draws the same.
- Some equipment stats in item descriptions on Windows: a bow's, and those of an item upgraded 8 times or more than 10 times.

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
    Rec["A recording, replayed"]

    Tables["Tables of the game's items and maps"]

    subgraph Engine["The engine"]
        Readers["Readers: status bar, gain messages, NPC shop, player shop, inventory, minimap, item descriptions"]
        State["Game state: accepted values and events"]
        Helpers["Helpers: level_ups, exp_progress, deaths, gains"]
    end

    Program["Your own program, through leafpeek host-process"]
    Plugins["The host's plugins: Debugger, Progression Tracker, Market Analyzer, Party Quester, your own"]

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
against the item and map tables; the game state accepts them and announces changes as events. The plugins or your program
use those, and the plugins are shown by displays. Nothing is ever sent back to the game.

### Where each part runs

There are three ways to run LeafPeek. In each of them the game, what takes or shares its pictures, and the overlay, if there is one, are on the player's
computer. The rest differs:

| | `leafpeek run` | A web page that reads in the browser | A server that reads |
|---|---|---|---|
| **For** | players who [install](#install) LeafPeek, and developers | players who install nothing | developers who host one |
| **The engine with its readers** | the player's computer | the player's browser | the server |
| **The plugins** | the player's computer | the player's browser | the server |
| **The web page** | given out by LeafPeek on that computer | given out by the site | given out by the server |
| **Saved data** | on the player's computer | in the player's browser | on the server |
| **Pictures of the game go** | nowhere | nowhere, unless the page's maker sends them; the official web app sends one only when the player adds it to a problem report | to the server |
| **The overlay** | with `--overlay` | with [`leafpeek overlay --page`](#beside-the-official-web-app), if the page takes part, as the official web app does | [`leafpeek overlay`](docs/displays.md#the-overlay-for-a-host-somewhere-else), which the developer connects to the server |

**The official LeafPeek web app** reads in the browser. The site gives out files and keeps the account; the game's pictures stay with the player, but for one that they add to a problem report:

```mermaid
flowchart TB
    subgraph Player["Player's computer"]
        Game["The game"]
        subgraph Browser["The player's browser"]
            Reader["LeafPeek reads the pictures<br/>and runs the plugins"]
            Page["The web pages"]
            Saved["Saved data"]
        end
        Overlay["The overlay, if you start it"]
    end
    Site["The site: files, accounts, reports"]

    Game -->|"pictures"| Reader
    Reader <--> Page
    Reader <--> Saved
    Page <-->|"what to draw,<br/>and clicks back"| Overlay
    Page <-->|"files, sign-in,<br/>reports you send"| Site
```

- **It is LeafPeek's own site,** built with the library and no part of it. It is being tried out, and not finished yet: [official-web-app/](official-web-app/README.md) says more.
- **`leafpeek run` reads more.** From a browser's pictures some things do not read ([docs/compatibility.md](docs/compatibility.md)).
- **To build a page or a server of your own,** see [docs/for-developers.md](docs/for-developers.md).

## Install

**To use LeafPeek without installing anything,** open https://leafpeek.app in Chrome or Edge on a computer. It runs in your
browser, is in an early state, and asks you to sign in with Discord. The rest of this section is for LeafPeek on your own computer.

**Version 0.4.0 comes in the next days** (written on 28 December 2026). Until then the release page has 0.3.0, which is installed as [its own README](https://github.com/brocef/LeafPeek/blob/v0.3.0/README.md#install) says, and the links below to files of 0.4.0 do not open yet.

LeafPeek is one program to download. It needs nothing else: no Python, no Git and no installer. Both files are on
[the release page](https://github.com/brocef/LeafPeek/releases/latest). The two archives there named "Source code" are for developers.

**Your system warns you at the first start,** because LeafPeek is not signed: neither Apple nor Microsoft can say who made it. The steps
say what to press. Do it only for a file from LeafPeek's release page.

### Mac

For a Mac with an M1 processor or later, and macOS 26. macOS 27 is untested.

1. Download the file whose name ends in `mac-arm64.zip`, and open it. A folder appears beside it. Keep it where you like.
2. Double-click **Start LeafPeek** in it. macOS refuses. Open System Settings > Privacy & Security, scroll down, press **Open Anyway** and enter your
   password. The button is there for about an hour after you tried. macOS may ask a second time, for the program itself.
3. A Terminal window opens. macOS asks whether Terminal may record the screen. Allow it, under System Settings > Privacy & Security >
   **Screen & System Audio Recording**. Then quit Terminal, and double-click **Start LeafPeek** again.
   **Every program that you run in Terminal can then see your screen,** not only LeafPeek.

The Terminal window stays open while LeafPeek runs. End LeafPeek with **Shut down** in its settings or on its web page, or close the window.

**Or in Terminal alone.** In this way macOS does not check the file and does not warn you, so you rely on this page alone:

```sh
curl -LO https://github.com/brocef/LeafPeek/releases/download/v0.4.0/leafpeek-0.4.0-mac-arm64.zip
unzip leafpeek-0.4.0-mac-arm64.zip
cd leafpeek-0.4.0-mac-arm64
./leafpeek run --overlay
```

### Windows

For Windows 11 on a PC with an Intel or AMD processor.

1. Download the file whose name ends in `windows-x64.zip`.
2. Right-click it, choose **Extract All**, and open the new folder, and the folder in it.
3. Double-click **leafpeek**. Windows says "Windows protected your PC". Press **More info**, then **Run anyway**.

A console window opens and stays open while LeafPeek runs. End LeafPeek with **Shut down** in its settings or on its web page, or close the window.

- If Windows says that **Smart App Control** blocked it, LeafPeek cannot run on that PC. Use https://leafpeek.app instead.
- If your virus scanner removes LeafPeek, leave the scanner on and [report it](https://github.com/brocef/LeafPeek/issues).

### Is the download whole?

The release page has a file `SHA256SUMS.txt`. Compare its line with what `shasum -a 256 FILE` prints on a Mac, or `Get-FileHash FILE` in PowerShell.

### Typing commands

A double click is enough to play. For everything else, open Terminal or PowerShell and go to LeafPeek's folder first (`cd`, and the folder's path).
Where this page says `leafpeek`, write `./leafpeek` on a Mac and `.\leafpeek` on Windows.

### Updating

Shut LeafPeek down, and close an overlay that runs by itself. Then download the new version in the same way, and delete the old folder. Your settings, sessions and recorded prices
are in another folder, `LeafPeekData` in your home folder, and stay.

### If you come from 0.3

LeafPeek 0.4 finds your settings, sessions and prices by itself. 0.3 was a Python program in a folder that you got with Git.

- **Shut the old LeafPeek down first, and never run both at the same time:** they would write into the same files.
- **Copy your data before you start,** to be safe: everything in `LeafPeekData` but `recordings`, `debug` and `item-icons`, which are large or can be made again.
- **To go back,** shut the new one down and start the old one. If you chose more than 5 pictures a second, or no limit, 0.3 says that the number does not fit and uses 4. Do not run `git pull` in the old folder: the old program is about to leave the repository, and goes from your folder with it. `git fetch --tags` and then `git checkout v0.3.0` there keep it, or bring it back.

### Removing

Delete LeafPeek's folder. To delete your settings, sessions and recordings too, delete `LeafPeekData`. On a Mac you can turn Terminal's permission off again.

## Quick start

With the game open, double-click **Start LeafPeek** on a Mac or **leafpeek** on Windows. That draws on the game, and does the same as `leafpeek run --overlay`. In a terminal
([how](#typing-commands)):

```sh
leafpeek doctor     # checks permission, finds the game's window, checks its interface size, takes one picture
leafpeek run        # reads the game and starts the plugins that are on, shown at http://127.0.0.1:8770; Ctrl+C, or Shut down there, stops it
```

`leafpeek run` shows the plugins on a web page on this computer and prints its address; nothing is drawn on the game. The
page has a sidebar with each plugin and whether it is on, off or has a problem; an Overview; a page for each plugin; and Settings, where the core's and each plugin's settings can be changed. **Pictures per second** there
says how many pictures of the game LeafPeek reads each second at most: 1 to 20, or `-1` for no limit. Until you choose, it is 10.

- **More** lets what is shown follow the game sooner: HP, MP, EXP and the map on the page, and the labels beside a shop's rows. It takes more of the processor and the battery.
- **What is counted and recorded** goes by 5 pictures a second at most, so a higher number changes nothing there. At 1 many short messages are missed.
- **On a Mac** the number may not be reached, since macOS can take long to hand over a picture.
- **While you choose a channel** it is up to 8, whatever you chose.

How many it reads now stands under the version at the top left, and beside the leaf on the overlay's toolbar, such as `10 FPS`.

The Overview is for a look while you play. First come the cards of the Market Analyzer and the Progression Tracker, then your character's name, job, level, EXP, HP and MP
and what LeafPeek is reading, then the other plugins, and last those you turned off. When something in the game does not read, a line beside the heading says so.
Each plugin can be turned on and off there, and its buttons work.

Its **Controls** page saves the picture of the game (**Capture**, at once or after a wait), opens the captures' folder and LeafPeek's
log, links to the issues page, and shuts LeafPeek down. Each settings file and log can be opened under Settings. All of this but the link works only on the computer that runs LeafPeek. `--port` picks another port. LeafPeek does not start on a port that another program, or another LeafPeek, already serves; it says so in one line.

<p align="center"><img src="https://raw.githubusercontent.com/brocef/LeafPeek/main/docs/screenshots/overview.png" alt="The Overview of LeafPeek's web page. The Market Analyzer's card lists the six items of the open shop, each with its deal in percent, green for a good one and red for a bad one, and its price. The Progression Tracker's card shows the EXP and mesos gained in a running session, and both per hour. Party Quester's card names the stages in which it counts. Below stand the character's values." width="800"></p>

*The Overview, with a shop open and a session running. The data is invented.*

`leafpeek run --overlay` also draws the plugins on top of the game, with **Settings** and **Hide** buttons at its top. On the
login, channel and character screens only a small **Show** button is left, so far only with the game at 1366 × 768 or 2560 × 1440. The
settings window starts, stops, shows and hides each plugin, saves the picture on screen (**Capture**), opens the web page (**Open web UI**) and shuts LeafPeek down
([docs/plugins.md](docs/plugins.md)).

<details>
<summary>Pictures: the settings window, and what the overlay says when it cannot read something</summary>

<p align="center"><img src="https://raw.githubusercontent.com/brocef/LeafPeek/main/docs/screenshots/overlay-settings.png" alt="The overlay's settings window on the game. It lists the four plugins, each on or off, with buttons to configure, stop and report the one that is chosen, what that plugin draws on the game, the text size, Capture, Open web UI and Shut down." width="800"></p>

*The settings window, with the Market Analyzer chosen.*

<p align="center"><img src="https://raw.githubusercontent.com/brocef/LeafPeek/main/docs/screenshots/overlay-unread.png" alt="The overlay beside a shop while the mouse pointer covers part of an item's description. The Market Analyzer's card says: The pointer hides the name: move up or down. Two rows are marked: hover to check." width="800"></p>

*The pointer covers the item's name, so the card says what to do. Rows that need the mouse on them say "hover to check".*

</details>

### Beside the official web app

You can play with https://leafpeek.app in your browser and still see LeafPeek on top of the game. This is new, and was not tried with the running game yet. You need LeafPeek itself [on the same computer](#install), and Chrome or Edge.

1. Sign in on the site.
2. Open PowerShell in LeafPeek's folder, and run `.\leafpeek overlay --page https://leafpeek.app`. On a Mac open Terminal there, and run `./leafpeek overlay --page https://leafpeek.app`.
   Your browser opens the site. If you use the site in another browser, or signed in only afterwards, copy the address that the command prints. Paste it in the browser where you share the game, into the field **Address from the overlay** under **Overlay on the game**, and press **Connect with this address**.
3. If you did not paste the address, press **Connect the overlay**. Choose **Allow** when the browser asks. This is needed once.
4. Share the game on the site and press **Start**. The overlay appears on the game.

After that, sharing the game and running the command are enough, in any order. **Overlay on the game**, at the foot of the site's side bar, shows the command and what is wrong when something is. **Forget the overlay** there ends it for this browser. What is read goes from your browser to the overlay
on your computer, and not over the internet.

### On Windows

- The game is pictured even when other windows cover it.
- With `--overlay`, the overlay works in a window or borderless full screen, not exclusive full screen, and never takes the
  keyboard.
- Stop LeafPeek with Shut down on the page's Controls, by closing its console window, or with Ctrl+C or Ctrl+Break in it.
- After you closed the console window, logged off or shut Windows down, LeafPeek has about 5 seconds to save. A long recording can
  lose its end. When you log off or shut down, Windows ends the plugins first, so
  up to the last 10 seconds of a session can be missing. If they matter, shut LeafPeek down before.
- With `--overlay`, the mouse wheel does not scroll the settings window; it goes to the game.

## Plugins

Four plugins come with LeafPeek.

- **Debugger:** shows everything that is read and where, outlined on the game, and each part that does not read, with the reason.
  Most players do not need it, so it is off until you turn it on: with **Run** on its page, or **Start** in the overlay's settings window.
- **Progression Tracker:** counts EXP, mesos and items in sessions you start, pause and end. It counts items from the game's messages,
  and from your inventory when you show it.
- **Market Analyzer:** records what player shops sell and for how much. Beside a row of another player's shop it shows how far
  the price is from what the item sold for, green for a good deal and red for a bad one. In your own shop it also shows what an NPC shop
  pays you, and while you set a price, what it knows of that item beside the window "To sell".
- **Party Quester:** in the stages of a party quest that ask for items, shows how many of them you hold and how old that number is.
  At https://leafpeek.app up to 4 players of a party see each other's numbers. It has not been tried in play yet.

[docs/bundled-plugins.md](docs/bundled-plugins.md) explains what the last three show, and what to do for it.

<table>
<tr>
<td width="50%"><img src="https://raw.githubusercontent.com/brocef/LeafPeek/main/docs/screenshots/overlay-tracker.png" alt="The Progression Tracker's card on the game during a hunt: 14 minutes, 7,222 EXP, 30,360 EXP per hour, 1 hour 20 minutes to the next level, 3,470 mesos and 35 items." width="100%"></td>
<td width="50%"><img src="https://raw.githubusercontent.com/brocef/LeafPeek/main/docs/screenshots/overlay-equipment.png" alt="The mouse on a cape in a player's shop. LeafPeek's labels say that it costs 14% less than what it sold for, that making one would cost 6.44M, and that the asking price of 4.60M is 29% less than that." width="100%"></td>
</tr>
<tr>
<td><em>The Progression Tracker during a hunt. The numbers are invented.</em></td>
<td><em>The Market Analyzer with the mouse on a piece of equipment: its price, and what it would cost to make one. The market's prices are invented.</em></td>
</tr>
</table>

<p align="center"><img src="https://raw.githubusercontent.com/brocef/LeafPeek/main/docs/screenshots/market-analyzer.png" alt="The Market Analyzer's page in LeafPeek's web page: a box to search for an item, and a table of the shop that is open, with each item's deal in percent, its price, its market value and in how many shops it was sold." width="800"></p>

*The Market Analyzer's page, with the shop that is open in the game. The data is invented.*

<details>
<summary>Picture: the price history of one item</summary>

<p align="center"><img src="https://raw.githubusercontent.com/brocef/LeafPeek/main/docs/screenshots/item-history.png" alt="One item in the Market Analyzer's page, Mithril Ore: what it sold for and was listed for in the last 7 days, a chart with a mark for each price seen, and the shops that list it now, cheapest first, each with how far its price is from what the item sold for." width="800"></p>

*Each mark in the chart is a price seen in a shop. The sellers and the prices are invented.*

</details>

### Your own

Put them in `plugins/` in the LeafPeek folder, which is `~/LeafPeekData` and not the folder with the program (below); [docs/plugins.md](docs/plugins.md) shows how to write one, in any
language. LeafPeek cannot stop a plugin from breaking the rules, so use only plugins you trust; `leafpeek check-rules
<folder>` scans one's Python and Rust files.

## Where LeafPeek keeps its files

| Folder | Where | What it holds |
|---|---|---|
| The LeafPeek folder | `~/LeafPeekData` (on Windows `%USERPROFILE%\LeafPeekData`), or the `LEAFPEEK_DATA` environment variable's folder | Settings (`settings/core.yaml`, and `settings/plugins/`, explained by their comments), what you chose on the overlay, such as its text size, and where you put things (`overlay.json`), the keys of the pages that the overlay has joined (`overlay-page.json`), your plugins (`plugins/`) |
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
show names alone.

## Commands

`leafpeek --help` lists every command, and `leafpeek <command> --help` explains one. The everyday ones follow.

### Starting and checking

| Command | |
|---|---|
| `leafpeek run` | Reads the game, starts the plugins that are on and shows them on a web page, where it can also be shut down. `--overlay` also draws on the game; `--port` picks the page's port; `--record` records everything. `--page`, once needed for the page, is still accepted and changes nothing. |
| `leafpeek overlay --page ADDRESS` | Draws on the game what a web page made for it reads in a browser on the same computer. The official web app is [such a page](#beside-the-official-web-app). The first time you join the two in the browser; `--join` does that anew ([docs/displays.md](docs/displays.md#the-overlay-for-a-page-in-your-browser)). |
| `leafpeek doctor` | Checks that LeafPeek can see the game. |
| `leafpeek browser-check` | Shows what LeafPeek reads from a browser's screen sharing ([docs/displays.md](docs/displays.md)). |
| `leafpeek check-rules FOLDER` | Scans Python and Rust files for what the rules forbid. |

### Reading and recording

| Command | |
|---|---|
| `leafpeek read [NAME]` | Prints the status bar's values as they change, from the game (as many pictures a second as chosen in the settings, but 5 at most, and 4 without a choice) or a recording. |
| `leafpeek events [NAME]` | Prints every change, from the game (as many pictures a second as for `read`) or a recording. |
| `leafpeek record NAME` | Records until Ctrl+C. Type a line and press Return to add a note. |
| `leafpeek recording ...` | `info`, `list`, `moments`, `cut`, `describe` ([docs/recordings.md](docs/recordings.md)). |

### Items and prices

| Command | |
|---|---|
| `leafpeek items --find TEXT` | Looks up items and maps by name, with a link to each one's page on OSMS Data Explorer. |
| `leafpeek price NAME --stats ...` | The average cost of making a scrolled piece of equipment from a clean one ([docs/plugins.md](docs/plugins.md)). |

### The others

`host-process`, `browser-share` and `browser-app` run parts of LeafPeek elsewhere ([docs/displays.md](docs/displays.md)). What brings the tables up to
date after a patch, or teaches LeafPeek new letters, is for developers and not in this program ([CONTRIBUTING.md](CONTRIBUTING.md)).

## Using LeafPeek from Python

**From 0.4 on LeafPeek is no Python package.** `import leafpeek`, with its `Engine`, its kit for plugins and its extensions, belongs to version 0.3. A Python program can
still use LeafPeek, as any other can: as a [plugin that speaks JSON](docs/plugins.md#in-another-language), or by starting
[`leafpeek host-process`](docs/for-developers.md#on-a-server-of-your-own) and handing it pictures.

## Values and events

A plugin gets both, in whatever language it is written. A program that starts `leafpeek host-process`, or a web page of your own, gets the values. [docs/for-developers.md](docs/for-developers.md) says how.

### Values

The message `state` maps each value's name to its newest reading, with `value`, `read_at` and `visible`. A value is
current, accepted from the newest picture, when its `read_at` is at or after `picture_time` in the same message (`null` when no
picture arrives). The view that a program or a page gets says a value's `age` instead ([docs/displays.md](docs/displays.md#the-view-and-the-messages)).

| Value | |
|---|---|
| `level`, `exp`, `exp_percent`, `hp`, `hp_max`, `mp`, `mp_max`, `job`, `character_name` | The status bar. |
| `character_name_folded` | The name with every capital I written as l; read even where `character_name` is not. It is what tells characters apart. Not announced. |
| `map` | From the minimap: the map's game ID, name and street. |
| `server` | The world you chose at login, Windia or Zenith, read before the game and kept through play (`visible` is always false). Missing when the login was not seen, or at a window size where it is not read. Not announced: see `whereabouts_changed`. |
| `channel` | The channel, a number, from the login and from the game's window "Change Channel" whenever you open it. Missing whenever it could have changed since. Not announced: see `whereabouts_changed`. |
| `minimap_edge` | From the minimap: its real right edge, from the WORLD button, so that the overlay sits beside it. Not announced. |
| `minimap_bottom` | From the minimap: the first row below it, its map's picture included, from its frame, so that the overlay's cards start below it. While it is not certain, the last value accepted stays. Not announced. |
| `shop` | An open NPC shop's visible rows (a covered row is null), your own rows and your mesos. |
| `player_shop` | An open player shop's title, seller and visible rows. |
| `inventory` | The open inventory's tab, mesos and visible slots. A filled slot without a name says in `covered` whether the mouse covers it (`null`: not certain). |
| `inventory_part` | From the open inventory's scroll bar: which part of the tab is in sight. `"whole"` when all of it is, else a number that grows as the list is scrolled down: 15 at the top, 166 at the end. Not announced. |
| `descriptions` | The description under the mouse, then the worn item's if shown beside it. |
| `equipment_numbers` | For the same descriptions, a piece of equipment's stats and remaining enhancements, given also when its name, Type or Attack Speed does not read. Not announced. |

### Events

The events ([design, section 7.5](docs/design.md#75-events)) include:

| Event | |
|---|---|
| `value_changed`, `value_changed:NAME` | Any value, or the one named, changed; the event's `data` has `old` and `new`. |
| `stint_started`, `stint_ended` | One character's continuous stretch in one game window began or ended. |
| `whereabouts_changed` | The world or the channel became known, changed or was lost; `data` has `server` and `channel`, null while not known. |
| `problem` | Something is wrong, in plain words, such as a missing permission. |
| `problem_ended` | A `problem` no longer holds; `text` in its `data` is its text. So far only the one about UI Size, which also names its `panel`. |
| `level_up`, `exp_progress`, `died`, `revived` | A level gained, the EXP gained with each change, a death and its end. |
| `exp_received`, `mesos_gained`, `item_gained` | Gain messages. An item the item table lacks is a misreading, given as `item_not_in_table`. |

## Documentation

- [docs/privacy.md](docs/privacy.md): what is read, what is kept, where, and who can see it.
- [docs/for-developers.md](docs/for-developers.md): what LeafPeek does for a tool of yours, and the ways to use it.
- [docs/bundled-plugins.md](docs/bundled-plugins.md): what the Progression Tracker, the Market Analyzer and Party Quester show.
- [docs/design.md](docs/design.md): the design, the rules, and every interface in full.
- [docs/compatibility.md](docs/compatibility.md): what LeafPeek is known to work with — systems, browsers, window sizes and
  UI Size — and what is untested.
- [docs/plugins.md](docs/plugins.md): the overlay and settings window, settings, logs, and writing plugins.
- [docs/displays.md](docs/displays.md): running without an overlay, web pages, and browser screen sharing.
- [docs/browser-reader.md](docs/browser-reader.md): the files with which a web page reads the game.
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
- Item icons, and the game in the pictures of the overlay above: the game's artwork, © Nexon.
- [Maple-Classic-Exp-Overlay](https://github.com/beanguri/Maple-Classic-Exp-Overlay) (MIT licensed), the source of much of
  LeafPeek's knowledge of the game's screen; no code is copied from it
  ([design, section 16](docs/design.md#16-knowledge-taken-from-the-reference-project)).
- The icon and banner in [docs/brand/](docs/brand/) were made with ChatGPT's image generation for LeafPeek; the SVG
  icon is a copy of the picture that ChatGPT wrote as SVG code.
