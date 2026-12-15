# Spec: one plugin contract, plugin UI as data, and the overlay as a client of the server

This item settles how plugins, their UI and the overlay fit the LeafPeek server, before the server's held parts are
built. It is a design item: its own output is the changed design documents and three child items that carry the code.
It rewrites the draft of 2026-12-08 (in Git history) into one design, following the owner's decisions of 2026-12-08
and 2026-12-15 and the spec review of 2026-12-08 (answered in "Answers to the spec review").

Words, as the one-name item fixed them: **plugin** (never "app"); **sign-in** for a player's place on a web server;
**share** for the game's window being shared from a browser. "Session" is left to the Progression Tracker.

## Capability changes

| Capability | Change |
|---|---|
| `server/overlay-connection` (new) | As a player, I can run only the overlay on my computer and see my plugins, running on a LeafPeek server, drawn on the game. |
| `apps/overlay` | changed: draws a server's view, and lines its drawings up with the game when the picture includes the title bar |
| `apps/displays` | changed: the view says where the game sits in the picture; plugins no longer bring their own web page |
| `host/process` | changed: the host process no longer answers requests for a plugin's page (`G`) |
| Taxonomy | new `frame/game-area` (where the game's drawing sits inside a picture) and `overlay/overlay-pairing` (joining an overlay to a player's sign-in); changed `overlay` |

`apps/connect` ("write a plugin in any language") does not change: plugins stay programs beside the core.

## Problem

1. **Plugins bring HTML.** A plugin's `web/index.html` replaces its panel on a page (`leafpeek/host/host.py:233-236`;
   the host process serves it as `G`, `leafpeek/host/process.py:161-172`). The Market Analyzer ships one
   (`leafpeek/plugins/market_analyzer/web/index.html`). The owner ruled out plain HTML pages (server epic, decisions,
   2026-12-05) and plugin HTML in particular (decision 3 below).
2. **The overlay cannot follow a server.** `leafpeek overlay` reads views only on its standard input
   (`leafpeek/tools/overlay.py:51-66`); nothing connects it to a LeafPeek server, which the owner's story needs.
3. **Drawings sit below what they mark** when the picture comes from a browser. Chrome's picture of a window includes
   its title bar (2732 x 1592 for a 2732 x 1536 game on Retina, the 2026-12-08 test), and the overlay stretches the whole
   picture over the game's drawing area (`leafpeek/overlay.py:173-174`, with the picture size from
   `leafpeek/tools/overlay.py:35`).
4. **An older overlay fails on a newer host's drawing.** The host builds each shape from every key the plugin sent
   (`leafpeek/host/plugins.py:184-186`), so a display that does the same and is older than its host fails on a new key.
   A downloaded overlay talking to a server will often be older or newer than it.
5. **Two lists of UI parts.** The 2026-12-08 draft had five parts; the overlay redesign's `foundation.md` section 6 has
   ten, with tones. Building against both would split the web app and the overlay.

## Goals

1. **One kind of plugin.** A plugin is a program beside the core, in any language, started by the host from its
   `plugin.yaml`. The same plugin runs unchanged under `leafpeek run` and in a server's host process.
2. **Plugin UI is data.** A plugin's panel is the UI parts of the overlay redesign; the web app and the overlay draw
   them. No plugin ships HTML, CSS or browser code.
3. **The overlay is a client of the server.** A player signs in on the website, shares the game's window there, and
   runs the overlay on the same computer; the overlay draws every plugin's shapes and cards on the game and sends clicks
   and settings back. It takes no pictures. In the first version, on the Mac and on Windows.
4. **Drawings line up** with the game whatever the share includes, because the view says where the game sits.
5. **Every plugin is optional and kept apart**: its own process, its own folder per player, turned on or off per
   player. A plugin that fails is stopped and shown as a problem; the core and other plugins go on (as now,
   `docs/plugins.md`).
6. **Only what the core reads.** Plugins get values and events, never pictures. Readers are part of LeafPeek and are
   not added from outside (the owner, 2026-12-08).

