# Spec: the rest of the LeafPeek server, as of 2026-12-20

The design of parts 3 to 7 of the server epic, brought up to date now that the owner has chosen browser sharing
(2026-12-20). The epic's own spec (`../spec/spec.md`, "the epic's spec" below) designed these parts on 2026-12-05 and
then held them. This spec keeps what still holds, changes what does not, and says why each time. It does not edit the
epic's spec.

The work is too large for one item. Section **Parts** splits it into child items, in order, each with its criteria.
Section **Open questions** lists the choices that neither the owner nor the code settles; each says which way this spec
leans and what changes if the other way is chosen.

## Capability changes

New (users: players, and operators who host a server):

- `server/sign-in`: as a player, I can sign in to a LeafPeek server with Discord, and sign out.
- `server/share-screen`: as a player, I can share the game's window from my browser on the server's own page, check
  what it reads, and the server reads it.
- `server/plugin-pages`: as a player, I see my plugins' pages on the server, use their controls, change their
  settings and turn them on and off.
- `server/kept-between-visits`: as a player, my plugins' data, my settings and plugin choices are still there when I
  come back, and are deleted with my account.
- `server/kept-pictures`: as a player, I can agree to let the server keep pictures of moments it could not read, see
  them, download and delete them, and take my agreement back.
- `server/self-host`: as an operator, I can run a LeafPeek server from this repository, with documented settings and
  a container.

Changed:

- `host/process`: the host process takes a picture sent again without its bytes, area pictures (with part 4), and the
  kept-picture setting (with part 6); it says which areas it needs; a player's logs hold no details of the operator's
  computer.
- `frames/areas-only` (now Missing): becomes Partial. Pushed pictures can be areas of the shared picture plus regular
  whole pictures, and the host says which areas it needs. The capture agent's half stays with milestone 4.
- `apps/displays`: the LeafPeek server is the repository's own display for a host somewhere else.
- `tools/browser-check`: its own share page goes; it reads only from `leafpeek browser-share` (open question 5).

Taxonomy, new: `leafpeek-server` (the web application), `account`, `operator` (whoever hosts a LeafPeek server),
`kept-picture`. `host-process` exists already (`docs/taxonomy/host-process`).

## Problem

A player who wants LeafPeek today must install Python and LeafPeek, or run the development pair `leafpeek browser-share`
and `leafpeek browser-app` on computers they own. The owner wants the recommended way to be a web server, with nothing
installed, or only the overlay (epic comments of 2026-12-15). On 2026-12-20 the owner chose how the pictures arrive:
the player's browser shares the game, on the server's own page.

What exists, and what the server can build on:

- **The host process.** `leafpeek host-process FOLDER` runs one player's `Host` through standard input and output.
  In: `P` a PNG, `M` a display message, `G` a page request. Out: `V` the view, `G` a page, `E` a problem
  (`leafpeek/host/process.py:3-4`, `162-186`). `--browser` reads the pictures as a browser's (`process.py:256`). An
  unknown kind ends it with exit code 2 (`process.py:186`).
