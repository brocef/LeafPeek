# Spec: the LeafPeek server

A web application in this repository that serves LeafPeek to people who run nothing but a desktop web
browser. This item is an epic: section "Parts" at the end splits it, and the plan stage makes each part its own item.

## Status after the first measurement (2026-12-05)

**The first part's question was answered early, and the answer is no, for now.** On the owner's Mac, Chrome's screen
sharing delivers video frames (`NV12` for a window or a screen, `I420` for a tab): brightness for every pixel, but
colour only once per 2 × 2 block and in a reduced range. The core's readers could not read such a picture of the game
(level, EXP, HP and MP all unreadable; no item named), while the Mac's own capture of the same window read them.
`browser-capture-findings.md` beside this spec has the method and the numbers.

Finding the game in such a picture works: matching brightness alone found it to the pixel. That answers the owner's
question about calibrating on a known element. But when the colour blocks do not line up with the game's doubled
pixels, the colours of two neighbouring pixels are mixed and cannot be separated; a simulation in which they do line
up still read the status bar, but no items and no shop.

What was not tested: Chrome on Windows, where most players are likely to be; Chrome sharing the real game on its
own monitor (blocked by the test computer's screen recording permission for automated browsers); Safari; Firefox
(inconclusive).

**What happens now.** The owner was offered three ways on: make the readers tolerate these pictures (players install
nothing), a small capture program for players (exact pictures, but not browser-only), or more testing first. The
owner had no preference. Two advisors (Codex, and a separate agent) both advised: do not treat the first part as
passed; build what every way needs; size the first way offline; hold the rest. So this item now goes on with three
parts only, and the others wait for the owner's choice:

1. **A check the owner runs with the real game** in their own Chrome (and, if possible, someone on Windows): it
   reports the pixel format and what the core reads from the browser's pictures.
2. **The host process** (part 2 below): needed whichever way is chosen, and by milestone 4.
3. **An offline measure of tolerant reading**: whether the status bar can be read reliably from such pictures, and
   what that would take for the rest of the readers. A report for the owner, not a change to the readers.

Parts 3 to 7 (the Next.js server, accounts, plugin pages, kept pictures, operators) are held until the owner
chooses. Their design below stays as written, with the review's corrections, but is not built now.

## Capability changes

New (the users are players, and operators who host a server):

- `official-web-app/sign-in`: as a player, I can make an account and sign in to a LeafPeek server.
- `official-web-app/share-screen`: as a player, I can share the game's window from my browser, and the server reads it.
- `official-web-app/plugin-pages`: as a player, I can see my plugins' pages in the web app and use their buttons, and turn
  plugins on and off.
- `official-web-app/kept-between-visits`: as a player, my plugins' data (such as the Progression Tracker's sessions), my
  plugin choices and my learned items are still there when I come back.
- `official-web-app/kept-pictures`: as a player, I can agree to let the server keep some of my pictures, see which ones it
  kept, delete them, and take my agreement back.
- `official-web-app/self-host`: as an operator, I can host a LeafPeek server of my own from this repository, with documented
  settings.
- `host/process`: as a developer, I can run a host as a separate process that I drive through its standard input
  and output: pictures in, views out. This is what the server uses, and other programs in other languages can too.

Changed:

- `frames/areas-only` (now Missing): becomes Partial. Pushed pictures can be areas of the game's window plus regular
  whole pictures, and the host says which areas it needs. The capture agent's half stays with milestone 4.
- `apps/displays`: its documentation no longer says that LeafPeek does not provide a web application.