## Non-goals

- **Players' own plugins** on a server, in a sandbox or elsewhere (postponed by the owner, decision 1).
- Readers from outside the project.
- An overlay that takes pictures; the pictures come from the browser.
- Combining players' data on a server (decision 6).
- Defining UI parts, tones or the look: they are the overlay redesign's (`foundation.md` sections 3 and 6, and its
  child "UI parts and tones in the plugin protocol"); this item adopts them.
- The server's pages, accounts, queue and hosting (server epic, its held part, and the public-server item), and the
  ready-to-run overlay download (the downloads item).
- `browser-check` and `browser-share`, which are developer tools; the epic's decision on `browser_check.html` stands.

## Design

### Where things run

```
player's computer                                     LeafPeek server
─────────────────                                     ───────────────
browser: shares the game window ── pictures ───────►  Next.js (Node): sign-in, the web app, pairing
         web app (React, UI parts) ◄────── views ──────┤
overlay: finds the game window on this computer,      ├─► host process (Python), one per player's share
         draws cards and shapes ◄────────── views ─────┤      readers → values and events
         sends clicks and settings ─── display messages►│      └─► plugins beside the core (the operator's)
```

The same parts run in the three ways of deploying (downloads item; the owner's direction of 2026-12-15, web-first):

| Way | Player installs | Runs on the server | Recommended |
|---|---|---|---|
| Server only | nothing | core, plugins, web app | yes |
| Local overlay only | the overlay | core, plugins, web app | yes, for drawings on the game |
| All local (`leafpeek run`) | everything | nothing | for players who share nothing, and developers |

All local keeps the web app too: it is prebuilt and served by `leafpeek run --page` with no Node (web redesign,
decision 1).

### The plugin contract

- **Unchanged:** a plugin is a program started from `plugin.yaml`'s `command`, talking lines of JSON with the host
  (design 12.5, `docs/plugins.md` "In another language"). On a server the operator installs plugins; each player's
  host process starts its own copies with that player's folder.
- **Its panel is UI parts**: the list in `foundation.md` section 6 (`row`, `pairs`, `stat`, `progress`, `notice`,
  `table`, `section`, `chart`, `chips`, `input`), each with a `tone`, as the child "UI parts and tones in the plugin
  protocol" defines them. Old rows and colours are converted as the overlay spec's "How plugins move" says.
- **Two display messages** come with the parts, and `Host.send` accepts them: `{"type": "input", "plugin", "id",
  "text"}` from an `input` part, and a chip's click as an ordinary `click`. The overlay never sends `input`.
- **`data`** stays, for programs that read views; no page reads it.
- **No plugin pages.** `web/index.html`, `Host.page()`, the host process's `G` messages, the `on_click` text about a
  plugin's own page, and the web app's interim "Plugin's own page" frame all go, once the Market Analyzer draws with
  parts (web redesign, part 2). A plugin folder that still has `web/index.html` gets one warning in the core's log
  saying it is no longer shown.

### Displays ignore what they do not know

A display may be older or newer than the host. Every display (the overlay, the web app, `leafpeek overlay`):

- ignores keys it does not know in the view, a shape or a part;
- draws a part of an unknown `type` as one `unknown`-tone line, "Needs a newer LeafPeek";
- skips a shape of an unknown kind.

The host stays strict towards plugins (it refuses a drawing it cannot check), since it is the newest side.

### Where the game sits in the picture

- The view gains **`game_area`**: `[x, y, width, height]` in pixels of the picture, the part of the picture that is
  the game's drawing.
- The host works it out from the picture's size alone, by the rule the Mac already uses for its window list
  (`leafpeek/platform/mac/windows.py:33-43`): for a scale `s` of 1 or 2, a picture whose width is one of the game's
  sizes times `s`, and whose height is that size's height times `s` plus at most 40 times `s`, has the title bar on
  top and the game below it. A picture that is exactly a game size is all game. Any other size gives `null`.
- The overlay maps `game_area` onto the game window's drawing area. With `null` it maps the whole picture, as now,
  and the dock shows a `warning` notice, "Drawings may not line up with this share".
- The web app's share page uses the same field to warn before the player starts (server's pages, web redesign part 3).
- Why the host and not the overlay: one rule, tested once in Python, that every display and the share page agree on;
  and it needs nothing from the player's computer.

