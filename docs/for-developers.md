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
| Values in a program of your own | [a host that your program starts](#in-a-program-of-your-own) | any | wherever your program has pictures |
| A panel in LeafPeek, on the game and on its web page | [a plugin](#as-a-plugin) | any | the player's computer |
| A web page with nothing to install, whose server gets no pictures | [the reader for web pages](#in-a-web-page-of-your-own) | JavaScript or TypeScript | the player's browser |
| A server that reads for its players | [a host for each player](#on-a-server-of-your-own) | any | your server |
| Another look for what the plugins show | [a display of your own](#a-display-of-your-own) | any | anywhere that your program can send the view to |
| Something read that LeafPeek does not read | [a change to LeafPeek](#read-something-more) | Rust | wherever LeafPeek runs |

## Getting it

**From version 0.4 on LeafPeek is written in Rust, and is no Python package any more.** Whoever used `import leafpeek` can stay with version 0.3 (`git checkout v0.3.0`), or take one of the ways below, which work from Python too.

- **The program:** download it as [Install](../README.md#install) says, or build it with `cargo build --release -p leafpeek` in `rust/` ([CONTRIBUTING.md](../CONTRIBUTING.md#setting-up)). A server on Linux has to build it; nobody has tried that yet.
- **The web library, `@leafpeek/web`:** with Node 24, in LeafPeek's folder:

  ```sh
  npm ci
  npm run build
  npm pack -w @leafpeek/web        # writes leafpeek-web-0.0.0.tgz
  ```

  Then `npm install <path>/leafpeek-web-0.0.0.tgz` in your own project. Its components need React 19. The reader and the window chooser use no React.

## In a program of your own

Your program starts `leafpeek host-process FOLDER`, hands it pictures of the game's window, and gets what was read. ["On a server of your own"](#on-a-server-of-your-own) has the example, and it works on the player's computer in the same way.

- **What comes back** is the view: every value, and what the plugins show. Events go to plugins alone, so a program that wants them brings a small plugin of its own (`--plugins FOLDER`).
- **It takes no pictures itself.** Where LeafPeek shall take them, write a plugin: then `leafpeek run` does.
- **More:** [the README](../README.md#values-and-events) lists the values and events.

## As a plugin

A plugin is a program that LeafPeek starts. It gets events and values, one JSON object a line, and says in the same way what to show. It can be one file in JavaScript, written with LeafPeek's kit, which so far runs only with a LeafPeek built from its repository ([plugins.md](plugins.md#with-the-kit), "With the kit"). Or it is a folder in `~/LeafPeekData/plugins/` with two files. `plugin.yaml`:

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

- **It needs** `leafpeek run`. The panel is then on LeafPeek's web page, and with `--overlay` on the game too. The plugin can also give its own card for the page's Overview ([plugins.md](plugins.md#ui-parts), "The plugin's card on the Overview").
- **In every language it is the same:** [plugins.md](plugins.md#in-another-language) has all messages. This one uses nothing but Python's own library. `python` in the command is the player's own Python, which has to be installed; a plugin that is a finished program needs none.
- **Limits:** plugins run on the computer where LeafPeek runs, and players put the folder there by hand. In a web page only the plugins that come with LeafPeek run.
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
  Retina screen. It needs Chrome or Edge on a computer (Edge has not been tried), since Firefox and Safari lack a function that it uses. It was tried with made and with kept pictures; a check with the running game is not on record yet. An overlay on the game needs LeafPeek installed on the same computer ([displays.md](displays.md#the-overlay-for-a-page-in-your-browser)), and there are no item icons
  ([compatibility.md](compatibility.md#a-browsers-screen-sharing-a-way-pictures-arrive-not-a-system)).

## On a server of your own

The player's browser can also send its pictures to a server, which reads them:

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

One host is LeafPeek with its plugins for one player. Run `leafpeek host-process players/17` for each player, and talk to it through its input and output; everything that it writes goes into that folder. In Node:

```js
import { spawn } from "node:child_process";
import { readFileSync } from "node:fs";

const host = spawn("leafpeek", ["host-process", "players/17"], { stdio: ["pipe", "pipe", "inherit"] });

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

- **It needs** lossless pictures (PNG) of the game's window at full size. For pictures from a browser, give `browser=True` or `--browser`.
- **You take on more:** the pictures show other players' names and chat. Accounts, consent, encryption and limits are yours to build. Whole pictures of a large window are about 5 MB each;
  [displays.md](displays.md#sending-less) says how to send only what changed.
- **Limits:** those of a browser's pictures, as above. Reading on Linux is untested.
- **More:** [the host](displays.md#the-host), and [a host in a process of its own](displays.md#a-host-in-a-process-of-its-own) with every message.

## A display of your own

Every display gets the same **view**, plain JSON, and sends messages back. With the `host` and `send` from above, inside `if (… === "V")`:

```js
console.log(view.values.level);                          // { value: 41, age: null }

for (const plugin of view.plugins) console.log(plugin.title, plugin.on ? "on" : "off", plugin.problem);

send("M", Buffer.from(JSON.stringify({ type: "click", plugin: "progression_tracker", id: "Start session" })));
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

1. **Keep how you take pictures.** Hand them to a [`leafpeek host-process`](#in-a-program-of-your-own), as PNG. They must be lossless and show the game's window in full size.
2. **Compare.** Let LeafPeek read beside your own code, from the same pictures, and see which values agree.
3. **Replace your reading** value by value, by what stands in the view. Then drop your own way of taking pictures too, if LeafPeek's works for you: as a plugin of `leafpeek run`.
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
