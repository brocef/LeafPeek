# Spec: the official web app, with the game read in the player's browser

Written on 2026-12-22, after the owner decided that the player's browser reads the game (comment `20261223T001127Z`); corrected after two review rounds
(`review-round-1.md`, `review-round-2.md`). The QA plan is `qa-plan.md`. It replaces the spec of 2026-12-20, by which the server read (commit 85c8eae7): the criteria
that finished children name are in that one.

- **The findings** are `../2026-12-22-could-the-player-s-browser-read-the/spec/findings.md`. Numbers here come from them, or from that item's comments, unless a line
  says otherwise.
- **The reader** is LeafPeek's engine, host and plugins, running in a worker (a program of the page with a thread of its own).
- **Assumption** marks what was not checked, with the child that tests it, numbered as in the last section.

## Capability changes

| | Capability | What it says |
|---|---|---|
| new | `official-web-app/share-screen` | I share the game's window on the site, check what is read, and press Start. My browser reads it, and no picture leaves my computer. I can save a picture to my own disk (question 1). |
| new | `official-web-app/kept-between-visits` | My plugins' data are still in this browser when I come back, and I can save them to a file and bring them back. My settings follow my account (question 2). |
| new | `official-web-app/wait-for-a-place` | When all places are taken I see my place in line, and I am told when it is my turn. |
| new | `official-web-app/own-plugins` | I load a plugin of my own from a folder on my computer and see it on the site. (After the opening.) |
| new | `official-web-app/self-host` | As an operator, I run the site from this repository, with documented settings and a container. |
| new | `apps/reader-in-browser` | As a developer, I run LeafPeek's reader in a web page of my own. (Child 4.) |
| changed | `official-web-app/plugin-pages`, `profile`, `sign-in` | Pages show what is read; an account, and the data in this browser, can be deleted; requests are limited. |
| changed | `host/isolation`, `tools/browser-share`, `tools/browser-check` | In a browser, a stuck shipped plugin stops the reader until the page starts it again. The first tool uses the site's picture-taking code, the second loses its own page. |

Sign-in, profile and plugin pages are records already, made by this item's children. `official-web-app/kept-pictures` is no longer planned (question 1).

## Problem

- A player who wants LeafPeek must install Python and LeafPeek today. The site has sign-in and the interface, but `official-web-app/app/(player)/not-shared.ts` says for
  ever that no game is shared.
- The findings and the owner's trial showed that the browser can read: 19,581 values in 1,305 pictures, all equal to the desktop's, and 1.99 pictures a second for 15
  minutes behind the game.

## Goals

1. A signed-in player in Chrome or Edge on a computer shares the game and sees what `leafpeek run` shows on its web page, with nothing installed.
2. **Nothing read from the game reaches the server.** What the server accepts (section 5) has no room for text.
3. Two pictures a second where the computer can. Where it cannot, fewer, and the player is told.
4. What plugins keep survives a reload, a closed browser and a new version.
5. The site runs on one modest server (estimate of the findings: 2 cores, 2 GB), at most $50 a month. Others can host it too, and any developer can use the reader
   without it.

## Non-goals

- Reading on the server, for anybody.
- Plugins' data that move between computers by themselves, and market prices shared between players.
- Plugins made by strangers, before a security review; item icons on the site; Firefox, Safari and phones.
- Making the reader faster (`2026-12-22-read-each-picture-faster-second-round-…`); choosing the host, automatic backups and monitoring (the public server item).

## Questions for the owner

1. **Kept pictures: drop the plan that players can send us pictures of their game?** You decided on 2026-12-05 that they may, if they agree to it.
   - *Recommendation:* yes, drop it. Then "no picture leaves your computer" is true without exception. In its place a button "Save this picture" writes the picture to
     the player's own disk, and whoever wants to help sends it by hand.
   - *With the other answer:* sending pictures gets a design of its own after the opening, and the privacy notice a line about it.
2. **Which of LeafPeek's own features may keep data in the site's database (Postgres)?** You said on 2026-12-22 that it is a real place for a few of them from the first
   version. That conflicts with the promise that nothing read from the game reaches the server (goal 2): the Market Analyzer's prices and the Progression Tracker's
   sessions are read from the game.
   - *Recommendation:* settings only, so that they follow the player from one computer to another.
   - *How much that is:* little. The Debugger has 7 settings, the Market Analyzer 6, the Progression Tracker none. Each of the three has two switches, whether it runs
     and whether it shows on the game. LeafPeek itself adds one, the size of the text on the game. What concerns the game's window has a use only once the overlay works
     with the site (child 22).
   - *Its price:* prices and sessions live in one browser on one computer. They are lost when the player clears the site's data, and sometimes when the disk is full.
     Only a file that the player saved brings them back.
   - *With the other answer:* if nothing, the part that keeps settings with the account (child 11) falls away, and they move only by a file. If more, goal 2 and the
     privacy notice change first; the design has the place for it already.

*Settled:* the site may give out LeafPeek's code, tables and item pictures, since the repository is public since 2026-12-01.

## Design

### 1. What goes where, as the privacy notice will say it

