# For developers: what LeafPeek does for you

LeafPeek turns pictures of MapleStory Classic World into values and events. If you have a tool that reads the screen, or want one, you can leave the reading to LeafPeek and write only what your tool does with it.

It is under the [MIT licence](../LICENSE). You need not take all of it: the ways below go from a plugin of 15 lines to a web page in which the player's own browser reads the game.

**To see LeafPeek at work first,** open https://leafpeek.app, its official web app. It runs in the browser with nothing to install, is in an early state, and asks for a sign-in with Discord.
That site is for people, by hand in a browser: it offers no interface for other programs, and [its terms](https://leafpeek.app/terms) allow no bots and no scraping. To build something, take LeafPeek's source and run it yourself, in one of the ways below.

## What is done for you

| Part | What you get |
|---|---|
| **Taking pictures** | The game's window on a Mac or on Windows, what a browser shares, a recording, or any pictures that your program hands over |
| **Reading** | Level, EXP, HP, MP, name, job, map, the EXP, meso and item messages, NPC and player shops, the inventory, and the description under the mouse |
| **Checking** | A value that is not certain is given as missing, with a reason. A change that looks wrong counts only when a later picture confirms it. The view for displays says in words what does not read, and what the player can do ([displays.md](displays.md#the-view-and-the-messages)) |
| **Events** | A value changed, a level-up, a death, EXP, mesos or an item gained, another character ([the list](../README.md#events)) |
| **Tables** | 5,386 items, 397 maps, 1,240 pieces of equipment and 218 scrolls, by the game's own IDs ([game-data.md](game-data.md)) |
| **Plugins** | Settings with a page to change them, a log for each plugin, and a new start after a crash |
| **Displays** | An overlay on the game and a web page, both drawn from one description of your panel |
| **Trying it without the game** | Recordings that are read again as if the game ran |

**How well it reads** is measured, and stands with its limits in [compatibility.md](compatibility.md). For example, of 2,493 rows of player shops in 495 pictures from Chrome on Windows it read 1,833, and no wrong reading was found. Nearly
all the others lay under the mouse pointer or a description. Wrong readings remain possible, and the page names those that are known.

## Which way fits

| You want | Use | Language | Runs on |
|---|---|---|---|
| A web page with nothing to install, whose server gets no pictures | [the reader for web pages](#in-a-web-page-of-your-own) | JavaScript or TypeScript | the player's browser |
| A panel in LeafPeek, on the game and on its web page | [a plugin](#as-a-plugin) | any | your own computer, with the program `leafpeek` |
| Values in a program of your own | [a host that your program starts](#in-a-program-of-your-own) | any | wherever your program has pictures |
| A server that reads for its players | [a host for each player](#on-a-server-of-your-own) | any | your server |
| Another look for what the plugins show | [a display of your own](#a-display-of-your-own) | any | anywhere that your program can send the view to |
| Something read that LeafPeek does not read | [a change to LeafPeek](#read-something-more) | Rust | wherever LeafPeek runs |

**LeafPeek's official web app runs in the browser alone,** with [the overlay](#the-overlay-for-a-site-of-your-own) as the one program on a player's computer. That holds for the official web app, not for what you build: programs of your own, in any language, can use LeafPeek's core
(decided on 2 January 2027). Today they do so by `leafpeek host-process`. A smaller way without plugins is planned. `host-process` stays until that is there, and its messages can change then.

## Getting it

**From version 0.4 on LeafPeek is written in Rust, and is no Python package any more.** Whoever used `import leafpeek` can stay with version 0.3 (`git checkout v0.3.0`), or take one of the ways below, which work from Python too.

**If you have a clone with version 0.3 in it, `git pull` removes that version from your folder,** since `main` has no Python any more. `git fetch --tags` and then `git checkout v0.3.0` bring it back, and keep a folder on it from the start. The last state of the Python code is at the tag `last-python`.

- **The program `leafpeek`:** build it with `cargo build --release -p leafpeek` in `rust/` ([CONTRIBUTING.md](../CONTRIBUTING.md#setting-up)). It is not given out. On Linux nobody has tried it yet. [What it does](#leafpeek-on-your-own-computer) is below.
- **The web library, `@leafpeek/web`:** with Node 24, in LeafPeek's folder:

  ```sh
  npm ci
  npm run build
  npm pack -w @leafpeek/web        # writes leafpeek-web-0.0.0.tgz
  ```

  Then `npm install <path>/leafpeek-web-0.0.0.tgz` in your own project. Its components need React 19. The reader and the window chooser use no React.

## LeafPeek on your own computer

The program `leafpeek` takes pictures of the game's window itself, reads them, and runs the plugins, all without a browser that shares the game. It is for people who build on LeafPeek or develop it. It is not given out: you build it from the source
([CONTRIBUTING.md](../CONTRIBUTING.md#setting-up)). Players use the site.

In the folder `rust/`:

```sh
cargo run --release -p leafpeek -- doctor           # checks permission, finds the game's window, checks its interface size, takes one picture, then 20 more to time them
cargo run --release -p leafpeek -- run              # reads the game and starts the plugins that are on, shown at http://127.0.0.1:8770
cargo run --release -p leafpeek -- run --overlay    # also draws on the game
```

Below, `leafpeek` stands for `cargo run --release -p leafpeek --`. `cargo build --release -p leafpeek` puts the program into `rust/target/release/`; it runs from any folder.

- **On a Mac** allow Terminal, or whatever program you start it in, to record the screen: System Settings > Privacy & Security > Screen & System Audio Recording. Then quit that program and open it again. Every program that you run in it can then see your screen, not only LeafPeek.
- **On a Mac only one program at a time can take pictures of the game.** A second one (`leafpeek record` included) gets none, and the first may get none until the second ends.
- **What it reads** at which window size stands in [compatibility.md](compatibility.md). It is more than from a browser's pictures.

### The web page and the overlay

The page has a sidebar with each plugin and whether it is on, off or has a problem; an Overview; a page for each plugin; and Settings, where the core's and each plugin's settings can be changed. **Pictures per second** there
says how many pictures of the game LeafPeek reads each second at most: 1 to 20, or `-1` for no limit. Until you choose, it is 10.

- **More** lets what is shown follow the game sooner: HP, MP, EXP and the map on the page, and the labels beside a shop's rows. It takes more of the processor and the battery.
- **What is counted and recorded** goes by 5 pictures a second at most, so a higher number changes nothing there. At 1 many short messages are missed.
- **On a Mac** the number may not be reached, since macOS can take long to hand over a picture.
- **While you choose a channel** it is up to 8, whatever you chose.

Its **Controls** page saves the picture of the game (**Capture**, at once or after a wait), opens the captures' folder and LeafPeek's
log, links to the issues page, and shuts LeafPeek down. Each settings file and log can be opened under Settings. All of this but the link works only on the computer that runs LeafPeek. `--port` picks another port. LeafPeek does not start on a port that another program, or another LeafPeek, already serves; it says so in one line.

`leafpeek run --overlay` also draws the plugins on top of the game, with **Settings** and **Hide** buttons at its top. On the
login, channel and character screens only a small **Show** button is left, so far only with the game at 1366 × 768 or 2560 × 1440. The
settings window starts, stops, shows and hides each plugin, saves the picture on screen (**Capture**), opens the web page (**Open web UI**) and shuts LeafPeek down
([plugins.md](plugins.md)).

### On Windows

- The game is pictured even when other windows cover it.
- The overlay works in a window or borderless full screen, not exclusive full screen, and never takes the
  keyboard. The mouse wheel does not scroll its settings window; it goes to the game.
- Stop LeafPeek with Shut down on the page's Controls, by closing its console window, or with Ctrl+C or Ctrl+Break in it.
- After you closed the console window, logged off or shut Windows down, LeafPeek has about 5 seconds to save. A long recording can
  lose its end. When you log off or shut down, Windows ends the plugins first, so
  up to the last 10 seconds of a session can be missing. If they matter, shut LeafPeek down before.

### Where it keeps its files

| Folder | Where | What it holds |
|---|---|---|
| The LeafPeek folder | `~/LeafPeekData` (on Windows `%USERPROFILE%\LeafPeekData`), or the `LEAFPEEK_DATA` environment variable's folder | Settings (`settings/core.yaml`, and `settings/plugins/`, explained by their comments), what you chose on the overlay, such as its text size, and where you put things (`overlay.json`), your plugins (`plugins/`) |
| The data folder | The LeafPeek folder, unless the `data_folder` setting names another | Recordings and captures (`recordings/`), debug pictures (`debug/`), learned items (`items/`), items' icons (`item-icons/`), plugins' files (`plugin-data/`), logs (`logs/`) |

The program `leafpeek-overlay` uses the same LeafPeek folder and the same `overlay.json` ([README](../README.md#what-it-asks-of-your-computer)). When something goes wrong, look in the logs first ([plugins.md](plugins.md#logs)).

**Saved by itself.** Unless turned off in `settings/core.yaml`, `leafpeek run` saves:

- a recording of each level-up, death and unreadable level, from 10 seconds before to 15 seconds after (`record_moments`).
  **Each can take more than 100 MB, and none is ever deleted by itself:** delete those you do not want from `recordings/`;
- a picture when something cannot be read for 5 seconds or a new item's name is shown shortened, and one of the message area
  alone when a message cannot be read (`debug_pictures`; the newest 100 are kept, or `debug_pictures_kept`).

Both show other players' names and chat, so do not share them ([recordings.md](recordings.md)). The Market Analyzer
keeps the names and shop titles of the players whose shops you open, with no limit, in `plugin-data/`.

### What it contacts

One web site while it runs: osmsdataexplorer.com, for the icons of items that its tables show. It downloads an icon when it is first
shown, keeps it, and may renew it after 30 days. That site can see your internet address and which icons were asked for. LeafPeek sends it
nothing else: no picture of your game, no character name, nothing it has read. To stop this, turn off `item_icons` under Settings; tables then
show names alone.

### Commands

`leafpeek --help` lists every command, and `leafpeek <command> --help` explains one.

| Command | |
|---|---|
| `leafpeek run` | Reads the game, starts the plugins that are on and shows them on a web page, where it can also be shut down. `--overlay` also draws on the game; `--port` picks the page's port; `--record` records everything. `--page`, once needed for the page, is still accepted and changes nothing. |
| `leafpeek doctor` | Checks that LeafPeek can see the game. |
| `leafpeek browser-check` | Shows what LeafPeek reads from a browser's screen sharing ([displays.md](displays.md#checking-a-browsers-pictures)). |
| `leafpeek check-rules FOLDER` | Scans Python and Rust files for what the rules forbid. |
| `leafpeek read [NAME]` | Prints the status bar's values as they change, from the game (as many pictures a second as chosen in the settings, but 5 at most, and 4 without a choice) or a recording. |
| `leafpeek events [NAME]` | Prints every change, from the game (as many pictures a second as for `read`) or a recording. |
| `leafpeek record NAME` | Records until Ctrl+C. Type a line and press Return to add a note. |
| `leafpeek recording ...` | `info`, `list`, `moments`, `cut`, `describe`, `task-folders` ([recordings.md](recordings.md)). |
| `leafpeek items --find TEXT` | Looks up items and maps by name, with a link to each one's page on OSMS Data Explorer. |
| `leafpeek price NAME --stats ...` | The average cost of making a scrolled piece of equipment from a clean one ([plugins.md](plugins.md)). |
| `leafpeek host-process`, `browser-share`, `browser-app` | Run parts of LeafPeek elsewhere ([displays.md](displays.md)). The last two will be taken out. |

What brings the tables up to date after a patch, or teaches LeafPeek new letters, is in `cargo dev` ([CONTRIBUTING.md](../CONTRIBUTING.md)).

## The overlay for a site of your own

`leafpeek-overlay` draws on the game what a page reads that is open in a browser on the same computer ([displays.md](displays.md#the-overlay-for-a-page-in-your-browser)). The copy that LeafPeek gives out draws for https://leafpeek.app after a double click, and for any other page
with `--page`:

```sh
./leafpeek-overlay --page https://example.org                                       # the copy that LeafPeek gives out
cargo run --release -p leafpeek-overlay-program -- --page http://localhost:3000     # from the source, in rust/
```

To give your players a copy that draws for your site after a double click, build one: `node tools/build-program.mjs --site https://example.org`, at the repository's top. It makes a zip for the system that it runs on, a Mac with an M1 processor or later or Windows on Intel or AMD. Until every
condition of a release of LeafPeek itself is met, it says so and puts the zip into `build/no-release/` ([CONTRIBUTING.md](../CONTRIBUTING.md#building-leafpeek-as-it-is-given-out)).

Your page has to take part, with `@leafpeek/web/overlay` ([displays.md](displays.md#the-pages-end-leafpeekweboverlay)).

## In a program of your own

**A smaller way without plugins will take this one's place** ([above](#which-way-fits)).

Your program starts `leafpeek host-process FOLDER`, hands it pictures of the game's window, and gets what was read. ["On a server of your own"](#on-a-server-of-your-own) has the example, and it works on the player's computer in the same way.

- **What comes back** is the view: every value, and what the plugins show. Events go to plugins alone, so a program that wants them brings a small plugin of its own (`--plugins FOLDER`).
- **It needs Node 24** on `PATH` for the plugins that are written with the kit: the Progression Tracker, Party Quester and the Debugger. Without it these are off and their `problem` says so.
- **It takes no pictures itself.** Where LeafPeek shall take them, write a plugin: then `leafpeek run` does.
- **More:** [the README](../README.md#values-and-events) lists the values and events.

## As a plugin

A plugin is a program that LeafPeek starts. It gets events and values, one JSON object a line, and says in the same way what to show. It can be one file in JavaScript, written with LeafPeek's kit ([plugins.md](plugins.md#with-the-kit), "With the kit"): players load it on a web page that offers that, and you can try it with a copy of LeafPeek's repository. Or it is a folder in `~/LeafPeekData/plugins/` with two files. `plugin.yaml`:

```yaml
title: Map Log
command: [python, main.py]
events: ["value_changed:map"]
reads: []
```

`reads` names the panels of the game that it takes values from, beside the status bar, the minimap and the window "Change Channel", which are always read ([plugins.md](plugins.md#what-your-plugin-reads)).

`main.py`:

```python
import json
import sys

visited = []

for line in sys.stdin:                                   # one message a line
    message = json.loads(line)
    if message["type"] == "event" and message["event"]["data"]["new"]:
        visited.append(message["event"]["data"]["new"]["map"]["name"])
    elif message["type"] == "state":                     # several times a second: say what to show now
        text = f"{len(visited)} maps, now in {visited[-1]}" if visited else "No map read yet"
        print(json.dumps({"type": "draw", "shapes": [], "panel": [{"type": "row", "pieces": [{"text": text}]}]}), flush=True)
    elif message["type"] == "goodbye":
        break
```

- **It needs** `leafpeek run`, built from the source. The panel is then on LeafPeek's web page, and with `--overlay` on the game too. The plugin can also give its own card for the page's Overview ([plugins.md](plugins.md#ui-parts), "The plugin's card on the Overview").
- **In every language it is the same:** [plugins.md](plugins.md#in-another-language) has all messages. This one uses nothing but Python's own library. `python` in the command is the player's own Python, which has to be installed; a plugin that is a finished program needs none.
- **Limits:** plugins run on the computer where LeafPeek runs, and you put the folder there by hand. In a web page only the plugins that come with LeafPeek run, so players cannot use yours yet.
- **More:** [plugins.md](plugins.md) has tables, buttons, charts, settings and marks on the game.

## In a web page of your own

LeafPeek can run inside your page: its readers and plugins, compiled to WebAssembly, in a worker of the page. The player chooses the game's window, and their browser reads it. Your server gives out files, and gets no picture and no value
unless your page sends one.

```html
<button id="share">Share the game</button>
<p id="level">No game is shared.</p>
<script type="module" src="./page.js"></script>
```

```js
import { BrowserReader } from "@leafpeek/web/reader";
import { chooseWindow } from "@leafpeek/web/share";

const reader = new BrowserReader("/reader/VERSION/worker.js");   // loads LeafPeek from your own site
const level = document.getElementById("level");

reader.connection.subscribe(() => {
  const view = reader.connection.current().view;                 // what every display gets: plain JSON
  if (view) level.textContent = `Level ${view.values.level?.value ?? "not read"}`;
});

document.getElementById("share").onclick = async () => {
  const problem = await reader.read(await chooseWindow());       // settled when the share is over
  if (problem) level.textContent = problem;
};
```

- **It needs** the reader's files on your site: `node tools/build-reader.mjs` makes them, in a folder whose name is the `VERSION` ([browser-reader.md](browser-reader.md#making-the-files)). It needs Rust. A player's first visit downloads 2 to 3 MB. Your page must be at `https` or on `127.0.0.1`, and a tool such as
  Vite puts the imports together.
- **If your site sends a policy** (`Content-Security-Policy`), see which one the reader's files need, and which one the frames for plugins will need ([browser-reader.md](browser-reader.md#giving-them-out)).
- **It can also** draw LeafPeek's whole web page (`App`), keep a player's settings and records in the browser, and check the window before anything starts
  ([displays.md](displays.md#leafpeeks-reader-in-a-page-of-your-own)).
- **It can give your page a picture** of the window that it reads, for somebody who looks for a fault. Other players' names are covered where LeafPeek knows their place. A page that sends one must tell the player ([displays.md](displays.md#leafpeeks-reader-in-a-page-of-your-own)).
- **It reads the same as on the desktop:** on 2026-12-23, 545 pictures that Chrome had shared gave the same 8,752 values both ways ([browser-reader.md](browser-reader.md#browser-and-desktop-compared)).
- **Limits:** less can be read from a browser's pictures than from LeafPeek's own. With the interface at its normal size only the status bar is known to read; the shops, the inventory, the descriptions and the map need the interface at double size, as in a window 1440 pixels tall under UI Size Ideal, or on a
  Retina screen. It needs Chrome or Edge on a computer (Edge has not been tried), since Firefox and Safari lack a function that it uses. It was tried with made and with kept pictures; a check with the running game is not on record yet. An overlay on the game needs [the program `leafpeek-overlay`](#the-overlay-for-a-site-of-your-own) on the same computer, and there are no item icons
  ([compatibility.md](compatibility.md#a-browsers-screen-sharing-a-way-pictures-arrive-not-a-system)).

## On a server of your own

**A smaller way without plugins will take this one's place** ([above](#which-way-fits)).

The player's browser can also send its pictures to a server, which reads them:

```mermaid
flowchart LR
    subgraph Player["Player's computer"]
        Game["The game"]
        Tab["A browser tab sharing the game's screen"]
        View["The web pages, in the player's browser"]
    end

    subgraph Server["Web server"]
        Host["The host: engine and readers, plugins, item tables, saved data"]
        Page["The web pages, served from here"]
    end

    Game -->|"the screen"| Tab
    Tab -->|"screen pictures"| Host
    Host <-->|"views, and clicks and settings back"| Page
    Page <-->|"shown in, and clicks back"| View
```

One host is LeafPeek with its plugins for one player. Run `leafpeek host-process players/17` for each player, and talk to it through its input and output; everything that it writes goes into that folder.

In Node, with the whole path of the program that you built in place of `/path/to/LeafPeek` (on Windows its name ends in `.exe`):

```js
import { spawn } from "node:child_process";
import { readFileSync } from "node:fs";

const host = spawn("/path/to/LeafPeek/rust/target/release/leafpeek", ["host-process", "players/17"], { stdio: ["pipe", "pipe", "inherit"] });

function send(kind, content) {              // 4 bytes with the length of the rest, 1 for the kind, the content
  const head = Buffer.alloc(5);
  head.writeUInt32BE(content.length + 1);
  head.write(kind, 4);
  host.stdin.write(Buffer.concat([head, content]));
}

let waiting = Buffer.alloc(0);
host.stdout.on("data", (bytes) => {
  waiting = Buffer.concat([waiting, bytes]);
  while (waiting.length >= 4 && waiting.length >= 4 + waiting.readUInt32BE()) {
    const end = 4 + waiting.readUInt32BE();
    if (waiting.toString("latin1", 4, 5) === "V") {
      const view = JSON.parse(waiting.toString("utf8", 5, end));
      console.log(view.values.level?.value, view.values.map?.value);
      if (view.values.level) host.stdin.end();            // it saves, and ends
    }
    waiting = waiting.subarray(end);
  }
});

send("P", readFileSync("game.png"));        // a lossless picture of the game's window; send one 2 to 4 times a second
```

- **It needs** lossless pictures (PNG) of the game's window at full size. For pictures from a browser, add `"--browser"` to the words after `"host-process"`.
- **You take on more:** the pictures show other players' names and chat. Accounts, consent, encryption and limits are yours to build. Whole pictures of a large window are about 5 MB each;
  [displays.md](displays.md#sending-less) says how to send only what changed.
- **Limits:** those of a browser's pictures, as above. Reading on Linux is untested.
- **More:** [the host](displays.md#the-host), and [a host in a process of its own](displays.md#a-host-in-a-process-of-its-own) with every message.

## A display of your own

Every display gets the same **view**, plain JSON, and sends messages back. With the `host` and `send` from above, inside `if (… === "V")`:

```js
console.log(view.values.level);                          // { value: 41, age: null }

for (const plugin of view.plugins) console.log(plugin.title, plugin.on ? "on" : "off", plugin.problem);

const tracker = view.plugins.find((plugin) => plugin.name === "progression_tracker");
if (JSON.stringify(tracker?.panel ?? []).includes('"id":"Start session"')) {   // it has drawn this button; before that a click is lost
  send("M", Buffer.from(JSON.stringify({ type: "click", plugin: "progression_tracker", id: "Start session" })));
}
```

- **On a web page,** `@leafpeek/web` has the finished parts in React: single tables, charts and figures (`Parts`), or all pages (`App`).
- **On the game,** the program `leafpeek-overlay` draws the views of a page that is open in a browser on the same computer ([displays.md](displays.md#the-overlay-for-a-page-in-your-browser)).
  A site of your own can be newer than the overlay on a player's computer. `@leafpeek/web/overlay` then sends what that overlay knows, and a line in the place of a newer part ([displays.md](displays.md#the-pages-end-leafpeekweboverlay)).
- **Limits:** a display that ignores certain keys shows something wrong, such as an old value as a new one. [displays.md](displays.md#the-view-and-the-messages) names them.

## Read something more

In version 0.3 an **extension** in Python could add a part of the screen and a reader for it. Version 0.4 has none: its readers are part of the program, in `rust/reader/`. A new one is a change to LeafPeek itself
([CONTRIBUTING.md](../CONTRIBUTING.md)). What only your tool needs, it can read beside LeafPeek from the same pictures.

## Moving a tool over

You need not do it in one step.

1. **Compare.** Let LeafPeek read beside your own code: [in a web page](#in-a-web-page-of-your-own), or as [a plugin](#as-a-plugin) of `leafpeek run`. See which values agree. On a Mac only one program at a time gets pictures of the game's window, so there take turns, or compare on a recording.
2. **Replace your reading** value by value, by what stands in the view or in the plugin's messages.
3. **Then drop your own way of taking pictures.** (A tool that has to keep its own can hand them to [`leafpeek host-process`](#in-a-program-of-your-own) as long as that is there.)
4. **Keep your window, or give it up.** Your program can go on drawing by itself. As a plugin it needs no window code: it says what to show, and LeafPeek draws it on the game and on the web page.
5. **What LeafPeek does not read,** you go on reading yourself.

Not there today: whole pictures for a plugin, and plugins that connect from another computer.

## Without the game

- **Record once:** `leafpeek record NAME`, with the game open. Then `leafpeek events NAME` prints every event in it, and `leafpeek read NAME` the status bar's values, as often as you like, without the game. The recording's pictures are PNG files, which your program can hand to a host.
- **No recording comes with LeafPeek,** since whole pictures show other players' names and chat. Keep yours out of public places for the same reason ([recordings.md](recordings.md)).
- **A plugin in JavaScript** can be tested with messages that you make up ([plugins.md](plugins.md#trying-it-without-the-game), "Trying it without the game"). For other languages there is nothing of the kind.

## What the licence asks

LeafPeek's own code is under the MIT licence: you may use, change and sell it, also in a closed program. Keep its copyright notice and licence text with your copies.

Other parts that you pass on have their own terms:

| Part | What it asks |
|---|---|
| The item, map and equipment tables | Name OSMS Data Explorer, CC BY 4.0 ([game-data.md](game-data.md#source-and-credit)) |
| The reader's files for a web page, and the program itself, with the packages in them | Pass on their licence texts: `licences.txt`, which is made with the files ([browser-reader.md](browser-reader.md#making-the-files)), and `LICENCES.txt` beside the program |
| The game's names and icons | They are Nexon's, and no licence here covers them |

This is no legal advice.

## What can change

LeafPeek's version begins with 0. **Until 1.0 the interfaces for plugins, displays and programs may change between versions.** [The release notes](release-notes/) have a part for plugin authors. Take a certain version or commit, and move on when it suits you.

## The rules

LeafPeek works from pictures of the screen alone. It reads no memory, no game files and no network traffic, and sends no input to the game ([design, section 2](design.md#2-rules-that-cannot-be-broken)). `leafpeek check-rules FOLDER` looks through Python and Rust files for functions that
would break these rules.

That is what LeafPeek does and does not do. It is no promise that the game's owners permit a tool built on it ([Disclaimer](../README.md#disclaimer)).

## Helping

Questions, problems and ideas go to [GitHub issues](https://github.com/brocef/LeafPeek/issues). [CONTRIBUTING.md](../CONTRIBUTING.md) says how to change LeafPeek itself.
