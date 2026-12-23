# Spec: the official web app, with the game read in the player's browser

Written on 2026-12-22, after the owner decided that the player's browser reads the game (comment `20261223T001127Z`). It replaces the spec of 2026-12-20, which had the server read;
Git keeps that one (commit 85c8eae7), and the criteria that the finished children name are its criteria. The request's words about a server that reads give way to that decision.

- **The findings** are `../2026-12-22-could-the-player-s-browser-read-the/spec/findings.md`, with the comments of that item. Numbers here come from them unless a line says otherwise.
- **The reader** is LeafPeek's engine, host and plugins, running in a worker (a program of the page with a thread of its own). **Assumption** marks what was not checked.
- **The QA plan** is `qa-plan.md` beside this file, to be posted as a comment.

## Capability changes

| | Capability | What it says |
|---|---|---|
| new | `official-web-app/share-screen` | I share the game's window on the site, check what is read, and press Start. My browser reads it, and no picture leaves my computer. |
| new | `official-web-app/kept-between-visits` | My settings and my plugins' data are still in this browser when I come back. I can save them to a file and bring them back. |
| new | `official-web-app/wait-for-a-place` | When all places are taken I see my place in line, and I am told when it is my turn. |
| new | `official-web-app/own-plugins` | I load a plugin of my own from a folder on my computer and see it on the site. |
| new | `official-web-app/self-host` | As an operator, I run the site from this repository, with documented settings and a container. |
| new | `apps/reader-in-browser` | As a developer, I run LeafPeek's reader in a web page of my own. |
| changed | `official-web-app/plugin-pages`, `profile`, `sign-in` | Pages show what is read; an account can be deleted; requests are limited. |
| changed | `host/isolation`, `tools/browser-share`, `tools/browser-check` | In a browser, a stuck shipped plugin stops the reader until the page starts it again. The first tool uses the site's picture-taking code, the second loses its own page. |

Sign-in, profile and plugin pages are records already, made by this item's children. `official-web-app/kept-pictures` is no longer planned (question 1).

## Problem

- A player who wants LeafPeek must install Python and LeafPeek today. The site has sign-in and the interface, but `official-web-app/app/(player)/not-shared.ts` says for ever that no
  game is shared.
- The findings and the owner's trial showed that the browser can read: 19,581 values in 1,305 pictures, all equal to the desktop's, and 1.99 pictures a second for 15 minutes behind the game.

## Goals

1. A signed-in player in Chrome or Edge on a computer shares the game and sees what `leafpeek run` shows on its web page, with nothing installed.
2. **Nothing read from the game reaches the server**, and the server has no way to take it.
3. Two pictures a second where the computer can. Where it cannot, fewer, and the player is told.
4. What plugins keep survives a reload, a closed browser and a new version.
5. The site runs on one modest server (estimate of the findings: 2 cores, 2 GB), at most $50 a month. Others can host it too, and any developer can use the reader without it.

## Non-goals

- Reading on the server, for anybody. A computer that is too slow is pointed to the installed LeafPeek.
- Data that moves between computers by itself, and market prices shared between players.
- Plugins made by strangers: no gallery and no link that loads one, before a security review.
- The overlay beside the site, Firefox, Safari and phones.
- Item icons on the site. Names stand alone, as in `leafpeek host-process`. Later the browser may fetch them under the exception in design section 2.
- Making the reader faster (`2026-12-22-read-each-picture-faster-second-round-…`); choosing the host, backups and monitoring (the public server item).

## Design

### 1. What goes where

The privacy notice rests on this table.