Taxonomy, new: `leafpeek-server` (the web application), `account`, `operator` (whoever hosts a LeafPeek server),
`host-process` (one player's host in its own process, driven through its input and output) and `kept-picture`.

## Problem

Today a player must install Python and LeafPeek on the computer that runs the game, and run `leafpeek run`. The core
already allows a server to do this instead, but nothing provides one:

- `Host` runs the core and the plugins for one player and takes pictures from any source
  (`leafpeek/host/host.py:25-39`). `PushInput.submit` accepts PNG pictures from another program
  (`leafpeek/engine/inputs.py:120-157`). `view()`, `send()` and `page()` give a display everything it needs
  (`leafpeek/host/host.py:54-75`), and `docs/displays.md` describes how to show plugin pages in sandboxed
  iframes.
- `examples/web_page.py` shows the plugins on a page, but only to the same computer
  (`examples/web_page.py:109`), for one player, with pictures from the Mac's own capture.
- The design says the opposite of this request in three places, and they must change: "It is not a hosted service
  and has no users, accounts or storage of its own" (`docs/design.md:36`); "has no server of its own"
  (`docs/design.md:111`); and "LeafPeek makes it possible and does not provide the web application"
  (`docs/design.md:1148`, `docs/displays.md:5-6`).

Three facts measured on 2026-12-05 shape the design:

1. **Upload.** A whole 2560 × 1440 picture of the game is about 2.1 MB as a PNG (average of 200 pictures from the
   recording `auto-session-20261204-105026`). At 4 a second, that is about 67 megabits per second of upload for
   each player, more than most home connections have. Whole pictures alone will not do.
2. **Processor and memory.** One host with no overlay, fed those pictures at 4 a second, used about 24% of one
   processor core and at most 523 MB of memory. Each of its two plugin processes used about 34 MB. 20 players need
   about 5 cores and 12 GB.
3. **Processes.** Plugins already run as separate processes started from a command
   (`leafpeek/host/plugins.py:42-58`). The core and the plugins are Python, and the server is TypeScript
   (request, Added 2026-12-05), so the server cannot run them inside its own process.

## Goals

1. A player signs in, shares the game window in a desktop browser, and within 10 seconds sees their plugins' pages
   showing what the core reads, as `leafpeek run` would.
2. Up to 20 players at once on one server. Each player's core and plugins are separate from everyone else's.
3. Each player's upload stays at or under 5 megabits per second on average while playing at 2560 × 1440. Pictures
   stay lossless.
4. What a player's plugins write, their choices and their learned items are kept between visits, and are deleted
   with their account.
5. Pictures are kept only after the player agrees, only those of moments the core could not read or that the
   player asks to keep, for a limited time, and the player can see and delete them.
6. One server is run by the project owner for the public, and others can run their own from the same repository
   and documentation.
7. The core stays usable without the server, as now. The server adds a command to the Python package
   (`leafpeek host-process`) and changes no reading.

## Non-goals

- Payments; phones and tablets (request).
- Running across several server machines. One machine serves everyone; above its limit, new players are told the
  server is full (no queue).
- Plugins that players upload. Only the operator installs plugins on a server. Postponed by the owner, 2026-12-08
  (plugin-architecture item, decision 1).
- The native capture agent and frame streams over the network between LeafPeek's own parts (milestone 4).
- Sharing what players learn with everyone: each player's learned items stay in their own folder. Gathering them
  for the shipped table is a later idea.
- Drawing the plugins' shapes over the shared picture in the browser. The overlay on the player's computer for a
  server is no longer left out: it is part C of the plugin-architecture item
  (`2026-12-08-plugin-architecture-one-contract-beside-the-core-or-in-the-server-s-sandbox-plugin-ui-as-data-and-the`).
- Chat reading (design section 18, question 5).
- Hosting on platforms that cannot run long-lived Python processes, such as Vercel's serverless functions.

## Design

### Where things run

```
browser ── HTTPS, one WebSocket per player ──► LeafPeek server (Node, Next.js) ──► one host process per player
  share the game window                         accounts, sessions,              (Python: leafpeek host-process)
  plugin panels drawn from UI parts              limits, kept pictures            └─► plugin processes
                                                 │
                                                 └── Postgres: accounts, choices, consent, list of kept pictures
                                                     data folder: one folder per account (plugin data, learned
                                                     items, kept pictures)
```

### The repository

- A new folder `server/` holds the Next.js application, written in TypeScript, with npm, Vitest for tests and
  Playwright for tests in a browser, like the owner's other projects. The Python package stays where it is.
- Next.js serves the pages and the sign-in. The WebSocket needs a long-lived Node server, so the server runs as its
  own Node program (a custom Next.js server), not on serverless hosting.
- A container image holds Node, Python and LeafPeek, and a Compose file starts it with Postgres. That is how both the
  public server and other operators run it.

### Accounts

- Sign-in uses Auth.js. **Discord** is the first way to sign in, since MapleStory players gather there. An
  operator can turn on other ways that Auth.js supports through settings. (Confirmed by the owner: see the end.)
- Postgres holds accounts, sessions, plugin choices, consent and the list of kept pictures. Each account has a
  folder in the server's data folder for everything its host writes, as `Host(frames, folder)` already does
  (`leafpeek/host/host.py:28-33`).
- An account can be deleted by its player. That deletes its folder, its kept pictures and its rows.
- One account has at most one running core. Sharing from a second tab or computer stops the first one.

### The host process

A new command, `leafpeek host-process FOLDER`, runs one `Host` with pushed pictures and talks only through its
standard input and output. Each message is a length in bytes followed by that many bytes, so pictures need no
text encoding:

- In: a picture (a whole one, or areas with their places); a display message, exactly those `Host.send` accepts
  (`leafpeek/host/host.py:60-70`); a request for a plugin's page; and the kept-picture setting (on or off).
- Out: the view, as `Host.view()` gives it, whenever it changes and at most 10 times a second; which areas the core
  needs; plugin pages; kept pictures (only while the setting is on); and problems.
- It ends when its input closes. Plugins have 2 seconds to save, as with `Host.stop()`.

Built now (part 2): whole pictures at the window's full size, display messages, views, plugin pages, and the
ending. Pictures made of areas, the areas the core needs, and kept pictures are added with parts 4 and 6, once the
picture source is settled, together with one rule for positions (review finding B4: a whole picture at half size and
areas at full size must not look like a change of window size).

The server starts a host process when a player starts sharing and stops it 60 seconds after sharing ends, so a page reload
does not lose the session. A host process that crashes is started again once. After a second crash the player sees an
error message.

A host process needs no network and opens no port. It is the only part that runs Python, so the rules of design
section 2 and `leafpeek check-rules` apply to it unchanged.

### Pictures from the browser

- The browser asks for the screen with the browser's screen-sharing feature, preferring a single window, and asks
  the player to choose the game's window. It takes still pictures from that stream about 4 times a second, encodes
  them losslessly and sends them over the WebSocket. It never sends the video stream itself, which is lossy
  (design section 5.5).
- **Sending less** (design 5.5, until now only for the capture agent): the host process tells the browser which areas the
  core needs (the panels it found, plus a margin). The browser then sends only those areas, and a whole picture
  every 5 seconds or whenever the host process asks (at the start, after a size change, and when a panel is lost).
  Recordings can already hold pictures made of areas (`leafpeek/frames/replay.py:30-46`); the host process puts
  them together the same way.
- When the game draws its interface at double size, the whole picture is sent at half size. This loses nothing
  the core reads, since it reads every second pixel anyway (`leafpeek/engine/analysis.py:51-59,77-78`).
- The format is PNG unless part 1 measures another lossless format that is much faster to make in the browser.
- The server checks every picture before passing it on: the player is signed in and owns this host process, there are at
  most 10 pictures a second, and each is at most 16 million pixels (`leafpeek/engine/inputs.py:25`). Above the
  rate, the oldest waiting pictures are dropped, as `PushInput` already does (`leafpeek/engine/inputs.py:152-157`).

### Plugin pages

- Every page of the web app is a React component in the Next.js application; there are no plain HTML pages (the
  owner's decision, below). A plugin's panel, which every plugin has, is drawn by a React component from the view.
- A plugin's panel is UI parts (the overlay redesign's `foundation.md` section 6), drawn by the web app's components.
  No plugin page is served: plugins bring no HTML (the plugin-architecture item, decision 3, 2026-12-08; its part B
  removes `web/index.html` and `Host.page()`).
- Views reach the browser over the same WebSocket. Clicks and turning plugins on and off go back over it, and the
  server passes them on unchanged, since `Host.send` refuses anything else.
- The plugins are the built-in ones (the Debugger and the Progression Tracker) plus any the operator installs.
  Which ones each player has turned on is kept between visits.

### Kept pictures

- Off by default. Turning it on shows what it means: the pictures show other players' names and chat; who can see
  them (the player and the operator, never other players); what they are for (finding and fixing reading
  problems); and how long they are kept.
- While it is on, the host process keeps a picture when reading has failed for 5 seconds, at most one a minute for the
  same failure, as the local debug pictures already do (`leafpeek/host/diagnostics.py:21`). The player can also
  press **Keep this moment**. At most 50 pictures are kept per player per day.
- The player sees a list of their kept pictures, can open, download and delete each one or all, and turning the
  setting off deletes them all. Pictures are deleted 30 days after they were taken. The operator can change both
  limits.
- Kept pictures are files in the account's folder, listed in Postgres. They are never served to anyone but their
  owner, and the operator reads them on the server itself.

### For operators

- All settings are environment variables, listed with their defaults in `server/.env.example`: database, sign-in
  secrets and ways to sign in, data folder, most players at once (20), picture limits, kept-picture limits, and
  extra plugin folders.
- When the most players at once are already sharing, the next player sees a message that the server is full, and
  no host process starts.
- HTTPS: browsers allow screen sharing only on HTTPS pages (or `localhost`). The Compose file includes a reverse
  proxy that gets a certificate for the operator's domain; an operator may use their own instead. Discord sign-in
  needs a Discord application registered with the server's exact address.
- The container image and the documentation set `NEXT_TELEMETRY_DISABLED=1`, so building and running the server
  sends nothing to Vercel.
- `docs/server.md` explains how to run it, the settings, backups, and an operator's duties: privacy rules for
  kept pictures, and the game's terms.

### Documents that change

- `docs/design.md` sections 1 ("What this is not"), 2 ("Sending pictures and results elsewhere"), 5.5 (areas from
  pushed pictures), 12.5 ("The parts and where they run"), 15 (package layout) and 17 (milestones);
  `docs/displays.md`; `README.md`.
- Section 2's new wording: LeafPeek's core and the host process still contact no internet service on their own.
  The LeafPeek server is a separate package that the operator runs on purpose; it talks to its sign-in provider and to
  players' browsers, and receives only the pictures each player chooses to share. The rules about the game do not
  change. The browser code is a new way of taking pictures, so, like the platform layer, a person reviews each change
  to it against section 2. The browser's "Captured Surface Control" feature, which can scroll and zoom a shared tab,
  is never used.
- Section 2's rules hold for the server: it learns about the game only from pictures the player chooses to share,
  and nothing in it can send anything to the game. The browser's screen sharing cannot send input either.

### Relation to milestone 4

This item does not wait for milestone 4. It uses pushed pictures, which exist, and builds "sending less" for them.
Milestone 4 keeps the capture agent and frame streams, and can reuse the same areas logic. A note goes on
milestone 4's request when this item's plan is written. Open questions 9 and 11 (design section 18) get their
first answers from part 1 and part 7.

## Acceptance criteria

Each is checked as written, by the person named or by a test.

1. **Browser pictures read the same as the Mac's capture.** With the game at 2560 × 1440, two minutes of pictures
   taken through Chrome's screen sharing, and the same two minutes recorded by `leafpeek record`, give the same
   level, EXP, HP, MP and mesos in at least 99% of the moments where both read a value. Measured by part 1's script,
   with the result written in `docs/server.md`.
2. **End to end, live.** The owner signs in on the public server (or a local one), shares the game window in
   Chrome, and the Progression Tracker shows their level and EXP percentage within 10 seconds. While they kill
   monsters, its EXP matches the game's within 2 seconds.
3. **End to end, automatic.** A Playwright test signs in with a test account, shares a fake screen made from
   generated pictures (design section 14.5: no whole recorded frames in the repository), and sees the Progression Tracker's page show the level from those pictures.
4. **Players are separate.** In a test with two accounts sharing at once, each sees only values from its own
   pictures. Nothing that account A's connection sends, whatever it contains (including any number of another
   session or process it might guess), reaches account B's host process: the server routes by the signed-in
   connection only. A WebSocket handshake without a valid sign-in, or whose `Origin` header names another site, is
   refused.
