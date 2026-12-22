# Spec: the rest of the LeafPeek server, as of 2026-12-20

The design of parts 3 to 7 of the server epic, brought up to date now that the owner has chosen browser sharing
(2026-12-20). The epic's own spec (`../spec/spec.md`, "the epic's spec" below) designed these parts on 2026-12-05 and
then held them. This spec keeps what still holds, changes what does not, and says why each time. It does not edit the
epic's spec.

The work is too large for one item. Section **Parts** splits it into ten child items, in order, each with its criteria.
Five choices that neither the owner nor the code settled were decided while the owner was away, with two advisors;
section **Decisions taken without the owner** says what was chosen and what changes if the owner chooses otherwise.
Revised on 2026-12-20 after two reviews (Codex and an adversarial reviewer, each time): the host process's messages are
one table, the launcher is a part of its own, every design statement has a criterion, and the second review's fixes are
in place (unchanged areas, acknowledgments, the launcher's rights, the parts' order).

## Capability changes

New (users: players, and operators who host a server):

- `official-web-app/sign-in`: as a player, I can sign in to a LeafPeek server with Discord, and sign out.
- `official-web-app/share-screen`: as a player, I can share the game's window from my browser on the server's own page, check
  what it reads, and the server reads it.
- `official-web-app/plugin-pages`: as a player, I see my plugins' pages on the server, use their controls, change their
  settings and turn them on and off.
- `official-web-app/kept-between-visits`: as a player, my plugins' data, my settings and plugin choices are still there when I
  come back, and are deleted with my account.
- `official-web-app/kept-pictures`: as a player, I can agree to let the server keep pictures of moments it could not read, see
  them, download and delete them, and take my agreement back.
- `official-web-app/self-host`: as an operator, I can run a LeafPeek server from this repository, with documented settings and
  a container.

Changed:

- `host/process`: the host process takes a picture sent again without its bytes, a halved picture with its block start,
  area pictures (with part 6), a checking mode that starts no plugin, display messages that it answers, and the
  kept-picture setting (with part 9); it says which areas it needs; a player's logs hold no details of the operator's
  computer.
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
  Every message is 4 bytes of length, 1 byte of kind, then its content (`leafpeek/host/process.py:1-4`, `47-60`). In:
  `P` a PNG, `M` a display message, `G` a page request. Out: `V` the view, `G` a page, `E` a problem
  (`process.py:162-186`). `--browser` reads the pictures as a browser's (`process.py:256`). An unknown kind, a length
  of 0 or over 64 MB, or input that closes mid-message ends it with exit code 2 (`process.py:53-59`, `186`). A `P` is
  unpacked in `Process.handle`, one message at a time (`process.py:162-165`), after its PNG header's size is checked
  against 16,000,000 pixels (`leafpeek/engine/inputs.py:25`, `28-34`).
- **What its messages cannot say yet.** `Process.write` writes only JSON (`process.py:143-144`), so nothing can send a
  picture out. A display message that succeeds gets no answer, and one that fails gets an `E` that names no message
  (`process.py:168-172`), while the library's `Connection.send` must resolve to "taken" or "refused with a reason"
  (`web/library/src/connection/connection.ts:15`, `21-22`).
- **Pushed pictures can be dropped.** `PushInput.submit` keeps at most 4 waiting pictures and drops the oldest
  (`inputs.py:184`, `199-203`), and decides whether a picture is "again" only when the engine takes it (`inputs.py:221`).
- **Plugins start from what was saved.** A plugin whose saved `started` is on is on from the moment the host makes it
  (`leafpeek/host/plugins.py:552`, made by `Host`, `leafpeek/host/host.py:106`). Nothing today holds them back.
- **Reading browser pictures.** Since 2026-12-05 the readers read a browser's near copies: the status bar at normal
  and double size, the inventory and shops, item descriptions and player shops at double size, the map name, and gain
  messages (the epic's completed children; `docs/design.md`, "Near copies from a browser", line 690). Windows players'
  pictures need Windows letters (`font_set: auto`).
- **How the engine finds a doubled interface** (`leafpeek/engine/analysis.py`), in this order:
  - `_scale` (`analysis.py:62-68`): a picture at least 1440 tall with even sides whose bottom 48 rows, in the middle
    1580 columns, repeat each pixel exactly (more than 95% of `bar[::2, ::2] == bar[1::2, 1::2]`, and not all dark) is
    doubled with blocks from (0, 0), and the interface is **taken** as every other pixel, not averaged
    (`analysis.py:174`).
  - Otherwise, if the status bar is not found at normal size, `_doubled` (`analysis.py:88-107`) halves from each of the
    four starts in `STARTS` order (`analysis.py:74`), averaging each 2 × 2 block with OpenCV's `INTER_AREA` (`_halved`,
    `analysis.py:110-113`); keeps only the starts where the status bar is found (`analysis.py:98-102`); takes the place
    found at the first kept start (`analysis.py:105`); and chooses the kept start where the pixels around that place
    differ least inside the blocks (`_spread`, `analysis.py:77-85`), the earlier start on a tie (`min`,
    `analysis.py:106`). The start can move by a row from one picture to the next (docstring, `analysis.py:90-91`).
  - The start is kept in `Frame.start` (`leafpeek/extend.py:64`, set at `analysis.py:187`), which the inventory and the
    descriptions use to name items (`leafpeek/builtin/inventory.py:152`, `leafpeek/builtin/descriptions.py:734-739`).
    Every `ReadArea` is in full-size pixels with its scale and start (`analysis.py:117-128`, `205`), and `interface()`
    halves a full-size picture again for whoever needs the interface's size (`analysis.py:131-134`; callers
    `descriptions.py:437`, `960`, `leafpeek/engine/learning.py:56`, `181`, `leafpeek/tools/minimap_font.py:53`).
  - On a picture that passes `_scale` with some blocks not exact, the engine is not consistent today: readers get the
    taken pixels (`analysis.py:174`), `interface()` averages (`analysis.py:134`). Browser pictures rarely pass `_scale`.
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
  have no system (`inputs.py:54-57`) and every Windows player would be read with the Mac's letters (comment of
  2026-12-19: nothing read on 495 Windows pictures). `P` has no way to say "sent again" although `PushInput.submit`
  takes `again` (`inputs.py:183-186`). It cannot be told what kind of share it got.
- **Log files** are opened by Python's `open` in the host process (`leafpeek/host/logs.py:177`), so they take the
  process's own user and group and its `umask`.
- **The web code.** An npm workspace at the repository's root holds `web/library` (`@leafpeek/web`), `web/local-app`
  and `web/next-check` (`package.json:5-9`). The library's `Connection` is the seam a server fills with a WebSocket
  (`connection.ts:1-25`). `web/next-check` proves Next.js (`next ^16.5.2`, `web/next-check/package.json`) builds a page
  that imports the library. `web/local-app` has one page today (`web/local-app/src/main.tsx`).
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
   halved with whole but do not say what Chrome will send; part 6 measures with Chrome's own encoder. The script is in
   the work notes, not the repository.

## Goals

1. A player signs in, shares the game window on the server's page in a desktop Chrome, and within 10 seconds of
   choosing the window sees their plugins' pages showing what the core reads, as `leafpeek run` would, also over an
   upload of 5 megabits per second.
