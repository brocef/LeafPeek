# Spec: the rest of the LeafPeek server, as of 2026-12-20

The design of parts 3 to 7 of the server epic, brought up to date now that the owner has chosen browser sharing
(2026-12-20). The epic's own spec (`../spec/spec.md`, "the epic's spec" below) designed these parts on 2026-12-05 and
then held them. This spec keeps what still holds, changes what does not, and says why each time. It does not edit the
epic's spec.

The work is too large for one item. Section **Parts** splits it into child items, in order, each with its criteria.
Five choices that neither the owner nor the code settled were decided while the owner was away, with two advisors;
section **Decisions taken without the owner** says what was chosen and what changes if the owner chooses otherwise.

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

- `host/process`: the host process takes a picture sent again without its bytes, a halved picture with its block start,
  area pictures (with part 4), a checking mode that starts no plugin, and the kept-picture setting (with part 7); it says
  which areas it needs; a player's logs hold no details of the operator's computer.
- `frames/areas-only` (now Missing): becomes Partial. Pushed pictures can be areas of the shared picture plus regular
  whole pictures, and the host says which areas it needs. The capture agent's half stays with milestone 4.
- `apps/displays`: the LeafPeek server is the repository's own display for a host somewhere else.
- `tools/browser-check`: its own share page goes; it reads only from `leafpeek browser-share` (decision 5).
- `tools/browser-share`: its page is a React page built on the share kit, and sends halved pictures and areas as the
  server's page does (decision 5).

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
  unknown kind ends it with exit code 2 (`process.py:186`). A `P` is unpacked in `Process.handle`, one message at a
  time (`process.py:162-165`), after its PNG header's size is checked against 16,000,000 pixels
  (`leafpeek/engine/inputs.py:25`, `28-34`).
- **Plugins start from what was saved.** A plugin whose saved `started` is on is on from the moment the host makes it
  (`leafpeek/host/plugins.py:552`, made by `Host`, `leafpeek/host/host.py:106`). Nothing today holds them back.
- **Reading browser pictures.** Since 2026-12-05 the readers read a browser's near copies: the status bar at normal
  and double size, the inventory and shops, item descriptions and player shops at double size, the map name, and gain
  messages (the epic's completed children; `docs/design.md`, "Near copies from a browser", line 690). Windows players'
  pictures need Windows letters (`font_set: auto`).
- **How the engine halves a doubled browser picture.** It averages each 2 × 2 block with OpenCV's `INTER_AREA`
  (`_halved`, `leafpeek/engine/analysis.py:110-113`), tries the four block starts, keeps those where the status bar is
  found, and takes the one where the pixels around the bar differ least inside the blocks (`_spread` and `_doubled`,
  `analysis.py:77-107`). The start can move by a row from one picture to the next (`analysis.py:90-91`). The start is
  kept in `Frame.start` (`leafpeek/extend.py:64`, set at `analysis.py:187`), which the inventory and the descriptions
  use to name items (`leafpeek/builtin/inventory.py:152`, `leafpeek/builtin/descriptions.py:734-739`). Every
  `ReadArea` is in full-size pixels with its scale and start (`analysis.py:117-128`, `205`), and `interface()` halves a
  full-size picture again for whoever needs the interface's size (`analysis.py:131-134`; callers
  `descriptions.py:437`, `960`, `leafpeek/engine/learning.py:56`, `181`, `leafpeek/tools/items.py:379`,
  `leafpeek/tools/minimap_font.py:53`).
- **The development share.** `leafpeek browser-share` serves a plain HTML page on this computer
  (`leafpeek/tools/browser_share.py:1-9`). Its worker sends a whole PNG about twice a second (`PACE_MS = 500`) and the
  last picture again each second while the game does not change (`AGAIN_MS = 1000`,
  `leafpeek/tools/browser_share.html:20-21`). With each picture it sends `X-About`: the browser's name and system,
  timings, `again`, `worker`, `visible` (`browser_share.py:39-42`). `SharedInput` turns the browser's name into the
  system (`system_of`, `browser_share.py:48-54`) so that `font_set: auto` reads Windows letters, and passes `again` on
  (`browser_share.py:320-325`). `leafpeek browser-app` reads it with `Host(browser=True)` and shows the local web app
  (`leafpeek/tools/browser_app.py:41-47`). `--network` lets named home-network computers in, without a password
  (`docs/displays.md`, "From another computer on the home network"). `leafpeek browser-check` has its own plain page
  too (`leafpeek/tools/browser_check.py:31`) and `--shared` to read from `browser-share` instead (`browser_check.py:201`).
- **What the host process cannot be told yet.** It makes a plain `PushInput()` (`process.py:287`), so pushed pictures
  have no system (`leafpeek/engine/inputs.py:54-57`) and every Windows player would be read with the Mac's letters
  (comment of 2026-12-19: nothing read on 495 Windows pictures). `P` has no way to say "sent again" although
  `PushInput.submit` takes `again` (`inputs.py:183-186`). It cannot be told what kind of share it got.
- **The web code.** An npm workspace at the repository's root holds `web/library` (`@leafpeek/web`), `web/local-app`
  and `web/next-check` (`package.json:5-9`). The library's `Connection` is the seam a server fills with a WebSocket
  (`web/library/src/connection/connection.ts:1-25`). `web/next-check` proves Next.js (`next ^16.5.2`,
  `web/next-check/package.json`) builds a page that imports the library. `web/local-app` has one page today
  (`web/local-app/src/main.tsx`).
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
   and 136 and 253 KB halved. These sizes come from OpenCV's encoder (`cv2.imencode`), not Chrome's, so they compare
   halved with whole but do not say what Chrome will send; part 4 measures with Chrome's own encoder. The script is in
   the work notes, not the repository.

## Goals

1. A player signs in, shares the game window on the server's page in a desktop Chrome, and within 10 seconds of
   choosing the window sees their plugins' pages showing what the core reads, as `leafpeek run` would, also over an
   upload of 5 megabits per second.