### The overlay as a client of the server

**Pairing**, in the way a TV app is joined to an account (the OAuth "device" flow), so the overlay never needs the
keyboard (`foundation.md` section 7, rule 4):

1. The overlay asks the server for a pairing; the server answers with a code of 8 letters and digits.
2. The overlay shows the code in its settings window and opens `<server>/pair` in the player's browser.
3. The signed-in player checks that the code matches and presses **Connect this overlay**.
4. The overlay, asking every 5 seconds, receives a token for that account.

A code is valid once, for 10 minutes; the page refuses after 5 wrong codes in 10 minutes per account. The overlay keeps
the token in its data folder and needs no pairing again.

**The token** lets the overlay do only what a display does: receive the account's view, and send `click`, `turn`,
`setting` (any the host accepts there; `local` ones are refused by the host, `docs/displays.md`) and `text_size`. It
cannot open pages, kept pictures, logs or the account. The web app lists the account's overlays with when each last
connected, and **Disconnect** revokes one. A token unused for 90 days expires. One overlay per account is connected at
a time; a newer one replaces the older, as a second share does (epic decisions).

**The connection** is a WebSocket over HTTPS with a verified certificate; the overlay refuses plain `ws://` except to
`127.0.0.1` (for tests and a server on the same computer). The server sends the view whenever the host process sends
one, without `data`. Messages from the overlay get the same rate limit as the browser's.

**What the player sees:**

- Not paired: the dock shows **Connect to `<server>`**, which starts pairing.
- Paired, no share running: an `info` notice, "Share the game on `<server>` to start".
- Connection lost: cards and shapes are hidden (they would mark the wrong places), the dock stays with a `warning`
  notice, "Reconnecting to `<server>`", and it tries again after 1, 2, 4 … up to 30 seconds.
- An overlay older than the server accepts: a notice, "Update the overlay", with the downloads address. The server
  states its oldest accepted overlay version when the overlay connects.