- **Reading browser pictures.** Since 2026-12-05 the readers read a browser's near copies: the status bar at normal
  and double size, the inventory and shops, item descriptions and player shops at double size, the map name, and gain
  messages (the epic's completed children; `docs/design.md`, "Near copies from a browser", line 690). Windows players'
  pictures need Windows letters (`font_set: auto`).
- **The development share.** `leafpeek browser-share` serves a plain HTML page on this computer
  (`leafpeek/tools/browser_share.py:1-9`). Its worker sends a whole PNG about twice a second (`PACE_MS = 500`) and the
  last picture again each second while the game does not change (`AGAIN_MS = 1000`,
  `leafpeek/tools/browser_share.html:20-21`). With each picture it sends `X-About`: the browser's name and system,
  timings, `again`, `worker`, `visible` (`browser_share.py:39-42`). `SharedInput` turns the browser's name into the
  system (`system_of`, `browser_share.py:48-54`) so that `font_set: auto` reads Windows letters, and passes `again` on
  (`browser_share.py:320-325`). `leafpeek browser-app` reads it with `Host(browser=True)` and shows the local web app
  (`leafpeek/tools/browser_app.py:41-47`). `--network` lets named home-network computers in, without a password
  (`docs/displays.md`, "From another computer on the home network").
- **What the host process cannot be told yet.** It makes a plain `PushInput()` (`process.py:287`), so pushed pictures
  have no system (`leafpeek/engine/inputs.py:54-57`) and every Windows player would be read with the Mac's letters
  (comment of 2026-12-19: nothing read on 495 Windows pictures). `P` has no way to say "sent again" although
  `PushInput.submit` takes `again` (`inputs.py:183-186`). It cannot be told what kind of share it got.
- **The web code.** An npm workspace at the repository's root holds `web/library` (`@leafpeek/web`), `web/local-app`
  and `web/next-check` (`package.json:5-9`). The library's `Connection` is the seam a server fills with a WebSocket
  (`web/library/src/connection/connection.ts:1-25`). `web/next-check` proves Next.js (`next ^16.5.2`,
  `web/next-check/package.json`) builds a page that imports the library.
- **The design already says** the server exists and how section 2 applies to it (`docs/design.md:36-44`, `115-124`,
  and the three ways of deploying at `2149`).

Three facts measured since 2026-12-05 change the epic's design most:

1. **Browser pictures are much larger than the Mac's own.** A whole 2560 × 1440 picture from Chrome is 3.8 to 6.8 MB
   as PNG (picture-rate item's spec, "What two whole pictures a second cost"), against 2.1 to 2.5 MB from the Mac's own
   capture. Measured again for this spec on two of the owner's kept shares (`~/LeafPeekData/browser-check/20261205-170652`
   and `player-shops-20261219-123426`, read only): 4.7 and 5.4 MB on average. Two whole pictures a second is 75 to 86
   megabits per second of upload. Whole pictures alone cannot cross the internet.
2. **Two pictures a second, from a worker, are enough and hold behind the game.** Gain messages are seen as often at
   two a second as at four; a page's main thread fell to one a second behind the game, a worker did not
   (`docs/design.md:536-544`). This answers the review's B2.
3. **Halving helps by about four.** For the same pictures, averaging each 2 × 2 block (as the engine does for a
   doubled interface) gives 1.15 and 1.44 MB; the bottom 220 rows (status bar and gain messages) are 432 and 845 KB,
   and 136 and 253 KB halved. Measured with `cv2.imencode` for this spec; the script is in the work notes, not the
   repository.

## Goals

1. A player signs in, shares the game window on the server's page in a desktop Chrome, and within 10 seconds of
   choosing the window sees their plugins' pages showing what the core reads, as `leafpeek run` would.
2. Up to 20 players at once on one server by default (an operator's setting). Each player's core and plugins are
   separate from everyone else's.
3. Upload is small enough for a home connection: at most 5 megabits per second on average, after the first 30
   seconds, with the interface at double size at 2560 × 1440 (open question 1 says how, and what normal size gets).
   Pictures stay lossless.
4. What a player's plugins write, their settings and plugin choices are kept between visits, and deleted with their
   account.
5. Pictures are kept only after the player agrees, only of moments the core could not read or that the player asks to
   keep, for a limited time and within limits on disk, and the player can see and delete them.
6. The owner can run a public server, and others their own, from the same repository and documentation.
7. The core stays usable without the server. The server changes no reader.
8. The public server item can add its waiting queue and session time limits without changing what this item builds,
   only adding to it.

## Non-goals

- How the server's pages look: the web redesign's item "The server's pages: sign in, share the game, waiting queue,
  session ending and account" owns that. This item builds what the pages do, from the library's components.
- Running the owner's public server cheaply: hosting, cost, the limit's value, the waiting queue and session time
  limits (the public server item). See "What the public server item builds on".
- Pairing the overlay with an account: part C of the plugin-architecture item (`2026-12-15-the-overlay`), whose request
  lists pairing, the token and the overlay list as its own product changes. This item gives it the WebSocket, the
  account tables and the `/settings` and `/logs` pages it opens.
- Removing `Host.page()`, plugins' `web/index.html` and the host process's `G` messages: part B of the
  plugin-architecture item (`2026-12-15-plugins-bring`).
- The view's `share` and the overlay's placement on the game window's frame: part A of the plugin-architecture item
  (`2026-12-15-the-game-s`).
- Telling the host process the browser's system: the font-set item (milestone 6,
  `2026-12-12-choose-the-font-set-at-run-time-…`, its D1 and D2: `PushInput(pictures_from=…)` and the message `B`).
- Learning items from a browser's pictures: the item "Learn an item's name by pointing at it in a browser's pictures"
  (2026-12-18). Until it exists, a server player teaches LeafPeek nothing; see "Learned items".
- What the epic's spec leaves out: payments, phones and tablets, several server machines, plugins players upload,
  milestone 4's capture agent and frame streams, chat reading, a capture program for players.
- Other browsers than Chrome and Edge, for now: the share needs `MediaStreamTrackProcessor` for its worker, and only
  Chrome has been measured (`docs/compatibility.md`). Others are told so on the share page.

## Design

### What changed since the epic's spec, in one list

Each line is a change to the epic's design, and why.

1. **Pictures come only from the browser, on the server's page** (owner, 2026-12-20). The epic left the source open.
2. **Two pictures a second, not four**, sent from a worker (measured, picture-rate item, 2026-12-18).
3. **Sending less is needed from the start, not an extra.** Browser pictures are about twice as large as the Mac's
   (fact 1), so even a whole picture every 5 seconds is about 6 to 11 megabits per second at full size.
4. **The server tells the host what it knows about the share**: the browser's system (`B`, font-set item), what kind
   of share it is (part A), a picture sent again (`R`, new), and later areas and kept pictures. The epic's host process
   had none of these.
5. **No plugin pages are served** (plugin-architecture decision 3, 2026-12-08). The epic's "a request for a plugin's
   page" and its sandboxed pages are gone; panels are UI parts drawn by the library.
6. **The npm workspace is the repository's root** (web redesign, 2026-12-16): `server/` is a workspace beside
   `web/library`, not a folder with its own npm. `web/next-check` goes once `server/` builds the same way.
7. **The overlay is a client of the server** (plugin-architecture part C), so the WebSocket has two kinds of client
   with different rights, and the server has `/settings` and `/logs` pages.
8. **The design documents changed early.** `docs/design.md` sections 1 and 2 already describe the server
   (`docs/design.md:36-44`, `115-124`); the review's S10 asked for this. Each part updates the documents it changes.
9. **Learned items are not promised.** Browser pictures teach nothing today (`docs/displays.md`, "A host in a process
   of its own"); the epic's comment of 2026-12-06 asked for this to be said.
10. **The full server refuses; the public server item may queue.** As the epic decided (review B5), with the hooks
    the queue needs (below).

### Where things run

```
player's computer                         LeafPeek server (one machine, one container image)
─────────────────                         ─────────────────────────────────────────────────
Chrome: the server's pages ── HTTPS ───►  reverse proxy (certificate) ─┬─► Next.js: pages, sign-in, pages' data
  share page: worker takes pictures                                    └─► session service: WebSockets, admission,
  pages: views, controls ◄── WebSocket ──                                    one host process per sharing account
overlay (optional) ◄──── WebSocket ─────                                     └─► leafpeek host-process (Python)
                                                                                  └─► plugin processes
                                          Postgres: accounts, sign-in sessions, shares, kept pictures' list, overlays
                                          data folder: accounts/<id>/ (settings, plugin data, logs, kept pictures)
```

Whether the session service is its own Node program or part of a custom Next.js server is open question 2. The rest of
this design holds either way: "the session service" names the code that owns WebSockets and host processes.

### The repository

- `server/` is a workspace of the root `package.json` (`@leafpeek/server`), in TypeScript, with Vitest for tests and
  Playwright for browser tests. It imports `@leafpeek/web` as a workspace package; React is a peer dependency of the
  library (`docs/design.md:2163-2177`).
- The browser code that takes pictures from the share lives in one folder, `web/library/src/share/` (the "share kit"):
  asking for the share, the worker, the pace, `again`, areas, the browser's name and the kind of share. It is the only
  browser code that touches the shared stream. Like the platform layer, every change to it is reviewed by a person
  against design section 2 (`docs/design.md:115-124`). In the library, so that a later local share page could use the
  same code; nothing in `web/local-app` uses it now.
- `web/next-check/` is removed when `server/` first builds with the library; `npm run check:next` then builds the
  server instead.
- One container image holds Node, Python and LeafPeek. A Compose file starts it with Postgres and a reverse proxy that
  gets a certificate for the operator's domain (review B9). Milestone 4's engine image (`docker/`, design 5.5) is a
  different product; the two share one build stage for the Python install, and nothing else (review S11).
- New npm and system dependencies are reviewed by the owner before they are merged (standing rule); each part that adds
  one says so at the top of its report.

### Accounts and sign-in

- **Discord first** (owner, 2026-12-05). The server asks Discord only for the `identify` scope: the Discord id, name and
  picture, no email (review S8). Must be checked when part 2 is planned: whether the chosen library's Discord provider
  asks for `email` by default, and how to narrow it.
- The sign-in library and the database layer are open question 3. Whatever is chosen, sign-in sessions are stored in
  Postgres (not only in a signed cookie), so that deleting an account or signing out everywhere ends them at once.
- An account has a random id, used for its folder: `<data>/accounts/<id>/`. Folder names never show Discord ids.
- **One running core per account** (owner, 2026-12-05). A share started from a second tab or computer replaces the
  first: the first page gets "replaced" and stops sharing; the host process keeps running, fed by the new share.
- **Deleting an account** (review S9): the session service first ends the account's host process (its input is closed;
  plugins have 2 seconds to save, `leafpeek/host/plugins.py:63`) and waits for it to exit, then the folder is deleted,
  then the rows (sign-in sessions, shares, kept pictures' list, overlays and their tokens). Its open pages and overlays
  are closed. Signing in again makes a new, empty account.

### The session service

- **WebSocket, signed in only.** The opening request of a page's WebSocket must carry a valid sign-in session cookie
  and an `Origin` header that is the server's own address; anything else is refused before the upgrade (review B6).
  Must be checked when part 2 is planned: how the chosen sign-in library's session is read from a request outside
  Next.js's own handlers (open question 2 decides where that code runs).
- **Two kinds of client.** A page (signed in by cookie) may share pictures, send every display message `Host.send`
  takes, and ask to keep a moment. An overlay (signed in by token, part C) may only receive views and send `click`,
  `turn`, `setting` and `text_size` (plugin-architecture spec, "The token"). The rights are one table in one module;
  part C adds the overlay's way in.
- **Routing.** Every message goes to the host process of the account the connection signed in as. Nothing in a message
  names an account, a share or a process, so nothing a client sends can reach another account (review B6).
- **Starting and stopping.** The host process starts when the account's first share starts, as `leafpeek host-process
  --browser <data>/accounts/<id>/` with the operator's `--plugins` folders, a cleaned environment (open question 4), and
  `TZ` set to the player's time zone (below). It stops 60 seconds after the last share ends, so a page reload keeps
  the session. A host process that ends on its own is started again once; after a second end within 10 minutes the
  player sees "LeafPeek stopped working for this share" and the operator's log has both exit codes.
- **Views.** The session service passes each `V` on to the account's pages and overlay, without `data` (no page reads
  it; plugin-architecture spec, "The plugin contract"). It sends one at most every 200 ms, and at most once a second
  while the view's text is over 300,000 bytes, the same rule as the local app's polling
  (`docs/design.md:2163-2177`); an unchanged view is not sent again.
- **Limits on what clients send** (review, "later part" list): a WebSocket message of at most 16 MB; at most 10
  pictures a second (above that, the oldest waiting picture is dropped, in the session service, before the host
  process); at most 20 display messages a second; at most 5 open connections per account and 20 per address (an IPv6
  address counted by its /64, as part C counts). A message over a limit is refused with a reason; a connection that
  keeps sending over the limits for 10 seconds is closed.
- **Counting** (review B7): the session service counts the bytes it receives and sends per connection and writes them
  to its log once a minute, with the pictures' count and the share's kind. Pictures and their bytes are never written
  to a log or to disk, except kept pictures.
- **Time zone** (review, later-part list): the share page sends the browser's time zone
  (`Intl.DateTimeFormat().resolvedOptions().timeZone`); the session service checks it against the time zone names the
  container knows and passes it as `TZ`, or `UTC` when unknown. The Progression Tracker's times then are the player's
  (`leafpeek/plugins/progression_tracker/main.py:36`, `255`). A time zone that changes mid-share takes effect at the
  next start.

### The share page

The page "Share the game" of the mockup `share.html` (web redesign): choose the window, check what is read, start.

- **Asking.** `getDisplayMedia` with `displaySurface: "window"`, no audio, and `width` and `height` at most 8192 (part
  A's request, so Chrome's default largest size cannot shrink the picture). The page is HTTPS, as screen sharing needs.
- **What it tells the host, with every share and whenever it changes:** the browser's name and system as
  `browser_share.html` makes it ("Google Chrome 159 on Win32"), and `track.getSettings().displaySurface` read after the
  share starts. The session service passes them as the font-set item's `B` message and part A's way of passing the
  kind of share. This spec recommends one message for both: `B` with `{"browser": …, "surface": …}`, sent before the
  first picture and whenever either changes; the two items decide.
- **Pictures.** The share kit's worker takes frames as `browser_share.html`'s does today (picture-rate item, D2): at
  most one new picture every 500 ms, never starting one before the last was sent; while nothing changes for a second,
  it sends "again" with no picture, and the session service sends `R` (the host process hands the last picture to
  `PushInput.submit(…, again=True)`). Sending less is part 4 (below).
- **The check step** replaces the player-facing job of `leafpeek browser-check`: after the window is chosen, the page
  shows from the live view whether the status bar is found, the values read, the map name, and pictures a second, as the
  mockup shows. "Start" turns the share from checking to running the player's plugins. Both steps use the same host
  process; checking starts no plugin, by sending `turn` messages only after Start.
- **"LeafPeek cannot see the game"** (part A's request): while the view's `status_bar` stays `null` for 5 seconds
  during a share, every page shows that sentence and what to share instead. A `share` other than `window` shows part
  A's notices.
- **Other browsers** without `MediaStreamTrackProcessor` or `getDisplayMedia` are told the share needs Chrome or Edge on
  a computer. No page-thread fallback on the server: it falls to one picture a second behind the game (fact 2).
- **The share ends** when the browser stops it, the window closes, the page closes, or the player presses Stop. The
  pages say which, as the mockup's "Sharing stopped" banner shows.

### Sending less (part 4)

The epic designed this for the capture agent (`docs/design.md:549-561`). The server needs it first. What is settled:

- **Where the logic lives** (review S11): choosing areas, rebuilding a picture from areas, and when to ask for a whole
  picture are in the engine and `leafpeek/frames`, not in the host-process command, so milestone 4's capture agent reuses
  them.
- **One system of positions** (review B4): every area and every whole picture is described in pixels of the shared
  picture at its full size, with that full size sent beside it. A halved picture says it is halved; it is never taken
  for a change of window size. The host process refuses an area that falls outside the full size it names, with `E`
  (review S6).
- **What the host asks for**: the areas of the panels it found, plus a margin; a whole picture now (at the start, after
  a size change, when a panel is lost, when `stream_lost` ended); and the interval between whole pictures (5 seconds).
  A new out message `W` carries this. The share kit sends only what was asked. Panels that open later (the inventory, a
  shop, a description) are found in the next whole picture, so they are noticed up to one interval late
  (`docs/design.md:549-561`).
- **Reading an area picture**: the engine reads the panels whose last known place the area covers; panels outside every
  area keep their last values and are not taken as lost; the reading rate counts only whole pictures and areas that hold
  the status bar. The rate item's later design (its spec, "For a later item: area pictures", D5) is the start for this.
- **Whether the browser halves pictures**, and so whether the 5-megabit goal holds, is open question 1.

### Plugin pages and settings

- The server's app shows the library's pages (Overview, a page per plugin, Settings) through a `Connection` written over
  the WebSocket. The same components as the local app; panels are UI parts.
- Pages that show views render in the browser only; the server renders only pages without live values (sign-in,
  account). The library's `Value` draws ages from `Date.now()`, which would differ between the server's first draw and
  the browser's (epic comment of 2026-12-16).
- **Settings** go through the host process, as everywhere: the page reads the view's `declarations` and `settings`, and
  sends `setting` messages (`leafpeek/host/host.py:289-320`). `local` settings do not exist on a server host
  (`docs/displays.md`, "The host"). While no share runs, the Settings page says "Share the game to change settings";
  nothing reads the YAML files outside Python.
- **`/settings` and `/logs`** are stable addresses the overlay's Configure and Open logs open (plugin-architecture spec,
  "The settings window"). `/settings/<owner>` opens one plugin's or the core's.
- **Logs** are read by the server from the account's folder, `logs/core.log` and `logs/plugins/<name>.log`, which the
  host process writes (`docs/displays.md`, "A host in a process of its own"). `/logs` lists them with sizes;
  `/logs/<name>` shows the last 500 lines and offers the whole file to download. Only the account's own files; a name is
  looked up in the folder's list, never joined into a path.
- **No operator details in a player's logs** (comment of 2026-12-08): the host process writes its "started" line
  without Python's version and the system's details (`leafpeek/host/logs.py:61-66`), which go to standard error, the
  operator's log, instead. Paths inside the installed `leafpeek` package are written from `leafpeek/` on. Plugins'
  own lines are theirs, as on a player's computer.

### Kept between visits

- Everything the host process writes is in the account's folder: `settings/`, `plugin-data/`, `logs/`, `items/`
  (`leafpeek/host/host.py:80-107`). Which plugins are on is the `started` setting of each plugin's file, so plugin
  choices are kept with no new storage.
- **Learned items.** `leafpeek host-process` names no folder of learned items and has no option for it
  (`docs/design.md`, line 883), and a browser's pictures teach nothing. So a server player's inventory names only the
  items that ship with LeafPeek. The learn-by-pointing item decides where a player's near copies go; when it does, the
  account's folder holds them and account deletion removes them with the folder.
- **Upgrades** (review S9): to upgrade, the operator stops the server; the session service closes every host process's
  input (plugins save) and waits up to 10 seconds; the database is migrated when the new version starts; players share
  again. Plugin data and settings written by an older LeafPeek are read by a newer one as on a player's computer, by the
  same code. `docs/server.md` says so, and that interfaces are 0.x (design 1.3).
- **Disk** (review S7): once an hour the server measures each account folder; above 500 MB (setting) it warns the
  operator and shows the player a notice. It deletes nothing of a plugin's data.

### Kept pictures (part 6)

As the epic designed them (off by default; consent text names other players' names and chat, who can see them, what
for, and for how long; 30 days; 50 a day; owner's decisions of 2026-12-05), with these changes:

- **Who decides.** The host process proposes; the session service keeps. With keeping on (`K` in, `{"keep": "on"}`
  or `"off"`), the host process sends out a `K` message with a PNG and its reason when reading has failed for 5 seconds,
  at most one a minute for the same failure (`leafpeek/host/diagnostics.py:24`). **Keep this moment** sends `K`
  `{"keep": "now"}`, and the host process answers with the picture it read last. The session service checks the
  consent, the limits and the disk, writes the file into `accounts/<id>/kept/`, and adds its row. So limits live in one
  place, and the host process never writes there.
- **Limits** (review S7): 50 a day, at most 200 per account in all (about 1 GB at the sizes measured), and none while
  the data folder's disk has less than 10 GB free (each an operator's setting). At a limit, the player sees which one,
  and the operator's log a warning. "Keep this moment" keeps only a picture the host process read from this account's
  share, never an upload of the player's choosing.
- **Time limit** (review S3): an hourly sweep, and one at start, deletes files and rows whose `taken_at` (the server's
  time when the row was written) is over 30 days old. Tested with the clock moved forward.
- **With area pictures** (part 4), the picture kept is the last whole picture, rebuilt with the newest areas on it, so
  it shows what was read.

### For operators

- **Settings** are environment variables, listed with defaults in `server/.env.example`: the database, the sign-in
  secrets, the server's public address, the data folder, most players at once (20), the message, picture and connection
  limits above, kept-picture limits, the folder-size warning, extra plugin folders, the host process's memory limit, the
  privacy notice's file, and `NEXT_TELEMETRY_DISABLED=1` (set in the image too, review S5).
- **A full server** refuses: when the most players at once already have a host process (those in their 60-second grace
  count, review B5), a new share gets "The server is full" and no host process starts.
- **Ending idle shares**: a share whose view has had no status bar for 15 minutes (setting; 0 turns it off) is ended
  with "Sharing ended: LeafPeek could not see the game for 15 minutes", which frees its place.
- **Privacy notice** (review S8): the sign-in page links `/privacy`. With no file set, it shows LeafPeek's own text,
  made from the settings: what is stored (Discord id, name and picture; settings; plugin data; logs; kept pictures only
  with consent), that shared pictures are read in memory and dropped, how long kept pictures and backups last, and how
  to delete the account. The public server's own notice is the owner's (public server item).
- **Backups** keep deleted accounts and pictures until the backup itself is deleted; `docs/server.md` says so and
  recommends keeping backups at most 30 days, which the default notice states.
- **The game's terms and section 2**: unchanged; `docs/server.md` names the operator's duties.

### What the public server item builds on

This item provides, and the public server item adds to without changing:

1. **One admission point**: every new share asks one function whether it may start a host process. It answers
   `admitted` or `full` today; the queue adds `queued` with a place. Places are counted as above.
2. **The limit as a setting**, read at each admission, so it can be changed between shares (from the environment
   now; the queue item may move it to the database).
3. **A record of shares** in Postgres: account, started, ended, and why it ended (stopped, replaced, closed, idle,
   ended by the server, crashed). The queue's time limit and the owner's "who is playing" read it.
4. **Ending a share from the server with a reason** the player sees, and a **notice to all of an account's pages**
   (the mockup's session-ending banner).
5. **Alerts**: warnings meant for the operator are log lines that start with `ALERT`, one line each, so monitoring can
   pick them up.
6. **Per-connection counts** of bytes and pictures, once a minute, for sizing the machine.

### Development tools

`leafpeek browser-share` and `leafpeek browser-app` stay as development tools (request). The server needs neither,
and `--network` stays theirs alone. `leafpeek browser-check`'s fate is open question 5. `docs/displays.md` says which
is which.

### Documents that change

Each part changes the documents for what it builds: `docs/design.md` sections 5.5 (sending less from a browser), 12.5
(the server's parts) and 15 (package layout); `docs/displays.md` (the host process's messages, the server);
`docs/compatibility.md` (the server is a new way pictures arrive; "Keeping this current"); `README.md` (the
recommended way to use LeafPeek); and a new `docs/server.md` (part 7).

### Answers to the review of 2026-12-05 deferred with these parts

The review's text is in the epic's session; its findings are summarised in the epic's comment of 2026-12-05.

| Finding | Answer |
|---|---|
| B3, upload depends on the interface size | Measured again with browser pictures (facts 1 and 3). Goal 3 names double size; open question 1 decides how, and part 4 measures it. |
| B4, one system of positions | "Sending less": full-size pixels always, the full size sent beside, halving said, never a size change. |
| S1, criterion 6 cannot fail | Criterion 24 has pass marks: pictures read per second and a memory ceiling, with the sending-less mix. |
| S2, criterion 2 checked by eye | Criterion 12 starts the clock at the share's first frame and reads both times from the server's log. |
| S3, the kept pictures' time limit | Hourly sweep and one at start; `taken_at` is the row's; tested with a moved clock (criterion 21). |
| S4, criterion 10 two ways | No plugin page exists to check (part B); criterion 16 is a 404 for `/plugins/<name>` signed in with a host running. |
| S6, host process isolation | Area checks and limits are designed here; isolation is open question 4. |
| S7, disk limits | Per account and per disk limits for kept pictures; folder-size warning (above). |
| S8, privacy | Discord `identify` only; `/privacy` from the start; backups (above). |
| S9, upgrades | "Kept between visits", upgrades; account deletion stops the host first. |
| S10, part order | Parts below; each has criteria; documents change with each part. |
| S11, overlap with milestone 4 | Area logic in the engine and `leafpeek/frames`; two images, one shared stage. |
| Later-part list | Byte, message and connection limits; halving (open question 1); learner and areas (it learns nothing from a browser); the custom server question (open question 2); time zone; logs never hold pictures. |

## Acceptance criteria

Each is checked as written, by a test unless a person is named. The part that meets it is in brackets.

**The host process** [part 1]

1. `R` makes the host process hand its last picture to `PushInput.submit` with `again=True`: a Python test sends `P`,
   then `R` three times, and the engine sees one new picture and three marked `again`. `R` before any `P` is answered
   with `E` and the process goes on.
2. With `TZ=Asia/Tokyo`, a host process's Progression Tracker writes its session's `started` with `+09:00`.
3. A host process's `logs/core.log` has no Python version and no system details; its standard error has both. A
   traceback's path inside the `leafpeek` package starts at `leafpeek/`.
4. `docs/displays.md`'s message table lists `R`, and `--browser` says what a server sends.

**The skeleton** [part 2]

5. `npm test` at the root builds and tests `server/` with the other workspaces; `web/next-check` is gone and `npm run
   check:next` builds the server.
6. A Playwright test signs in through a test sign-in provider that only the test configuration turns on (never in
   `.env.example`), sees the account's name, signs out, and is signed out on a second tab too.
7. A WebSocket opening request without a sign-in, with an expired one, or with an `Origin` of another site is refused
   (no upgrade); with a sign-in and the server's own `Origin` it opens.
8. The Discord provider asks for the `identify` scope only (a test of the configuration).
9. `docker compose up` with a filled `.env` starts the proxy, the server and Postgres; `https://<domain>/` answers;
   the image has `NEXT_TELEMETRY_DISABLED=1`.

**Sharing and the plugin pages** [part 3]

10. A Playwright test signs in, shares a made-up window built from generated pictures (design 14.5: no recorded frames
    in the repository), and sees the Progression Tracker's page show the level drawn in those pictures.
11. The share page sends the browser's name, the share's kind and its time zone before the first picture; a test with a
    fake `getDisplayMedia` returning `displaySurface: "monitor"` gets part A's notice on the pages.
12. **Live, by the owner** on the owner's Mac, game at 2560 × 1440, double size, signed in on a local server: the
    server's log line "first values" comes at most 10 seconds after "share started"; then, for 3 kills recorded on
    screen with the page beside the game, the page's EXP changes within 2 seconds of the game's bar (frame count).
13. Two accounts share at once, each from generated pictures of a different level: each sees only its own level. A test
    sends, on account A's connection, messages naming B's plugin, B's account id, a share number and a process number:
    B's host process receives nothing.
14. With most players at once set to 2 and two accounts sharing (one stopped less than 60 seconds ago), a third gets
    "The server is full" and no third host process exists.
15. A second tab's share replaces the first: the first page shows "replaced", one host process exists, and the view
    follows the second tab's pictures.
16. Signed in, with a host process running, `GET /plugins/progression_tracker` answers 404, and no page has an
    `iframe`.
17. While the view's `status_bar` is `null` for 5 seconds during a share, every page shows "LeafPeek cannot see the
    game".
18. A host process killed by a test is started again once; killed again within 10 minutes, the page shows "LeafPeek
    stopped working for this share".

**Sending less** [part 4]

19. Python tests: an area outside the full size it names is refused with `E`; a halved whole picture (if open question 1
    chooses halving) is never taken as a window size change (the view's `picture` keeps the full size); panels outside
    the areas keep their values; `W` asks for a whole picture at the start, after a size change and after a panel is
    lost.
20. **Live, by the owner**, criterion 12's session lasting 10 minutes: after the first 30 seconds, the server's
    per-minute log shows at most 5 megabits per second received on every minute, with the interface at double size.
    The result, and the same measurement at normal size, are written in `docs/server.md`.

**Kept between visits, settings and logs** [part 5]

21. A player starts and stops a tracker session, turns the Debugger off, signs out and in again: the session is listed
    and the Debugger is off. Deleting the account ends its host process first (a test sees it exit before the folder
    goes), removes its folder (checked on disk) and every row (checked in the database), and closes its pages.
22. `/logs` lists only the account's own logs; `/logs/../x`, `/logs/%2e%2e`, and another account's log name answer 404;
    `/logs/core` shows the last 500 lines and downloads the whole file. `/settings/<owner>` opens that owner's settings.

**Kept pictures** [part 6]

23. Without consent, after a session with reading failures, `accounts/<id>/kept/` does not exist or is empty. With
    consent, a covered status bar for 5 seconds adds one picture to the list within 10 seconds; Keep this moment adds
    one; deleting one removes its file and row; turning consent off removes all; the 51st in a day, the 201st in all,
    and any with the disk under its floor are not kept and the page says why; with the clock moved 31 days ahead, the
    hourly sweep deletes them.

**For operators** [part 7]

24. On the machine named in `docs/server.md`, a script feeds 20 host processes from browser pictures at the share's
    pace and mix (whole and areas) for 10 minutes: every host process reads at least 95% of the pictures it is sent,
    each stays under the host memory limit, and the totals are written in `docs/server.md`.
25. **By the owner**: on a computer without the repository's development tools, following `docs/server.md` with `docker
    compose up` starts a server where Discord sign-in and criterion 12 work, reached at its HTTPS address.
26. `.venv/bin/pytest`, `npm test`, `leafpeek check-rules leafpeek/` and `tcw validate` pass. `docs/design.md`,
    `docs/displays.md`, `docs/compatibility.md` and `README.md` describe the server as built.

## Risks

- **Upload over real home connections.** Criterion 20 is measured on the owner's network; uploads vary. A share that
  cannot keep the pace lowers it on its own (the worker never starts a picture before the last was sent), so the risk
  is late values, not a broken share. Panels that open later are found up to 5 seconds late.
- **Chrome changes.** The share relies on `MediaStreamTrackProcessor` in a worker and on `displaySurface`; a Chrome
  change could stop it. The share page's check step shows it at once.
- **A browser on Windows sharing a window of another size than the game**, or a share shrunk by Chrome: part A's
  checks and notices; the readers read nothing rather than wrong values.
- **Untrusted pictures** reach OpenCV's PNG decoder in each host process. Pictures are checked for size first
  (`leafpeek/engine/inputs.py:25-33`); isolation (open question 4) limits what a broken decoder could reach.
- **The sign-in library** (open question 3): if its maintenance has moved, part 2's plan must check what replaces it.
- **Next.js and WebSockets** (open question 2): a custom server needs care at every Next.js upgrade.
- **Privacy law.** Kept pictures show other people's names and chat; account data is personal data. An operator may
  have duties (such as under the EU's GDPR) that LeafPeek cannot fulfil for them. `docs/server.md` says so; the
  public server needs its notice before it opens (public server item).
- **The game's terms.** A public service that reads pictures follows section 2, but the publisher may see it
  differently from a program on one computer. Nothing here settles that.
- **meowdb.com's data.** The item table links to meowdb.com, which refused automated use on 2026-12-15. The public
  server waits on the item "Before the repository goes public: settle meowdb.com's permission for meowdb.json".
- **Plugins run the operator's code** with the host process's rights; only the operator installs them.

## Parts

The plan makes each part a child item, in this order. Each is built and tested on its own. "Blocked by" names items
outside this one.

1. **The host process for a server** (Python only). `R`; the player's logs without operator details; `TZ` checked;
   `docs/displays.md`. Criteria 1 to 4. Blocked by nothing.
2. **The server's skeleton.** `server/` in the workspace; Next.js with the library; sign-in with Discord; Postgres
   and its migrations; the session service's WebSocket that refuses what criterion 7 names; the container image, the
   Compose file with the reverse proxy, `.env.example`; `web/next-check` removed. Criteria 5 to 9. Adds dependencies
   (owner's review). Blocked by open questions 2 and 3 being answered.
3. **Sharing and the plugin pages.** The share kit and the share page (whole pictures at two a second, again, the
   check step); the session service's host processes, admission, replacement, grace, restart once, the limits and
   counts; views to pages; the library's pages over the WebSocket; the idle end; "LeafPeek cannot see the game".
   Criteria 10 to 18. Blocked by the font-set item (`B`) and plugin-architecture part A (`share`). Works on a local
   network; part 4 makes it fit the internet.
4. **Sending less.** Areas and whole pictures in the engine and `leafpeek/frames`; the host process's area pictures and
   `W`; the share kit sends what is asked; halving if chosen. Criteria 19 and 20.
5. **Kept between visits, settings and logs.** Account folders, account deletion, `/settings` and `/logs`, the
   folder-size warning, upgrades written down. Criteria 21 and 22.
6. **Kept pictures.** Consent, `K` both ways, the list, deleting, limits and sweeps. Criterion 23.
7. **For operators.** `docs/server.md` (running, settings, backups, upgrades, duties, privacy), the default privacy
   notice, the 20-player measurement, the self-hosting check, `leafpeek browser-check` as open question 5 decides, the
   design documents. Criteria 24 to 26.

After part 3, plugin-architecture part C (pairing and the overlay) can be built; after part 6 and the server pages
item, the public server item.

## Open questions

Each is put to two advisors; the answers are written in below each.

### 1. What crosses the internet: how pictures fit in 5 megabits per second

The numbers (fact 3, double size, 2560 × 1440): full-size whole pictures are about 5 MB, halved about 1.3 MB; the bottom
strip (status bar and gain messages) is about 0.4 to 0.8 MB at full size and 0.14 to 0.25 MB halved.

- **A. The browser halves, at the block start the host names.** At double size, the host process says in `W` where the
  doubled blocks start (it already finds this, `docs/design.md`, line 690); the share kit averages each 2 × 2 block
  from that start, for whole pictures and areas alike. A full-size whole picture is sent only when the host asks (at the
  start, after a size change, when reading fails). Estimate: about 2 megabits per second for halved whole pictures every
  5 seconds, plus 2 to 4 for the halved strip twice a second: about 4 to 6. At normal size nothing is halved.
- **B. Full-size areas, rare whole pictures.** No halving: areas twice a second and a whole picture every 5 seconds.
  Estimate: 7 to 14 for the strip plus 7 to 9 for whole pictures: far over 5.
- **C. Whole pictures only, slower.** One halved or full whole picture every second or two, no areas. Simplest; at one
  halved picture a second, about 9 to 12 megabits per second, and gain messages are missed (fact 2).

**Lean: A**, because only it comes near the goal; part 4 measures it before the goal is fixed. The browser's averaging
must equal the engine's (a test compares them on the same frame). **If B or C:** goal 3 becomes "measured and written
down", not 5, and the public server item must expect players with fast uploads only.

### 2. One Node program, or Next.js beside a session program

- **A. A custom Next.js server**: one Node program serves the pages and the WebSockets and starts the host processes.
  One process to run; sign-in sessions are read by the same code as the pages. But a custom server needs care at each
  Next.js upgrade, and in development the WebSocket must share the port with Next.js's own reloading.
- **B. Two programs from one image**: `next start` for pages and sign-in, and a small session program for WebSockets
  and host processes, routed by the reverse proxy (`/ws` to the session program). The session program reads sign-in
  sessions from Postgres. Restarting the pages does not end anyone's share, and the session program is tested without
  Next.js.

**Lean: B**, because the session program holds every player's running state and is the part most worth testing on its
own, and Next.js upgrades then never touch it. **If A:** the reverse proxy needs no route, part 2 has one process
fewer, and a page deploy restarts every share.

### 3. The sign-in library and the database layer

- **A. Auth.js with its Postgres adapter, plain SQL migrations** in numbered files run at start: fewest dependencies.
- **B. Auth.js with Drizzle** (its adapter and migrations from TypeScript tables): typed queries, one more dependency.
- **C. Another sign-in library**, if Auth.js no longer suits the Next.js version in the lock file.

Must be checked when part 2 is planned, without assuming: whether Auth.js is maintained for Next.js 16, how its
session is read outside Next.js (question 2), and its Discord scope. **Lean: A**, since every dependency waits for the
owner's review and the tables are few. **If B:** migrations are generated, and the schema lives in TypeScript.

### 4. How far host processes are kept apart

Each host process decodes pictures from the internet and runs the operator's plugins.

- **A. Same operating-system user as the server**, with a cleaned environment (no database password or sign-in
  secret), a memory limit, and no secrets in the server's environment that a process of the same user can read.
- **B. One separate user for all host processes**, with the memory limit: they cannot read the server's files or
  memory, but can read each other's account folders.
- **C. One user per account**, from a pool, owning that account's folder: no host process can read another's folder.
  The session service then needs the right to start processes as other users.

**Lean: B for the first version**, written so that C can follow: it keeps the server's secrets away from the part that
decodes untrusted pictures, at the cost of one capability in the container. **If A:** a broken decoder reaches the
sign-in secret. **If C:** part 3 also manages users and folder owners.

### 5. The plain HTML development pages

The owner decided "React, and no plain HTML pages" (2026-12-05), and the request asks to replace
`leafpeek/tools/browser_check.html` and its command with a server page. But `leafpeek browser-check --shared` reads from
`leafpeek browser-share` without a page of its own, and `browser_share.html` is a plain page too.

- **A. Remove `browser-check`'s own page only**: `browser-check` keeps `--shared` as its only way, and the server's check
  step replaces the page for players. `browser_share.html` stays as a development page.
- **B. Remove `browser-check` entirely**, and make `browser-share`'s page a React page in `web/local-app`.
- **C. Keep everything** as development tools.

**Lean: A**: it does what the request asks for players, keeps the owner's development workflow, and removes one of the
two plain pages. **If B:** part 7 also builds a React share page served by Python, and the owner's printout from
`browser-check` goes. **If C:** the request's "Added 2026-12-05" is withdrawn, which needs the owner.
