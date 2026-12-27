# For developers: what LeafPeek does for you

LeafPeek turns pictures of MapleStory Classic World into values and events. If you have a tool that reads the screen, or want one, you can leave the reading to LeafPeek and write only what your tool does with it.

It is under the [MIT licence](../LICENSE). You need not take all of it: the ways below go from ten lines of Python to a web page in which the player's own browser reads the game.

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
| Values and events in a program of your own | [`leafpeek.Engine`](#in-your-python-program) | Python | the player's computer, or wherever pictures are sent |
| A panel in LeafPeek, on the game and on its web page | [a plugin](#as-a-plugin) | any; for Python there is a library | the player's computer |
| A web page with nothing to install, whose server gets no pictures | [the reader for web pages](#in-a-web-page-of-your-own) | JavaScript or TypeScript | the player's browser |
| A server that reads for its players | [a host for each player](#on-a-server-of-your-own) | any | your server |
| Another look for what the plugins show | [a display of your own](#a-display-of-your-own) | any | anywhere that your program can send the view to |
| Something read that LeafPeek does not read | [an extension](#read-something-more) | Python | in your own `Engine` |

## Getting it

Neither package is on PyPI or npm yet. You take LeafPeek from its repository:

- **Python:** follow [Install](../README.md#install). For a program with an environment of its own, name the folder in its `pip`: `pip install -e "<LeafPeek's folder>[mac]"`, or `[windows]`. Without the brackets it comes without taking pictures
  itself, for a server.
- **The web library, `@leafpeek/web`:** with Node 24, in LeafPeek's folder:

  ```sh
  npm ci
  npm run build
  npm pack -w @leafpeek/web        # writes leafpeek-web-0.0.0.tgz
  ```

  Then `npm install <path>/leafpeek-web-0.0.0.tgz` in your own project. Its components need React 19. The reader and the window chooser use no React.

## In your Python program

This prints your EXP whenever it changes, from a recording. Without `frames` it reads the running game.

```python
import leafpeek

engine = leafpeek.Engine(frames=leafpeek.Replay("NAME"))


@engine.on("value_changed:exp")
def exp_changed(event):
    print("EXP", event.data["new"]["exp"])


engine.start()        # reads in the background
engine.wait()         # until the recording ends
engine.stop()
```

- **It needs** Python 3.13 or newer, and for the running game a Mac or Windows with [a supported window](../README.md#systems-and-screen-size).
- **Limits:** on a Mac only one program at a time can take pictures of the game. Several engines in one program work.
- **More:** [Using LeafPeek from Python](../README.md#using-leafpeek-from-python) lists the values and events, and [`examples/`](../examples/) has complete programs.

## As a plugin

A plugin is a program that LeafPeek starts. It gets events and values, and says what to show. A folder in `~/LeafPeekData/plugins/` with two files is one. `plugin.yaml`:

```yaml
title: Map Log
command: [python, main.py]
events: ["value_changed:map"]
reads: []
```

`reads` names the panels of the game that it takes values from, beside the status bar, the minimap and the window "Change Channel", which are always read ([plugins.md](plugins.md#what-your-plugin-reads)).

`main.py`:

```python
from leafpeek.plugin import Plugin, Row

plugin, visited = Plugin(), []

@plugin.on("value_changed")
def moved(event):
    if event.data["new"]:
        visited.append(event.data["new"]["map"]["name"])

@plugin.draw
def draw(state):
    return [Row(f"{len(visited)} maps, now in {visited[-1]}" if visited else "No map read yet")]

plugin.run()
```

- **It needs** `leafpeek run`. The panel is then on LeafPeek's web page, and with `--overlay` on the game too. The plugin can also give its own card for the page's Overview ([plugins.md](plugins.md#ui-parts), "The plugin's card on the Overview").
- **In another language** it reads and writes one JSON object a line ([plugins.md](plugins.md#in-another-language)).
- **Limits:** plugins run on the computer where LeafPeek runs, and players put the folder there by hand. In a web page, plugins run inside LeafPeek's own Python, and only those that come with it do so there today.
- **More:** [plugins.md](plugins.md) has tables, buttons, charts, settings and marks on the game.

## In a web page of your own

LeafPeek can run inside your page: Python, OpenCV and the readers, compiled to WebAssembly, in a worker of the page. The player chooses the game's window, and their browser reads it. Your server gives out files, and gets no picture and no value
unless your page sends one.

```html
<button id="share">Share the game</button>
<p id="level">No game is shared.</p>
<script type="module" src="./page.js"></script>
```

```js
import { BrowserReader } from "@leafpeek/web/reader";
import { chooseWindow } from "@leafpeek/web/share";

const reader = new BrowserReader("/reader/VERSION/worker.js");   // loads Python and LeafPeek from your own site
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

- **It needs** the reader's files on your site: `python tools/build_reader.py` makes them, in a folder whose name is the `VERSION` ([browser-reader.md](browser-reader.md)). A player's first visit downloads about 20 MB. Your page must be at `https` or on `127.0.0.1`, and a tool such as
  Vite puts the imports together.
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

One host is LeafPeek with its plugins for one player:

```python
import leafpeek

frames = leafpeek.PushInput(pictures_from="mac")        # or "windows": which letters the game's text has
host = leafpeek.Host(frames, "players/17", reads=())     # everything that it writes goes into this folder; only what its plugins need is read
host.start()

frames.submit(open("game.png", "rb").read())            # again for each new picture, from any thread
```

`host.view()` then has what was read and what the plugins show. **From another language,** run `leafpeek host-process players/17` for each player, and talk to it through its input and output. In Node:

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

Every display gets the same **view**, plain JSON, and sends messages back. With the `host` from above:

```python
print(host.view()["values"]["level"])                   # {'value': 41, 'age': None}

for plugin in host.view()["plugins"]:
    print(plugin["title"], "on" if plugin["on"] else "off", plugin["problem"])

host.send({"type": "click", "plugin": "progression_tracker", "id": "Start session"})
```

- **On a web page,** `@leafpeek/web` has the finished parts in React: single tables, charts and figures (`Parts`), or all pages (`App`).
- **On the game,** `leafpeek overlay` draws the views that your program gives it ([displays.md](displays.md#the-overlay-for-a-host-somewhere-else)).
- **Limits:** a display that ignores certain keys shows something wrong, such as an old value as a new one. [displays.md](displays.md#the-view-and-the-messages) names them.
- **More:** [`examples/web_page.py`](../examples/web_page.py) shows the plugins on a web page while the overlay runs.

## Read something more

An **extension** adds a part of the screen and a reader for it to an `Engine` of your own, through the interface that LeafPeek's own readers use. [design.md](design.md#126-writing-an-extension) has an example, a reader for a bar of buffs.

- **Limits:** it runs inside the engine, so one that hangs stops the engine. `leafpeek run` loads none. Whether it ever will is open.

## Moving a tool over

You need not do it in one step.

1. **Keep how you take pictures.** Hand them to `PushInput`, as PNG or as an array of blue-green-red pixels (OpenCV's order). They must be lossless and show the game's window in full size.
2. **Compare.** Let LeafPeek read beside your own code, from the same pictures, and see which values agree.
3. **Replace your reading** value by value: `engine.state.snapshot()` for what stands there now, `engine.on(...)` for what changes. Then drop your own way of taking pictures too, if LeafPeek's works for you.
4. **Keep your window, or give it up.** Your program can go on drawing by itself. As a plugin it needs no window code: it says what to show, and LeafPeek draws it on the game and on the web page.
5. **What LeafPeek does not read,** you go on reading yourself, or write as an extension.

Not there today: whole pictures for a plugin, and plugins that connect from another computer.

## Without the game

- **Record once:** `leafpeek record NAME`, with the game open. Then `leafpeek.Replay("NAME")` gives the recording to an `Engine` as often as you like, without the game. `leafpeek events NAME` prints every event in it.
- **No recording comes with LeafPeek,** since whole pictures show other players' names and chat. Keep yours out of public places for the same reason ([recordings.md](recordings.md)).
- **There is no kit yet** for testing a plugin against a made-up engine.

## What the licence asks

LeafPeek's own code is under the MIT licence: you may use, change and sell it, also in a closed program. Keep its copyright notice and licence text with your copies.

Other parts that you pass on have their own terms:

| Part | What it asks |
|---|---|
| The item, map and equipment tables | Name OSMS Data Explorer, CC BY 4.0 ([game-data.md](game-data.md#source-and-credit)) |
| The reader's files for a web page: Python, NumPy, OpenCV with FFmpeg, and others | Link to their licences and sources, which are made with the files ([browser-reader.md](browser-reader.md#what-we-give-out)) |
| The game's names and icons | They are Nexon's, and no licence here covers them |

This is no legal advice.

## What can change

LeafPeek's version begins with 0. **Until 1.0 the interfaces for plugins, displays and programs may change between versions.** [The release notes](release-notes/) have a part for plugin authors. Take a certain version or commit, and move on when it suits you.

## The rules

LeafPeek works from pictures of the screen alone. It reads no memory, no game files and no network traffic, and sends no input to the game ([design, section 2](design.md#2-rules-that-cannot-be-broken)). `leafpeek check-rules FOLDER` looks through Python files for functions that
would break these rules.

That is what LeafPeek does and does not do. It is no promise that the game's owners permit a tool built on it ([Disclaimer](../README.md#disclaimer)).

## Helping

Questions, problems and ideas go to [GitHub issues](https://github.com/brocef/LeafPeek/issues). [CONTRIBUTING.md](../CONTRIBUTING.md) says how to change LeafPeek itself.