5. **Upload.** In criterion 2's session, after the first 30 seconds, the browser sends at most 5 megabits per
   second on average over each minute (counted by the server per connection and written to its log once a minute). Criterion 2's session lasts at least
   10 minutes.
6. **Twenty players.** On the machine in `docs/server.md`, a script plays 20 recordings into 20 host processes at 4
   pictures a second for 10 minutes. Every host process's view changes at least once a second throughout, and the
   processor and memory used are written in `docs/server.md`.
7. **Full.** With the most players at once set to 2, a third player who starts sharing sees the "server is full"
   message, and no third host process exists.
8. **Kept between visits.** A player starts and stops a tracker session, signs out, signs in again, and sees that
   session in the tracker. Deleting the account removes its folder (checked on disk) and its rows (checked in the
   database).
9. **Kept pictures.** Without consent, after a 10-minute session that includes reading failures, the account's
   folder holds no picture. With consent, a picture of a covered status bar appears in the list within 10
   seconds after reading has failed for 5 seconds; **Keep this moment** adds one; deleting one removes its file;
   turning the setting off removes all; a picture dated 31 days ago is deleted within an hour of the server
   starting.
10. **No plugin page is served** (the plugin-architecture item's part B, its criteria). This replaces the earlier
    check of a sandboxed plugin page's security header (changed 2026-12-15).
11. **Self-hosting.** On a computer without the repository's development tools, following `docs/server.md` with
    `docker compose up` and a filled-in `.env.example` starts a server where Discord sign-in and criterion 2 work.
12. **The host process.** Python tests drive `leafpeek host-process` through its input and output: pictures in, views out;
    display messages; plugin pages; ends within 3 seconds after its input closes.
13. **Nothing else breaks.** `.venv/bin/pytest`, `npm test` in `server/`, `leafpeek check-rules leafpeek/` and
    `tcw validate` pass. The documents in "Documents that change" no longer say that LeafPeek provides no web
    application.

## Risks

- **Browser pictures may not be exact.** Browsers may convert the screen's colours on the way (for example to a
  format that stores colour at half resolution), or scale a window on high-resolution screens. The game's letters
  are one or two pixels wide and some readers use exact colours. Part 1 measures this first. If Chrome's pictures
  cannot be read, the plan has to change before anything else is built.