2. Up to 20 players at once on one server by default (an operator's setting). Each player's core and plugins are
   separate from everyone else's: they run as an operating-system user of their own, and cannot read another player's
   folder or the server's secrets.
3. Upload aims at a home connection: **at most 5 megabits per second on average over every whole minute after the first
   30 seconds of a share, with the interface at double size at 2560 × 1440, and the status bar, the inventory, a shop
   and the minimap open while the player uses them**, measured with Chrome's own PNGs (criterion 41 says how). Pictures
   stay lossless. At normal size the rate is measured and written down, with no target. If part 6 measures double size
   over 5 in any such minute, part 6 is not accepted: its numbers go to the owner, who decides what comes next (for
   example the follow-up item for sending only the changed parts of a picture). The target is not moved. The estimate
   below, made before skipping unchanged areas, misses it with those panels open.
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
  session ending and account" owns that (see "The server's pages and the pages item").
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
- Sending only the changed parts of a picture (pieces smaller than a panel's area, cut wherever pixels changed): a
  follow-up, for the owner to order if part 6 misses goal 3. Part 6 only skips a whole area that did not change.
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
   of share it is (part A), a picture sent again (`R`, new), halved pictures and areas, Start, and kept pictures. The
   epic's host process had none of these.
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
- **One channel from Next.js to the session program**, for what must act at once on open connections: signing out,
  account deletion, ending a share from the server. It is HTTP over a Unix socket in a folder only the server's user
  can open (`0700`), or Postgres `LISTEN/NOTIFY` (which needs the database's password, which no host process has); never
  a TCP port, whether or not host processes keep a network (criterion 21). Part 2's plan picks one. The session program
  also checks expiry itself (below).
- **In development**, `next dev` and the session program run on two ports of `localhost`; the server's address setting
  is the page's address, and the `Origin` check accepts only it, as in production.

### The repository

- `server/` is a workspace of the root `package.json` (`@leafpeek/server`), in TypeScript, with Vitest for tests and
  Playwright for browser tests. It imports `@leafpeek/web` as a workspace package; React is a peer dependency of the
  library (`docs/design.md:2163-2177`).
- The browser code that takes pictures from the share lives in one folder, `web/library/src/share/` (the "share kit"):
  asking for the share, the worker, the pace, `again`, halving, areas, the browser's name and the kind of share. It is
  the only browser code that touches the shared stream, on the server's page and on the development share's page (part
  6). Like the platform layer, every change to it is reviewed by a person against design section 2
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
  signed cookie, so that deleting an account or signing out ends them at once. Part 2's plan must check, without
  assuming: Better Auth's current state and its fit with the locked Next.js; that its Discord provider can be narrowed
  to `identify`; that its sessions live in Postgres through `pg`; how the session program checks a cookie from a
  request's headers without Next.js; how it stores Discord's tokens (none are needed after sign-in). If it does not
  fit, part 2's plan comes back with the reason before another library is chosen.
- **The database**: `pg` and numbered plain SQL files (the sign-in library's tables included, written as SQL). They are
  run by **one** migration step at the container's start, holding a Postgres advisory lock, before either program
  serves; each program checks at start that the database is at the number it expects, and exits with a message if not.
- An account has a random id, used for its folders: `<data>/accounts/<id>/` and `<data>/kept/<id>/`. Folder names never
  show Discord ids.
- **One running core per account** (owner, 2026-12-05). A share started from a second tab or computer replaces the
  first. Each share gets the next **generation** number of its account, held by the session service beside the
  connection, never sent by a client. Only the connection of the newest generation may send pictures, `again`, `B`,
  Start (`S`) and keep requests; those from an older one are refused and never reach the host process. Display messages
  (clicks, settings) from any open page of the account still go through. The first page gets "replaced" and stops
  sharing; the host process keeps running, fed by the new share.
- **Revoking a sign-in session closes its connections.** Every way a session ends closes the open WebSockets of the
  sessions it ends within 5 seconds, not only refuses new ones: signing out (that session), signing out everywhere (all
  of the account's), deleting the account, and expiry. Expiry is checked by the session service at the session's expiry
  time, from the database (a renewed session is not closed).
- **Deleting an account** (review S9) is durable: Next.js first marks the account **deleting** in its row; from then on
  sign-in, WebSockets and shares for it are refused. The session service ends the account's host process (its input is
  closed; plugins have 2 seconds to save, `leafpeek/host/plugins.py:63`) and waits for its whole process tree to exit,
  then its folders are deleted, then the rows (sign-in sessions, shares, kept pictures' list, overlays and their
  tokens), the account's last. At its start the session service finishes every account still marked deleting, so a
  crash part way leaves nothing behind. Its open pages and overlays are closed. Signing in again makes a new, empty
  account.

### The host process's messages

Framing is as today for every message: 4 bytes of length, 1 byte of kind, then the content (`process.py:1-4`). A
**picture with a head** is: 4 bytes (big-endian) with the head's length, the head as a UTF-8 JSON object, then the PNG.
Positions are in pixels of the shared picture at its full size; the one exception is `W`'s `bar`, which is the status
bar's place in the halved picture, as `_spread` takes it (`analysis.py:77-79`). Every `E` is answered and the process
goes on; only what the last row names ends it.

**What this spec settles, and what each part's spec settles.** This table settles which messages exist, what each
carries and what a failure does. The exact layout of each field and its checks (`W`'s `areas` and `check`, the types
in `A`'s head, `chosen`, and how a one-shot request such as `whole` is cleared and asked again) are written in the spec
of the part that builds the message, whose criteria send malformed input. Every such layout follows these rules:

- numbers are whole numbers, never fractions or text; widths, heights and intervals are above zero;
- an area lies inside the full size it names, and on a halved share starts and ends on the block grid;
- an object has exactly the keys its layout names;
- a failure is an `E` naming the message's kind (`about`) and its `ask` when it had one, and the process goes on.

**Answers.** Every message the session service waits on carries an `ask` number and gets exactly one answer: `D` when
it was done (or, for a display message, when the host refused it with a reason), `E` with the same `ask` when the
message itself was wrong. These are the asked `M`, `S`, `B` and the in `K`. Pictures and `R` carry no `ask` and get an
answer only when they fail.

| Kind | Way | Content | Checked, and what a failure does | Part |
|---|---|---|---|---|
| `P` | in | a PNG of the whole picture at full size (as today) | PNG signature, at most 16,000,000 pixels before unpacking, unpacks (`inputs.py:28-34`, `191-193`); `E`, dropped | today |
| `H` | in | picture with a head: `{"full": [w, h], "start": [down, across], "frame": n}` and the halved whole picture | `w`, `h` at least 4, `w × h` at most 16,000,000; `down`, `across` each 0 or 1; the PNG is exactly `((w − across) ÷ 2, (h − down) ÷ 2)` rounded down, as `_halved` cuts; `frame` (the kit's count of the frames it took in this share) above the last `H`'s or `A`'s; `E`, dropped | 6 |
| `A` | in | picture with a head: which of `W`'s areas it is (`area`), `full`, its place and size, `start` or none, `chosen` or none, `frame`, and the area's pixels | before any `P` or `H`: `E`; an `area` that the last `W` did not name: `E`; `full` not the last whole picture's full size: `E` and `W` asks for a whole picture; the area not inside `full`; with a `start`: the last whole picture was an `H` with that start (the share kit sends an `H` first whenever its start changes, so anything else means that rule was broken), the area is on that block grid, and the PNG is half its width and height; without: the PNG is its width and height, and it is the check strip (with `chosen`) or the last whole picture was a `P`; `E`, dropped | 6 |
| `R` | in | empty | hands the last observation handed to the engine (the same pixels and the same areas) to `PushInput.submit(…, again=True)`; before any picture, or with content: `E` | 1 (areas: 6) |
| `M` | in | a display message (as today), or `{"ask": n, "message": {…}}` | plain: as today, `E` on failure, no answer on success; asked: always answered by `D`, never `E`, if `n` is a whole number from 0 to 2^53 − 1 and no other key is present, else `E` | 1 |
| `S` | in | `{"ask": n}` | only while checking: starts the plugins whose saved `started` is on, then the process is running, and answers `D` with `taken: true`; not checking (started without `--checking`, or after an `S`), or other content: `E` with the `ask`, nothing changes | 1 |
| `B` | in | as the font-set item defines it, with an `ask` (this spec recommends `{"ask": n, "browser": …, "surface": …}` and asks that item for the `ask`) | as that item says; success is a `D`, a failure an `E` with the `ask` | font-set item |
| `K` | in | `{"ask": n, "keep": "on" \| "off" \| "now"}` | `on` and `off` answer `D`; `now` answers with an out `K` of the picture read last; another value or key, or `now` before any picture: `E` with the `ask` | 9 |
| `G` | in | as today, until plugin-architecture part B removes it | the session program never sends it | today |
| `V` | out | the view as JSON (as today) | | today |
| `E` | out | `{"problem": text, "about": kind, "ask": n}` | `about` (new) is the kind of the message it answers; `ask` only when that message had one | 1 |
| `D` | out | `{"ask": n, "taken": true}` or `{"ask": n, "taken": false, "reason": text}` | the answer to an asked `M`, `S`, `B` or in `K` (`taken: false` only for `M`) | 1 |
| `W` | out | JSON: `doubled`, `start`, `bar`, `areas` (each with a name, a place and size, and how often it may be sent), `whole`, `whole_every`, `check`, `check_every`, `halve` (see "Sending less") | written whenever one of them changes | 6 |
| `K` | out | picture with a head: `{"ask": n, "reason": text, "full": [w, h]}` and the PNG; `ask` only when it answers `K` `now` | written by a new binary write beside `Process.write`, which writes only JSON today (`process.py:143-144`) | 9 |
| any | in | | ends the process with exit code 2, as today: a length of 0 or over 64 MB, input closed mid-message, an unknown kind (`process.py:53-59`, `186`) | today |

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
- **Answers.** Each message a page sends that is not a picture or `again` carries an `ask` number from the page and
  gets exactly one answer `{ask, taken, reason}`: from the session service when it refuses (a limit, the rights table,
  an older generation, no host process running), otherwise from the host process. The session service sends it on with
  its own `ask` number (a display message as an asked `M`; Start as `S`; the browser's name and the share's kind as `B`;
  a keep request as an in `K`) and maps the answer back: `D` with `taken: true` is taken, `D` with `taken: false` or an
  `E` with that `ask` is refused with its reason. With no answer within 5 seconds (a host process that ended
  meanwhile), the answer is refused with "no answer". That is how the server's `Connection.send` resolves. A picture or
  `again` gets no answer; an `E` about it is written to the operator's log with the account's id.
- **State changes on the answer, not on the request.** The session service changes what it keeps about a host process
  only when the host process's `D` arrives: the gate becomes running on the `D` for `S`; keeping is on or off on the
  `D` for `K`. On an `E` or no answer it stays as it was, and the page's request resolves refused.
- **Starting and stopping.** The host process starts when the account's first share starts, through the launcher
  (below), as `leafpeek host-process --browser --checking <data>/accounts/<id>/` with the operator's `--plugins`
  folders, an environment holding only what it needs (no database address, password or sign-in secret), and `TZ` set
  to the player's time zone (below). It stops 60 seconds after the last share ends, so a page reload keeps the session.
  A host process that ends on its own is started again once; after a second end within 10 minutes the player sees
  "LeafPeek stopped working for this share" and the operator's log has both exit codes. **Stopping ends the whole
  process tree**, plugins included: after the input is closed and the plugins' time is up, the launcher ends every
  process left of that pool user. When the session program itself is asked to stop (an upgrade), it closes every host
  process's input, waits up to 10 seconds, and has the launcher end what is left.
- **The gate: checking or running.** The session service keeps, beside the generation, whether the account's host
  process is checking or running.
  - A share that starts a host process starts it checking; only that share's Start (`S`), once answered `D`, makes it
    running.
  - A share that replaces another, or starts during the 60-second grace, joins the host process as it is. If it is
    checking, the new page shows the check step and its Start applies. If it is running, the new page skips the check
    step and says the plugins are already running. Going back to checking would stop the plugins, which ends a
    tracker's session on a mere page reload; so it does not.
  - A host process started again after ending on its own starts with `--checking`; if the account was running, the
    session service sends `S` before any picture, and the account is running again on its `D`. An `E` or no answer
    counts as the host process ending on its own.
- **Views.** The session service passes each `V` on to the account's pages and overlay, without `data` (no page reads
  it; plugin-architecture spec, "The plugin contract"). It sends one at most every 200 ms, and at most once a second
  while the view's text is over 300,000 bytes, the same rule as the local app's polling
  (`docs/design.md:2163-2177`); an unchanged view is not sent again.
- **Limits on what clients send** (review, "later part" list): a WebSocket message of at most 16 MB; at most 10
  pictures a second; at most 20 display messages a second; at most 5 open connections per account and 20 per address
  (an IPv6 address counted by its /64, as part C counts). A message over a limit is refused with a reason; a connection
  that keeps sending over the limits for 10 seconds is closed.
- **A client's address** is the one the reverse proxy writes in `X-Forwarded-For`, trusted only on connections that
  come from the proxy. The Compose file gives the proxy a fixed address on a network of its own (or names a subnet that
  only the proxy is on), and the setting names that address or subnet. On any other connection the address is the
  socket's own, and a connection from elsewhere that carries `X-Forwarded-For` also writes an `ALERT` line with both
  addresses (something reaches the session program around the proxy). Without this every client would look like the
  proxy, and "20 per address" would cap the server at 20. Part 2's plan checks that the chosen proxy replaces a header
  the client sent rather than adding to it, or else takes the entry the proxy added, and that Compose keeps the proxy's
  address fixed across restarts.
- **Limits on what pictures cost** (the 16 MB limit alone does not bound memory). The session service reads each
  picture's width and height from its PNG header before passing it on, and refuses one over 16,000,000 pixels (the host
  process's own bound, `inputs.py:25`; part 4). Once pictures carry their full size (part 6), it also refuses one
  larger than the full size the share last named.
- **Waiting pictures.** Pictures wait to be written to the host process in slots, one per kind, so that one kind never
  pushes out another (part 4 has only the first):
  - **whole**: a newer whole picture takes the waiting one's place, except that a full-size one is replaced only by
    another full-size one;
  - **one per area** that the last `W` named (part 6): a newer picture of the same area takes its place, and a picture
    of an area the last `W` did not name is refused;
  - **the check strip** (part 6).

  When a halved whole picture arrives, the areas waiting from earlier frames (by their `frame`) are dropped, since it
  holds newer pixels of them; a full-size `P`, which names no frame, drops every waiting area (an area lost this way is
  sent again within 3 seconds, see "Sending less"). Slots are written in the order their pictures arrived. `W` names
  at most a fixed number of areas (part 6's spec sets it), so an account holds at most that many waiting pictures plus
  two. Each host process unpacks one picture at a time (`process.py:162-165`), so at most as many are unpacked at once
  as there are host processes, which admission bounds.
- **Counting** (review B7): the session service counts the bytes it receives and sends per connection and writes them
  to its log once a minute, with the pictures' count and the share's kind. Two more lines, with times to the
  millisecond and the account's id: **"share started"** when the first message of a generation arrives, which the
  share page sends as soon as the browser accepts the share (the player has chosen the window), before it takes a
  picture; and **"first values"** when it first passes on, after that, a view whose `status_bar` is not `null`
  (`host.py:226`). Each counting line gives the times its minute began and ended, so a minute can be placed against
  "share started". Pictures and their bytes are never written to a log or to disk, except kept pictures.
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
- **Folders.** `<data>` and `<data>/accounts/` belong to the server's user and let others pass through but not list
  them (`0711`); `<data>/kept/` is `0700`. While an account runs, its folder and every folder in it belong to its pool
  user and the server's group with the group passed on to new files (`2750`, set-group-id), and its files are `0640`.
- **The launcher** is a small program that alone may change user. It keeps which pool user it gave to which account;
  the session program names only accounts.
- **How the launcher gets its rights.** The container's entrypoint runs as root. It starts the launcher as root, with
  one end of a pipe pair, then starts Next.js and the session program as the server's user, giving the session program
  the other end. The launcher keeps only the capabilities it needs (`CAP_SETUID`, `CAP_SETGID`, `CAP_CHOWN`,
  `CAP_FOWNER`, `CAP_KILL`, and for walking folders a pool user closed, `CAP_DAC_OVERRIDE` and `CAP_DAC_READ_SEARCH`)
  and drops the rest at its start. When the launcher or the session program ends, the entrypoint ends the other and the
  container stops, so the container's restart policy starts both again and the launcher's own start cleans up.
  - **A pool user cannot use it.** The launcher's file is `0750 root:<the server's group>`, so a pool user cannot run
    it (and would gain nothing if it could: the rights come from being started as root). Its pipe is held only by the
    session program, and no host process inherits it (below).
  - **What part 3's plan must check, not assume**: that the image's entrypoint runs as root while both programs run as
    the server's user; that the container's capability set holds the ones listed (Docker's default set is believed to,
    but that is not checked here) and that `no-new-privileges` does not get in the way; and that a pool user can neither
    run the launcher's file nor open its pipe through `/proc`.
- **What the launcher does**, asked by the session program over its pipe, and nothing else:
  - **start** an account: refused for an account it already runs, and for an id that is not a well-formed account id.
    It picks a free pool user itself, one that runs nothing and owns nothing outside account folders. It walks the
    account's folder (below), giving it to that user as "Folders" says, then starts `leafpeek host-process` for it as
    that user with no supplementary groups, no inherited descriptors except its three pipes, the environment it was
    given plus `HOME` and `TMPDIR` set to `home/` and `tmp/` inside the account's folder, `umask 027`, and a memory
    limit on the whole tree. It starts no other program.
  - **end** an account (refused for one it did not start): ends every process of its pool user and waits until none
    is left; deletes the folder's `tmp/` and `home/` (nothing a player keeps is there: see "Kept between visits") and
    everything the pool user owns outside account folders (in `/tmp`,
    `/var/tmp`, `/dev/shm`, and its shared memory, semaphores and message queues); walks the folder back to the
    server's user; frees the pool user.
  - at its own start: ends every pool user's processes and does end's cleaning for each (a crash part way).
- **Walking a folder** never follows a link and never leaves the folder. It opens each folder without following links
  and works relative to it (in Python, `os.fwalk` with `os.chown(…, dir_fd=…, follow_symlinks=False)`). It removes
  every symbolic link, special file (pipe, socket, device) and file with more than one name that it meets, with an
  `ALERT` line for each. It runs only while no process of the folder's pool user runs (before the host process starts,
  or after all have ended), so nobody but the server's own user can change a path during the walk; walking by open
  folder is the second defence.
- **Folders a pool user closed.** A pool user can set a folder it owns to `0000`, or make it read-only, so that its
  owner-to-be could neither list it nor remove a link in it. The walk must still enter and clean it: with
  `CAP_DAC_OVERRIDE` and `CAP_DAC_READ_SEARCH` it opens such a folder as root would; without them it first gives the
  folder a mode it can use (`0700`), by name inside its open parent after a no-follow check that the name is a folder,
  which is safe because no process of the pool user runs. Part 3's plan checks which way the container allows.
- **What part 3's plan must check, not assume**, on the container's kernel and file system: that `O_NOFOLLOW` and
  no-follow ownership changes behave as above; that a set-group-id folder passes its group to new files and folders;
  whether `fs.protected_hardlinks` stops a pool user making a second name for another user's file; and every place a
  pool user can write in the image, each covered by end's cleaning. If the container lets the launcher make a mount
  namespace, a private `/tmp` and `/dev/shm` per host process may replace cleaning them.
- **The memory limit on the tree**: a control group per pool user if the container lets the launcher make one; if not,
  a limit per process (`RLIMIT_AS`) with a limit on the pool user's process count (`RLIMIT_NPROC`, which counts that
  user's processes, so the tree). Part 3's plan checks which the container allows. What happens differs, and the
  launcher and session service handle each:
  - **A control group**: when the tree goes over, the kernel ends a process in it, and which one is the kernel's choice.
    The launcher sets the group to end all its processes together (`memory.oom.group`, which part 3's plan checks), and
    reports the end; the session service treats it as a host process that ended on its own (started again once).
  - **`RLIMIT_AS`**: nothing is ended by the kernel. An allocation over the limit fails in the process that asked: a
    plugin gets a `MemoryError` and may go on or end; the host process likewise. The tree can then hold up to the limit
    times the process count, which is what `RLIMIT_NPROC` bounds. The host process's limit must leave room for a
    picture of 16,000,000 pixels (criterion 50 measures what it uses).
- **Kept pictures are outside the account's folder**, in `<data>/kept/<id>/`, owned by the server's user, so no
  host process can reach or rename them (the host process never writes there anyway).
- **Logs while running**: Next.js reads `logs/` of a folder a pool user owns, as a member of the server's group. The
  set-group-id folders and `umask 027` make every log file the host process opens, also after a rotation
  (`logs.py:177`), readable by the server's group and by no other pool user. A host process can make its own logs
  unreadable; that hides only its own player's logs.
- **Network**: host processes need none (no shipped plugin opens a connection: no `socket`, `urllib` or `http` in
  `leafpeek/plugins/`). Part 3 denies it, by a network namespace with only loopback made by the launcher, or by firewall
  rules on the pool users' ids at the container's start. Both need a right Docker does not give by default
  (`CAP_SYS_ADMIN` or `CAP_NET_ADMIN`); part 3's plan checks which works. If neither does, the plan says so and the
  risk is written in `docs/server.md`, for the owner to accept, before part 3 is built. The channel from Next.js is
  closed to host processes either way.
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
  most one new picture every 500 ms, never starting one before the last was sent; while Chrome gives it no new frame
  for a second, it sends "again" with no picture, and the session service sends `R`. That is today's rule: the worker
  compares no pixels (`browser_share.html:68-72`, where `changed` means only that Chrome gave a new frame). Sending less,
  and skipping areas whose pixels did not change, is part 6 (below).
- **The check step** replaces the player-facing job of `leafpeek browser-check`: after the window is chosen, the page
  shows from the live view whether the status bar is found, the values read, the map name, and pictures a second, as the
  mockup shows. "Start" turns the share from checking to running the player's plugins. Both steps use the same host
  process, started with `--checking`: it starts **no plugin**, whatever their saved `started` says, until it gets `S`.
  A `turn` while checking changes the saved setting and starts nothing; `S` starts the plugins whose saved `started` is
  on. Holding back `turn` messages would not do this, since saved plugins start on their own (`plugins.py:552`). A
  share that joins a running host process skips this step (see "The gate").
- **"LeafPeek cannot see the game"** (part A's request): while the view's `status_bar` stays `null` for 5 seconds
  during a share, every page shows that sentence and what to share instead. A `share` other than `window` shows part
  A's notices.
- **Other browsers** without `MediaStreamTrackProcessor` or `getDisplayMedia` are told the share needs Chrome or Edge on
  a computer. No page-thread fallback on the server: it falls to one picture a second behind the game (fact 2).
- **The share ends** when the browser stops it, the window closes, the page closes, or the player presses Stop. The
  pages say which, as the mockup's "Sharing stopped" banner shows.

### Sending less (part 6)

The epic designed this for the capture agent (`docs/design.md:549-561`). The server needs it first.

- **Where the logic lives** (review S11): choosing areas, rebuilding a picture from areas, and when to ask for a whole
  picture are in the engine and `leafpeek/frames`, not in the host-process command, so milestone 4's capture agent reuses
  them.
- **One system of positions** (review B4): every area and every whole picture is described in pixels of the shared
  picture at its full size, with that full size sent beside it. A halved picture says it is halved and where its blocks
  start, in full-size pixels; it is never taken for a change of window size. The host process checks each as the
  message table says (review S6).
- **What the host asks for** (`W`): whether the interface is doubled (`doubled`), the engine's last block start
  (`start`) and the status bar's place as `_spread` takes it (`bar`: top and left in the halved picture, the one value
  not in full-size pixels); the areas of the panels it found, plus a margin, on the block grid, each with a name and how
  often it may be sent (`areas`); a whole picture at full size now (`whole`: at the start, after a size change, when a
  panel is lost, when reading fails, when `stream_lost` ended, after a disagreement on the check strip); the interval
  between halved whole pictures (`whole_every`, 5 seconds); the check strip and its interval (`check`, `check_every`,
  below); and whether to halve at all (`halve`). The share kit sends only what was asked, and sends a full-size whole
  picture on its own when the window's size changes. Panels that open later (the inventory, a shop, a description) are
  found in the next whole picture, so they are noticed up to one interval late (`docs/design.md:549-561`).
- **The bottom strip is narrowed** to the rows and columns the readers use there: the status bar's panel and the place
  of the gain messages, as two areas, not the whole width of the bottom 220 rows that fact 3 measured.
- **The browser halves, by the engine's rule where it can, and is checked where it cannot** (decision 1). For each
  picture the share kit:
  1. applies `_scale`'s test exactly (same rows, columns, 95% and darkness rule). When it passes, the start is (0, 0),
     and the kit halves a picture (whole or area) only if every 2 × 2 block in it repeats exactly, so that taking a
     block's top-left pixel and averaging the block give the same pixel; otherwise it sends that picture full size. On
     such frames the engine's readers take pixels while `interface()` averages (Problem); halving must not pick one.
     The item `2026-12-20-the-engine-s-two-halved-pictures-agree-readers-and-interface-take-the-same-pixels-when-the-interface-is`
     decides that, and its answer may change this rule. The game's world beside the status bar is not doubled
     (`analysis.py:68`), so a whole picture of such a frame is likely to go full size, and such shares cost more;
  2. otherwise measures `_spread` at each of the four starts around `W`'s `bar`, by `_spread`'s rows, columns and cut
     (`analysis.py:77-85`), in whole numbers (the sum of `|4x − (a + b + c + d)|`, which orders the starts as the mean
     does when they cover the same pixels), and takes the least, the earlier in `STARTS` order on a tie;
  3. averages each 2 × 2 block per channel as `(a + b + c + d + 2) >> 2`, which equals `INTER_AREA` (`_halved`;
     rounding down does not), on the pixels it would otherwise encode (the same `drawImage` of the frame, in sRGB),
     cutting the edges as `_halved` does (the rows and columns before the start, and an odd last one); whole pictures
     and areas are halved on the same block grid, and areas start and end on it;
  4. halves an area only on the start of the last whole picture it sent, and a full-size `P` has none. So when the
     start it takes differs from the last `H`'s, or the last whole picture was a `P`, it first sends a halved whole
     picture `H` on the new start, then the areas. If step 1 does not let it halve that whole picture, it sends the
     areas unhalved until it can. Each change of start costs one halved whole picture; part 6's plan measures how often
     the start changes on the owner's shares.

  A start named once by the host would go stale when the picture moves by a row, and the status bar would still be
  found, so nothing would say reading had failed; so the kit chooses per picture.
- **Where the kit and the engine can differ, and how it is caught.** The kit cannot search for the status bar (the
  template search stays in the engine), so it cannot drop the starts where the bar is not found, as `_doubled` does
  (`analysis.py:98-102`), and it uses the bar's place from an earlier picture. A floating-point near tie could also
  order two starts differently. So:
  - `W` asks for a **check strip** every 30 seconds and whenever reading fails: the full-size pixels both of the
    engine's tests need, that is `_scale`'s bottom 48 rows in the middle 1580 columns (`analysis.py:62-70`), and the
    status bar plus the 60 × 1120 pixels `_spread` measures, beginning on an even row and column so that a start found
    in it is the picture's. The kit sends it as an unhalved `A` with `chosen`, the start it chose for that same frame
    (none when it sent the frame full size).
  - The host process decides on the strip as the engine's whole path decides on a whole picture
    (`analysis.py:173-184`): `_scale`'s test first (taking the height and evenness rules from `full`), then the status
    bar at normal size, then `_doubled`. It is a **disagreement** when that decision's start differs from `chosen`, and
    also when it finds none (`_doubled` returns `None`, for example when the status bar has moved outside the strip).
  - On a disagreement, `W` sets `halve` off and asks for a full-size whole picture; the kit sends full-size pictures for
    the rest of the share, and the operator's log says so. The engine reads that whole picture by its own path, and
    its result, not the strip's, sets `doubled`, `start` and `bar` in `W`. Part 6's plan may decide when to try halving
    again, only after a full-size whole picture read by the engine's path agrees with the kit's choice.
  - Reading that fails also brings a full-size whole picture, from which the engine finds its own start and `W` names
    `bar` again.
- **Skipping areas that did not change** (new: nothing does this today; today's `again` means only that Chrome gave no
  new frame, see "The share page"):
  - The kit keeps, for each area `W` names, the pixels of the newest frame it sent for it, in an `A` or inside an `H`
    (its baseline). It sends nothing for an area whose pixels in this frame, as it would send them, equal the baseline:
    no picture and no mark.
  - It sends in the order of the frames, except that a halved whole picture may arrive after areas of later frames
    (it takes longer to encode). Every `H` and `A` carries its `frame`, and the host process keeps, for each area, the
    pixels of the newest frame it got: an `H` that arrives after an area's last send, but comes from an earlier frame,
    leaves the area's newer pixels on top in the rebuilt picture. So the host holds what the kit's baseline holds.
  - Every area is sent again at least every 3 seconds even if it did not change, because a message can be lost on the
    way (a waiting slot taken by a newer picture; `PushInput`'s 4 waiting pictures, `inputs.py:23`, `199-203`) and the
    kit would otherwise never learn it.
  - `PushInput.next` reports `stream_lost` after 3 seconds without a picture (`LOST`, `inputs.py:24`, `211-216`). While
    Chrome gives frames but nothing changed and no whole picture is due, the kit sends nothing; so it sends "again" (and
    the session service `R`) whenever a second passes in which it sent nothing, as today's worker does while Chrome
    gives no frame.
  - Every baseline resets, so the next frame sends every area, when `W`'s areas, the start or `halve` change, and when
    a new share generation starts.
  - `W` may set how often each area may be sent (for example the minimap once a second).
- **What the host process does with a halved picture.** It rebuilds a full-size picture by repeating each pixel 2 × 2
  from the start (the cut edges copied from their neighbours), and hands the engine that picture with "doubled, blocks
  start at (row, column)". The engine then skips its own search (`analysis.py:173-184`) and takes the halved pixels it
  was sent as the interface, with `Frame.start` set to the start. So every `ReadArea` stays in full-size pixels with its
  scale and start (`analysis.py:205`), the view and the overlay get full-size places as today, and every caller of
  `interface()` (listed under Problem) keeps working: averaging an exact 2 × 2 repeat from the start gives back the
  halved pixels unchanged (`analysis.py:134`), so nothing is halved twice. The cost is one full-size array per picture,
  as whole pictures cost today. After a full-size `P`, with unhalved areas, the engine is told nothing and finds its own
  start, as today.
- **Reading an area picture**: the host process keeps the rebuilt full-size picture (the last whole picture with every
  area received since laid on it, the newest frame on top) and hands the engine that picture with the areas that
  brought new pixels. The engine reads the panels whose last known place those areas cover; panels outside them keep
  their last values and are not taken as lost. `R` hands the last observation again: the same pixels and the same
  areas, marked `again`. The rate item's later design (its spec, "For a later item: area pictures", D5) is the start
  for this.
- **The reading rate** (`per_second`) counts every observation that has pixels today, `again` ones included
  (`leafpeek/engine/loop.py:284-285`, `leafpeek/engine/reading_status.py:36-45`). With areas it counts whole pictures
  and areas that hold the status bar; a skipped area is no observation, so it does not count; an `R` counts as `again`
  counts today.
- **When the interface changes size** (UI Size, or the window): a halved picture of an interface at normal size has no
  readable status bar, reading fails, and the host asks for a full-size whole picture, from which `W` is sent again.
- **Part 6's plan starts by measuring**, before anything is built, on the owner's two kept shares (fact 1, read only):
  how often each area is unchanged from one frame to the next, how many frames pass `_scale`'s test, and the sizes of
  the halved pictures and areas as Chrome's own encoder writes them. Criterion 41 stays the gate.
- **The estimate, honestly**, at double size with the status bar, the inventory, a shop and the minimap open (goal 3),
  from OpenCV's sizes (fact 3), before skipping unchanged areas and narrowing the bottom strip:

  | What | How often | Megabits per second |
  |---|---|---|
  | halved whole picture | every 5 seconds | about 2 |
  | halved bottom strip (status bar, gain messages) | twice a second | 2 to 4 |
  | inventory, shop and minimap areas, halved | twice a second | about 4.5 to 6 |
  | check strip, full size | every 30 seconds | under 0.2 |
  | **in all** | | **about 9 to 12** |

  The panels' row assumes they cover about a quarter of the halved picture and cost what its average pixel costs; both
  are assumptions part 6's plan measures. With only the status bar open the total is 4 to 6. So with those panels open
  the estimate misses 5 by about two times. Skipping unchanged areas saves most on panels the player is not using; the
  gain messages, the minimap's dots and a pointer moving over a panel change often, so how much it saves is not known
  until part 6's plan measures it (criterion 41).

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
- **Opening a log follows no link.** A pool user can put a link where a log should be, pointing at another account's
  files or the server's secrets, and Next.js could read both. So Next.js opens from the account's folder one name at a
  time, each without following a link (`O_NOFOLLOW`, with `O_DIRECTORY` for `logs` and `logs/plugins`, and `O_NONBLOCK`
  so a named pipe cannot block it), and reads only a regular file with one name (`fstat` after opening). Anything else
  is left out of `/logs` and answers 404. Node has no call that opens a name inside an open folder; part 8's plan checks
  a way (for example `/proc/self/fd/<folder>/<name>` on Linux) and that `O_NOFOLLOW` holds on the container's file
  system.
- **No operator details in a player's logs** (comment of 2026-12-08): the host process writes its "started" line
  without Python's version and the system's details (`leafpeek/host/logs.py:61-66`), which go to standard error, the
  operator's log, instead. Paths inside the installed `leafpeek` package are written from `leafpeek/` on. Plugins'
  own lines are theirs, as on a player's computer.

### The server's pages and the pages item

The web redesign's item for the server's pages (`2026-12-15-the-server-s-pages-…`) is already blocked by this item.

- **This item builds each page working**: what it shows, what it sends and its states, from the library's existing
  components, with no look of its own. Sign-in: part 2. Share, with the check step and the share's notices: part 4.
  Account, `/settings` and `/logs`: part 8. Kept pictures and consent: part 9.
- **The pages item gives each page the mockups' look** afterwards, without changing what it does, and may start on a
  page once the part that builds it is done. No part here waits for it.

### Kept between visits

- Everything the host process writes is in the account's folder: `settings/`, `plugin-data/`, `logs/`, `items/`
  (`leafpeek/host/host.py:80-107`). Which plugins are on is the `started` setting of each plugin's file, so plugin
  choices are kept with no new storage.
- **Not kept**: `home/` and `tmp/` in the account's folder (the host process's `HOME` and `TMPDIR`) are emptied each
  time the host process ends (the launcher's end), so a plugin keeps nothing there between visits. Plugins keep their
  data in `plugin-data/`.
- **Learned items.** `leafpeek host-process` names no folder of learned items and has no option for it
  (`docs/design.md`, line 883), and a browser's pictures teach nothing. So a server player's inventory names only the
  items that ship with LeafPeek. The learn-by-pointing item decides where a player's near copies go; when it does, the
  account's folder holds them and account deletion removes them with the folder.
- **Upgrades** (review S9): to upgrade, the operator stops the server; the session program stops as "Starting and
  stopping" says (plugins save; nothing is left after 10 seconds); the migration step runs when the new version starts;
  players share again. Plugin data and settings written by an older LeafPeek are read by a newer one as on a player's
  computer, by the same code. `docs/server.md` says so, and that interfaces are 0.x (design 1.3).
- **Disk** (review S7): once an hour the server measures each account folder; above 500 MB (setting) it writes an
  `ALERT` line for the operator and shows the player a notice. It deletes nothing of a plugin's data.

### Kept pictures (part 9)

As the epic designed them (off by default; consent text names other players' names and chat, who can see them, what
for, and for how long; 30 days; 50 a day; owner's decisions of 2026-12-05), with these changes:

- **Who decides.** The host process proposes; the session service keeps. With keeping on (`K` in, `on` or `off`), the
  host process sends an out `K` with a PNG and its reason when reading has failed for 5 seconds, at most one a minute for
  the same failure (`leafpeek/host/diagnostics.py:24`). **Keep this moment** sends `K` `now`, and the host process
  answers with the picture it read last. The session service checks the consent, the limits and the disk, writes the
  file into `<data>/kept/<id>/`, and adds its row. So limits live in one place, and the host process cannot write there
  (decision 4).
- **Limits** (review S7): 50 a day, at most 200 per account in all (about 1 GB at the sizes measured), and none while
  the data folder's disk has less than 10 GB free (each an operator's setting). At a limit, the player sees which one,
  and the operator's log a warning. "Keep this moment" keeps only a picture the host process read from this account's
  share, never an upload of the player's choosing.
- **Time limit** (review S3): an hourly sweep, and one at start, deletes files and rows whose `taken_at` (the server's
  time when the row was written) is over 30 days old. Tested with the clock moved forward.
- **With area pictures** (part 6), the picture kept is the one the host process handed the engine last: the last whole
  picture rebuilt with the newest areas on it, so it shows what was read; a halved one is kept as the host process
  rebuilt it. Whichever of parts 6 and 9 is built second makes this hold.

### For operators

- **Settings** are environment variables, listed with defaults in `server/.env.example`: the database, the sign-in
  secrets, the server's public address, the proxy's address or subnet (fixed in the Compose file), the data folder, most
  players at once (20, at most the pool's size), the message, picture and connection limits above, the idle-share
  time, kept-picture limits, the folder-size warning, extra plugin folders, the host process's memory limit, the privacy notice's file, and
  `NEXT_TELEMETRY_DISABLED=1` (set in the image too, review S5).
- **A full server** refuses: when the most players at once already have a host process (those in their 60-second grace
  count, review B5), a new share gets "The server is full" and no host process starts.
- **Ending idle shares**: a share whose view has had no status bar for 15 minutes (setting; 0 turns it off) is ended
  with "Sharing ended: LeafPeek could not see the game for 15 minutes", which frees its place.
- **Privacy notice** (review S8): the sign-in page links `/privacy`. With no file set, it shows LeafPeek's own text,
  made from the settings: what is stored (Discord id, name and picture; settings; plugin data; logs; kept pictures only
  with consent), that shared pictures are read in memory and dropped, how long kept pictures and backups last, and how
  to delete the account. With a file set, it shows that file. The public server's own notice is the owner's (public
  server item).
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
`README.md` (the recommended way to use LeafPeek); and a new `docs/server.md` (part 10).

### Answers to the review of 2026-12-05 deferred with these parts

The review's text is in the epic's session; its findings are summarised in the epic's comment of 2026-12-05.

| Finding | Answer |
|---|---|
| B3, upload depends on the interface size | Measured again with browser pictures (facts 1 and 3). Goal 3 names double size, the panels open and Chrome's encoder; decision 1 halves in the browser; part 6 measures both sizes (criterion 41). |
| B4, one system of positions | "Sending less": full-size pixels always, the full size sent beside, halving and its start said, never a size change (criteria 38 and 39). |
| S1, criterion 6 cannot fail | Criterion 50 has pass marks: pictures read per second and a memory ceiling, with the sending-less mix. |
| S2, criterion 2 checked by eye | Criterion 24 starts the clock at "share started" and reads both times from the server's log; criterion 40 adds a slow upload. |
| S3, the kept pictures' time limit | Hourly sweep and one at start; `taken_at` is the row's; tested with a moved clock (criterion 48). |
| S4, criterion 10 two ways | No plugin page exists to check (part B); criterion 29 checks that the built pages have no `iframe` and that a page request never reaches a host process. |
| S6, host process isolation | The message table's checks and picture limits are designed here; isolation is decision 4 (criteria 16 to 21, and 30). |
| S7, disk limits | Per account and per disk limits for kept pictures (criterion 48); folder-size warning (criterion 47). |
| S8, privacy | Discord `identify` only (criterion 12); `/privacy` from the start (criterion 49); backups (above). |
| S9, upgrades | "Kept between visits", upgrades (criterion 37); account deletion stops the host first and survives a crash (criterion 45). |
| S10, part order | Parts below; each has criteria; documents change with each part. |
| S11, overlap with milestone 4 | Area logic in the engine and `leafpeek/frames`; two images, one shared stage. |
| Later-part list | Byte, message, picture and connection limits (criterion 33); halving (decision 1); learner and areas (it learns nothing from a browser); two programs (decision 2); time zone (criteria 2 and 23); logs never hold pictures (criterion 36). |

## Acceptance criteria

Each is checked as written, by a test unless a person is named. The part that meets it is in brackets.

**The host process** [part 1]

1. `R` hands the last picture to `PushInput.submit` with `again=True`: a Python test sends `P` and waits until the
   engine has taken it, then sends `R` three times, waiting each time until the engine has taken the observation; the
   engine sees one new observation and three marked `again`. `R` before any picture, and `R` with content, are answered
   with `E` naming `R`, and the process goes on.
2. With `TZ=Asia/Tokyo`, a host process's Progression Tracker writes its session's `started` with `+09:00`.
3. A host process's `logs/core.log` has no Python version and no system details; its standard error has both. A
   traceback's path inside the `leafpeek` package starts at `leafpeek/`.
4. A host process started with `--checking`, for a folder where a test plugin's saved `started` is on, reads pictures
   and starts no plugin process (none is running, its log has no "started" line), also after a `turn` on; after `S`
   with an `ask`, that plugin starts and the `S` is answered `D` with that `ask` and `taken: true`. A second `S`, and an
   `S` to a process started without `--checking`, are answered with `E` naming `S` and carrying its `ask`, and nothing
   else changes.
5. An asked `M` holding a click on a known plugin is answered `D` with its `ask` and `taken: true`; one on an unknown
   plugin, `D` with `taken: false` and the host's reason; an envelope whose `ask` is not a whole number, or that has
   another key, is answered with `E` naming `M`. A plain `M` behaves as today.
6. Each failure the message table lists for `R`, `M` and `S` is answered with `E` naming the kind, and carrying the
   `ask` when the message had one, and the process reads the next message; a length of 0, a message cut short and an
   unknown kind still end it with code 2.
7. `docs/displays.md`'s message table lists `R`, `S`, the asked `M`, `D` and `E`'s `about`, and `--browser` and
   `--checking` say what a server sends.

**The skeleton** [part 2]

8. `npm test` at the root runs the server's plain tests and its type check with the other workspaces; `npm run test:server`
   builds the server and runs its database and browser tests, and passes before each merge that touches `server/` or its
   packages; `web/next-check` is gone and `npm run check:next` builds the server. (Changed on 2026-12-22 by part 2's second
   spec review: `npm test` stays quick and needs only Node.)
9. A Playwright test signs in through a test sign-in provider that only the test configuration turns on (never in
   `.env.example`), sees the account's name, signs out, and is signed out on a second tab too.
10. A WebSocket opening request without a sign-in, with an expired one, or with an `Origin` of another site is refused
    (no upgrade); with a sign-in and the server's own `Origin` it opens.
11. With two WebSockets open on one sign-in session and a third on another session of the same account: signing out
    closes the first two within 5 seconds and leaves the third open; signing out everywhere then closes the third; with
    the clock moved past a session's expiry, its open WebSocket is closed within 5 seconds, and a renewed session's is
    not.
12. The Discord provider asks for the `identify` scope only (a test of the configuration).
13. Two migration steps started at once on an empty database apply each numbered file once; a program started on a
    database one number behind exits with a message and serves nothing.
14. `docker compose up` with a filled `.env` starts the proxy, the server and Postgres; `https://<domain>/` answers;
    the image has `NEXT_TELEMETRY_DISABLED=1`.
15. In the container, a process running as a user other than the server's cannot use the channel from Next.js: its
    attempt to sign a session out through it fails, and the session stays signed in.

**The launcher and the pool of host users** [part 3]

16. In the container, with host processes started through the launcher for two accounts: they run as two different
    pool users, neither the server's user nor root, with no supplementary groups and no open descriptors but their
    three pipes. A test plugin in A's host process tries to read B's `settings/core.yaml`, anything in `<data>/kept/`,
    the session program's environment (`/proc/<pid>/environ`) and the image's server files that hold secrets: each is
    refused.
17. The launcher refuses another program, a malformed account id, a second start for an account it runs, and an end
    for an account it did not start; the session program cannot name a pool user. A pool user cannot run the launcher's
    file (refused for lack of permission) and cannot open the launcher's or the session program's pipe through `/proc`.
    **Memory**, by the mechanism part 3's plan chose: with a control group, a test plugin that allocates past the limit
    ends the whole tree, and the launcher reports the end to the session program; with `RLIMIT_AS`, that plugin gets a
    `MemoryError` (its log says so), the host process goes on reading pictures, and no process of the tree holds more
    than the limit. After end, no process of the pool user is left (a plugin that started a child of its own included)
    and the folder belongs to the server's user again.
18. **Hostile links.** A test plugin leaves in its account's folder a symbolic link to `<data>/kept/`, one to a file of
    the server's user, a folder replaced by a link to another account's folder, a named pipe, a second name for one of
    its own files, a folder set to `0000` holding a link, and a read-only folder holding a link. After end, none of the
    links, the pipe or the second name is in the folder, each has an `ALERT` line, both closed folders belong to the
    server's user, and no file outside the folder changed owner. A test that pauses the walk (a test hook) and swaps a
    folder for a link meanwhile also changes the owner of nothing outside the folder.
19. **Leftovers.** With a pool of one user given to two accounts in turn: what the first account's test plugin wrote in
    `/tmp`, `/var/tmp`, `/dev/shm`, its `TMPDIR` and its `HOME`, and a shared-memory segment it made, are gone before the
    second starts (the first account's `home/` and `tmp/` are empty), and the second's `TMPDIR` and `HOME` are inside its
    own folder.
20. While a host process runs, a process running as the server's user reads its `logs/core.log` and a log file the host
    process made after a rotation; a process running as another pool user cannot.
21. In the container, a test plugin in a host process cannot open a TCP connection to Postgres or to an address outside
    the container. Part 3's plan may replace this one criterion by a risk written in `docs/server.md`, with the reason,
    only if it shows that neither way in "Keeping accounts apart" works.

**Sharing and the plugin pages** [part 4]

22. A Playwright test signs in, shares a made-up window built from generated pictures (design 14.5: no recorded frames
    in the repository), presses Start, and sees the Progression Tracker's page show the level drawn in those pictures.
23. The share page sends the browser's name, the share's kind and its time zone before the first picture; a test with a
    fake `getDisplayMedia` returning `displaySurface: "monitor"` gets part A's notice on the pages. With the time zone
    `Asia/Tokyo` the host process gets `TZ=Asia/Tokyo`; with one the container does not know, `TZ=UTC`.
24. **Live, by the owner** on the owner's Mac, game at 2560 × 1440, double size, signed in on a local server: the
    server's log line "first values" comes at most 10 seconds after "share started" (written when the browser accepted
    the share); then, for 3 kills recorded on screen with the page beside the game, the page's EXP changes within 2
    seconds of the game's bar (frame count).
25. Two accounts share at once, each from generated pictures of a different level: each sees only its own level. A test
    sends, on account A's connection, messages naming B's plugin, B's account id, a share number and a process number:
    B's host process receives nothing.
26. With most players at once set to 2 and two accounts sharing (one stopped less than 60 seconds ago), a third gets
    "The server is full" and no third host process exists.
27. **Replacement.** Replacing a share that is checking: the second page shows the check step; an `S` sent on the first
    tab's connection is refused, and the test plugin saved on starts only on the second page's Start. Replacing a share
    that is running: the first page shows "replaced"; the second shows the plugins running and no Start; one host
    process exists and its plugin processes keep their process ids; the view follows the second tab's pictures.
    Pictures, `again`, `B`, `S` and keep requests then sent on the first tab's connection are refused, and the host
    process receives none of them (it counts what it gets).
28. A host process killed by a test while running is started again once, receives `S` before any picture, and its
    plugins run again without a new Start; killed while checking, it starts again checking. Killed again within 10
    minutes, the page shows "LeafPeek stopped working for this share".
29. The built server's pages contain no `iframe` (a test searches the build's HTML and the page sources). A page request
    (`G`) sent on the WebSocket is refused by the rights table, and the host process receives no `G`. While the view's
    `status_bar` is `null` for 5 seconds during a share, every page shows "LeafPeek cannot see the game".
30. A picture whose PNG header names more than 16,000,000 pixels is refused with a reason and never reaches the host
    process. A test sends 50 whole pictures faster than its host process reads them: the session service never holds
    more than one waiting whole picture for that account. On the share page, with a test plugin saved on, the check
    step starts no plugin until Start.
31. **Answers.** On the server's `Connection`, a click on a known plugin resolves taken; one on an unknown plugin resolves
    refused with the host process's reason; one over a limit, or a Start from an older generation, resolves refused
    with the session service's reason; one sent while the host process is stopped by a test resolves refused within 6
    seconds. A Start resolves taken only after the host process's `D`: with a test host process that holds back its
    answer to `S`, the session service still counts the account as checking (a second page joining it shows the check
    step) until the `D` arrives; with one that answers `S` with an `E`, the Start resolves refused with its reason and
    the account stays checking. The browser's name and kind of share (`B`) get an answer the same way.
32. **Views.** With a test plugin that changes its view every 50 ms, a page receives at most 5 views a second; with a view
    over 300,000 bytes, at most 1 a second; with a view that does not change, none after the first; no view sent has a
    `data` field.

**Limits, the record of shares and stopping** [part 5]

33. **Limits.** A WebSocket message over 16 MB, the 11th picture in a second, the 21st display message in a second, a
    6th connection of one account and a 21st from one address are each refused with a reason; a connection that keeps
    over a limit for 10 seconds is closed. Through the reverse proxy, two clients with different addresses are counted
    apart, two addresses in one IPv6 /64 together, and an `X-Forwarded-For` a client sends itself is not believed. A
    connection that reaches the session program from an address other than the proxy's, carrying `X-Forwarded-For`, is
    counted by its socket's address and writes an `ALERT` line.
34. **Idle shares.** With the idle time set to its least and a share whose pictures show no status bar, the share is
    ended with the idle sentence, its record says idle, and a new share of another account is admitted in its place;
    with the setting at 0, it is not ended.
35. **The record of shares and ending from the server.** Each way a share ends (stopped, replaced, closed, idle, ended by
    the server, crashed) is caused by a test and leaves a row with that reason and both times. Ending a share through
    the channel from Next.js shows its reason on every page of the account within 5 seconds and stops the share.
36. **Counting.** With a share running for a little over a minute (the clock moved in the test), the log has a counting
    line per connection with bytes, pictures, the share's kind and the times its minute began and ended, and one "share
    started" line, written before the first picture arrives, and one "first values" line, with times. No log or file
    outside `<data>/kept/` contains a PNG's signature.
37. **Stopping for an upgrade.** With two host processes running, one with a test plugin that saves when asked to stop
    and one with a plugin that ignores stopping, stopping the session program saves the first plugin's data, and no
    process of either pool user is left 10 seconds later.

**Sending less** [part 6]

38. Python tests: an area outside the full size it names, or off the block grid of a halved share, is refused with `E`;
    each other failure the message table lists for `H` and `A` (a malformed head, a PNG of another size than it claims,
    a halved picture not half its full size, a start other than 0 or 1, an area before any whole picture, an area of
    another full size, an area `W` did not name, an area with a start after a `P`) is answered with `E` naming its kind
    and the process goes on; `R` after a halved picture or an area hands it again marked `again`; a halved whole picture
    is never taken as a window size change (the view's `picture` keeps the full size); panels outside the areas keep
    their values; `W` asks for a whole picture at the start, after a size change, after a panel is lost and when reading
    fails. The session service refuses a picture larger than the full size the share last named, and a test sending
    many areas, a halved whole picture and a check strip faster than the host process reads them sees each kind and
    each area keep its own waiting slot: no `H` or check strip is pushed out by an area.
39. **Halving is exact, and a difference is caught.** On generated doubled frames, including ones whose blocks start one
    row lower than the last and ones that pass `_scale`'s test, the share kit (run in Chrome by Playwright) and the
    engine choose the same start and give the same interface pixels; the engine fed the kit's halved picture with its
    start gives the same readings, the same `ReadArea`s (in full-size pixels) and the same `Frame.start` as when fed the
    full-size picture; and every `interface()` caller listed under Problem gets the same pixels both ways. On the frames
    whose start moved, the kit sends an `H` on the new start before their areas, and the host process answers no `E`
    to any of them. A frame that passes `_scale`'s test with a block that does not repeat exactly is sent full size,
    never halved. On a frame where the two choose differently (generated so that the least spread falls on a start
    where the status bar is not found, or, if part 6's plan shows none can be generated, the kit made to choose another
    start by a test option), and on a check strip in which `_doubled` finds nothing (the status bar moved out of it), the
    host process turns `halve` off and asks for a full-size whole picture, and from then on the readings equal the
    engine's on full-size pictures.
40. **A slow upload**: with the share page's upload held to 5 megabits per second, a Playwright test sharing generated
    2560 × 1440 double-size pictures, padded with noise outside the interface's panels so that each is at least 4.7 MB
    as PNG, sees "first values" in the server's log at most 10 seconds after "share started" (written when the fake
    share was accepted, before the first picture), and, after the first 30 seconds, a level change drawn in the pictures
    on the page within 2 seconds. Part 6's plan must check whether Chrome's own throttling holds back WebSocket messages;
    if not, the test limits the rate at a proxy of its own.
41. **Live, by the owner**, criterion 24's session lasting 10 minutes, with Chrome's own PNGs, at double size: the owner
    stands in a shop with the status bar, the inventory, the shop and the minimap open, and for the whole 10 minutes
    buys and sells, moving the pointer over the panels. The server's counting lines give the megabits per second
    received in every whole minute that begins at least 30 seconds after "share started". The same is then done at
    normal size. Both are written in `docs/server.md`. Double size passes at 5 or less in every such minute. If it does
    not, part 6 is not accepted: its report gives the numbers to the owner, who decides what comes next.
42. **Areas that did not change.** With the share kit in Chrome (Playwright) and a host process, on generated frames in
    which Chrome gives a new frame each time but only the inventory changes: no `A` is sent for the other areas except
    once every 3 seconds each; the kit sends "again" whenever a second passes with nothing sent, and in 30 seconds the
    engine never reports `stream_lost`; after `W` changes its areas, the start or `halve`, and after a new share
    generation, every area is sent with the next frame; an area `W` gives a rate of once a second is sent at most once a
    second; when a panel closes, its area is sent and `W` asks for a whole picture. In Python, an `H` whose `frame` is
    older than an area's last `A` leaves that area's pixels from the `A` in the rebuilt picture, and the reading rate
    does not count skipped areas.

**The development share on the share kit** [part 7]

43. `leafpeek/tools/browser_share.html` and `leafpeek/tools/browser_check.html` are gone; `leafpeek browser-share`
    serves a React page from `web/local-app`'s build; no source in `web/local-app` calls `getDisplayMedia` or
    `MediaStreamTrackProcessor` except through the share kit (a test searches the sources).
44. A Playwright test with a fake `getDisplayMedia` of generated double-size pictures shares through `browser-share`;
    `browser-app` reads the level, and `browser-share`'s log shows halved pictures and areas after the first whole one.
    `leafpeek browser-check --shared` still prints its reading of the same share.

**Kept between visits, settings and logs** [part 8]

45. A player starts and stops a tracker session, turns the Debugger off, signs out and in again: the session is listed
    and the Debugger is off. Deleting the account ends its host process first (a test sees its whole tree exit before
    the folder goes), removes its folders (checked on disk) and every row (checked in the database), and closes its
    pages. A test stops the server after the host process ended and before the folder was removed: meanwhile sign-in and
    WebSockets for that account are refused, and after the restart the folder and rows are gone.
46. `/logs` lists only the account's own logs; `/logs/../x`, `/logs/%2e%2e`, and another account's log name answer 404;
    `/logs/core` shows the last 500 lines and downloads the whole file, also while the host process runs as its pool
    user. With a running host process's test plugin making `logs/core.log` a symbolic link to another account's log,
    `logs/plugins` a link to another account's `logs/`, `logs/pipe.log` a named pipe, and `logs/two.log` a second name
    of another file: none is listed, each answers 404 within a second, and no other account's text is shown.
    `/settings/<owner>` opens that owner's settings.
47. With the folder-size warning at 1 MB and an account folder over it, the hourly measure (run by the test) writes an
    `ALERT` line and the account's pages show the notice; nothing in the folder is deleted.

**Kept pictures** [part 9]

48. Without consent, after a session with reading failures, `<data>/kept/<id>/` does not exist or is empty. With
    consent, a covered status bar for 5 seconds adds one picture to the list within 10 seconds; Keep this moment adds
    one; deleting one removes its file and row; turning consent off removes all; the 51st in a day, the 201st in all,
    and any with the disk under its floor are not kept and the page says why; with the clock moved 31 days ahead, the
    hourly sweep deletes them. Python tests: an in `K` `on` or `off` is answered `D` with its `ask`; an in `K` with
    another value or key, and `K` `now` before any picture, are answered with `E` naming `K` and carrying its `ask`; an
    out `K` answering `now` carries that `ask` and is a picture with a head whose PNG unpacks to the picture read last.

**For operators** [part 10]

49. `/privacy` with no file set names each thing stored that "For operators" lists, that shared pictures are dropped
    after reading, the kept pictures' 30 days and the backup advice, and how to delete the account; with a file set it
    shows that file; the sign-in page links it.
50. On the machine named in `docs/server.md`, a script feeds 20 host processes from browser pictures at the share's
    pace and mix (halved whole pictures and areas) for 10 minutes: every host process reads at least 95% of the
    pictures it is sent, each tree stays under the host memory limit, and the totals are written in `docs/server.md`.
51. **By the owner**: on a computer without the repository's development tools, following `docs/server.md` with `docker
    compose up` starts a server where Discord sign-in and criterion 24 work, reached at its HTTPS address.
52. `.venv/bin/pytest`, `npm test`, `leafpeek check-rules leafpeek/` and `tcw validate` pass. `docs/design.md`,
    `docs/displays.md`, `docs/compatibility.md` and `README.md` describe the server as built.

## Risks

- **Upload over real home connections.** The estimate with the inventory, a shop and the minimap open is about twice
  goal 3's 5 megabits per second, so part 6 is likely to miss it and the owner to be asked for the changed-parts
  follow-up. Skipping unchanged areas may close part of the gap; how much is measured first (part 6's plan). Shares
  whose frames pass `_scale`'s test send their whole pictures full size (halving step 1), which costs more again.
  Criterion 41 is measured on the owner's network; uploads vary. A share that cannot keep the pace lowers it
  on its own (the worker never starts a picture before the last was sent), so the risk is late values, not a broken
  share. Panels that open later are found up to 5 seconds late.
- **The first picture is full size.** At 5 megabits per second a 5 MB whole picture takes about 8 seconds, and goal
  1's 10 seconds count from the moment the player chose the window, so it is close. If criterion 40 fails on it, part
  6's plan may send the bottom strip at full size first (enough to find the status bar, its size and the block start)
  and the rest halved.
- **Halving that differs from the engine's** would change readings silently. Criterion 39 runs both on the same frames,
  the check strip catches a difference within 30 seconds, and the share kit's halving is reviewed by a person with the
  rest of the kit. Until a difference is caught, up to 30 seconds of readings may come from another start.
- **Areas the host process does not hold.** A skipped area is right only while the host holds what the kit last sent;
  a message lost on the way breaks that until the area's next send, at most 3 seconds later (criterion 42).
- **Chrome changes.** The share relies on `MediaStreamTrackProcessor` in a worker and on `displaySurface`; a Chrome
  change could stop it. The share page's check step shows it at once.
- **A browser on Windows sharing a window of another size than the game**, or a share shrunk by Chrome: part A's
  checks and notices; the readers read nothing rather than wrong values.
- **Untrusted pictures** reach OpenCV's PNG decoder in each host process. Pictures are checked for size first, by the
  session service and again by the host process (`inputs.py:28-34`); a pool user of its own limits what a broken
  decoder could reach.
- **The launcher** holds the right to change user and owner: a mistake in it reaches every account, and its walks are
  where links could turn its rights against the server. It is kept small, does only what "Keeping accounts apart"
  lists, and every change to it is reviewed by a person. Whether the container gives it what it needs (changing user
  and owner, a control group, a network namespace or firewall rules, a mount namespace) and how the kernel's link rules
  behave are for part 3's plan to check; the network may stay open (criterion 21).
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

The plan makes each part a child item, in this order. Each is built and tested on its own. "Blocked by" names the parts
and the items outside this one that must be done first.

1. **The host process for a server** (Python only). `R`; `--checking` and `S`; the asked `M`, `D` and the `ask` on
   `S`; `E`'s `about`; the player's logs without operator details; honouring `TZ`; `docs/displays.md`. Criteria 1 to 7.
   Blocked by nothing.
2. **The server's skeleton.** `server/` in the workspace; Next.js and the session program from one image; sign-in with
   Discord through Better Auth (if part 2's plan confirms it), and the sign-in page; Postgres, `pg` and the locked
   migration step; the session program's WebSocket that refuses what criterion 10 names and closes revoked sessions;
   the channel from Next.js; the container image, the Compose file with the reverse proxy at a fixed address,
   `.env.example`; `web/next-check` removed. Criteria 8 to 15. Adds dependencies (owner's review). Blocked by nothing
   now that decisions 2 and 3 are taken.
3. **The launcher and the pool of host users** (decision 4). The pool in the image; the entrypoint that starts the
   launcher as root; the folders' modes; the launcher's start, end and recovery, walking without following links
   (closed folders included), cleaning a pool user's leftovers; the memory limit on the tree; the network denied.
   Tested by starting host processes through the launcher directly, before any share exists. Criteria 16 to 21. Adds
   the launcher (person's review) and perhaps system packages (owner's review). Blocked by parts 1 and 2.
4. **Sharing and the plugin pages.** The share kit and the share page (whole pictures at two a second, again, the check
   step); the session service's host processes through the launcher, admission, replacement with generations and the
   gate, grace, restart once, answers, the size bound and the whole picture's waiting slot, views, the time zone's
   check; the library's pages over the WebSocket; "LeafPeek cannot see the game". Criteria 22 to 32. Blocked by part 3,
   the font-set item and plugin-architecture part A (the font-set item decides `B`'s fields together with part A).
   Works on a local network; part 6 makes it fit the internet.
5. **Limits, the record of shares and stopping.** The limits on messages, connections and addresses (with the proxy's
   `ALERT`); the idle end; the record of shares; ending a share from the server; counting and its log lines; stopping
   for an upgrade. Criteria 33 to 37. Blocked by part 4.
6. **Sending less.** Areas, whole pictures and halved pictures in the engine and `leafpeek/frames`; the host process's
   `H`, `A` and `W`, the rebuilt picture and the check strip; the session service's slot per area; the share kit
   halves, finds the start, skips unchanged areas and sends what is asked. Its plan starts with the measurements in
   "Sending less". Criteria 38 to 42. Blocked by part 4 for the share kit and the session service; **its Python half**
   (the engine, `leafpeek/frames` and the host process's messages, criterion 38 and the Python checks of 39 and 42)
   needs only part 1 and can be built beside parts 2 to 4. Not blocked by the item
   `2026-12-20-the-engine-s-two-halved-pictures-agree-readers-and-interface-take-the-same-pixels-when-the-interface-is`,
   whose answer may change step 1 of halving. A miss of criterion 41 stops it there and goes to the owner.
7. **The development share on the share kit.** browser-share's page rebuilt as a React page in `web/local-app` on the
   share kit; its protocol extended for halving, areas and `W`; browser-check's page removed. Criteria 43 and 44.
   Blocked by part 6 (the kit's halving and areas).
8. **Kept between visits, settings and logs.** Account folders, durable account deletion, the account page,
   `/settings` and `/logs` with logs opened without following links, the folder-size warning, upgrades written down.
   Criteria 45 to 47. Blocked by part 4.
9. **Kept pictures.** Consent, `K` both ways with its answers, the list, deleting, limits and sweeps. Criterion 48.
   Blocked by part 8 (account deletion removes kept pictures).
10. **For operators.** `docs/server.md` (running, settings, the pool and the launcher, backups, upgrades, duties,
    privacy), `/privacy` and its default notice, the 20-player measurement, the self-hosting check, the design
    documents. Criteria 49 to 52. Blocked by parts 5 to 9 (criterion 50 feeds halved pictures and areas; the documents
    describe every part).

Outside this item:

- **Plugin-architecture part C** (pairing and the overlay) can start after part 4, which gives it the WebSocket and the
  pages over it, and can finish only after part 8, which builds the `/settings` and `/logs` its Configure and Open logs
  open.
- **The server's pages item** gives each page its look after the part that builds it (see "The server's pages and the
  pages item"); nothing here waits for it.
- **The public server item** needs parts 9 and 10 (kept pictures; the privacy notice and `docs/server.md`) and the
  server's pages item.

## Decisions taken without the owner

The owner was away on 2026-12-20 and asked for the work to go on. The orchestrator put each question to two read-only
advisors, Codex and a separate reviewing agent, and weighed their arguments rather than counting them. The design above
is written to each choice; each paragraph says what changes if the owner chooses otherwise.

**1. How pictures fit in 5 megabits per second: the browser halves, and finds the block start itself for every
picture.** Halving in the browser is the only way that came near the goal (about 4 to 6 against 14 or more, with only
the status bar open; about 9 to 12 with the inventory, a shop and the minimap open, which goal 3 now names). The start
is found by the browser per picture, not named once by the host, because a stale start fails silently; where the
browser's rule cannot equal the engine's, a full-size check strip catches the difference. Codex: halving works only if
the colours, block start, edges and rounding equal the engine's exactly; measure with Chrome's PNGs; 4 to 6 does not
meet 5. The other advisor: halving, but the browser picks the start per picture, with `(a+b+c+d+2)>>2` rounding and the
engine told the start. **If the owner chooses full-size areas or slower whole pictures instead**: part 6 drops halving
and criterion 39, and goal 3 becomes "measured and written down", so the public server must expect players with fast
uploads only.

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
memory limit must be named. **If the owner chooses one shared host user**: the pool, the ownership walks, the cleaning
of leftovers and criterion 16's cross-account half go; the launcher, its refusals and the no-follow reading of logs
stay.

**5. Development pages: browser-check's page goes, browser-share's is rebuilt on the share kit.** The owner decided "no
plain HTML pages", and two copies of the picture-taking code would both need a person's review while only one could
halve. Codex: remove browser-check's page, keep `--shared`, make browser-share's page React. The other advisor: the
same, with the React page on the share kit in `web/local-app`. **If the owner keeps `browser_share.html`**: part 7
goes, and the development pair cannot test halving or areas.

Eight more defects the advisors raised were accepted and are in the design above: checking starts no plugin
(criteria 4 and 30); share generations (27); revoked sessions close their connections (11); limits on what pictures cost
(30); durable account deletion (45); a slow-upload check (40); fact 3's encoder (goal 3, criterion 41); halved pictures
in full-size positions (39). The first review of this spec (2026-12-20) added the message table, answers, the gate on
replacement and restart, the check strip, the launcher's part, and criteria 5, 6, 15, 18 to 20 and 31 to 37 (numbered
as now).

Reviews of this spec: two rounds on 2026-12-20, each by Codex and an adversarial reviewer. By the orchestrator's
decision, the review stops there: the exact layout of each message's fields is left to the spec of the part that
builds it, within the rules in "The host process's messages", and the orchestrator checked the second round's fixes
against the spec itself, without a third full review.
