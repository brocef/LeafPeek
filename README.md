<p align="center"><img src="https://raw.githubusercontent.com/brocef/LeafPeek/main/docs/brand/leafpeek-banner.png" alt="LeafPeek: An Open Source Ecosystem. Play smarter." width="100%"></p>

# LeafPeek

LeafPeek is an open-source framework, written in Rust, for building read-only analysis tools for MapleStory Classic World. It works only
from pictures of the game's screen. It never reads the game's memory, never sends keystrokes or clicks to the game, never
touches its files and never reads its network traffic ([design, section 2](docs/design.md#2-rules-that-cannot-be-broken)).

It is an unofficial fan project, not made or endorsed by Nexon ([Disclaimer](#disclaimer)).

## Your game stays with you

- **Read in your own browser.** Open https://leafpeek.app, [the official web app](official-web-app/README.md). There is nothing to
  install. It is in an early state, and asks you to sign in with Discord. LeafPeek itself runs inside the page, compiled to
  WebAssembly, a form of program that browsers can run. No picture of the game is sent to the site, and nothing that is read
  from it, except the details that go along when you report a problem, and a picture if you add one to that report. If you join
  a party there, the party gets the name you choose and how many of the quest's items you hold.
- **What that site does keep:** who you are at Discord, your sign-ins, your reports, and your party while it goes on. The companies that run it for
  LeafPeek log the requests that reach them. An AI assistant from Anthropic may read the problems that you report.
- **One small program, if you want it:** [the overlay](#the-overlay) draws on top of the game what the page reads. It holds no code that takes
  pictures, records, reads the game or contacts the internet, and tests check that.

<details>
<summary>Pictures of leafpeek.app: signing in, and the page while the game is read</summary>

<p align="center"><img src="https://raw.githubusercontent.com/brocef/LeafPeek/main/official-web-app/docs/pictures/sign-in.png" alt="The sign-in page of leafpeek.app: one button, Sign in with Discord, and links to the Terms of Service and the Privacy Policy." width="480"></p>

<p align="center"><img src="https://raw.githubusercontent.com/brocef/LeafPeek/main/official-web-app/docs/pictures/reading.png" alt="The Overview of leafpeek.app while the game is shared. The side bar says Reading, 2 a second. The Market Analyzer's card lists the six items of the open shop with their prices, the Progression Tracker's card shows a session that has just begun, and below stand the character's values and which parts of the game are read." width="800"></p>

*Made on a test copy of the site. The player, the shop and the numbers are invented.*

</details>

[docs/privacy.md](docs/privacy.md) says what is read, what is kept, where, and who can see it, also for a page that somebody else runs.

## Install

**There is nothing to install.** Open https://leafpeek.app in Chrome or Edge on a computer, and sign in with Discord. Share the game's window there, and press **Start**.

- **Choose the game's window alone,** since a whole screen shows more. The browser asks which window each time that you share: it does not let a page remember that.
- **Pictures per second:** the page reads 2 a second, and you can choose up to 5 under Settings.
- **What reads** depends on the size at which the game draws its interface ([Systems and screen size](#systems-and-screen-size)).

To see LeafPeek on top of the game too, get the overlay.

### The overlay

The overlay is a small program for your computer, and the only one that LeafPeek gives out. It draws on the game what the page in your browser reads. You can use the site without it.

**It is not out yet as a program of its own** (written on 31 December 2026). It comes with the next version. Until then the release page has version 0.4.0, a larger program that takes pictures of the screen itself, and
[its own README](https://github.com/brocef/LeafPeek/blob/v0.4.0/README.md#beside-the-official-web-app) says how to use that beside the site.

**It was tried with the running game on Windows, and not yet on a Mac.** If something is wrong, [tell us](https://github.com/brocef/LeafPeek/issues).

**Your system warns you at the first start,** because LeafPeek is not signed: neither Apple nor Microsoft can say who made it. The steps
say what to press. Do it only for a file from [LeafPeek's release page](https://github.com/brocef/LeafPeek/releases/latest). The two archives there named "Source code" are for developers.

**On a Mac** with an M1 processor or later, and macOS 27 or later:

1. Download the file whose name ends in `mac-arm64.zip`, and open it. A folder appears beside it. Keep it where you like.
2. Double-click **Start the overlay** in it. macOS refuses. Open System Settings > Privacy & Security, scroll down and press **Open Anyway**. macOS may ask a second time, for the program itself.
3. A Terminal window opens. Leave it open while you play.

The overlay needs no permission to record the screen, and never asks for one.

**On Windows 11,** on a PC with an Intel or AMD processor:

1. Download the file whose name ends in `windows-x64.zip`.
2. Right-click it, choose **Extract All**, and keep the new folder where you like.
3. Double-click **leafpeek-overlay** in it. Windows says "Windows protected your PC". Press **More info**, then **Run anyway**. A window with text opens. Leave it open while you play.

- If Windows says that **Smart App Control** blocked it, the overlay cannot run on that PC. The site works without it.
- If your virus scanner removes it, leave the scanner on and [report it](https://github.com/brocef/LeafPeek/issues).

#### Connecting it with the site

This is needed once. Sign in on the site before you start the overlay.

1. The overlay opens the site in a new tab of your usual browser.
2. Press **Connect the overlay**, and choose **Allow** when the browser asks.
3. Share the game, and press **Start**. The overlay appears on the game. If you share it in another tab of the same browser already, that tab connects by itself.

- **If you play in another browser** than the one that opened, do not press there. Then, and also if you signed in only afterwards, copy the address that the overlay printed in its window. Paste it in the browser where you share the game, into the field **Address from the overlay** under
  **Overlay on the game**, and press **Connect with this address**. The address works once, for at most 10 minutes, and while that overlay runs.
- **After that** the two find each other whenever both run, whichever you started first.
- **Overlay on the game,** at the foot of the site's side bar, says what is wrong when something is. **Forget the overlay** there ends it for this browser.
- **To end the overlay,** press **Close overlay** twice in its settings, press Ctrl+C in its window, or close that window.

#### Starting it with a line that you type

A double click starts the overlay for https://leafpeek.app. To move to another browser, for another page, or when the two do not know each other any more, open Terminal or PowerShell in the overlay's folder and type the line:

```sh
./leafpeek-overlay --page https://leafpeek.app            # on Windows: .\leafpeek-overlay
./leafpeek-overlay --page https://leafpeek.app --join     # connects it anew; the last browser counts
./leafpeek-overlay --help
```

#### What it asks of your computer

- **To find the game:** where windows are, how large they are, which lie above others and which can be seen, and which program (Mac) or which kind of window (Windows) each one is. It does not read their titles.
- **Of your mouse:** where it is. It gets clicks, drags and scrolling only on its own buttons and windows.
- **It speaks with your browser** on the same computer, and with no other computer.
- **It opens two things,** both in your browser: a small file of its own that leads to the site, and LeafPeek's page at GitHub when you press **Report issue**.

[docs/privacy.md](docs/privacy.md#the-overlay-on-your-computer) has the whole list.

**Its files** lie in the folder `LeafPeekData` in your home folder:

| File | What for |
|---|---|
| `overlay.json` | Its settings, and where you put things. One that cannot be read is put aside as `overlay-damaged.json` |
| `overlay-page.json` | A key for each site that you connected it with |
| `overlay-join.html` | Leads your browser to the site while the two are being connected |
| `logs/overlay.log`, with `.1` to `.3` | What it did and what went wrong |

#### Is the download whole?

The release page has a file `SHA256SUMS.txt`. Compare its line with what `shasum -a 256 FILE` prints on a Mac, or `Get-FileHash FILE` in PowerShell.

### Updating

The site is always the newest version. To update the overlay, close it, download the new one in the same way, and start it in the new folder. Its settings stay, and it stays connected. You can delete the old folder.

### If you used LeafPeek 0.4.0 or earlier

Until then LeafPeek was a program that read the game on your computer. It is not given out any more.

- **Take back the permission on a Mac.** You allowed Terminal to record your screen, and with it every program that you run there. The overlay does not need that. If you need it for nothing else, turn Terminal off under
  System Settings > Privacy & Security > **Screen & System Audio Recording**.
- **The new overlay goes on where the old one was:** what you placed stays there, and a site that you had connected stays connected.
- **Your sessions and recorded prices do not come along.** They stay in `LeafPeekData`, and nothing deletes them. The site keeps its own in your browser, and starts empty.
- **The overlay needs only its own files** (above). You may delete everything else in `LeafPeekData`, if you want none of your old sessions, prices and recordings. The setting `data_folder` may have put some of it elsewhere.
- **What the site does not have:** items' icons, recordings of a level-up or a death, whole pictures that you save (**Capture**), a seller's name from the window "Character Info", more than 5 pictures a second, and most of the reading
  while the game draws its interface at normal size.

### Removing

Delete the overlay's folder, and `LeafPeekData` with its settings and its log. What the site keeps, you delete on the site: Profile, and the page `/privacy`, say how.

## Build on it

- **The reading is done for you:** level, EXP, HP, MP, map, messages, shops, inventory and item descriptions, as values and
  events, with tables of 5,386 items and 397 maps by the game's own IDs.
- **Use it where your tool lives:** in a web page of yours that reads the game in the player's browser, or as a plugin.
- **Work without the game:** record it once, and replay the recording through the same readers as often as you like.
- **MIT licence.** While the version begins with 0, the interfaces may still change.

[docs/for-developers.md](docs/for-developers.md) has a small example for each way, what it needs, its limits, and how to move a tool over. It also has the program `leafpeek`, which reads the game on your own computer without a browser. That one
is for developers: you build it from the source.

## Features

- **Shows what it reads** on the site and, with the overlay, on top of the game.
- **Four plugins:** the Progression Tracker counts EXP, mesos and items, the Market Analyzer records prices in player shops,
  and Party Quester counts a party quest's items. The Debugger shows everything that is read, and is off until you turn it on.

<p align="center"><img src="https://raw.githubusercontent.com/brocef/LeafPeek/main/docs/screenshots/overlay.png" alt="LeafPeek's overlay on the game, with a player's shop open. Beside each of the shop's six rows a label says how far the price is from what the item sold for, such as -20% in green or +25% in red, with the price and the market value; the last one has a dash, since nothing is known of that item. At the left are the cards of the Market Analyzer and the Progression Tracker, and at the top the buttons of the overlay. Players' names, shop titles and chat are covered with black." width="800"></p>

*The overlay on the game: how far each price in a shop is from what the item sold for. In the pictures here, players' names and chat are covered, and the sellers, the market's history and the session are invented. All of them were made with the developers' program.*

<details>
<summary>More pictures: the overlay's settings, what it says when it cannot read something, and the Overview</summary>

<p align="center"><img src="https://raw.githubusercontent.com/brocef/LeafPeek/main/docs/screenshots/overlay-settings.png" alt="The overlay's settings window on the game. It lists the four plugins, each on or off, with buttons to configure, stop and report the one that is chosen, what that plugin draws on the game, the text size, Capture, Open web UI and Shut down." width="800"></p>

*The settings window, with the Market Analyzer chosen. The overlay beside the site has no Capture, View screenshots or Open web UI, and its last button is Close overlay.*

<p align="center"><img src="https://raw.githubusercontent.com/brocef/LeafPeek/main/docs/screenshots/overlay-unread.png" alt="The overlay beside a shop while the mouse pointer covers part of an item's description. The Market Analyzer's card says: The pointer hides the name: move up or down. Two rows are marked: hover to check." width="800"></p>

*The pointer covers the item's name, so the card says what to do. Rows that need the mouse on them say "hover to check".*

<p align="center"><img src="https://raw.githubusercontent.com/brocef/LeafPeek/main/docs/screenshots/overview.png" alt="The Overview of LeafPeek's web page. The Market Analyzer's card lists the six items of the open shop, each with its deal in percent, green for a good one and red for a bad one, and its price. The Progression Tracker's card shows the EXP and mesos gained in a running session, and both per hour. Party Quester's card names the stages in which it counts. Below stand the character's values." width="800"></p>

*The Overview, with a shop open and a session running. The data is invented.*

</details>

## Status and limitations

LeafPeek is early: this is version 0.4.0 ([release notes](docs/release-notes/v0.4.0.md)). While the number starts with 0,
the interfaces for plugins, displays and web pages may change between versions. `./leafpeek-overlay --version` prints the version of
your overlay. Each feature's known gaps are listed under [docs/capabilities/](docs/capabilities/).

### Systems and screen size

- **The site** needs Chrome on a Mac or a Windows PC. Edge should work too, and was not tried. Firefox and Safari lack something that it needs.
- **The game's interface has to be drawn at double size.** Otherwise only the status bar is known to read: name, job, level, EXP, HP and MP. It is at double size
  - with **UI Size Ideal** and the game 1440 pixels tall, such as 2560 × 1440, and
  - on a Mac's Retina screen, with the game in a window that draws its interface at normal size, such as 1366 × 768.
- **The overlay on a Mac:** macOS 27 is supported. macOS 26 and older are untested: the overlay may not find the game's window there, and then says so. The site does not need macOS 27. There is no overlay for a Mac with an Intel processor.
- **The overlay on Windows:** Windows 11 on a PC with an Intel or AMD processor, and the game in its own full screen. With the game in a window it may be that nothing is drawn, and the overlay then says that the picture does not fit. That is untested, and so are Windows 10 and
  Windows on Arm.
- **Not supported:** the overlay over exclusive full screen, and the overlay on Linux.

[docs/compatibility.md](docs/compatibility.md) lists every setup tested so far and what is still untested, with the
evidence for each. It also says what the developers' own program reads, which is more.

### Not read yet

- The window "Character Info", from a browser's pictures. The window "To sell" is not read there either while the game draws its interface at normal size.
- Levels 1 to 9 and levels of 100 or more. EXP is counted without the level, wherever the game shows the EXP as a number.
- The EXP bar from about level 57, where the game shows only a percentage. EXP is not counted there.
- Names with a capital I or a lowercase l, which the game draws the same.
- Some equipment stats in item descriptions on Windows: a bow's, and those of an item upgraded 8 times or more than 10 times.

Inventory items are named by their picture. In the browser LeafPeek names only those whose pictures come with it
([docs/items.md](docs/items.md)). A map whose title letters were never recorded gives no map, never a wrong one.

## How it works

```mermaid
flowchart TB
    Game["The game's window"]

    subgraph Live["Live pictures"]
        Browser["Browser screen sharing"]
        Own["LeafPeek's own capture, for developers"]
    end

    Saved["Recordings saved earlier"]
    Rec["A recording, replayed"]

    Tables["Tables of the game's items and maps"]

    subgraph Engine["The engine"]
        Readers["Readers: status bar, gain messages, NPC shop, player shop, inventory, minimap, item descriptions"]
        State["Game state: accepted values and events"]
        Helpers["Helpers: level_ups, exp_progress, deaths, gains"]
    end

    Plugins["The plugins: Debugger, Progression Tracker, Market Analyzer, Party Quester, and a developer's own"]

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
    State --> Plugins
    Helpers --> Plugins
    Plugins <-->|"views, and clicks and settings back"| Overlay
    Plugins <-->|"views, and clicks and settings back"| Page
```

Pictures come live from the game's screen or from a saved recording. The readers turn each picture into values, checked
against the item and map tables; the game state accepts them and announces changes as events. The plugins
use those, and are shown by displays. Nothing is ever sent back to the game.

### Where each part runs

Everything that touches the game is on the player's computer. For players LeafPeek reads in the browser. Developers can also read without one:

| | In the browser | `leafpeek run` |
|---|---|---|
| **For** | players | [developers](docs/for-developers.md#leafpeek-on-your-own-computer) |
| **Takes the pictures** | the browser, after you chose what to share | LeafPeek itself |
| **The engine with its readers, and the plugins** | in the page, in your browser | a program on your computer |
| **The web page** | given out by the site | given out by LeafPeek on that computer |
| **Saved data** | in your browser | on your computer |
| **Pictures of the game go** | nowhere, unless the page's maker sends them; the official web app sends one only when you add it to a problem report | nowhere |
| **The overlay** | [a program of its own](#the-overlay), if the page takes part, as the official web app does | with `--overlay` |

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
- **To build a page of your own,** see [docs/for-developers.md](docs/for-developers.md).

## Plugins

Four plugins come with LeafPeek.

- **Debugger:** shows everything that is read and where, outlined on the game, and each part that does not read, with the reason.
  Most players do not need it, so it is off until you turn it on: with **Run** on its page, or **Start** in the overlay's settings window.
- **Progression Tracker:** counts EXP, mesos and items in sessions you start, pause and end. Their time runs only while you fight. It counts items from
  the game's messages, and from your inventory when you show it.
- **Market Analyzer:** records what player shops sell and for how much. Beside a row of another player's shop it shows how far
  the price is from what the item sold for, green for a good deal and red for a bad one. In your own shop it also shows what an NPC shop
  pays you. While you set an item's price in the window "To sell", what it knows of the item stands beside that window, if it saw you drag
  the item there. From a browser that works only with the game's interface at double size.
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

On the site only LeafPeek's own plugins run so far.

- **To load one that somebody else wrote,** you need a page that offers "Manage plugins", such as the small page that developers start from this repository. It says what the plugin gets before any of it runs, and your browser shuts it in ([what it can see and do](docs/privacy.md#plugins)).
- **To write one,** a single file in JavaScript is enough: [docs/plugins.md](docs/plugins.md#with-the-kit) shows how, and how to try it.

The developers' program runs plugins too, but shuts none in, and LeafPeek cannot stop one there from breaking the rules. So use only plugins you trust there; `leafpeek check-rules <folder>` scans one's Python and Rust files.

## Values and events

A plugin gets both, in whatever language it is written. A web page of your own gets the values. [docs/for-developers.md](docs/for-developers.md) says how.

### Values

The message `state` maps each value's name to its newest reading, with `value`, `read_at` and `visible`. A value is
current, accepted from the newest picture, when its `read_at` is at or after `picture_time` in the same message (`null` when no
picture arrives). The view that a page gets says a value's `age` instead ([docs/displays.md](docs/displays.md#the-view-and-the-messages)).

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
- [docs/for-developers.md](docs/for-developers.md): what LeafPeek does for a tool of yours, the ways to use it, and the program `leafpeek` with its commands.
- [docs/bundled-plugins.md](docs/bundled-plugins.md): what the Progression Tracker, the Market Analyzer and Party Quester show.
- [docs/design.md](docs/design.md): the design, the rules, and every interface in full.
- [docs/compatibility.md](docs/compatibility.md): what LeafPeek is known to work with — systems, browsers, window sizes and
  UI Size — and what is untested.
- [docs/plugins.md](docs/plugins.md): the overlay and settings window, settings, logs, and writing plugins.
- [docs/displays.md](docs/displays.md): web pages, the overlay's connection with a page, and browser screen sharing.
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