**The settings window** works as in `leafpeek overlay` today (`docs/displays.md`, "The overlay for a host somewhere
else"), except that Configure opens `<server>/settings` (at the plugin's place) and Open logs opens `<server>/logs` in
the player's browser; those pages are the server's (held part's notes of 2026-12-08).

**Where the server is.** The overlay has no address built into the Python package. `leafpeek overlay --server URL`
gives it, and is kept in the overlay's own settings after pairing; a ready-to-run download for a given server carries
that server's address in a file beside the program, written by whoever builds it (downloads item). So the framework
still never chooses a destination itself (design section 2).

**Delay.** On the Mac on 2026-12-08, pictures arrived once a second and the drawings trailed the game by a bit over one
second. That rate is `browser_share.html`'s own (`leafpeek/tools/browser_share.html:108`), not Chrome's; the server's
share page aims at 4 a second (epic, "Pictures from the browser"). Drawings on things that stay put (the inventory,
shops, panels) are fine; drawings on things that move trail them by the time between pictures plus two network trips.

### Design section 2

A server now drives a program on the game's computer. Section 2 gains: the overlay, connected to a server, receives
only views to draw and sends only display messages; it reads nothing of the game but its window's place (already
allowed); it sends no pictures and no values. Its network code, and the WebSocket package it needs, are reviewed by a
person like the platform layer.

### The parts

This item's implement step changes the design documents (see Acceptance criteria). The code comes in three child
items:

| Part | What | Blocked by |
|---|---|---|
| A. The game's place in the picture | `game_area` in the view; the overlay maps it; the dock's warning | nothing |
| B. No plugin pages | removing `web/index.html`, `Host.page()`, `G`, the interim frame; the log warning | web redesign parts 1 and 2 |
| C. The overlay connects to a server | pairing, the token, the WebSocket client and server end, the states above, displays ignoring unknown keys | A; the server's held part; the UI-parts child |

Players' own plugins, if they come back, start from the review's alternative: a Web Worker in the player's own browser
tab, with no network, so the server never runs players' code (decision 1).

### Criteria the parts must meet

- **A:** a host test gives 2732 x 1592 → `[0, 56, 2732, 1536]`; 1366 x 796 → `[0, 28, 1366, 768]`; 2560 x 1440 →
  `[0, 0, 2560, 1440]`; 1000 x 1000 → `null`. An overlay test with a fake canvas, a 2732 x 1592 picture and a game
  window whose 1366 x 768 drawing area is at (50, 128) on the screen, draws a box placed at picture (100, 156) at (50, 50)
  of the drawing area, which is (100, 178) on the screen. On the owner's Mac (QA) the drawings line up with
  Chrome's window share, windowed and in full screen.
- **B:** `grep -rn '"web" / "index.html"\|def page' leafpeek/ --include=*.py` finds nothing; a host process sent `G` ends with
  2 as for any unknown kind (`docs/displays.md`); a test plugin folder with `web/index.html` gives one warning line; the
  Market Analyzer's search works on the web app (web redesign criterion 5).
- **C:** tests of the server end: a code works once, expires after 10 minutes, and is refused after 5 wrong tries; a
  token cannot fetch a page, kept pictures or logs (each answered 403); a revoked token is refused at once, on an open
  connection too; a second overlay replaces the first. Tests of the overlay: unknown keys and part types are drawn as
  said above; a dropped connection hides cards and shapes and shows the notice; `ws://` to another address is refused.
  QA: the owner's story on the Mac and on Windows.

## Decisions

From the owner (2026-12-08, in chat, after review round 1; and 2026-12-15):

1. **Players' own plugins are left out for now.** The request's sandbox and its fourth product change are postponed;
   every plugin runs beside the core.
2. **Windows from the start.** The overlay already runs on Windows (milestone 6); the overlay without Python is the
   downloads item's.
3. **No HTML from plugins.** This reverses, on purpose, the epic's "plugin authors' own pages are not affected"
   (2026-12-05) and design 12.5's approval of the Market Analyzer's page (2026-12-08).
4. **Assume Chrome on Windows works** (2026-12-15): readable pictures, as on the Mac, with the game's place given by
   `game_area`. The owner's `leafpeek browser-check` on Windows is a later check and blocks nothing.

Made here, each with its reason:

5. **Adopt `foundation.md` section 6 and the UI-parts child as the contract**, not a list of our own: one list for the
   web app, the overlay and plugin authors. It also covers the review's finding 7 (coloured cells, second lines, buttons,
   several series, reference lines, suggestion buttons).
6. **Every plugin's data is per player on a server.** Each player has their own host process and folder, so a plugin
   cannot see another player's data. Pooling the Market Analyzer's scans needs its own consent and privacy design; it
   stays with the stub "Keep the Market Analyzer's scans on the public server", which this decision answers for now.
7. **The web app runs on one computer too**, prebuilt and shipped in the Python package (web redesign, decision 1). This
   answers the draft's open question 1, and so `leafpeek run` keeps the Market Analyzer's search (review finding 8).
8. **The view says where the game sits** (`game_area`), worked out by the host from the picture's size: see above.
9. **Pairing by a code shown on the overlay and confirmed on the website**: no typing on the overlay, and the website,
   where the player is signed in, is the one that grants the token.
10. **The overlay's token is a display's and nothing more**: a stolen token can at worst click the player's plugins.
11. **Hide drawings while disconnected**: a drawing that no longer follows the game marks the wrong place.
12. **Displays ignore what they do not know**, and the host stays strict: a downloaded overlay and a server are updated
    at different times (the comment of 2026-12-08 on `Drawing.of`).
13. **Plugin pages go at once, with a log warning, not after a period of both**: the interfaces are version 0.x and
    may change without notice (design 1.3), and the only known plugin page is the Market Analyzer's, which moves first.