| Data | Where it goes | How long |
|---|---|---|
| Discord id, name, address of the Discord picture; a random name for the account's data in the browser | the server's database | until the account is deleted |
| Sign-in sessions | the server's database; a cookie in the browser | 7 days from the last visit, 90 at most |
| When the account had a place, from and until | the server's database | 90 days (question 3) |
| Place in the line | the server's database | until it is used or given up |
| Internet address | the server's memory, to limit requests; never written down | at most 1 hour |
| Sign-in | Discord, which learns that the player signs in here | Discord's rules |
| Version of LeafPeek the page runs, and "I want a place", "I give it up" | the server's memory | while the page is open |
| Pictures of the game | **never leave the browser**; in memory only | until the next picture |
| Values read, events, other players' names, chat, shops and prices | **never leave the browser** | as the plugin keeps them |
| Settings, plugins' data, logs | **never leave the browser**, unless the player saves them to a file | until the player deletes them, or the browser does |
| A player's own plugin | **never leaves the browser** | until removed |
| Reading speed, errors, kind of computer | **never sent**. A log can be saved to a file by hand | as the logs |

- **How it is held:** the WebSocket takes only the few messages of section 5, each of a fixed form and at most 1 KB (`maxPayload: 1024` today, `official-web-app/session/sockets.ts`). Any other message
  closes it. No address of the site takes game data.
- A browser sends its name and version with every request, as to every site. The app does not keep them. **The cost:** we do not see errors on players' computers, unless they send us a log.

### 2. Parts in the browser

```
the page (Next.js, the library's App)      draws, asks for the share, talks to the server
  ├─ the reader: a dedicated worker        Pyodide, engine, host, LeafPeek's plugins, saving
  ├─ closed frame, one worker per plugin   a player's own plugins (section 9)
  └─ service worker                        keeps LeafPeek's files, nothing else
the server                                 pages, sign-in, places, record of use, the files
```

- **A dedicated worker,** since only that kind can take the shared window's pictures by the standard ([MDN](https://developer.mozilla.org/en-US/docs/Web/API/MediaStreamTrackProcessor)).
- **The reader belongs to the library.** The Python side goes into `leafpeek/host/`; the worker, the taking of pictures (the "share kit") and the `Connection` go into `web/library/`. The site adds sign-in,
  places, its security headers and the giving out of files. Nothing in the library names the site.
- **The share kit is reviewed by a person** like the platform layer (design section 2). It is the only code that touches the shared stream.

### 3. Host and plugins without threads and programs