2. Up to 20 players at once on one server by default (an operator's setting). Each player's core and plugins are
   separate from everyone else's: they run as an operating-system user of their own, and cannot read another player's
   folder or the server's secrets.
3. Upload aims at a home connection: **at most 5 megabits per second on average after the first 30 seconds, with the
   interface at double size at 2560 × 1440**, measured with Chrome's own PNGs. Pictures stay lossless. At normal size
   the rate is measured and written down, with no target. If part 4 measures double size over 5, it says so and a
   follow-up item for sending only the changed parts of a picture is filed; the target is not moved.
4. What a player's plugins write, their settings and plugin choices are kept between visits, and deleted with their
   account.
5. Pictures are kept only after the player agrees, only of moments the core could not read or that the player asks to
   keep, for a limited time and within limits on disk, and the player can see and delete them.
6. The owner can run a public server, and others their own, from the same repository and documentation.
7. The core stays usable without the server. The server changes no reader.
8. The public server item can add its waiting queue and session time limits without changing what this item builds,
   only adding to it.
9. One copy of the browser code that takes pictures: the server's page and the development share use the same share
   kit, so the development pair tests what the server uses.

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
- Sending only the changed parts of a picture: a follow-up, filed only if part 4 measures over 5 megabits (goal 3).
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
   of share it is (part A), a picture sent again (`R`, new), that a picture is halved and where its blocks start, and
   later areas and kept pictures. The epic's host process had none of these.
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
11. **Each running account is its own operating-system user** (decision 4). The epic left isolation open.

### Where things run

```
player's computer                         LeafPeek server (one machine, one container image)
─────────────────                         ─────────────────────────────────────────────────
Chrome: the server's pages ── HTTPS ───►  reverse proxy (certificate) ─┬─► Next.js: pages, sign-in, pages' data
  share page: worker takes pictures                                    └─► session program (/ws): WebSockets,
  pages: views, controls ◄── WebSocket ──                                    admission, host processes
overlay (optional) ◄──── WebSocket ─────                                     └─► launcher (may change user)
                                                                                  └─► leafpeek host-process, as a
                                                                                      pool user ─► plugin processes
                                          Postgres: accounts, sign-in sessions, shares, kept pictures' list, overlays
                                          data folder: accounts/<id>/ (settings, plugin data, logs), kept/<id>/
```

Two programs from one image (decision 2): `next start` serves the pages and sign-in; the **session program**, a small
Node program, owns the WebSockets, admission and host processes. The reverse proxy routes `/ws` to it. "The session
service" below is that program.

- **The session program is the only authority for admission**: Next.js never starts or counts host processes.
- **It does not import Next.js.** It reads sign-in sessions from Postgres with the sign-in library's own check (see
  "Accounts and sign-in"). Independent programs reduce coupling, but do not end it: a change to the cookie's name, the
  sign-in tables or the shared packages touches both, and part 2's tests run both together.
- **One channel from Next.js to the session program**, for what must act at once on open connections: signing out
  everywhere, account deletion, ending a share from the server. Internal HTTP on the container's private network, or
  Postgres `LISTEN/NOTIFY`; part 2's plan picks one. The session program also checks expiry itself (below).
- **In development**, `next dev` and the session program run on two ports of `localhost`; the server's address setting
  is the page's address, and the `Origin` check accepts only it, as in production.

### The repository

- `server/` is a workspace of the root `package.json` (`@leafpeek/server`), in TypeScript, with Vitest for tests and
  Playwright for browser tests. It imports `@leafpeek/web` as a workspace package; React is a peer dependency of the
  library (`docs/design.md:2163-2177`).
- The browser code that takes pictures from the share lives in one folder, `web/library/src/share/` (the "share kit"):
  asking for the share, the worker, the pace, `again`, halving, areas, the browser's name and the kind of share. It is
  the only browser code that touches the shared stream, on the server's page and on the development share's page (part
  5). Like the platform layer, every change to it is reviewed by a person against design section 2
  (`docs/design.md:115-124`).
- `web/next-check/` is removed when `server/` first builds with the library; `npm run check:next` then builds the
  server instead.
- One container image holds Node, Python, LeafPeek, the launcher and a fixed pool of host users. A Compose file starts
  it with Postgres and a reverse proxy that gets a certificate for the operator's domain (review B9). Milestone 4's
  engine image (`docker/`, design 5.5) is a different product; the two share one build stage for the Python install,
  and nothing else (review S11).
- New npm and system dependencies are reviewed by the owner before they are merged (standing rule); each part that adds
  one says so at the top of its report.

### Accounts and sign-in

- **Discord first** (owner, 2026-12-05). The server asks Discord only for the `identify` scope: the Discord id, name and
  picture, no email (review S8).
- **A maintained library, Better Auth first** (decision 3), with sign-in sessions stored in Postgres, not only in a
  signed cookie, so that deleting an account or signing out everywhere ends them at once. Part 2's plan must check,
  without assuming: Better Auth's current state and its fit with the locked Next.js; that its Discord provider can be
  narrowed to `identify`; that its sessions live in Postgres through `pg`; how the session program checks a cookie from
  a request's headers without Next.js; how it stores Discord's tokens (none are needed after sign-in). If it does not
  fit, part 2's plan comes back with the reason before another library is chosen.