## If the Windows check fails

The owner's later `leafpeek browser-check` with Chrome on Windows may show unreadable pictures, black pictures with the
overlay in front, or a frame the size rule does not recognise. Then:

- **Size rule only** (borders on the sides or bottom): part A's rule grows to allow them; nothing else changes.
- **Black or unreadable pictures:** the "local overlay only" and "server only" ways are not offered on Windows. Windows
  players use the all-local install (Windows capture, milestone 6), and this spec is revisited for another route, such
  as the overlay sending pictures to the server, which is a non-goal now.

Part C's Windows QA scenario waits for the check either way.

## Answers to the spec review (2026-12-08)

| Finding | Answer |
|---|---|
| 1. Alignment | `game_area` (part A) |
| 2. Black pictures | None in 99 pictures on the Mac with the overlay in front (2026-12-08 test); Windows: decision 4 |
| 3. Delay | Measured: one picture a second, set by the share page; "Delay" above |
| 4. The overlay on Windows, and without Python | The overlay runs on Windows (milestone 6); without Python is the downloads item's |
| 5. The sandbox's data path | No sandbox (decision 1) |
| 6. Reversed decisions | Said in decision 3 |
| 7. Parts for the Market Analyzer | Decision 5 |
| 8. Local search without `--page` | Decision 7 |
| 9. Pairing details, and section 2 | "The overlay as a client of the server"; "Design section 2" |
| 10. Market data, and old risks | Decision 6; Risks below |

## Acceptance criteria

For this item (the design); the parts' own are above.

1. `docs/design.md`:
   - 12.5 no longer says a plugin may bring its own web page; `grep -n "may bring its own web page" docs/design.md`
     finds nothing.
   - 12.5 "The parts and where they run" names the three ways of deploying, the overlay connecting to a server, and
     this item.
   - Section 2 has the paragraph of "Design section 2" above.
   - 12.8 says the overlay lines up a browser's picture by `game_area`.
   - Open question 10 is marked answered, naming this item.
   - Section 19 has a dated line for the review of 2026-12-08.
2. The epic's spec: its non-goals no longer exclude connecting the overlay to a server; its "Plugin pages" section says
   plugins send UI parts and no plugin page is served; criterion 10 (the page's security header) is replaced by part B's
   check; its decisions list records decisions 1 to 4 above.
3. `docs/plugins.md` ("On a web page, and for other programs") and `docs/displays.md` ("On a web page") each say, in
   one or two sentences naming this item, that plugin pages are going and new plugins should use UI parts.
4. Child items A, B and C exist under this item with the blockers in "The parts"; this item blocks nothing new.
5. `tcw validate` reports 0 errors, and `.venv/bin/pytest` passes.

## Risks

- **Two drawings of every part.** Each UI part needs a React and an overlay drawing; the overlay draws less (section 6
  says how much). Shared tests from JSON on both sides keep them in step.
- **The overlay's delay** may disappoint where plugins mark moving things; the server's rate (4 a second) is a target,
  not a measurement.
- **Windows is assumed** (decision 4); "If the Windows check fails" says what changes.
- **Readers of a browser's pictures**: the status bar, the inventory and shops read at double size; normal size, the
  map name and the channel are separate items under the epic. The Market Analyzer needs them; until then it does less
  from a browser.
- **A server drives a program on the player's computer.** Kept narrow by the token (decision 10) and section 2's new
  paragraph; the overlay's WebSocket package is a new dependency, reviewed by a person.
- **The level is not read from Chrome's pictures** today (epic comment of 2026-12-05), so the Progression Tracker counts
  no EXP from a browser until it is; that is the reading items', not this one's.

## Questions only the owner can answer

1. **Pool the Market Analyzer's scans on the public server?** Decision 6 keeps each player's scans to themselves.
   Pooling would make prices better for everyone, but needs players' consent and a privacy note. Recommended: per
   player now; pooling as its own item when the public server runs.
2. **The public server's address**, for the overlay download that is set up for it (downloads item). Nothing is built
   into the Python package either way.
