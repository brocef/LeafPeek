# Spec: one plugin contract, plugin UI as data, and the overlay as a client of the server

This item changes the design of the server epic (`../spec/spec.md`) and of design section 12 before any of the held
parts are built. It is a design item: its output is the changed design documents and the epic's parts re-planned.
Code comes in the parts it lists.

## What exists now

- The core reads pictures into values and events (readers, `leafpeek/builtin/`). The host (`leafpeek/host/`) runs
  each plugin as a program of its own (`plugin.yaml`'s `command`, any language), sends it the values and events it
  asked for as lines of JSON on its standard input, and gets back on standard output its **drawing**: `shapes` for
  the game (boxes, lines, text in the picture's pixels), a `panel` (rows of text and buttons), and `data`
  (`leafpeek/host/plugins.py` `Drawing`, docs/plugins.md "In another language").
- Displays get a **view** (`Host.view()`: every plugin's shapes, panel and data) and send back clicks, turns and the
  text size (docs/displays.md). The overlay is one such display; `leafpeek overlay` already runs as a display for a
  host elsewhere, reading views on standard input (docs/displays.md, "The overlay for a host somewhere else").
- A plugin may bring `web/index.html`, shown in a sandboxed iframe that gets its data with `postMessage`. The Market
  Analyzer does. The owner decided on 2026-12-05 that there are no plain HTML pages.
- The server epic plans: the browser shares the game window; a Node.js (Next.js) server signs players in with Discord
  and passes pictures to one Python host process per player, which runs the operator's plugins. Its non-goals exclude
  players' own plugins and connecting the overlay to a server.

## Goals

1. **One kind of plugin.** A plugin is a program that gets values and events and answers with a drawing and its UI.
   The same contract holds wherever it runs.
2. **Two places to run.**
   - *Beside the core*: a process started by the host, in any language, installed by whoever runs the core (the
     player on their own computer, or the operator on a server). As now.
   - *In the server's sandbox*: JavaScript supplied by a player, run by the server for that player only, with no
     file system, no network and no other process. It gets only that player's values and events.
3. **Plugin UI is data.** A plugin describes its UI with a fixed set of parts; the Next.js app draws it as React, and
   the overlay draws what it can of it on the game. No plugin ships HTML, CSS or code for a browser.
4. **The overlay is a client of the server.** The player shares the game window in the website, starts the overlay
   program on the same computer, and connects it to their session; it then draws every plugin's shapes and panels on
   the game, and sends clicks back. It takes no pictures. In the first version.
5. **Every plugin is optional**, turned on or off per player, and kept apart: its own process or sandbox, its own
   storage, its own limits on time and memory. A plugin that fails or is too slow is stopped and shown as a problem;
   the core and the other plugins go on.
6. **Only what the core reads.** Plugins get values and events; never pictures. Readers are part of the core and are
   not added from outside the project (the owner, 2026-12-08).

## Non-goals

- Readers from outside the project.
- Plugins that need the player's computer while the core runs on a server (a plugin beside the core on the server is
  the operator's; a player's own runs in the sandbox).
- An overlay that takes pictures for the server (the pictures come from the browser).
- Players' plugins in languages other than JavaScript, or with their own browser code.
- A plugin store or sharing plugins between players (a player adds their own; sharing is later).

## Design

### Where things run

```
player's computer                                   LeafPeek server
─────────────────                                   ───────────────
browser: shares the game window ── pictures ──►     Next.js (Node): sign-in, sessions, the web app
         web app (React): panels, plugin UIs ◄─ views ─┤
overlay program: finds the game window,              ├─► host process (Python), one per player
         draws shapes and panels ◄──── views ────────┤      readers → values, events
         sends clicks ──────────────── messages ────►│      └─► plugins beside the core (operator's; processes)
                                                     └─► sandbox, one per player: the player's own JS plugins
```

On one computer without a server (`leafpeek run`), the same parts run locally: the host, plugins beside it, and the
overlay drawing the view. The web app is the only web UI; `leafpeek run --page` and `leafpeek/host/web/panel.html` go
when the web app can run locally (see "Open questions", 1).

### The plugin contract

Kept: the messages a plugin gets (values and events it asked for, clicks, the text size) and the drawing it sends
(shapes and panel), as lines of JSON. Changed:

- `panel` grows into **UI parts** (below), and `data` stays for programs that read views, but no page reads it any
  more.
- A plugin says in its manifest where it may run: `beside` (a process; may use its folder) or `sandbox` (JavaScript;
  no folder, only the storage below). The Debugger, Progression Tracker and Market Analyzer stay `beside`.
- **Storage** for sandboxed plugins: a small key-value store per player and plugin, kept by the server (Postgres),
  with a size limit. Plugins beside the core keep their folder.

### UI parts

A panel is a list of parts, each plain JSON with a `type`:

| Part | Web app | Overlay |
|---|---|---|
| `row`: text pieces and buttons, a colour (as now) | yes | yes |
| `table`: column titles and rows of text or numbers, at most N rows | yes | first rows |
| `chart`: series of (time, number) with a title and unit | line chart | not drawn (a "see the website" line) |
| `input`: a text box with a button; sends `{"type": "input", "id", "text"}` | yes | not drawn |
| `section`: a title and parts, open or folded | yes | title and open parts |

The set grows by changing LeafPeek, never by a plugin. The Market Analyzer's page becomes a panel of `input`,
`table` and `chart` parts.

### The overlay as a client

- The website shows a short code for the player's session; the player types it into the overlay program once
  (or opens the overlay from a link on the website that carries a one-time code). The overlay then holds a token for
  that session only, which can receive views and send clicks, turns and the text size, and nothing else.
- The overlay finds the game window on its own computer, as now (the operating system's list of windows; nothing of
  the game is read), and draws the view's places, which are in pixels of the shared picture, onto that window.
- The overlay talks to the server over a WebSocket, as the browser does. When the connection drops it draws nothing
  and tries again.
- Delay: pictures reach the server about 4 times a second; a drawing follows a change in the game by about the time
  between pictures plus two network trips. Shapes on things that stay put (the inventory, panels) are fine; shapes on
  things that move will trail them.

### The sandbox

- Each player's own plugins run in a JavaScript sandbox on the server with no file system, network, timers beyond a
  limit, or access to other players: for example V8 isolates (`isolated-vm`) or a WebAssembly JavaScript engine. The
  choice is the plan's, after measuring.
- Limits per plugin: memory, time per message, messages per second, storage size. Over a limit, the plugin is
  stopped and its problem shown.
- A player adds a plugin by pasting or uploading its code in the web app; it runs only for them. The operator can
  turn players' plugins off for their server.

## Acceptance criteria (for this design item)

1. `docs/design.md` section 12 and the epic's spec describe this design; the epic's non-goals and plugin pages
   section are changed to match, and its decisions list records the owner's answers of 2026-12-08.
2. The epic's parts are re-planned: which part brings the UI parts, the overlay connection, the sandbox, and the
   removal of `web/index.html`, `panel.html` and `browser_check.html`.
3. docs/plugins.md and docs/displays.md say what changes for plugin authors, as planned (not yet built).
4. The adversarial spec review's findings are answered, and those that need the owner are brought to them.

## Risks

- **Rendering in two places.** Every UI part needs a React drawing and an overlay drawing; the overlay draws less.
- **The overlay's delay** may disappoint where plugins outline moving things.
- **Running players' code** on a shared server is the most serious security work in the project.
- **Readers of a browser's pictures**: the owner's story relies on them; the status bar reads, but items and shops
  need more work (the epic's status section and its browser-reading parts).
- **Market data across players**: the Market Analyzer's value grows with many players' scans; on a server, whether
  one player's scans may be used for another's prices is a privacy and design question (see Open questions).

## Open questions

1. `leafpeek run` without a server: run the web app locally too (Node needed on every player's computer), or keep
   the overlay as the only UI there?
2. May plugins beside the core on a server combine players' data (the Market Analyzer's prices), or is every
   plugin's data per player?
3. Is a player's own plugin in the first version, or after the overlay connection?

## Decisions by the owner, and changes after the spec review (2026-12-08)

The owner answered in chat on 2026-12-08, after spec review round 1 (the item's comment of that day). These override the
sections above where they differ; the sections are rewritten to match once the test below has answered.

**Decisions:**

1. **Players' own plugins are left out for now.** Goal 2's second place to run ("in the server's sandbox") and the
   "The sandbox" section are postponed; every plugin runs beside the core, installed by whoever runs it. If they come
   back, the review's alternative goes first: run them in the player's own browser tab (a Web Worker with no network),
   which must stay open for the sharing anyway, so that the server never runs players' code.
2. **Windows from the start.** The first version supports Windows as well as the Mac. That brings forward the overlay
   on Windows (milestone 6) and a way to install the overlay without Python. The owner tests Chrome's sharing on
   Windows.
3. **No HTML from plugins.** The only UIs are the Next.js app and the overlay. This reverses two earlier decisions on
   purpose: the epic's "plugin authors' own pages ... are not affected" (2026-12-05) and design 12.5's plugin pages
   (2026-12-08, the Market Analyzer's page). The Market Analyzer's page is redone as UI parts; until the web app runs on
   one computer too (open question 1), `leafpeek run` has no search for it.
4. **A test before adopting** (below), set up now.

**Changes from the review, accepted:**

- **Where the game is in the picture.** Chrome's picture of a window includes its title bar (1366 x 796 for a 1366 x
  768 game; 2732 x 1592 on Retina), and the overlay now stretches the whole picture over the game's drawing area. The
  view gets the game's drawing area inside the picture as a rectangle, and the overlay maps that rectangle onto the
  game's window. Tested on Retina, after the window moves and is resized, and in full screen.
- **Black pictures.** Chrome sent black pictures while `leafpeek run`'s overlay was in front of the game (qa round 1 of
  the inventory-and-shops browser item). The owner's story needs exactly that combination, so it is tested first.
- **Delay.** Measured: about 1 picture a second from Chrome, once 7 in 30 seconds on Retina, not 4. The delay is
  measured in the test, and the design states what was measured.
- **UI parts for the Market Analyzer:** `table` cells get a colour, a second smaller line and a button; `chart` gets
  several series, dots or lines, and reference lines; buttons in rows can be suggestions ("did you mean").
- **Pairing:** a code of at least 8 characters, valid for 10 minutes and once, with a limit on attempts; the
  overlay's token is for one account, can be seen and revoked in the web app, and is used only over verified HTTPS.
  Design section 2 gains a note: a server now drives a program on the game's computer, and that program accepts only
  views to draw (finding the game's window is already allowed there).
- **Market data across players** is the stub item "Keep the Market Analyzer's scans on the public server", which this
  item folds in as open question 2.
- **Risks, corrected:** the inventory and shops read from a browser's pictures at double size; normal size, the map
  name and the channel do not yet, and the Market Analyzer needs them.

## The test before adopting (set up 2026-12-08)

`overlay_test.py` (the session's scratch folder; not part of LeafPeek): with `leafpeek browser-share` running and the
game's window shared in Chrome, it runs the host on the share's pictures, as `browser-app` does, and draws its view with
the overlay over the game. It writes, for each picture, the time since the last one, its size, its brightness (black
pictures) and whether the level was read in it, with a summary every 10 seconds. The owner watches whether the
drawings line up and how far they trail. On Windows, where there is no overlay yet, `leafpeek browser-check` measures
the pictures alone.