- **The database**: `pg` and numbered plain SQL files (the sign-in library's tables included, written as SQL). They are
  run by **one** migration step at the container's start, holding a Postgres advisory lock, before either program
  serves; each program checks at start that the database is at the number it expects, and exits with a message if not.
- An account has a random id, used for its folders: `<data>/accounts/<id>/` and `<data>/kept/<id>/`. Folder names never
  show Discord ids.
- **One running core per account** (owner, 2026-12-05). A share started from a second tab or computer replaces the
  first. Each share gets the next **generation** number of its account, held by the session service beside the
  connection, never sent by a client. Only the connection of the newest generation may send pictures, `again`, `B` and
  keep requests; anything else from an older one is refused and dropped before the host process. The first page then
  gets "replaced" and stops sharing; the host process keeps running, fed by the new share.
- **Revoking a sign-in session closes its connections.** Signing out everywhere, deleting the account, and a session
  reaching its expiry each close that session's open WebSockets within 5 seconds, not only refuse new ones. Expiry is
  checked by the session service at the session's expiry time, from the database (a renewed session is not closed).
- **Deleting an account** (review S9) is durable: Next.js first marks the account **deleting** in its row; from then on
  sign-in, WebSockets and shares for it are refused. The session service ends the account's host process (its input is
  closed; plugins have 2 seconds to save, `leafpeek/host/plugins.py:63`) and waits for its whole process tree to exit,
  then its folders are deleted, then the rows (sign-in sessions, shares, kept pictures' list, overlays and their
  tokens), the account's last. At its start the session service finishes every account still marked deleting, so a
  crash part way leaves nothing behind. Its open pages and overlays are closed. Signing in again makes a new, empty
  account.

### The session service

- **WebSocket, signed in only.** The opening request of a page's WebSocket must carry a valid sign-in session cookie
  of an account that is not deleting, and an `Origin` header that is the server's own address; anything else is refused
  before the upgrade (review B6).
- **Two kinds of client.** A page (signed in by cookie) may share pictures, send every display message `Host.send`
  takes, and ask to keep a moment. An overlay (signed in by token, part C) may only receive views and send `click`,
  `turn`, `setting` and `text_size` (plugin-architecture spec, "The token"). The rights are one table in one module;
  part C adds the overlay's way in.
- **Routing.** Every message goes to the host process of the account the connection signed in as. Nothing in a message
  names an account, a share or a process, so nothing a client sends can reach another account (review B6).
- **Starting and stopping.** The host process starts when the account's first share starts, through the launcher
  (below), as `leafpeek host-process --browser --checking <data>/accounts/<id>/` with the operator's `--plugins`
  folders, an environment holding only what it needs (no database address, password or sign-in secret), and `TZ` set
  to the player's time zone (below). It stops 60 seconds after the last share ends, so a page reload keeps the session.
  A host process that ends on its own is started again once; after a second end within 10 minutes the player sees
  "LeafPeek stopped working for this share" and the operator's log has both exit codes. **Stopping ends the whole
  process tree**, plugins included: after the input is closed and the plugins' time is up, the launcher ends every
  process left of that pool user.
- **Views.** The session service passes each `V` on to the account's pages and overlay, without `data` (no page reads
  it; plugin-architecture spec, "The plugin contract"). It sends one at most every 200 ms, and at most once a second
  while the view's text is over 300,000 bytes, the same rule as the local app's polling
  (`docs/design.md:2163-2177`); an unchanged view is not sent again.
- **Limits on what clients send** (review, "later part" list): a WebSocket message of at most 16 MB; at most 10
  pictures a second; at most 20 display messages a second; at most 5 open connections per account and 20 per address
  (an IPv6 address counted by its /64, as part C counts). A message over a limit is refused with a reason; a connection
  that keeps sending over the limits for 10 seconds is closed.