- **Making PNGs in the browser may be too slow** at 4 a second. Part 1 measures it, and the format may change.
- **Upload.** Criterion 5 depends on sending only areas. Pictures taken while panels open and close may be
  larger than the average.
- **Privacy law.** Kept pictures show other people's names and messages. An operator in some countries has duties
  (such as under the EU's GDPR) that LeafPeek cannot fulfil for them. `docs/server.md` says so; the owner's public server
  needs a privacy policy before kept pictures are offered.
- **The game's terms.** A hosted service that reads pictures follows the rules of design section 2, but the game's
  publisher may see a public service differently from a program on one computer. Nothing here can settle that.
- **meowdb.com's data at a public service.** The item table shows numbers with links to meowdb's pages, which
  NiaDB allow (design section 11). A public service shows them to many more people; asking NiaDB (design section
  18, question 8) becomes more pressing.
- **Plugins on a server run the operator's code** with the server's access. Only the operator installs them, and
  host processes should run as a user with no other rights (design section 18, question 7).
- **Next.js and WebSockets**: they need a custom Node server, which rules out some hosting and needs care when
  Next.js is upgraded.

## Parts

The plan makes each of these an item, in this order. The first decides whether the rest can be built as written.

1. **Pictures from a browser.** Measured on 2026-12-05 (see the status section). Still to do, and built now: a check
   the owner runs in their own Chrome with the real game, reporting the pixel format and what the core reads.
   Criterion 1 is replaced by: the check runs, and its result is written in `browser-capture-findings.md`.
1b. **Tolerant reading, measured offline.** A report on reading the status bar from pictures like Chrome's. Built
   now; it changes no reader.
2. **The host process.** `leafpeek host-process` with whole pictures, display messages, views and pages; criterion 12.
   Built now.
3. **The server's skeleton.** `server/`, the Node server with the WebSocket, Postgres, Auth.js with Discord, the
   container image and Compose file.
4. **Sharing and plugin pages.** The browser's sharing, sending less, the host processes, the plugin pages, limits and the
   "server is full" message; criteria 2, 3, 4, 5, 7, 10.
5. **Kept between visits.** Folders and plugin choices, deleting an account; criterion 8.
6. **Kept pictures.** Consent, the list, deleting, time limits; criterion 9.
7. **For operators.** `docs/server.md`, the settings, the 20-player measurement and the design documents;
   criteria 6, 11, 13.

## Decisions confirmed by the owner

Confirmed by the project owner in chat on 2026-12-05:

- **Discord** as the first way to sign in.
- **Kept pictures**: 30 days, 50 a day per player, only after reading failures or when asked.
- **One running core per account**: a second tab takes over.
- **React, and no plain HTML pages** (the owner in chat, 2026-12-05: "We shouldn't have regular HTML pages. Perhaps
  we should drop the ones we have now if they can be replaced."). The two plain pages in the package are replaced
  by the server's React pages and then removed (part 4): `leafpeek/host/web/panel.html`, which shows any
  plugin's panel, by the panel component; and `leafpeek/tools/browser_check.html`, the check of a browser's
  pictures, by a page of the server that does the same check. Until the server exists both stay, because nothing
  replaces them yet: `browser-check` is how the owner tests the real game now, and `host.page()` gives
  `examples/web_page.py` its panels. Plugin authors' own pages are theirs to write and are not affected (reversed on
  2026-12-08: no HTML from plugins, plugin-architecture item, decision 3).

Confirmed by the project owner in chat on 2026-12-08 and 2026-12-15, for the plugin-architecture item:

- **Players' own plugins are left out for now** (2026-12-08). Every plugin runs beside the core, installed by the
  operator.
- **Windows from the start** (2026-12-08). The overlay already runs on Windows; the overlay without Python is the
  downloads item's.
- **No HTML from plugins** (2026-12-08). A plugin's panel is UI parts; this reverses the bullet above.
- **Assume Chrome on Windows works** (2026-12-15): readable pictures, as on the Mac, with the game's place given by the
  window's frame. The owner's `leafpeek browser-check` on Windows is a later check and blocks nothing.