[Pyodide has no threads and no processes](https://pyodide.org/en/stable/usage/wasm-constraints.html). Today the host has a thread of its own (`leafpeek/host/host.py`, `Host._run`), so has the engine
(`Engine.start`), and each plugin is a program with four threads (`leafpeek/host/plugins.py`, `_Process`).

- **The host can be driven by its owner:** one call takes a picture through `Engine.process()` and does one step. `leafpeek run` keeps its threads.
- **Two ways to run a plugin** behind what `Running` uses today: as a program, or in the same Python through `Plugin.receive()`, which already takes the protocol's messages (`leafpeek/plugin.py`).
  Drawings pass the same checks in both.
- **LeafPeek's three plugins run in the reader's worker** (4 ms a picture). An error in one is caught and shown, as today. An endless loop is not: if the reader is silent for 20 seconds while
  pictures come, the page offers "Start the reader again".
- **Times are in the player's time zone.** Assumption: Python in the browser knows it; the findings did not test it, so child 1 does.

### 4. Bringing Python into the browser

| Part | MB | Licence |
|---|---|---|
| OpenCV | 9.1 | Apache-2.0; the build of today also holds FFmpeg (LGPL) |
| Python and its library, Pyodide 314 | 5.5 | MPL-2.0 for [Pyodide](https://pyodide.org/en/stable/project/about.html), PSF for Python |
| NumPy and PyYAML | 3.1 | BSD and MIT |
| LeafPeek with its tables | 0.7 | MIT; item and map data CC BY 4.0 |
| **All, compressed** | **18.3** | |

- **From our own site,** under `/reader/<version>/`, not from Pyodide's public address: no other company learns who plays, and no foreign script source is needed.
  [Pyodide allows this](https://pyodide.org/en/stable/usage/downloading-and-deploying.html). The proxy gives the files out, compressed beforehand, so Next.js does no work for them.
- **Made by a build step** that takes Pyodide's files by exact version and checksum, and packs LeafPeek from the repository. A new version of Pyodide is a change to the dependencies, so the owner reviews it.
- **Left out of LeafPeek's pack:** capture code, tools, web pages, and `leafpeek/tables/meowdb.json`, which waits for its owner's permission. Nothing but links needs it.
- **Our own OpenCV build before the site opens to the public:** without FFmpeg and image formats we do not use, and with vector instructions (steps that handle several numbers at once).
  - It settles FFmpeg's licence, which asks more of whoever passes it on; [Pyodide's recipe](https://github.com/pyodide/pyodide-recipes/blob/main/packages/opencv-python/meta.yaml) names `libffmpeg` as a part.
  - Assumption: it is smaller and faster. If it fails, we give out Pyodide's build with FFmpeg's licence, source and build recipe; that is not legal advice.
- **A page `/licences`** names every part with its licence text and where its source is, credits OSMS Data Explorer for the data, and says that the game's names and pictures are Nexon's.

**Keeping and replacing**

- A version's address never changes its content, so the browser may keep the files for a year. A second start then loads nothing and takes about 2 seconds.
- **The service worker** adds that all files of one version are kept together, and older ones removed. It speeds nothing up (measured), so it comes last. Its scope is `/reader/`, so it never
  sees a page or a cookie. Assumption: a worker started from `/reader/` falls under that scope in Chrome and Edge, as [the standard](https://w3c.github.io/ServiceWorker/#control-and-use-worker-client) says.
- **An open page keeps its version.** The server says over the WebSocket which version is out, and the page shows "A new version of LeafPeek is ready. Reload when it suits you." It never
  reloads by itself, since the player must then choose the window again. The server holds the files of the newest two versions and understands the messages of both.

### 5. How page, reader, plugins and server talk

**Page and reader** exchange `postMessage` messages. What they carry is what `docs/displays.md` describes already:

| Way | Message | From today's host process |
|---|---|---|
| to the reader | the stream of pictures, with the browser's name and the kind of share | `B`; the rule `system_of` chooses Windows or Mac letters |
| to the reader | a display message (click, setting, page…) with an `ask` number; Start | `M` and `S`, with `Host(checking=True)` and `begin()` |
| to the reader | the share ended; save and stop; write or read a file of all data | new |
| to the page | the view, when it changed; the answer to an `ask` | `V`, `D` and `E`, unchanged |
| to the page | loading progress, "saved", "cannot save" | new |

- **The page's side is a `Connection`** (`web/library/src/connection/connection.ts`), so the interface's pages do not change. It takes the place of `not-shared.ts`.
- **Not used again:** the 4-byte lengths, `P`, `R`, `H` and `W`. The stream goes straight to the reader. When Chrome gives no new picture for a second, the reader takes the last one as
  "sent again" (`PushInput.submit(again=True)`).
- A click waits until the picture being read is done. The page itself never waits.

**Page and server** use the WebSocket of part 2.
- **To the server:** the page's version; I want a place; I give it up.
- **To the page:** you have a place; you are number n of m; your turn, until this time; another page took over; the newest version; others are waiting.
- **The server being away stops nobody:** reading goes on, and the page says that the site cannot be reached. An ended sign-in does stop it: the reader saves, and the page goes to `/sign-in`.

### 6. Sharing the game

1. **Share the game.** The page first asks for a place (section 8), then loads the reader and shows how far it is.
2. **Choose the window.** `getDisplayMedia` with `displaySurface: "window"`, no sound, at most 8192 × 8192, 10 pictures a second. The game stays in front.
3. **Check.** The page shows whether the status bar, the map and the interface's size are read, and what to change if not. No plugin runs before **Start**. A window chosen again in the
   same page skips the check.

| What happens | What the player gets |
|---|---|
| **Hidden tab** | Reading goes on. Trial: 822 of 900 seconds hidden, 1.99 pictures a second. The pace comes from arriving pictures, never from the page's timers. [Chrome does not freeze a page that captures](https://developer.chrome.com/blog/freezing-on-energy-saver). |
| **Second tab, same browser** | It says "LeafPeek runs in another tab", with "Use it here". The first then saves, stops its share and lets go. A [Web Lock](https://developer.mozilla.org/en-US/docs/Web/API/Web_Locks_API) sees to it that one page has the data. |
| **Second computer or browser, same account** | The newest page takes the place, and the older one saves, stops and says so (one per account, the owner, 2026-12-05). Each browser has data of its own. |
| **Reload or closed page** | The share ends; [a browser must ask again each time](https://developer.mozilla.org/en-US/docs/Web/API/MediaDevices/getDisplayMedia#security). Data are there up to the last save. The page says "Choose the window again". |
| **The share ends** (window closed, "Stop sharing", computer asleep) | The reader stays loaded and the last values stand with their age. "Share again" goes on without a new load. Assumption: a share that sleep ends is reported like any other. |
| **The wrong window, or the game covered** | After 5 seconds without a status bar: "LeafPeek cannot see the game", and what to share instead. |
| **Browser that cannot** | Before anything is loaded: "LeafPeek reads the game in Chrome or Edge on a computer." The page looks for the functions it needs, not for the browser's name. |

Limits of reading from a browser stay as in `docs/compatibility.md`: at normal interface size, inventory and shops are not read. The check step says so.

### 7. Slower computers

- **Nothing piles up.** The reader takes the newest picture when it is ready, and the browser drops the ones between.
- **It leaves room for the game.** The next picture is taken half a second after the last one was, or 1.5 times the usual reading time (the median of the last 5) if that is longer. So it
  uses at most two thirds of one core.
- **What that gives,** before the faster reader: 2 pictures a second up to 333 ms a picture (NPC shop in the trial: 178). A description in the trial, 395 ms: 1.7. With the processor
  slowed 4 times, a player shop at 631 ms and a description at 751: 1.1 and 0.9.
- **What the player sees:** the side bar gives the pace already ("Reading · 2 a second"). Two sentences are new, each after a minute:
  - under 1.5 a second: "This computer reads fewer pictures, so some gain messages can be missed." A message is readable for about a second (`docs/design.md`, "A browser's pace").
  - under 0.5 a second: "This computer is too slow to read the game in the browser", with a link to the installed LeafPeek, which reads 2.5 to 3.5 times as fast.

### 8. Places, the queue and the record of use

**Is a queue of use now? Little.** Reading costs the server nothing. What costs is the first download (18 MB) and an open connection. So my advice is to build it small, set the limit
high, and turn it down only on a bad day.

- **Counted:** accounts with a place, not tabs and not visitors who only look around. An account takes one when the player presses "Share the game", before the reader is loaded.
- **The limit:** a setting, `LEAFPEEK_PLACES`, 200 at first (an estimate; the public server item measures and decides). No time limit for a visit.
- **Freed** at once when the player gives it up, signs out or deletes the account; and 60 seconds after the account's last connection ended, so a reload keeps it.
- **Freed when others wait,** 15 minutes after the page last read a status bar. The page notices this itself and gives the place up; the server learns only that.
- **Waiting:** "You are number 7 of 11. You keep your place in line while this page is open." There is no guess of the time, since visits have no fixed length. The interface stays usable, without values.
- **Your turn:** the page and the tab's title say so, and the player has 2 minutes to press "Share the game". After that the next one is asked.
- **The session program alone decides,** in Postgres, so a restart loses neither places nor the line. A changed page could still read without a place; that harms nobody.

**The record of use** is one row for each time an account held a place: account, from, until. The end is written once a minute, so a crash loses no more. Nothing else is recorded: no
page, no plugin, no character, no speed.

### 9. Data in the browser, and a player's own plugins

**Keeping**

- **In IndexedDB, through Pyodide's [file system for it](https://pyodide.org/en/stable/usage/file-system.html).** Settings, logs and each plugin's `data_folder` lie there, so shipped
  plugins work unchanged, SQLite too.
- **One interface for what is new:** the item `2026-12-22-one-way-for-plugins-to-keep-data` gives plugins named values and records, with a folder and IndexedDB as places.
  Postgres is never a place for anything a player loads; only the site's own code uses it, in the first version for accounts, places and use.
- **Saved** after each change, at most once a second, and before the reader stops. No picture is read during a save (1 to 4 ms). What came after the last save can be lost.
- **Each account has a part of its own,** under a random name that the server makes for this purpose, so that no page learns the account's id. It is not locked: whoever uses the same
  browser profile can reach it.
- **The browser may delete it** when the disk is nearly full. The page [asks it not to](https://developer.mozilla.org/en-US/docs/Web/API/StorageManager/persist), and the profile page says what it answered.
- **A file of everything:** "Save my data to a file" and "Bring data back" are there from the start. A file is read as a stranger's: its size, its names and its version are checked first.
- **Versions:** data name the version that wrote them. A reader older than its data asks for a reload in place of opening them. When saving fails, the page says so until it works again.

**Between computers nothing moves in the first version,** except by that file. Settings would be the first candidate later, since they hold nothing read from the game.

**Deleting.** Signing out keeps the data in the browser. Deleting the account removes everything on the server, and the data in the browser where it is done; the page says that other
browsers keep theirs until the player clears them.

**A player's own plugin runs in the closed frame from the start.** The site cannot tell who wrote a folder on the player's disk, and the frame costs about 1 second and 31 to 38 MB of memory. The findings tried it.

- **It can reach** the values, areas and events that every plugin gets, with character and shop names; its own settings; 10 MB of its own data.
- **It cannot reach** pictures, the site as the player, cookies, other plugins' data, any web address, or the page's look. It sends UI parts, which the host checks.
- **It can still do harm** by using processor and memory until the page ends it (no answer for 10 seconds, as `STUCK` today), by showing false things, and by putting a few letters into
  a request for our own files.
- **Loading:** choose the folder with `plugin.yaml` and a Python program. Chrome and Edge can see a saved change and load it again
  ([experimental](https://developer.mozilla.org/en-US/docs/Web/API/FileSystemObserver)); "Load again" is always there. A name that LeafPeek's own plugins have is refused.
- The page says: "Load only what you wrote or have read. It sees everything LeafPeek reads." **A security review comes before strangers' plugins are offered** in any way.

### 10. The page's security

A [worker does not take over the page's policy](https://developer.mozilla.org/en-US/docs/Web/API/Web_Workers_API/Using_web_workers#content_security_policy); its own file must carry one.
Today `next.config.mjs` sends none with `/_next/static/`, so the reader's worker must not be served from there.

| Answer | `Content-Security-Policy`, in short |
|---|---|
| pages | today's, and scripts only from the site itself, inline ones only with a [number used once](https://nextjs.org/docs/app/guides/content-security-policy); connections only to the site and its WebSocket; frames only the closed one |
| the reader's worker | nothing but `/reader/<version>/`, for scripts and connections; `'wasm-unsafe-eval'`, without which [no WebAssembly runs](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy/script-src) |
| the closed frame | `sandbox allow-scripts`; no connections; scripts only from Pyodide's files; workers only from `blob:`, which inherit this policy |

- **No other site's scripts, anywhere.** Advertisements would break this, so they need a new decision.
- The reader's worker can fetch LeafPeek's files and nothing else, so even a fault in it could not act as the player at the site or send anything away. It can reach IndexedDB, which it needs.
- `Permissions-Policy` allows screen sharing to our own pages only.

## Acceptance criteria

1. **Same values:** a test reads the repository's test pictures on the desktop and in Chromium with the files that are given out; every value, area and event is equal. The 1,305 kept
   pictures are compared by hand before a new Pyodide or OpenCV is taken.
2. The three shipped plugins, over one recorded sequence, give the same drawings as programs and without programs. The tests of `leafpeek run` and `leafpeek host-process` pass unchanged.
3. With a canvas as the picture source, a signed-in player goes through share, check and Start, and sees a level, a plugin's page and a changed setting. No plugin's code runs before Start.
4. At 25 megabits a second, first values stand within 15 seconds of "Share the game" on a first visit and 5 on a later one, not counting the time to choose the window.
5. **Nothing leaves:** during criterion 3, with another player's name in a shop, a test records every request and WebSocket message. None but those of section 5 occurs, and none holds a
   value, a name or a picture. A WebSocket message of any other form, or over 1 KB, closes the connection.
6. Hidden behind another tab for 10 minutes with the real game: at least 1.8 pictures a second on the owner's PC, no gap over 1 second.
7. With reading made to take 800 ms, the reader takes one picture each 1.2 seconds (within 10%), never an old one, and the sentence for a slow computer shows after a minute.
8. Two hours of reading: Python's memory grows by less than 50 MB in the second hour.
9. After a reload, and after the browser is killed 2 seconds after a change, settings and the Market Analyzer's visits are there.
10. A second tab takes over by "Use it here"; at no time do two readers hold the data. A second browser with the same account takes the place.
11. Data saved to a file and brought back into an empty browser are the same. A damaged file, one with a path out of its folder and one over the limit are refused, and change nothing.
12. With 1 place and 3 accounts: the second and third see 1 and 2 of 2; the order holds over a restart of the session program; a turn not taken passes on after 2 minutes; a reload
    within 60 seconds keeps the place.
13. The record of use holds account, from and until and no other column, and rows older than its limit are gone after the daily clean-up. Deleting an account leaves no row that names it, also after a crash in the middle, and closes its pages within 5 seconds.
14. When a new version is out, an open page says so and reads on; its next load uses the new files and opens the old data. While server and database are stopped, reading goes on for 5 minutes, and the page connects again by itself.
15. In the reader's worker, requests to `/`, to `/session/renew` and to another address fail. In the closed frame these, IndexedDB and cookies fail too.
16. An own plugin that loops for ever is ended within 15 seconds, and reading goes on.
17. In a browser without `getDisplayMedia` or `MediaStreamTrackProcessor`, the sentence of section 6 shows and nothing of the reader is loaded.
18. `/licences` names every file given out; a test fails when the files hold a package that is not named, or `meowdb.json`.
19. A stranger who asks for sign-ins or accounts without end is refused, and Discord is not asked more often than its limit allows.

## Risks

- **Slow computers.** Only a very fast PC was tried with the real game. The table in section 7 comes from slowing a fast one, and a real laptop can be worse.
- **Browsers change.** Reading in a hidden tab rests on Chrome's and Edge's rules for pages that capture. Criterion 6 is repeated before each release.
- **Data live in one browser.** Players will lose some, by clearing site data or changing computers. The file is the only help.
- **Pyodide sets the pace:** Python 3.14 today, and an OpenCV one main version behind ours. Criterion 1 guards the difference.

## Questions for the owner

1. **Kept pictures (part 9): drop sending them to us?** You decided on 2026-12-05 that players may agree to it. *Recommendation:* yes, drop it. Then "no picture leaves your computer"
   is true without exception. In its place a button "Save this picture" writes it to the player's own disk, and whoever wants to help sends it by hand.
2. **May the site give out LeafPeek's Python code, tables and letter templates before the repository is public?** Every visitor's browser gets them, with 100 small
   pictures of the game's items (`leafpeek/tables/item-pictures`, Nexon's artwork), without which no inventory item is named. *Recommendation:* yes, without `meowdb.json`; the code is
   meant to be open. Assumption: the repository is still private.
3. **How long do we keep the record of use?** *Recommendation:* 90 days for each account, and after that only totals for each day (players and hours) that name nobody.

## What happens to each part and child

**Finished or nearly finished**

| Item | Now | Why |
|---|---|---|
| Part 1, host process; part 6a, sending less in Python | **kept**, not used by the site | Other developers' servers can use part 1, and the reader uses its checking mode. Part 6a is for milestone 4's capture agent. |
| Part 2, skeleton (qa) | **kept and used** | Pages, sign-in, database, WebSocket, container. New messages and headers are added. |
| Interface with profile (qa), sign-in by name (qa), one-time code (done), known folders (done) | **kept** | The first three are the site; the last belongs to part 1. |
| Could the browser read | **finish it** | It is answered and decided. Its branch `browser-reader-kit` is never merged. |

*Cost of keeping parts 1 and 6a:* about 1,400 lines of code (`process.py`, `hide.py`, `asking.py`, `parts.py`) and 4,900 lines of tests, which must pass at every change of the host.
Look at 6a again when milestone 4 is planned or given up.

**Not begun**

| Item | Now | Why |
|---|---|---|
| Part 3, launcher and pool | **drop** | No player's program runs on the server. |
| Part 4, sharing and plugin pages | **change**: child 5 below | No pictures sent, no programs started. Its blockers fall away: part 3, the browser's letters (done) and plugin-architecture part A. |
| Part 5, limits and record of shares | **change**: child 7 below | Limits on requests stay needed; those on pictures go. The record moves to child 8. |
| Part 6b, sending less, browser | **drop** | Nothing is sent. Its note on the wait after a loading screen moves to part 6a's documents. |
| Part 7, development share's page | **change**: child 14 below | Still one copy of the picture-taking code. No halving; blocked by child 5 in place of 6b. |
| Part 8, kept between visits | **change**: child 9 below | Only deleting the account is left on the server; data move to child 6. `/logs` becomes a button that saves the logs. |
| Part 9, kept pictures | **drop**, if question 1 is a yes | Otherwise it waits for a design of its own. |
| Part 10, for operators | **change**: child 11 below | No launcher and no measurement with 20 players; privacy notice and licences come in. |
| One way for plugins to keep data | **keep**: child 12 below | IndexedDB and a folder are its places; an account's copy is not in the first version. |
| Two items on checks of a pushed PNG | **join into one, low priority**, outside this parent | No stranger's picture reaches our server. The fault stays for whoever builds a server on `host-process`. |

**Children, in the order to build them**

| | Child | Side | Blocked by |
|---|---|---|---|
| 1 | Host and shipped plugins without threads or programs | library | the faster reader's merge, which also repairs `Finder.near` for browsers (findings, section 1) |
| 2 | The reader's files: build step, exact versions, the test of criterion 1 | library | 1 |
| 3 | The reader's worker, its messages, its `Connection` and its pace, tried with a canvas | library | 2 |
| 4 | The site gives out the files: addresses, security headers, notice of a new version | site | 2 |
| 5 | The share kit and "Share the game": window, check, Start, everything in section 6 but tabs (part 4) | both | 3, 4 |
| 6 | Data in the browser: saving, one page at a time, the file of everything | both | 3 |
| 7 | Limits on requests and connections (part 5) | site | none |
| 8 | Places, the queue and the record of use | site | 5, 7 |
| 9 | Deleting the account, and the profile's data section (part 8) | site | 6, 8 |
| 10 | Our own OpenCV build | library | 2 |
| 11 | Privacy notice, licences, guide for operators (part 10) | site | 5 to 10 |
| | **The site can open to the public here** (public server item) | | |
| 12 | One way for plugins to keep data | library | 6 |
| 13 | A player's own plugins in the closed frame | both | 5, 12 |
| 14 | `browser-share`'s page on the share kit; `browser-check` loses its page (part 7) | library | 5 |
| 15 | The service worker | site | 4 |

- **Reviewed by the owner before merging:** 2 and 10 (dependencies), and 5 (code that takes pictures).
- **Documents** change with the child that makes them wrong. Child 5 corrects `official-web-app/docs/design.md`, which says that the app will receive shared pictures, and `docs/compatibility.md`.
- **The public server item** loses its blocker part 9, keeps part 10, and measures places and traffic on the rented machine. The server's pages item is met by 5, 8 and 9.
- **The overlay's connection to a server** (plugin-architecture part C) no longer fits: views would have to pass through the server, against goal 2. It waits for a new decision. A
  [small window that stays on top](https://developer.mozilla.org/en-US/docs/Web/API/Document_Picture-in-Picture_API) may do its job.