| Data | Where it goes | How long |
|---|---|---|
| Discord id and name | the server's database | until the account is deleted |
| Sign-in sessions | the server's database; a cookie in the browser | 7 days from the last visit, 90 at most |
| Settings of LeafPeek and its own plugins (question 2) | the server's database and the browser | until the account is deleted |
| When the account had a place, from and until | the server's database | 90 days; the operator can change it |
| Totals for each day: how many players, how many hours | the server's database; they name nobody | without end |
| Place, or place in the line | the server's database | until it is given up or used |
| Backups of all of these | the operator's computer | at most 30 days, so a deleted account can be in one for that long |
| Internet address | the server's memory, to limit requests; never written down | at most 1 day |
| Sign-in | Discord, which learns that the player signs in here | Discord's rules |
| Version of LeafPeek the page runs, and the messages about places | the server's memory | while the page is open |
| Pictures of the game | **never leave the browser**, unless the player saves one to their own disk (question 1); in memory only | until the next picture |
| Values read, events, other players' names, chat, shops, prices | **never leave the browser** | as the plugin keeps them |
| Plugins' data; logs, with reading speed and errors; which page is looked at | **never leave the browser**, unless the player saves them to a file | until the player deletes them, or the browser does |
| For each account used in this browser, a mark that it has data here | a cookie with the name of the account's part (section 9). Like every cookie it comes with each request; the server neither uses it nor writes it down | 400 days from the last visit |
| A player's own plugin, with its name and settings | **never leaves the browser** | until removed |

- No longer stored: the address of the Discord picture, which no page shows. Never stored: the browser's name, which comes with every request. **The cost:** errors on
  players' computers stay unseen, unless they send a log.
- **What this rests on:** the page and the reader are LeafPeek's own code, which everybody can read, and are trusted to send nothing else. Code of others runs only in
  the closed frame (section 9).

### 2. Parts in the browser

```
the page (Next.js, the library's App)      draws, asks for the share, talks to the server
  ├─ the reader: a dedicated worker        Pyodide, engine, host, LeafPeek's plugins, saving (why this kind: findings, section 5)
  ├─ closed frame, one worker per plugin   a player's own plugins (section 9)
  └─ service worker                        keeps LeafPeek's files, nothing else
the server                                 pages, sign-in, settings, places, record of use, the files
```

- **The reader belongs to the library.** The Python side goes into `leafpeek/host/`; the worker, the taking of pictures (the "share kit") and the `Connection` go into
  `web/library/`. Nothing there names the site. The share kit is the only code that touches the shared stream, so a person reviews it, like the platform layer.
- **A small page without the site** comes with the reader (child 4): the library and the reader's files, given out by any web server. Its guide says how a developer
  makes the files with the build step of section 4.
- **Pages change in the browser alone.** The route stands after `#`, as in the local app (`hashFromRoute`), so the server never learns which plugin is looked at. Today
  each click asks the server. When that is away or has a new version, Next.js loads a whole new page, which would end the share. The addresses `/plugins/…` and
  `/settings/…` go.
- **Profile** is drawn in the same page, so the share goes on. **Signing out** says first that reading ends; the reader saves and stops, the place is given up, and then
  the page leaves.

### 3. Host and plugins without threads and programs

[Pyodide has no threads and no processes](https://pyodide.org/en/stable/usage/wasm-constraints.html). Today the host has a thread of its own (`leafpeek/host/host.py`,
`Host._run`), so has the engine (`Engine.start`), and each plugin is a program with four threads (`leafpeek/host/plugins.py`, `_Process`).

- **The host can be driven by its owner:** begin, take a picture through `Engine.process()` and do one step, take a message, end. None of these starts a thread or
  waits. `leafpeek run` keeps its threads.
- **Two ways to run a plugin** behind what `Running` uses today: as a program, or in the same Python through `Plugin.receive()`. Drawings pass the same checks in both.
  The second way needs, in child 2:

| Today | In the same Python |
|---|---|
| `goodbye` and the `on_end` functions are handled only in `Plugin.run()` | an ending of its own, which runs them once, so that a plugin's last save is not lost |
| Drawings are printed to standard output | they are handed to the host; what a plugin prints goes to its log |
| One counter of repeated errors for the whole program (`_errors`, `_web_errors`) | one for each plugin |
| The logs' threads, and the waits when a program ends | logs are written at once; nothing is waited for |
| `os.link`, by which `_move` in `leafpeek/plugin.py` sets a damaged file aside (settings, learned items, plugins) | it always fails there ([Emscripten's code](https://github.com/emscripten-core/emscripten/blob/5.0.3/system/lib/libc/emscripten_syscall_stubs.c): "no hardlinks for us"). A rename after a look that the name is free; no other program can take it meanwhile |

- **LeafPeek's three plugins run in the reader's worker** (4 ms a picture). An error in one is caught and shown, as today. An endless loop is not: if the reader is
  silent for 20 seconds while pictures come, the page offers "Start the reader again" and, since the same loop could come back, "Start it without plugins".
- **Times are in the player's time zone.** Assumption (child 2): Python in the browser knows it.

### 4. Bringing Python into the browser

| Part, compressed: 18.3 MB in all | MB | Licence |
|---|---|---|
| OpenCV; the build of today also holds FFmpeg | 9.1 | Apache-2.0; FFmpeg: LGPL |
| Pyodide 314 with Python and its library | 5.5 | [MPL-2.0](https://pyodide.org/en/stable/project/about.html) and PSF |
| NumPy and PyYAML | 3.1 | BSD and MIT |
| LeafPeek with its tables | 0.7 | MIT; item and map data CC BY 4.0 |

| Matter | Decision |
|---|---|
| **Where from** | Our own site, under `/reader/<version>/`, [as Pyodide allows](https://pyodide.org/en/stable/usage/downloading-and-deploying.html), so no other company learns who plays. |
| **How made** | A build step takes Pyodide's files by exact version and checksum, and packs LeafPeek without capture code, tools, web pages and `leafpeek/tables/meowdb.json`, which nothing there needs. The owner reviews each new version, as a dependency. |
| **OpenCV at the opening** | Pyodide's. [Its recipe](https://github.com/pyodide/pyodide-recipes/blob/main/packages/opencv-python/meta.yaml) names `libffmpeg` as a part. The LGPL then asks us to give out its licence text, the exact source and the recipe, so that anybody can build it with a changed FFmpeg (not legal advice). |
| **OpenCV later** | Our own build without FFmpeg, and with vector instructions (steps that handle several numbers at once). Assumption (child 17): it is smaller and faster. |
| **Licences** | A page `/licences` names every part, its licence and its source, credits OSMS Data Explorer for the data, and says that the game's names and pictures are Nexon's. |
| **`<version>`** | LeafPeek's version with a checksum of the files, so an address never changes its content and the browser may keep it for a year. A second start then loads nothing and takes about 2 seconds. |
| **Giving out** | On a server the proxy does it, from files compressed beforehand in a Docker volume (a folder that outlives a container). Each start copies its own version there, keeps the newest two different versions, and removes the others. In development and tests a route of the app does it, which exists only there; a test compares its headers with the proxy's. |
| **Service worker** | It keeps the files of one version together. It speeds nothing up (measured), so it comes last. Its scope is `/reader/`, so it never sees a page or a cookie. Assumption (child 21): the reader falls under that scope, as [the standard](https://w3c.github.io/ServiceWorker/#control-and-use-worker-client) says. |

**An open page keeps its version.** When a new one is out, it shows "A new version of LeafPeek is ready. Reload when it suits you." It never reloads by itself, since
the player must then choose the window again. The server understands the messages of the version before, too. A page older than that, which needs a file that is gone,
says that a reload is needed.

### 5. How page, reader, plugins and server talk

**Page and reader** exchange `postMessage` messages. What they carry is what `docs/displays.md` describes already:

| Way | Message | From today's host process |
|---|---|---|
| to the reader | the stream of pictures, with the browser's name and the kind of share | `B`; the rule `system_of` chooses Windows or Mac letters |
| to the reader | a display message (click, setting, page…) with an `ask` number; Start | `M` and `S`, with `Host(checking=True)` and `begin()` |
| to the reader | the share ended; save and stop; stop without saving; write or read a file of all data | new |
| to the page | the view, when it changed; the answer to an `ask` | `V`, `D` and `E`, unchanged |
| to the page | loading progress, "saved", "cannot save", when a status bar was last read | new |

- **The page's side is a `Connection`** (`web/library/src/connection/connection.ts`) in place of `not-shared.ts`, so the library's pages that draw a view do not change.
  Loading, the share, places and saving get an interface of their own beside it.
- When Chrome gives no new picture for a second, the reader takes the last one as "sent again" (`PushInput.submit(again=True)`). A click waits until the picture being
  read is done; the page itself never waits.

**Page and server** use the WebSocket of part 2. It takes only the messages below, each of a fixed form and at most 1 KB (`maxPayload: 1024` today,
`official-web-app/session/sockets.ts`); any other closes it.

| Matter | What holds |
|---|---|
| **To the server** | The page's version; I want a place, with a window chosen or not yet; I still have place number n; I give it up. |
| **To the page** | A place is free, or none is; your account has a place in another page; you have place number n; you are k of m in line; your turn, for this many seconds; another page took over; your place is gone; others are waiting, or nobody is; the newest version. |
| **Settings** | They go by one address of the site, at most 8 KB. It takes only settings that LeafPeek and its own plugins declare, and of these only numbers and yes or no. In the browser stay: `font_set`, which names the letters of the computer that the game runs on; settings marked `local`; and those of a player's own plugin. |
| **Is the browser still there?** | The server asks every 20 seconds (a WebSocket ping) and ends the connection when no answer came before the next. A page that has a place or waits for one tries again at least every 10 seconds (today up to 30, `stay-connected.ts`). |
| **The server is away** | Reading goes on, and the page says that the site cannot be reached. |
| **The sign-in has ended** | A connected page stops within 5 seconds: the reader saves, and the page goes to `/sign-in`. A page without a connection cannot learn of it and reads on until it connects again, which harms nobody. |

### 6. Sharing the game

1. **Share the game.** On this one press the page opens the window chooser at once, and meanwhile loads the reader and asks for a place (section 8). The chooser cannot
   wait for them: Chrome opens it only within [5 seconds of a
   press](https://github.com/chromium/chromium/blob/main/third_party/blink/public/common/frame/user_activation_state.h), and a first download can take longer.
2. **Choose the window.** `getDisplayMedia` with `displaySurface: "window"`, no sound, at most 8192 × 8192, 10 pictures a second. The game stays in front.
3. **Check.** The page shows how far the reader is, and then whether the status bar, the map and the interface's size are read, and what to change if not; at normal
   interface size, inventory and shops are not read (`docs/compatibility.md`). No plugin runs before **Start**. A window chosen again in the same page skips the check.

| When the page asks for the place | |
|---|---|
| **At the press** | When the account has no place and no turn. If the chooser is then closed without a choice, the page gives up the place that this press got. |
| **Only once a window is chosen** | When the account has a place already (another page's, or its own from before a reload), or it is its turn. So a closed chooser stops no other computer and costs no turn. If the page did not know of the place, the server says so and changes nothing, and the page asks again when a window is chosen. |
| **Not at all** | When this page still has its place, as after "Share again". |

**When no place is free** and the account has none and no turn, the page knows it before the press: the button says "Get in line" and opens no chooser. If the last
place went at the same moment, the page ends the new share at once, before a picture is read, and shows the player's number in line. If the server gives no answer
within 10 seconds, the share ends too, and the page says that the site cannot be reached.

| What happens | What the player gets |
|---|---|
| **Hidden tab** | Reading goes on. Trial: 822 of 900 seconds hidden, 1.99 pictures a second. The pace comes from arriving pictures, never from the page's timers. [Chrome does not freeze a page that captures](https://developer.chrome.com/blog/freezing-on-energy-saver). |
| **Second page of the account** | In the same browser it says "LeafPeek runs in another tab", with "Use it here" (section 9). In another browser or computer, the page that last chose a window after "Share the game" has the place. The older one, once connected, saves, stops and says so (one per account, the owner, 2026-12-05). |
| **Reload or closed page** | The share ends; [a browser must ask again each time](https://developer.mozilla.org/en-US/docs/Web/API/MediaDevices/getDisplayMedia#security). Data are there up to the last save. The page says "Choose the window again". |
| **The share ends** (window closed, "Stop sharing", computer asleep) | The reader stays loaded and the last values stand with their age. "Share again" goes on without a new load. Assumption (child 7): a share that sleep ends is reported like any other. |
| **The wrong window, or the game covered** | After 5 seconds without a status bar: "LeafPeek cannot see the game", and what to share instead. |
| **Browser that cannot** | Before anything is loaded: "LeafPeek reads the game in Chrome or Edge on a computer." The page looks for each function where it is used: Chrome has `MediaStreamTrackProcessor` on the page, the standard only in a worker. |

### 7. Slower computers

| Matter | What holds |
|---|---|
| **Pace** | Nothing piles up: the reader takes the newest picture when it is ready, and the browser drops the ones between. A picture is taken half a second after the last one was taken, or 1.5 times the usual reading time (the median of the last 5) if that is longer. So the game has room: the aim in steady reading is at most two thirds of one core. A sudden slow picture, plugins and saving come on top. |
| **What that gives today** | 2 pictures a second up to 333 ms a picture (NPC shop in the trial: 178), 1.7 for a description (395 ms). With the processor slowed 4 times: 1.1 for a player shop, 0.9 for a description. |
| **Shown always** | The pace, in the side bar, as today ("Reading · 2 a second"). |
| **After a minute under 1.5 a second** | "This computer reads fewer pictures, so some gain messages can be missed." A message is readable for about a second (`docs/design.md`, "A browser's pace"). |
| **After a minute under 0.5 a second** | "This computer is too slow to read the game in the browser", with a link to the installed LeafPeek, which reads 2.5 to 3.5 times as fast. |
| **The log** | A line each minute with the pace, the longest gap between two pictures, the median reading time and whether the tab was hidden. The player can save it to a file. |

### 8. Places, the queue and the record of use

**A queue is of little use now.** Reading costs the server nothing; only the first download (18 MB) and an open connection do. So it is built small, with a high limit
that is turned down only on a bad day.

**An account is in one of five states.** The session program alone changes them, one change at a time, in Postgres, with each time limit written as a moment.

| State | Counts as a place | What ends it | Then |
|---|---|---|---|
| **none** | no | a page asks for a place: one is free, and no connected account waits | held by that page |
| | | a page asks for a place otherwise, or "Get in line" | waiting, at the end |
| **waiting** | no | a place is free, and this is the first in line with a connected page | offered, for 2 minutes |
| | | the player leaves the line, or no page of the account was connected for 60 seconds | none |
| **offered** | yes | any page of the account asks, with a window chosen | held by that page |
| | | the player gives it up, or the 2 minutes are over | none, and the next is asked |
| **held** by one page | yes | the same page connects again | still held, by the new connection |
| | | the connection that last showed the place's number ends | in its 60 seconds |
| | | another page of the account asks, with a window chosen | held by that page |
| | | that page gives it up, or its sign-in ends | none |
| **in its 60 seconds** | yes | the same page connects again | held, by the new connection |
| | | any page of the account asks, with a window chosen, as after a reload | held by that page |
| | | the 60 seconds are over, or the sign-in ends | none |

| Rule | What it says |
|---|---|
| **The limit** | A setting, `LEAFPEEK_PLACES`, 200 at first (an estimate; the public server item measures and decides). A visit has no time limit. When it is lowered, nobody is thrown out, and no turn is offered until places are free. |
| **The number** | Each time a page gets the place, it gets a number that was never used before, and sends it with every message about its place. A message with an older number changes nothing, and a page that connects again while another page of the account has a newer one is told that this page took over. Connecting alone never takes a place. |
| **A change of network** | Only the end of the connection that last showed the number counts. The page is back within seconds, while the server notices up to 40 seconds later that the old connection is dead. That late end changes nothing. |
| **Other open pages** | They do not hold a place: with the reading tab closed and Profile open elsewhere, the 60 seconds run. Waiting and an offered turn belong to the account and show in all its pages. |
| **A restart** | When the session program starts again, or the database comes back, every connection counts as ended at that moment. A held place, one in its 60 seconds and those in line have 60 seconds from then for their pages to come back, and an offered turn has at least 60 seconds left. |
| **A page that comes back too late** | It is told that its place is gone. If it still reads, it asks again at once, with its window chosen, like any other page: it gets a free place if no connected account waits, and else goes to the end of the line, or keeps the place there that its account has already. It reads on until that answer. With a place it goes on without a word; in line, it saves, stops, ends the share and shows its number. |
| **What that can cost** | Somebody who is playing can lose the place, if only the connection to our site fails, for over a minute and on a full site. |
| **Freed when others wait** | The page notes when a status bar was last read in a new picture, beginning with the moment the place was given. Any new picture counts, however small its change; one sent again does not. Once others wait and that was at least 15 minutes ago, whichever comes last, it says: "Others are waiting. LeafPeek has not seen the game for 15 minutes and gives your place up in a minute." If no status bar is read in that minute, the page gives the place up, the reader saves, the share ends, and the last values stand with their age. A changed page could keep its place, or read without one; that harms nobody. |
| **What that rests on** | Assumption (child 13, from the log of the owner's first try): the game's picture moves all the time, with its figures and the map. So a window that gives no new picture for 15 minutes is hidden, minimised or stands still. |
| **What those in line see** | "You are number 7 of 11. You keep your place in line while this page is open." There is no guess of the time, since visits have no fixed length. The page and the tab's title say when it is the player's turn. |

**The record of use** is one row for each time an account held a place, as the server saw it: account, from, until. Nothing else is recorded, not even whether the game
was read. `until` is written once a minute, and at the end. A place that runs out ends when its connection ended. If the server was away and the page comes back in
time, the row goes on; if not, it ends with the last minute written. After 90 days a row goes into the totals of its day and is deleted.

### 9. Data in the browser, and a player's own plugins

**One interface for what is kept,** with named values and records, is designed before the first data are kept (child 8, the item
`2026-12-22-one-way-for-plugins-to-keep-data`), for three places: a folder on the computer, for the installed LeafPeek; IndexedDB, the browser's own database, for
everything on the site; and the account, in Postgres, for the settings of LeafPeek and its own plugins alone (question 2). A plugin that a player loads never uses the
account.

**Shipped plugins stay on their files and SQLite,** which work unchanged in the browser, until an item of their own moves them. No plugin keeps an SQLite transaction
open from one message to the next; a test fails when a shipped one leaves a `-journal` or `-wal` file between two steps.

**Settings, in the browser and the account**

| Rule | What it says |
|---|---|
| **One by one** | Each setting is kept on its own. A change is used at once and gets a mark in the browser: not yet confirmed. The mark goes when the server confirms the value that stands there. |
| **When a page connects** | It first sends the marked changes, and then takes the account's values for all the others. A value without a mark is never sent, so an older one that nobody touched never overwrites the account's. |
| **Two changes of one setting** | The last one that arrives wins. One made without a connection can so replace a newer one from another computer. That is meant. |
| **The first copy** | Where the account holds no value yet, the browser offers its own, if it is not the default. The server takes it only if the account still holds none at that moment. So settings kept before that place exists move to it, and of two browsers the first one counts. |

**Saving in the browser** uses Pyodide's [file system for IndexedDB](https://pyodide.org/en/stable/usage/file-system.html).

| Matter | What holds |
|---|---|
| **When** | After a change, and before the reader stops. The next save waits at least a second, and at least ten times as long as the last one took. A save took 3 ms with 1 MB, 33 with 10 and 190 with 50, so at the limit of 200 MB the wait is about 8 seconds (worked out, not measured). The owner's Market Analyzer files are 64 and 120 KB. What came after the last save can be lost. |
| **One save is one moment** | No picture, click or message is handled during it. It is one IndexedDB transaction, reported only once that is complete ([Emscripten 5.0.3](https://github.com/emscripten-core/emscripten/blob/5.0.3/src/lib/libidbfs.js), which Pyodide 314 uses). **One exception in that code:** if a single file is refused, the others are stored all the same, with an error. The page then says that it cannot save, and tries again until it works. |
| **Limit** | At most 200 MB and 2,000 files for an account, with a warning at three quarters. Past that nothing more is saved, and the page says so. It does not try again until the data are under the limit. |
| **Data deleted by the browser** | It may do so when the disk is nearly full. The page [asks it not to](https://developer.mozilla.org/en-US/docs/Web/API/StorageManager/persist), and the profile page says what it answered. If the mark for this account is there (section 1) and its data are not, the page says "This browser has deleted your LeafPeek data". Assumption (child 9): Chrome keeps cookies when it does this. |

**One page at a time.** Before the reader's worker loads data it takes a [Web Lock](https://developer.mozilla.org/en-US/docs/Web/API/Web_Locks_API), which the browser
gives to one holder at a time, and keeps it until its last save is confirmed.

| Case | What happens |
|---|---|
| **"Use it here"** | The other tab saves, stops its share and lets go. This tab loads the data only when it has the lock; then the player shares the game. |
| **No answer within 10 seconds** | "The other tab does not answer. Close it to go on here." The lock is never taken by force. The browser frees it when a tab is closed or crashes; its last whole save then counts. |
| **Deleting the data or the account, and "Bring data back"** | They first stop the reader, in whichever tab it runs, without a last save, and take the lock. Otherwise its next save would write the old data again. |

**The data of an account**

| Matter | What holds |
|---|---|
| **Whose they are** | Each account has a part of its own. The server computes its name from the address it made up for the account (`<Discord id>@discord.invalid`; an account made with a name alone has one too) and a random key. The key is the site's own, made once and kept in the database, so every backup holds it, and the secret for sign-in can be changed freely. |
| **What the name tells** | Nothing is stored for a player, so they find their data also after the site went back to an older backup. The page cannot tell the id from the name. The site's operator could work out whose a name is; that gives no access to a browser's data. The part is not locked: whoever uses the same browser profile can reach it. |
| **A file of everything** | "Save my data to a file" and "Bring data back". A file is read as a stranger's: the limits above, no path out of its folder, a format that this reader knows. |
| **Bringing back** | It replaces what is there. The page says so first and offers to save the present data. The file is checked whole before the reader stops. If anything fails, nothing is changed. |
| **Versions** | The data carry the number of their format, raised only when an older reader could no longer read them. Child 9 brings the number, and the refusal of newer data. The first change of the format brings the conversion and its test: a newer reader converts older data before it uses them, and saves only when all are converted. |
| **An older reader** | As after an operator took an update back, it does not open newer data. The page offers "Save my data to a file", "Start with no data", or waiting. Such a file can be brought back only once the site has the newer version again. "Start with no data" asks once more if no file was saved, since the data are then gone. |
| **Deleting** | Signing out keeps the data. The profile page has "Delete my data in this browser", for a shared computer, which removes this account's mark too. Deleting the account removes everything on the server, and the data in this browser. The page says that other browsers keep theirs until they are cleared, and that the same player would find them there again. |

**A player's own plugin** comes after the opening (child 19). It runs in the closed frame from the first version of that feature, since the site cannot tell who wrote a
folder on the player's disk. It costs about 1 second and 31 to 38 MB of memory (tried in the findings).

| | |
|---|---|
| **It can reach** | The values, areas and events that every plugin gets, with character and shop names; its own settings; 10 MB of its own data. It can use processor and memory until the page ends it (no answer for 10 seconds, as `STUCK` today), and show false things. |
| **It cannot reach** | Pictures, the site as the player, cookies, other plugins' data, any web address, or the page's look. It sends UI parts, which the host checks and the page draws; they never go to the server. |
| **Loading** | Choose the folder with `plugin.yaml` and a Python program. "Load again" is there after a change, which Chrome and Edge can also [see by themselves](https://developer.mozilla.org/en-US/docs/Web/API/FileSystemObserver). A name of LeafPeek's own plugins is refused. The page says: "Load only what you wrote or have read. It sees everything LeafPeek reads." |
| **Strangers' plugins** | A security review comes before they are offered in any way. |

### 10. The page's security

A [worker does not take over the page's policy](https://developer.mozilla.org/en-US/docs/Web/API/Web_Workers_API/Using_web_workers#content_security_policy); its own
file must carry one. Today `next.config.mjs` sends none with `/_next/static/`, so the reader's worker must not be served from there.

| Answer | `Content-Security-Policy`, in short |
|---|---|
| pages | today's, and scripts only from the site itself, inline ones only with a [number used once](https://nextjs.org/docs/app/guides/content-security-policy); connections only to the site and its WebSocket; frames only the closed one |
| the reader's worker | nothing but `/reader/<version>/`, for scripts and connections; `'wasm-unsafe-eval'`, without which [no WebAssembly runs](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy/script-src) |
| the closed frame | `sandbox allow-scripts; default-src 'none'`; scripts: its own one by checksum, `blob:` and `'wasm-unsafe-eval'`; workers only from `blob:`, which inherit this policy |

| Rule | Why |
|---|---|
| **No other site's scripts, anywhere** | Advertisements would break this, so they need a new decision. `Permissions-Policy` allows screen sharing to our own pages only. |
| **The reader's worker reaches only our own files** | It is LeafPeek's own code. This is no closed door: the text after a `?` in such a request would reach our server. The page and the reader are one trusted program and share the site's storage, so the reader has no second address. |
| **The closed frame gets no address at all, not even ours** | The page hands it Pyodide's files, and it runs them from `blob:` (data in memory with an address of its own). Assumption (child 19, first step): Pyodide starts that way; the findings loaded its script from our address. |
| **A plugin never runs in the frame's own document,** only in a worker, which has no way to load a page | A frame can load another address into itself. The sandbox does not forbid it ([the standard](https://html.spec.whatwg.org/multipage/browsers.html#sandboxing)), and `connect-src` does not count here. The page's `frame-src`, which [Chrome checks here](https://github.com/chromium/chromium/blob/main/content/browser/renderer_host/navigation_request.cc), holds the frame to its one address, but not to the text after its `?`. |
| **The frame's script passes a plugin's messages on as data** | Workers that a plugin starts have the same policy and end with it. |

## Acceptance criteria

Criteria 27, 28 and the closed frame's half of 26 come after the opening. Children 18, 20 and 22 have none here: their own specs bring them.

| | Child | What must hold |
|---|---|---|
| 1 | 3 | **Same values:** the repository's test pictures, read on the desktop and in Chromium with the files that are given out, give equal values, areas and events. The 1,305 kept pictures are compared by hand before a new Pyodide or OpenCV is taken. |
| 2 | 2 | The three shipped plugins, over one recorded sequence, draw the same as programs and without programs; `on_end` runs once, and a damaged file is set aside, in both. The tests of `leafpeek run` and `leafpeek host-process` pass unchanged. |
| 3 | 7 | With a canvas as the picture source, a signed-in player goes through share, check and Start, and sees a level, a plugin's page and a changed setting. No plugin runs before Start. With the reader's files held back for 20 seconds, the chooser still opens on the first press. |
| 4 | 7 | On the owner's Windows PC, at 25 megabits a second and with a canvas chosen at once, first values stand within 15 seconds of the press with an empty browser cache, and within 5 on a later visit. |
| 5 | 7, 11 | **Nothing leaves:** during criterion 3, with another player's name in a shop, every page of the library and Profile is opened, and every request and WebSocket message is recorded. There are only the site's pages and files, `/reader/<version>/` without a `?`, the renewal of the session, the settings' address and the messages of section 5; none holds a value, a picture, or a player's or plugin page's name. Any other WebSocket message, or one over 1 KB, closes the connection. The settings' address refuses any text, `font_set` and undeclared names. |
| 6 | 7 | Behind another tab for 10 minutes with the real game on the owner's PC, by the log: at least 1.8 pictures a second and no gap over 1 second while hunting with no panel open; 1.5 a second and 1.5 seconds with an item description open. |
| 7 | 4 | With reading made to take 800 ms, after 5 pictures the reader takes the newest one each 1.2 seconds from start to start (within 10%), and the sentence for a slow computer shows after a minute. |
| 8 | 4 | Over two hours of the kept pictures at two a second, all kinds in turn, Python's memory grows by less than 50 MB in the second hour. |
| 9 | 7 | When a shipped plugin loops for ever, the page offers both ways to start again within 25 seconds, and without plugins the reader reads. |
| 10 | 6, 7 | In a browser without `getDisplayMedia` or `MediaStreamTrackProcessor`, the sentence of section 6 shows and nothing of the reader is loaded. |
| 11 | 9 | With less than 1 MB of data, after a reload and after the browser is killed, these are there, and SQLite's own check passes: a setting and a Market Analyzer visit from 2 seconds before, a Progression Tracker session from 12 seconds before (it writes every 10). With 190 MB, everything up to the last confirmed save is there. |
| 12 | 9 | Killed at any point of a save, the browser has the state before or after it. When a single file is refused, the page says so within 5 seconds, and the next save that works holds everything. When an account's data are gone but its mark is there, the page says so; a second account that is new in this browser is told nothing, and deleting its data leaves the first one's mark. |
| 13 | 9 | "Use it here" works, and at no time do two readers hold the data, also when both tabs press at once or the first is killed while saving. When the first does not answer, the second says so and loads nothing. |
| 14 | 9, 10 | Data in a made-up newer format are neither opened nor changed, and can be saved to a file. "Start with no data" asks once more when none was saved. |
| 15 | 10 | Data saved to a file and brought back into an empty browser are the same, also at 200 MB. Brought back over other data while a reader runs in another tab, they replace them after a warning, and stay. A damaged file, one with a path out of its folder, one in a newer format and one over either limit are refused, and change nothing. |
| 16 | 11 | A setting changed in one browser is there in another at its next start. Two browsers, the second without a connection: X is changed in the second, then Y in the first. Once the second has connected and the first has started again, both have both changes. If both changed X, the one that arrives last stands. When both hold a value from before and the account none, that of the first to connect stands in both. |
| 17 | 13 | With 1 place and 3 accounts, the second and third see 1 and 2 of 2. A turn not taken passes on after 2 minutes. After a reload, a window chosen within the 60 seconds keeps the place, and coming back within them keeps a place in line. An offered turn counts as a place. A chooser closed without a choice gives up a place got by that press, and keeps an offered turn. |
| 18 | 13 | A restart of the session program keeps a held place, one in its 60 seconds, the order in line and an offered turn. A place whose page does not come back is free 60 seconds after the start. A page that comes back later and still reads goes on if a place is free and nobody waits; if somebody waits, it stops and is last in line. |
| 19 | 13 | A second browser with the same account takes the place once it has chosen a window; a closed chooser there changes nothing. The first page then stops, and its giving up, disconnecting and connecting again change nothing. A page that connects again before its old connection is noticed as dead keeps the place, also after that one ends. With the reading tab closed and Profile open, the place is free after 60 seconds. A browser that no longer answers loses its connection within 40 seconds. |
| 20 | 13 | After 15 minutes without a status bar the place is free within 2 minutes if somebody waits, and kept if nobody does. If somebody starts to wait after 20 minutes, it is free within 2 more. New pictures that differ in a few pixels, with a status bar, keep it. |
| 21 | 14 | The record of use holds account, from and until and no other column. Rows older than the limit are gone after the daily clean-up, and are counted in totals that name nobody. |
| 22 | 15 | Deleting an account leaves no row that names it, also after a crash in the middle, and closes its connected pages within 5 seconds. Signing out everywhere stops every connected reader, after a save. The profile's button empties this browser, and it stays empty, also when a reader runs in this tab or another. |
| 23 | 12 | **Limits,** all settings, first estimates: from one internet address (or IPv6 network of 64 bits) 10 sign-ins begun in 10 minutes and 20 new accounts a day; for an account 5 WebSockets, with 30 messages a minute on each. Discord is asked at most 10 times a second; it [allows 50](https://docs.discord.com/developers/topics/rate-limits). What is over a limit is refused with a sentence, and others are still served. |
| 24 | 5, 7, 9 | When a new version is out, an open page says so and reads on, every page of the library still opens, and "Start the reader again" works; the next load uses the new files. While server and database are stopped, reading goes on for 5 minutes, every page of the library opens, and the page connects again by itself. From child 9 on, the new version opens the old data. |
| 25 | 16 | `/licences` names every file given out; a test fails when the files hold a package that is not named, or `meowdb.json`. |
| 26 | 4, 19 | In the reader's worker, requests to `/`, `/session/renew` and another address fail. **In the closed frame,** from a plugin's worker, and from one that it starts, `fetch`, scripts, WebSockets and new workers from `/`, `/reader/<version>/` and another address fail; so do IndexedDB and cookies. No message from a plugin makes the frame load another address. |
| 27 | 19 | An own plugin that loops for ever is ended within 15 seconds, with the workers it started, and reading goes on. One that keeps more than 10 MB is refused. Criterion 5 holds with an own plugin too: its name, settings and data are in no request and no message. |
| 28 | 21 | After an update, the service worker holds the files of the new version whole, and none of the old. |
| 29 | 4 | **Without the site:** the small page of section 2, given out by a plain web server on `127.0.0.1`, reads a level from a canvas and shows a plugin's page. |
| 30 | 10 | "Save this picture" (question 1) writes the picture that the reader last took to the player's disk, with the same pixels, and no request or message goes out for it. |

## Risks

| Risk | What is done |
|---|---|
| **Slow computers.** Only a very fast PC was tried with the real game; section 7's numbers come from slowing a fast one | An ordinary laptop is tried at the stop after child 9. |
| **Browsers change.** Reading in a hidden tab rests on their rules for pages that capture | Criterion 6 is repeated before each release. |
| **Plugins' data live in one browser.** Players will lose some, by clearing site data or changing computers | Only the file helps. |
| **Pyodide sets the pace:** Python 3.14 today, and an OpenCV one main version behind ours | Criterion 1 guards the difference. |
| **A key in the site's database names the data in browsers.** A site that starts again with an empty database has another key, and players no longer find theirs | The guide for operators says so, and that a backup keeps the key. |

## What happens to each part and child

| Item | Now | Why |
|---|---|---|
| Part 1, host process; part 6a, sending less in Python | **kept**, not used by the site | Other developers' servers can use part 1; the reader uses its checking mode. 6a is for milestone 4's capture agent; look at it again when that is planned or given up. Cost: 1,400 lines of code, 4,900 of tests. |
| Part 2, skeleton (qa); interface with profile (qa), sign-in by name (qa), one-time code (done) | **kept and used** | They are the site. New messages and headers are added. Known folders (done) belongs to part 1. The item that asked whether the browser can read is answered; its branch `browser-reader-kit` is never merged. |
| Part 3, launcher and pool; part 6b, sending less, browser | **drop** | No player's program runs on the server, and nothing is sent. 6b's note on the wait after a loading screen moves to part 6a's documents. |
| Part 4, sharing and plugin pages | **change**: children 6 and 7 | No pictures sent, no programs started. Its blockers fall away: part 3, the browser's letters (done) and plugin-architecture part A. |
| Part 5, limits and record of shares | **change**: children 12 and 14 | Limits on pictures go. Ending a share from the server, and seeing the record of use, go to the public server item. |
| Part 7, development share's page | **change**: child 20 | Still one copy of the picture-taking code. No halving; blocked by child 6 in place of 6b. |
| Part 8, kept between visits | **change**: child 15 | Data move to children 9 to 11. `/logs` becomes a button that saves the logs, in child 7, since the owner's first try needs it. |
| Part 9, kept pictures | **drop**, if question 1 is a yes | "Save this picture" is in child 10. |
| Part 10, for operators | **change**: child 16 | No launcher and no measurement with 20 players; privacy notice and licences come in. |
| One way for plugins to keep data | **keep**: its spec is child 8, its building child 18 | |
| Two items on checks of a pushed PNG | **join into one, low priority**, outside this parent | No stranger's picture reaches our server. The fault stays for whoever builds a server on `host-process`. |

**Children, in the order to build them.** *Its own spec settles* what the second review round left to that child.

| | Child | Side | Blocked by |
|---|---|---|---|
| 1 | The repair of `Finder.near` for browsers (commit ecf590b7), taken out of the faster reader | library | none |
| 2 | Host and shipped plugins without threads or programs | library | none |
| 3 | The reader's files: build step, exact versions, the test of criterion 1 | library | 1 |
| 4 | The reader's worker, under the policy of section 10: its messages, its `Connection`, its pace and the log's line, tried with a canvas on the small page without the site | library | 2, 3 |
| 5 | The site made ready: pages change in the browser alone; giving out the reader's files, their headers, notice of a new version, all tried with made-up files. *Its own spec settles:* Back and Forward with the server stopped, since Next.js may ask the server, or load the page anew, for an entry that it wrote itself | site | none |
| 6 | The share kit: chooser, stream, and what the browser lacks, tried on a plain page | library | none |
| 7 | "Share the game" on the site: the rest of section 6 but tabs, signing out, the button that saves the logs (part 4). The messages about places are there; until child 13 every ask gets one | site | 4, 5, 6 |
| 8 | One way to keep data: the spec alone, for all three places | library | none |
| 9 | Saving in the browser: one page at a time, the format's number and the refusal of newer data, the site's key, deleted data | both | 7, 8 |
| | **Stop: the owner plays with it, and it is tried on an ordinary laptop** | | |
| 10 | Files on the player's disk: the file of everything, and "Save this picture" (question 1) | both | 9 |
| 11 | Settings kept with the account (question 2). *Its own spec settles:* which settings win after "Bring data back", and after the site went back to an older backup; and a change that arrives twice because its confirmation was lost | both | 9 |
| 12 | Limits on requests and connections (part 5). *Its own spec settles:* what a sixth tab shows, so that it does not try again without end; dead connections count among the 5 for up to 40 seconds | site | none |
| 13 | Places and the line. *Its own spec settles:* a player in line has the game in front and may miss the turn, and Chrome may put the waiting tab to sleep; a notification that the player allows may help with both | site | 9, 12 |
| 14 | The record of use, its daily clean-up and totals | site | 13 |
| 15 | Deleting the account; the profile's data section; the Discord picture's address goes (part 8) | site | 10, 11, 14 |
| 16 | Privacy notice, licences, guide for operators with backups, upgrades and running it at home (part 10) | site | 15 |
| | **The site can open to the public here** (public server item) | | |
| 17 | Our own OpenCV build | library | 3 |
| 18 | One way to keep data: values and records for plugins | library | 9 |
| 19 | A player's own plugins in the closed frame. *Its own spec settles:* a plugin's own web page, which `web/library/src/pages/OwnPage.tsx` loads from the site under `/plugins/<name>`, so the host must report none here; and a security review of what handles a plugin's messages and drawings, whose text never becomes an address to load or code to run | both | 5, 18 |
| 20 | `browser-share`'s page on the share kit; `browser-check` loses its page (part 7) | library | 6 |
| 21 | The service worker | site | 3, 5 |
| 22 | The overlay beside the site, on the same computer | both | 7 |

| Around the children | |
|---|---|
| **Reviewed by the owner before merging** | 3 and 17 (dependencies), and 6 (code that takes pictures). |
| **Documents** | They change with the child that makes them wrong. Child 7 corrects `official-web-app/docs/design.md`, which says that the app will receive shared pictures, and `docs/compatibility.md`. |
| **The public server item** | It loses its blocker part 9 and keeps part 10. It measures places and traffic on the rented machine, and gets the owner's tools: ending a share, seeing who waits, and the record of use. The server's pages item is met by 7, 13 and 15. |
| **Plugin-architecture part C,** by which the overlay connects to the server | Child 22 changes it: the page sends its views to an overlay on the same computer, so nothing passes through our server. Its first step looks at Chrome's rules for a page that speaks to `127.0.0.1` (since version 142 it [asks the player](https://developer.chrome.com/blog/local-network-access)). The other way is a [small window that stays on top](https://developer.mozilla.org/en-US/docs/Web/API/Document_Picture-in-Picture_API). |