- **Limits on what pictures cost** (the 16 MB limit alone does not bound memory). The session service reads each
  picture's width and height from its PNG header before passing it on, and refuses one larger than the full size the
  share last named (part 4) or than 16,000,000 pixels (the host process's own bound, `inputs.py:25`). At most one
  picture per account waits to be written to its host process: a newer one takes the waiting one's place, except that a
  full-size whole picture is replaced only by another. Each host process
  unpacks one picture at a time (`process.py:162-165`), so at most as many are unpacked at once as there are host
  processes, which admission bounds.
- **Counting** (review B7): the session service counts the bytes it receives and sends per connection and writes them
  to its log once a minute, with the pictures' count and the share's kind. Pictures and their bytes are never written
  to a log or to disk, except kept pictures.
- **Time zone** (review, later-part list): the share page sends the browser's time zone
  (`Intl.DateTimeFormat().resolvedOptions().timeZone`); the session service checks it against the time zone names the
  container knows and passes it as `TZ`, or `UTC` when unknown. The Progression Tracker's times then are the player's
  (`leafpeek/plugins/progression_tracker/main.py:36`, `255`). A time zone that changes mid-share takes effect at the
  next start.

### Keeping accounts apart (decision 4)

Each host process unpacks pictures from the internet and runs the operator's plugins. A broken decoder must not reach
another player's settings, logs or kept pictures, or the server's secrets.

- **The server's user** is the operating-system user both programs run as; it holds the secrets, and no host process
  runs as it.
- **A pool of host users**, made in the image (`leafpeek-host-01` and on), at least as many as the most players at
  once, none in the server's group. A running account gets a free pool user for as long as its host process runs, its
  60-second grace included.
- **The launcher** is a small program that alone may change user (it runs as root in the container, or holds only
  `CAP_SETUID`, `CAP_SETGID`, `CAP_CHOWN` and `CAP_KILL`; part 3's plan checks which the container allows). It does
  only these, asked by the session program over a pipe:
  - **start**: give `<data>/accounts/<id>/` to a pool user and the server's group (`chown -R`; folders `0750`), then start `leafpeek host-process`
    for that folder as that user, with no supplementary groups, no inherited descriptors except its three pipes, the
    environment it was given, and a memory limit on the whole tree; it refuses any other program, any folder outside
    `<data>/accounts/`, and any user outside the pool;
  - **end**: end every process of that pool user, wait for none to be left, then give the folder back to the server's
    user, so the pool user owns nothing when the next account gets it;
  - at its own start: give back every folder still owned by a pool user that runs nothing (a crash part way).
- **The memory limit on the tree**: a control group per pool user if the container lets the launcher make one; if not,
  a limit per process (`RLIMIT_AS`) with a limit on the pool user's process count (`RLIMIT_NPROC`, which counts that
  user's processes, so the tree). Part 3's plan checks which the container allows.
- **Kept pictures are outside the account's folder**, in `<data>/kept/<id>/`, owned by the server's user, so no
  host process can reach or rename them (the host process never writes there anyway).
- **Logs while running**: Next.js reads `logs/` of a folder a pool user owns. The launcher starts the host process
  with `umask 027`, so what it writes is readable by the server's group and by no other pool user; part 3's plan checks
  that the host process's log files keep that (`leafpeek/host/logs.py`).
- **Network**: host processes need none (no shipped plugin opens a connection: no `socket`, `urllib` or `http` in
  `leafpeek/plugins/`). Part 3 denies it, by a network namespace with only loopback made by the launcher, or by firewall
  rules on the pool users' ids at the container's start. Both need a right Docker does not give by default
  (`CAP_SYS_ADMIN` or `CAP_NET_ADMIN`); part 3's plan checks which works. If neither does, the plan says so and the
  risk is written in `docs/server.md`, for the owner to accept, before part 3 is built.
- **What this does not do**: different users are a boundary, not a complete sandbox. The launcher is security code
  every change to which is reviewed by a person, as the share kit is.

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
  process, started with `--checking`: it starts **no plugin**, whatever their saved `started` says, until it gets the
  new in message `S`. A `turn` while checking changes the saved setting and starts nothing; `S` starts the plugins whose
  saved `started` is on. Holding back `turn` messages would not do this, since saved plugins start on their own
  (`plugins.py:552`).
- **"LeafPeek cannot see the game"** (part A's request): while the view's `status_bar` stays `null` for 5 seconds
  during a share, every page shows that sentence and what to share instead. A `share` other than `window` shows part
  A's notices.
- **Other browsers** without `MediaStreamTrackProcessor` or `getDisplayMedia` are told the share needs Chrome or Edge on
  a computer. No page-thread fallback on the server: it falls to one picture a second behind the game (fact 2).
- **The share ends** when the browser stops it, the window closes, the page closes, or the player presses Stop. The
  pages say which, as the mockup's "Sharing stopped" banner shows.

### Sending less (part 4)

The epic designed this for the capture agent (`docs/design.md:549-561`). The server needs it first.

- **Where the logic lives** (review S11): choosing areas, rebuilding a picture from areas, and when to ask for a whole
  picture are in the engine and `leafpeek/frames`, not in the host-process command, so milestone 4's capture agent reuses
  them.
- **One system of positions** (review B4): every area and every whole picture is described in pixels of the shared
  picture at its full size, with that full size sent beside it. A halved picture says it is halved and where its blocks
  start, in full-size pixels; it is never taken for a change of window size. The host process refuses an area that
  falls outside the full size it names, or is not on the block grid of a halved share, with `E` (review S6).
- **What the host asks for**: a new out message `W` carries whether the interface is doubled and where the status bar
  is (full-size pixels); the areas of the panels it found, plus a margin, on the block grid; a whole picture at full
  size now (at the start, after a size change, when a panel is lost, when reading fails, when `stream_lost` ended); and
  the interval between whole pictures (5 seconds). The share kit sends only what was asked, and sends a full-size whole
  picture on its own when the window's size changes. Panels that open later (the inventory, a shop, a description) are
  found in the next whole picture, so they are noticed up to one interval late (`docs/design.md:549-561`).
- **The browser halves, and finds the block start itself for every picture** (decision 1). When `W` says doubled, the
  share kit, for each picture, measures how much the pixels differ inside 2 × 2 blocks around the status bar at each of
  the four starts, by `_spread`'s rule (`analysis.py:77-85`), and halves from the lowest. A start named once by the host
  would go stale when the picture moves by a row (`analysis.py:90-91`), and the status bar would still be found, so
  nothing would say reading had failed. To give the engine's own pixels exactly:
  - each 2 × 2 block is averaged per channel as `(a + b + c + d + 2) >> 2`, which must equal `INTER_AREA` (`_halved`);
    rounding down does not. A test proves it on the same frames (criterion 26);
  - the pixels averaged are those the kit would otherwise encode (the same `drawImage` of the frame, in sRGB);
  - the edges are cut as `_halved` cuts them: the rows and columns before the start, and an odd last one;
  - whole pictures and areas are halved on the same block grid, and areas start and end on it.
- **What the host process does with a halved picture.** It rebuilds a full-size picture by repeating each pixel 2 × 2
  from the start (the cut edges copied from their neighbours), and hands the engine that picture with "doubled, blocks
  start at (row, column)". The engine then skips its own search (`analysis.py:176-183`) and takes the halved pixels it
  was sent as the interface, with `Frame.start` set to the start. So every `ReadArea` stays in full-size pixels with its
  scale and start (`analysis.py:205`), the view and the overlay get full-size places as today, and every caller of
  `interface()` (listed under Problem) keeps working: averaging an exact 2 × 2 repeat from the start gives back the
  halved pixels unchanged (`analysis.py:132-133`), so nothing is halved twice. The cost is one full-size array per
  picture, as whole pictures cost today.
- **Reading an area picture**: the engine reads the panels whose last known place the area covers; panels outside every
  area keep their last values and are not taken as lost; the reading rate counts only whole pictures and areas that hold
  the status bar. The rate item's later design (its spec, "For a later item: area pictures", D5) is the start for this.
- **When the interface changes size** (UI Size, or the window): a halved picture of an interface at normal size has no
  readable status bar, reading fails, and the host asks for a full-size whole picture, from which `W` is sent again.
- **The estimate, honestly**: halved whole pictures every 5 seconds (about 2 megabits per second) plus the halved
  bottom strip twice a second (2 to 4) is about 4 to 6, from OpenCV's sizes (fact 3). That straddles 5; part 4 measures
  with Chrome's encoder (goal 3).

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
  input (plugins save), waits up to 10 seconds, and the launcher ends what is left; the migration step runs when the
  new version starts; players share again. Plugin data and settings written by an older LeafPeek are read by a newer
  one as on a player's computer, by the same code. `docs/server.md` says so, and that interfaces are 0.x (design 1.3).
- **Disk** (review S7): once an hour the server measures each account folder; above 500 MB (setting) it warns the
  operator and shows the player a notice. It deletes nothing of a plugin's data.

### Kept pictures (part 7)

As the epic designed them (off by default; consent text names other players' names and chat, who can see them, what
for, and for how long; 30 days; 50 a day; owner's decisions of 2026-12-05), with these changes:

- **Who decides.** The host process proposes; the session service keeps. With keeping on (`K` in, `{"keep": "on"}`
  or `"off"`), the host process sends out a `K` message with a PNG and its reason when reading has failed for 5 seconds,
  at most one a minute for the same failure (`leafpeek/host/diagnostics.py:24`). **Keep this moment** sends `K`
  `{"keep": "now"}`, and the host process answers with the picture it read last. The session service checks the
  consent, the limits and the disk, writes the file into `<data>/kept/<id>/`, and adds its row. So limits live in one
  place, and the host process cannot write there (decision 4).
- **Limits** (review S7): 50 a day, at most 200 per account in all (about 1 GB at the sizes measured), and none while
  the data folder's disk has less than 10 GB free (each an operator's setting). At a limit, the player sees which one,
  and the operator's log a warning. "Keep this moment" keeps only a picture the host process read from this account's
  share, never an upload of the player's choosing.
- **Time limit** (review S3): an hourly sweep, and one at start, deletes files and rows whose `taken_at` (the server's
  time when the row was written) is over 30 days old. Tested with the clock moved forward.
- **With area pictures** (part 4), the picture kept is the last whole picture, rebuilt with the newest areas on it, so
  it shows what was read; a halved one is kept as the host process rebuilt it.

### For operators

- **Settings** are environment variables, listed with defaults in `server/.env.example`: the database, the sign-in
  secrets, the server's public address, the data folder, most players at once (20, at most the pool's size), the
  message, picture and connection limits above, kept-picture limits, the folder-size warning, extra plugin folders, the
  host process's memory limit, the privacy notice's file, and `NEXT_TELEMETRY_DISABLED=1` (set in the image too,
  review S5).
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

1. **One admission point**, in the session program: every new share asks one function whether it may start a host
   process. It answers `admitted` or `full` today; the queue adds `queued` with a place. Places are counted as above.
2. **The limit as a setting**, read at each admission, so it can be changed between shares (from the environment
   now; the queue item may move it to the database).
3. **A record of shares** in Postgres: account, generation, started, ended, and why it ended (stopped, replaced,
   closed, idle, ended by the server, crashed). The queue's time limit and the owner's "who is playing" read it.
4. **Ending a share from the server with a reason** the player sees (through the channel from Next.js), and a **notice
   to all of an account's pages** (the mockup's session-ending banner).
5. **Alerts**: warnings meant for the operator are log lines that start with `ALERT`, one line each, so monitoring can
   pick them up.
6. **Per-connection counts** of bytes and pictures, once a minute, for sizing the machine.

### Development tools (decision 5)

- `leafpeek browser-share` and `leafpeek browser-app` stay as development tools (request). The server needs neither,
  and `--network` stays theirs alone.
- **browser-share's page is rebuilt on the share kit**, as a React page in `web/local-app` built by `npm run build:app`
  and served by `browser-share` from what that writes. So one copy of the picture-taking code remains, and the
  development pair sends halved pictures and areas as the server's page does. Its protocol with its readers stays
  (`X-About`, `again`), extended for halving, areas and `W`. Its page-thread fallback stays an option of the kit that
  only the development page turns on.
- **browser-check's own page goes** (`leafpeek/tools/browser_check.html`); `browser-check --shared` and its printout
  stay. The server's check step does its job for players.
- `docs/displays.md` says which is which.

### Documents that change

Each part changes the documents for what it builds: `docs/design.md` sections 5.5 (sending less from a browser), 12.5
(the server's parts) and 15 (package layout); `docs/displays.md` (the host process's messages, the server, the
development share); `docs/compatibility.md` (the server is a new way pictures arrive; "Keeping this current");
`README.md` (the recommended way to use LeafPeek); and a new `docs/server.md` (part 8).

### Answers to the review of 2026-12-05 deferred with these parts

The review's text is in the epic's session; its findings are summarised in the epic's comment of 2026-12-05.

| Finding | Answer |
|---|---|
| B3, upload depends on the interface size | Measured again with browser pictures (facts 1 and 3). Goal 3 names double size and Chrome's encoder; decision 1 halves in the browser; part 4 measures both sizes (criterion 28). |
| B4, one system of positions | "Sending less": full-size pixels always, the full size sent beside, halving and its start said, never a size change (criteria 25 and 26). |
| S1, criterion 6 cannot fail | Criterion 34 has pass marks: pictures read per second and a memory ceiling, with the sending-less mix. |
| S2, criterion 2 checked by eye | Criterion 15 starts the clock at the share's first frame and reads both times from the server's log; criterion 27 adds a slow upload. |
| S3, the kept pictures' time limit | Hourly sweep and one at start; `taken_at` is the row's; tested with a moved clock (criterion 33). |
| S4, criterion 10 two ways | No plugin page exists to check (part B); criterion 23 is a 404 for `/plugins/<name>` signed in with a host running. |
| S6, host process isolation | Area checks and picture limits are designed here; isolation is decision 4 (criteria 17, 18, 19 and 24). |
| S7, disk limits | Per account and per disk limits for kept pictures; folder-size warning (above). |
| S8, privacy | Discord `identify` only; `/privacy` from the start; backups (above). |
| S9, upgrades | "Kept between visits", upgrades; account deletion stops the host first and survives a crash (criterion 31). |
| S10, part order | Parts below; each has criteria; documents change with each part. |
| S11, overlap with milestone 4 | Area logic in the engine and `leafpeek/frames`; two images, one shared stage. |
| Later-part list | Byte, message, picture and connection limits; halving (decision 1); learner and areas (it learns nothing from a browser); two programs (decision 2); time zone; logs never hold pictures. |

## Acceptance criteria

Each is checked as written, by a test unless a person is named. The part that meets it is in brackets.

**The host process** [part 1]

1. `R` makes the host process hand its last picture to `PushInput.submit` with `again=True`: a Python test sends `P`,
   then `R` three times, and the engine sees one new picture and three marked `again`. `R` before any `P` is answered
   with `E` and the process goes on.
2. With `TZ=Asia/Tokyo`, a host process's Progression Tracker writes its session's `started` with `+09:00`.
3. A host process's `logs/core.log` has no Python version and no system details; its standard error has both. A
   traceback's path inside the `leafpeek` package starts at `leafpeek/`.
4. A host process started with `--checking`, for a folder where a test plugin's saved `started` is on, reads pictures
   and starts no plugin process (none is running, its log has no "started" line), also after a `turn` on; after `S`,
   that plugin starts.
5. `docs/displays.md`'s message table lists `R` and `S`, and `--browser` and `--checking` say what a server sends.

**The skeleton** [part 2]

6. `npm test` at the root builds and tests `server/` with the other workspaces; `web/next-check` is gone and `npm run
   check:next` builds the server.
7. A Playwright test signs in through a test sign-in provider that only the test configuration turns on (never in
   `.env.example`), sees the account's name, signs out, and is signed out on a second tab too.
8. A WebSocket opening request without a sign-in, with an expired one, or with an `Origin` of another site is refused
   (no upgrade); with a sign-in and the server's own `Origin` it opens.
9. With two WebSockets open on one sign-in session, signing out everywhere closes both within 5 seconds; with the clock
   moved past a session's expiry, its open WebSocket is closed within 5 seconds, and a renewed session's is not.
10. The Discord provider asks for the `identify` scope only (a test of the configuration).
11. Two migration steps started at once on an empty database apply each numbered file once; a program started on a
    database one number behind exits with a message and serves nothing.
12. `docker compose up` with a filled `.env` starts the proxy, the server and Postgres; `https://<domain>/` answers;
    the image has `NEXT_TELEMETRY_DISABLED=1`.

**Sharing and the plugin pages** [part 3]

13. A Playwright test signs in, shares a made-up window built from generated pictures (design 14.5: no recorded frames
    in the repository), and sees the Progression Tracker's page show the level drawn in those pictures.
14. The share page sends the browser's name, the share's kind and its time zone before the first picture; a test with a
    fake `getDisplayMedia` returning `displaySurface: "monitor"` gets part A's notice on the pages.
15. **Live, by the owner** on the owner's Mac, game at 2560 × 1440, double size, signed in on a local server: the
    server's log line "first values" comes at most 10 seconds after "share started"; then, for 3 kills recorded on
    screen with the page beside the game, the page's EXP changes within 2 seconds of the game's bar (frame count).
16. Two accounts share at once, each from generated pictures of a different level: each sees only its own level. A test
    sends, on account A's connection, messages naming B's plugin, B's account id, a share number and a process number:
    B's host process receives nothing.
17. In the container, with two accounts sharing: their host processes run as two different pool users, neither the
    server's user nor root, with no supplementary groups and no open descriptors but their three pipes. A test
    plugin in A's host process tries to read B's `settings/core.yaml`, anything in `<data>/kept/`, the session program's
    environment (`/proc/<pid>/environ`) and the image's server files that hold secrets: each is refused.
18. The launcher refuses to start another program, a folder outside `<data>/accounts/`, root, or a user outside the
    pool. A test plugin that allocates past the memory limit is ended, and the restart rule of criterion 22 applies.
    After a share ends and its grace passes, no process of its pool user is left (a plugin that started a child of its
    own included) and its folder belongs to the server's user again.
19. In the container, a test plugin in a host process cannot open a TCP connection to Postgres or to an address outside
    the container. Part 3's plan may replace this one criterion by a risk written in `docs/server.md`, with the reason,
    only if it shows that neither way in "Keeping accounts apart" works.
20. With most players at once set to 2 and two accounts sharing (one stopped less than 60 seconds ago), a third gets
    "The server is full" and no third host process exists.
21. A second tab's share replaces the first: the first page shows "replaced", one host process exists, and the view
    follows the second tab's pictures. Pictures, `again` and keep requests then sent on the first tab's connection are
    refused, and the host process receives none of them (it counts what it gets).
22. A host process killed by a test is started again once; killed again within 10 minutes, the page shows "LeafPeek
    stopped working for this share".
23. Signed in, with a host process running, `GET /plugins/progression_tracker` answers 404, and no page has an
    `iframe`. While the view's `status_bar` is `null` for 5 seconds during a share, every page shows "LeafPeek cannot
    see the game".
24. A picture whose PNG header names a size larger than the share's full size, or than 16,000,000 pixels, is refused
    with a reason and never reaches the host process. A test sends 50 pictures faster than its host process reads them:
    the session service never holds more than one waiting picture for that account. On the share page, with a test
    plugin saved on, the check step starts no plugin until Start.

**Sending less** [part 4]

25. Python tests: an area outside the full size it names, or off the block grid of a halved share, is refused with
    `E`; a halved whole picture is never taken as a window size change (the view's `picture` keeps the full size);
    panels outside the areas keep their values; `W` asks for a whole picture at the start, after a size change, after a
    panel is lost and when reading fails.
26. **Halving is exact**: on generated doubled frames, including ones whose blocks start one row lower than the last,
    the share kit (run in Chrome by Playwright) and the engine (`_doubled`) choose the same start and give the same
    pixels; the engine fed the kit's halved picture with its start gives the same readings, the same `ReadArea`s (in
    full-size pixels) and the same `Frame.start` as when fed the full-size picture; and every `interface()` caller
    listed under Problem gets the same pixels both ways.
27. **A slow upload**: with the share page's upload held to 5 megabits per second, a Playwright test sharing generated
    2560 × 1440 double-size pictures sees "first values" in the server's log at most 10 seconds after "share started",
    and, after the first 30 seconds, a level change drawn in the pictures on the page within 2 seconds. Part 4's plan
    must check whether Chrome's own throttling holds back WebSocket messages; if not, the test limits the rate at a
    proxy of its own.
28. **Live, by the owner**, criterion 15's session lasting 10 minutes, with Chrome's own PNGs: after the first 30
    seconds, the server's per-minute log shows the megabits per second received on every minute, at double size and
    then at normal size. Both are written in `docs/server.md`. Double size passes at 5 or less on every minute; if it
    does not, part 4 says so in its report and the changed-parts follow-up is filed (goal 3).

**The development share on the share kit** [part 5]

29. `leafpeek/tools/browser_share.html` and `leafpeek/tools/browser_check.html` are gone; `leafpeek browser-share`
    serves a React page from `web/local-app`'s build; no source in `web/local-app` calls `getDisplayMedia` or
    `MediaStreamTrackProcessor` except through the share kit (a test searches the sources).
30. A Playwright test with a fake `getDisplayMedia` of generated double-size pictures shares through `browser-share`;
    `browser-app` reads the level, and `browser-share`'s log shows halved pictures and areas after the first whole one.
    `leafpeek browser-check --shared` still prints its reading of the same share.

**Kept between visits, settings and logs** [part 6]

31. A player starts and stops a tracker session, turns the Debugger off, signs out and in again: the session is listed
    and the Debugger is off. Deleting the account ends its host process first (a test sees its whole tree exit before
    the folder goes), removes its folders (checked on disk) and every row (checked in the database), and closes its
    pages. A test stops the server after the host process ended and before the folder was removed: meanwhile sign-in and
    WebSockets for that account are refused, and after the restart the folder and rows are gone.
32. `/logs` lists only the account's own logs; `/logs/../x`, `/logs/%2e%2e`, and another account's log name answer 404;
    `/logs/core` shows the last 500 lines and downloads the whole file, also while the host process runs as its pool
    user. `/settings/<owner>` opens that owner's settings.

**Kept pictures** [part 7]

33. Without consent, after a session with reading failures, `<data>/kept/<id>/` does not exist or is empty. With
    consent, a covered status bar for 5 seconds adds one picture to the list within 10 seconds; Keep this moment adds
    one; deleting one removes its file and row; turning consent off removes all; the 51st in a day, the 201st in all,
    and any with the disk under its floor are not kept and the page says why; with the clock moved 31 days ahead, the
    hourly sweep deletes them.

**For operators** [part 8]

34. On the machine named in `docs/server.md`, a script feeds 20 host processes from browser pictures at the share's
    pace and mix (halved whole pictures and areas) for 10 minutes: every host process reads at least 95% of the
    pictures it is sent, each tree stays under the host memory limit, and the totals are written in `docs/server.md`.
35. **By the owner**: on a computer without the repository's development tools, following `docs/server.md` with `docker
    compose up` starts a server where Discord sign-in and criterion 15 work, reached at its HTTPS address.
36. `.venv/bin/pytest`, `npm test`, `leafpeek check-rules leafpeek/` and `tcw validate` pass. `docs/design.md`,
    `docs/displays.md`, `docs/compatibility.md` and `README.md` describe the server as built.

## Risks

- **Upload over real home connections.** Criterion 28 is measured on the owner's network; uploads vary. A share that
  cannot keep the pace lowers it on its own (the worker never starts a picture before the last was sent), so the risk
  is late values, not a broken share. Panels that open later are found up to 5 seconds late.
- **The first picture is full size.** At 5 megabits per second a 5 MB whole picture takes about 8 seconds, close to
  goal 1's 10. If criterion 27 fails on it, part 4's plan may send the bottom strip at full size first (enough to find
  the status bar, its size and the block start) and the rest halved.
- **Halving that differs from the engine's by one rounding** would change readings silently. Criterion 26 runs both on
  the same frames; the share kit's halving is reviewed by a person with the rest of the kit.
- **Chrome changes.** The share relies on `MediaStreamTrackProcessor` in a worker and on `displaySurface`; a Chrome
  change could stop it. The share page's check step shows it at once.
- **A browser on Windows sharing a window of another size than the game**, or a share shrunk by Chrome: part A's
  checks and notices; the readers read nothing rather than wrong values.
- **Untrusted pictures** reach OpenCV's PNG decoder in each host process. Pictures are checked for size first, by the
  session service and again by the host process (`leafpeek/engine/inputs.py:28-34`); a pool user of its own limits what
  a broken decoder could reach.
- **The launcher** holds the right to change user: a mistake in it reaches every account. It is kept small, does only
  what "Keeping accounts apart" lists, and every change to it is reviewed by a person. Whether the container gives it
  what it needs (changing user and owner, a control group, a network namespace or firewall rules) is for part 3's plan
  to check; the network may stay open (criterion 19).
- **Two programs that must agree** (decision 2): the cookie's name, the sign-in tables and the shutdown order are
  shared. Part 2 tests both together; the channel from Next.js is how revocation reaches open connections.
- **The sign-in library** (decision 3): Better Auth's fit is checked by part 2's plan; Auth.js now receives only
  security and urgent fixes, which is why it was not chosen.
- **Privacy law.** Kept pictures show other people's names and chat; account data is personal data. An operator may
  have duties (such as under the EU's GDPR) that LeafPeek cannot fulfil for them. `docs/server.md` says so; the
  public server needs its notice before it opens (public server item).
- **The game's terms.** A public service that reads pictures follows section 2, but the publisher may see it
  differently from a program on one computer. Nothing here settles that.
- **meowdb.com's data.** The item table links to meowdb.com, which refused automated use on 2026-12-15. The public
  server waits on the item "Before the repository goes public: settle meowdb.com's permission for meowdb.json".
- **Plugins run the operator's code** with the host process's rights, as the account's pool user; only the operator
  installs them.

## Parts

The plan makes each part a child item, in this order. Each is built and tested on its own. "Blocked by" names items
outside this one.

1. **The host process for a server** (Python only). `R`; `--checking` and `S`; the player's logs without operator
   details; `TZ` checked; `docs/displays.md`. Criteria 1 to 5. Blocked by nothing.
2. **The server's skeleton.** `server/` in the workspace; Next.js and the session program from one image; sign-in with
   Discord through Better Auth (if part 2's plan confirms it); Postgres, `pg` and the locked migration step; the
   session program's WebSocket that refuses what criterion 8 names and closes revoked sessions; the channel from
   Next.js; the container image, the Compose file with the reverse proxy, `.env.example`; `web/next-check` removed.
   Criteria 6 to 12. Adds dependencies (owner's review). Blocked by nothing now that decisions 2 and 3 are taken.
3. **Sharing and the plugin pages.** The share kit and the share page (whole pictures at two a second, again, the
   check step); the session service's host processes, admission, replacement with generations, grace, restart once,
   the limits on messages and on what pictures cost, and counts; **the launcher and the pool of host users, with the
   memory limit and the network denied** (decision 4); views to pages; the library's pages over the WebSocket; the idle
   end; "LeafPeek cannot see the game". Criteria 13 to 24. Adds the launcher (person's review) and perhaps
   system packages (owner's review). Blocked by the font-set item (`B`) and plugin-architecture part A (`share`).
   Works on a local network; part 4 makes it fit the internet.
4. **Sending less.** Areas, whole pictures and halved pictures in the engine and `leafpeek/frames`; the host process's
   area and halved pictures and `W`; the share kit halves, finds the start and sends what is asked. Criteria 25 to 28.
5. **The development share on the share kit.** browser-share's page rebuilt as a React page in `web/local-app` on the
   share kit; its protocol extended for halving, areas and `W`; browser-check's page removed. Criteria 29 and 30.
6. **Kept between visits, settings and logs.** Account folders, durable account deletion, `/settings` and `/logs`, the
   folder-size warning, upgrades written down. Criteria 31 and 32.
7. **Kept pictures.** Consent, `K` both ways, the list, deleting, limits and sweeps. Criterion 33.
8. **For operators.** `docs/server.md` (running, settings, the pool and the launcher, backups, upgrades, duties,
   privacy), the default privacy notice, the 20-player measurement, the self-hosting check, the design documents.
   Criteria 34 to 36.

After part 3, plugin-architecture part C (pairing and the overlay) can be built; after part 7 and the server pages
item, the public server item.

## Decisions taken without the owner

The owner was away on 2026-12-20 and asked for the work to go on. The orchestrator put each question to two read-only
advisors, Codex and a separate reviewing agent, and weighed their arguments rather than counting them. The design above
is written to each choice; each paragraph says what changes if the owner chooses otherwise.

**1. How pictures fit in 5 megabits per second: the browser halves, and finds the block start itself for every
picture.** Halving in the browser is the only way that came near the goal (about 4 to 6 against 14 or more). The start
is found by the browser per picture, not named once by the host, because a stale start fails silently. Codex: halving
works only if the colours, block start, edges and rounding equal the engine's exactly; measure with Chrome's PNGs; 4 to
6 does not meet 5. The other advisor: halving, but the browser picks the start per picture, with `(a+b+c+d+2)>>2`
rounding and the engine told the start. **If the owner chooses full-size areas or slower whole pictures instead**: part
4 drops halving and criterion 26, and goal 3 becomes "measured and written down", so the public server must expect
players with fast uploads only.

**2. Two programs, not a custom Next.js server.** The session program holds every player's running state; on its own
it can be tested without Next.js, and restarting the pages ends nobody's share. Codex: two programs, with one authority
for admission, a shared session check, and supervision that ends whole process trees; "upgrades never touch it" is too
strong. The other advisor: two programs, plus a channel from Next.js for revocation. **If the owner chooses one
program**: the reverse proxy needs no `/ws` route and the channel goes, but a page deploy restarts every share and the
WebSocket shares Next.js's port in development.

**3. Sign-in: a maintained library, Better Auth first; `pg` with plain SQL.** Sign-in is security code we should not
own, and Auth.js now gets only security and urgent fixes, with v5 still beta. Codex: Auth.js provisionally, but its
maintenance is the strongest risk; migrations run once under a lock. The other advisor: a small sign-in of our own, or
Better Auth, whose session check runs in plain Node. **If the owner chooses Auth.js**: part 2 checks the same list
against it; **if our own**: part 2 adds the Discord exchange and session code, and a person reviews it.

**4. Isolation: one operating-system user per running account, from a pool.** Once a launcher that changes user
exists, a pool costs little more than one shared host user, and a shared user leaves every account readable by a broken
decoder. Codex: one user per account, a narrow launcher, no supplementary groups, care when a user is reused, limits on
the whole tree. The other advisor: one shared user now, per-account later; the right to change user and a tree-wide
memory limit must be named. **If the owner chooses one shared host user**: the pool, the `chown`s and criterion 17's
cross-account half go; the launcher stays.

**5. Development pages: browser-check's page goes, browser-share's is rebuilt on the share kit.** The owner decided "no
plain HTML pages", and two copies of the picture-taking code would both need a person's review while only one could
halve. Codex: remove browser-check's page, keep `--shared`, make browser-share's page React. The other advisor: the
same, with the React page on the share kit in `web/local-app`. **If the owner keeps `browser_share.html`**: part 5
goes, and the development pair cannot test halving or areas.

Eight more defects the advisors raised were accepted and are in the design above: checking starts no plugin
(criteria 4 and 24); share generations (21); revoked sessions close their connections (9); limits on what pictures cost
(24); durable account deletion (31); a slow-upload check (27); fact 3's encoder (goal 3, criterion 28); halved pictures
in full-size positions (26).
