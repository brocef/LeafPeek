# Spec: one plugin contract, plugin UI as data, and the overlay as a client of the server

This item settles how plugins, their UI and the overlay fit the LeafPeek server, before the server's held parts are
built. It is a design item: its own output is the changed design documents and three child items that carry the code.
It rewrites the draft of 2026-12-08 (in Git history) into one design, following the owner's decisions of 2026-12-08
and 2026-12-15, the spec review of 2026-12-08 (answered in "Answers to the spec review"), and the two review rounds of
2026-12-15 (answered in "Review round answers, 2026-12-15" and its second round).

Words, as the one-name item fixed them: **plugin** (never "app"); **sign-in** for a player's place on a web server;
**share** for the game's window being shared from a browser. "Session" is left to the Progression Tracker.

## Capability changes

| Capability | Change |
|---|---|
| `server/overlay-connection` (new) | As a player, I can run only the overlay on my computer and see my plugins, running on a LeafPeek server, drawn on the game. |
| `apps/overlay` | changed: draws a server's view, and lines its drawings up with a browser's share of the game's window, in a window or in full screen |
| `apps/displays` | changed: the view says what a browser share shows (a window, a whole screen or a tab); plugins no longer bring their own web page |
| `host/process` | changed: the host process no longer answers requests for a plugin's page (`G`) |
| Taxonomy | new `frame/shared-surface` (what a browser share shows: a window, a whole screen or a tab) and `overlay/overlay-pairing` (joining an overlay to a player's sign-in); changed `overlay` |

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
4. **Drawings line up** with the game for a share of the game's window, in a window or in full screen, without guessing
   from the picture's size. Any other share is said to the player, never guessed.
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

The picture's size cannot say where the game is (design 5.1, "Some frames must not be read"). A full-screen game on a
1920 x 1100 screen gives a 1920 x 1100 picture, which the Mac's title-bar rule (`leafpeek/platform/mac/windows.py:37-41`)
would read as a 1920 x 1080 game under a 20-row title bar, with no warning. So nothing here guesses from the size. The
overlay uses two facts it can trust instead.

- **What was shared.** The share page reads what it actually got, `track.getSettings().displaySurface`, not what it
  asked for: `window`, `monitor` (a whole screen) or `browser` (a tab). It sends that value with the share, every time
  (part A's plan chooses a host-process option or message). Today's `leafpeek/tools/browser_share.html:62` only asks
  for `"window"` and sends nothing of what it got; part A changes it, and the server's share page does the same (a
  comment on the server's held part asks for it). The view gains **`share`**:
  - `{"surface": "window"}`, `{"surface": "monitor"}` or `{"surface": "browser"}` for those three;
  - `{"surface": "unknown"}` when the pictures come from a share page but the value is missing or is anything else
    (an older share page, another browser, a value Chrome adds later); the host writes a log line naming the value;
  - `null` only when the pictures do not come from a browser at all (the platform layer's own capture).

  So "from a browser, kind unknown" is never taken for "not from a browser", whose mapping would stretch a picture with
  a title bar over the drawing area: the silent 28-point error this part removes.
- **The game window's whole frame.** Chrome's picture of a window is the whole window, title bar included (2732 x 1592
  for a window of 1366 x 796 points with a 28-point title bar, the 2026-12-08 test); in full screen the window is the
  whole screen and has none. The system already gives the overlay the window's whole place before the title bar is taken
  off: `kCGWindowBounds` on the Mac (`leafpeek/platform/mac/windows.py:47`), and the visible frame on Windows
  (`DWMWA_EXTENDED_FRAME_BOUNDS`, `leafpeek/platform/win/windows.py:112-113`). `GameWindow` gains it as `frame`. Nothing
  depends on whether there is a title bar or how tall it is.

The overlay then places the picture as follows.

| The view's `share` | What the overlay does |
|---|---|
| `null` (the platform layer's own capture, whose picture is exactly the drawing area) | maps the picture onto the drawing area, as now |
| `window`, and the picture matches the frame (below) | places the picture on the frame: a picture point (x, y) is at frame x + x × frame width ÷ picture width, and the same for y; its canvas covers the frame |
| `window` whose picture does not match the frame, `monitor`, `browser`, or `unknown` | draws no shapes, keeps cards, and shows a `warning` notice |

**The picture matches the frame** when, on each side separately, the picture's size in pixels is within 2 pixels of
the frame's size times the expected scale: |picture width − frame width × scale| ≤ 2, and the same for the height. The
expected scale is the one the platform layer already gives, `WindowFinder.backing_scale` (`leafpeek/platform/base.py:118`):
the backing scale of the screen showing the window on the Mac (2 on a Retina screen, `leafpeek/platform/mac/windows.py:144`),
and 1 on Windows, where the frame is already in physical pixels (`leafpeek/platform/win/windows.py:168`). If the scale
is unknown (`None`), the picture does not match. The 2026-12-08 test passes exactly: 2732 = 1366 × 2 and 1592 = 796 × 2.

Why per side, in pixels, and against the expected scale, rather than comparing the two sides' ratios with each other
(the shape) or allowing a percentage:

- **A shape check cannot see a border all round.** A picture with an invisible 7-pixel border on the left, right and
  bottom (as Windows windows have) is 14 pixels wider and 7 taller than the frame; for a 1366 x 796 frame at scale 1
  (a 1380 x 803 picture) that changes the shape by about 0.14%, inside any shape tolerance, and every drawing would land
  7 to 11 pixels off with no warning. Compared with the frame times the scale, the width is 14 pixels out and the
  height 7: refused.
- **A border's error is a number of pixels, not a fraction.** A 0.5% tolerance would let those 14 pixels through on any
  picture wider than 2800 pixels. Two pixels allow only rounding (a frame in points times a scale, rounded by Chrome).
- **The title-bar case is far outside it.** A picture that left out a 28-point title bar on a Retina screen would be
  56 pixels short in height (28 of 796 rows of the frame, 3.5%), and on Windows at scale 1 a 28-pixel bar is 28 pixels
  out, 1.28% even for the tallest game size (28 of 2188 rows): refused with room either way.

**Chrome shrinking a large window's picture** would make both sides smaller by the same factor. It is refused, not
allowed for: accepting it means working the scale out from the picture again, and a scale worked out from a picture
with a border absorbs the border, which is the error the check exists to catch. The 2026-12-08 test shows no shrinking
at 2732 x 1592, but that is under Chrome's default largest share size (believed to be about 2880 x 1620 when none is
asked for, not confirmed), so a full-screen game on a Retina screen could still be shrunk. The share page therefore
asks for a generous largest size (`width: {max: 8192}, height: {max: 8192}`) so that default cannot apply, and when both sides are
short by the same factor (within the 2 pixels) the notice says "The browser is shrinking the share; make the game's
window smaller". If the Mac QA or the owner's Windows check shows Chrome shrinking ordinary game sizes, a later change
decides whether to accept an equal shrink.

Full screen is not a special case: the frame and the picture are both the whole screen. **A share of the whole screen
(`monitor`) keeps the warning even for a full-screen game**, on purpose for now: its picture would line up, but the
overlay cannot yet confirm that the screen shared is the one the game fills, and the server's readers would then see
whatever covers the game. A later change may accept a `monitor` share whose picture matches the frame of a full-screen
game window on that screen.

The notices say what to do: "Share the game's window, not the whole screen" for `monitor`, "Share the game's window, not
a tab" for `browser`, "LeafPeek cannot tell what the browser is sharing; share the game's window in Chrome" for
`unknown`, the shrinking notice above, and "This share is not the game's window" for any other picture that does not
match. Drawings are hidden rather than stretched, for the reason of decision 11: a drawing in the wrong place marks the
wrong thing.

**What no size check can see.** A picture of exactly the right size whose contents are shifted (a border included on
one side and the same width left out on the other) would pass. Nothing known does this; the owner's Windows check
records it (see "If the Windows check fails").

**When it could still be wrong.** If the player shares a different window that has exactly the game window's size
(or, on Windows, in the shifted case above). Then the core reads nothing from the pictures (no status bar is found, so the view's `status_bar` is `null`), so
plugins have nothing of the game to mark; and the server's pages tell the player "LeafPeek cannot see the game" while
`status_bar` stays `null` (asked of the server's held part in a comment of 2026-12-15).

**Until the overlay layout child lands** (overlay redesign, "The new overlay layout: dock, cards, notices"), today's
overlay has no dock. The warning is then added to the notice line today's overlay already draws beside its toolbar
(`leafpeek/host/screen.py:269,312-314`), and moves into the dock with that child. So part A does not wait for it. In
the warning case today's toolbar and panels are placed on the drawing area as the platform layer gives it
(`GameWindow.screen`, the mapping of the `null` row), never on the frame: the frame includes the title bar, so a
toolbar placed at the frame's top could sit on the title bar, while the drawing area cannot.

Why on the overlay and not the host: only the overlay knows the game window's frame, and it can know it exactly; the host
would have to guess from the size. The web app's share page uses `share` too, to warn before the player starts.

### The overlay as a client of the server

**Pairing**, in the way a TV app is joined to an account (the OAuth "device" flow, RFC 8628), so the overlay never
needs the keyboard (`foundation.md` section 7, rule 4):

1. The overlay asks the server for a pairing (no sign-in needed). The server makes two things and keeps them together
   in one pairing record: a **code** of 8 letters and digits for people to read (from an alphabet without look-alikes
   such as 0 and O), and a **pairing secret** of 32 random bytes that only the overlay receives. The server keeps only a
   hash of the secret. Both last 10 minutes.
2. The overlay shows the code in its settings window and opens `<server>/pair?code=<code>` in the player's browser. The
   page reads the code from the address; a player who opened `/pair` by hand types it there.
3. The page asks the player to sign in if needed, shows the code large beside "Check that your overlay shows this code"
   and when the pairing was asked for ("20 seconds ago"), and the player presses **Pair this overlay**. That binds the
   pairing to the signed-in account. A pairing can be bound once; a second account's press is refused.
4. The overlay asks every 5 seconds, sending the **secret** in the body of a `POST`, never the code. Once the pairing
   is bound, the server issues the token, marks the pairing used and returns the token in one database transaction that
   changes the pairing only if it is still bound, unused and not expired. So a token is issued at most once, and only
   to whoever holds the secret: the code alone, seen over someone's shoulder or guessed, gets nothing.

**An expired code at the moment of redemption.** Expiry is checked inside the same transactions as binding and issuing,
against the server's clock. A press of **Pair this overlay** after the 10 minutes is refused ("This code has expired;
pair again from the overlay") and binds nothing. A pairing bound in time but not collected before it expires (the
overlay was closed, say) is never issued; the overlay's next poll gets "expired", and it shows **Pair with
`<server>`** again.

**Limits on asking and guessing.** Every per-address limit counts an IPv4 address on its own and an IPv6 address by its
first 64 bits (its /64 network), since one home or phone is usually given a whole /64 and could otherwise use a fresh
address for each try. Starting a pairing: 10 an hour from one address. Asking for the token: once in 5 seconds per
pairing (faster gets "slow down" and a longer wait, as RFC 8628 says), and 60 a minute from one address for secrets the
server does not know. Codes on `/pair`: 5 wrong in 10 minutes per account, then that account's presses are refused for
the rest of the 10 minutes. Across all accounts, more than 100 wrong codes in 10 minutes **slows** `/pair` (each wrong
code is answered only after 3 seconds) and alerts the operator (a `warning` in the server's log and the operator's
alert, server epic); it never refuses every code.

Why a slowdown and not a lockout: a server-wide lockout would let one person stop every player from pairing, and
guessing gains little. A guessed code lets the guesser bind someone else's pairing to the guesser's own account; the
token still goes only to the overlay holding the 32-byte secret, which then shows the guesser's views, not the reverse,
and the real player's press is refused as already bound, so they notice and pair again. With 31 ^ 8 (about 850
thousand million) codes, a few live at a time, and each account limited to 5 tries in 10 minutes, a hit needs a very
large number of signed-in accounts.

The overlay keeps the token in its data folder, readable only by the player's own account, and needs no pairing again.
It sends the token only in a header (`Authorization: Bearer <token>`) of the WebSocket's opening request, never in the
address, since addresses are written to servers' and proxies' logs.

**The token** lets the overlay do what a display does, and nothing else. It receives the account's views, without
`data`: every plugin's cards and shapes, with the values they show (EXP, mesos, market figures), and the settings'
values. It may send `click`, `turn` (starting and stopping plugins), `setting` (any the host accepts from a display;
`local` ones are refused by the host, `docs/displays.md`) and `text_size`. Every other message type is refused: `input`
(only the web app sends it), pictures, and anything unknown. It cannot open pages, kept pictures, logs, the account, or
another account's anything. The web app lists the account's overlays with when each last connected, and **Disconnect**
revokes one. A token unused for 90 days expires.

**One overlay at a time.** A newer overlay that connects for the same account replaces the older, as a second share
does (epic decisions). The server closes the older one's connection with a "replaced" reason; the older overlay then
stops, shows "Replaced by another overlay" and a **Use this overlay** button, and does not reconnect by itself. Only the
player's press reconnects it (and then it replaces the other in turn). Its token is not revoked, since the player may
use two computers. Reconnecting by itself happens only after a lost connection, never after "replaced".

Two kinds of button, two names: **Pair with `<server>`** (on the overlay) and **Pair this overlay** (on the website)
join an overlay to an account; **Use this overlay** takes the connection back for an overlay already paired. Neither
is called "Connect".

**The connection** is a WebSocket over HTTPS with a verified certificate; the overlay refuses plain `ws://` except to
`127.0.0.1` (for tests and a server on the same computer). The server sends the view whenever the host process sends
one, without `data`. Messages from the overlay get the same rate limit as the browser's.

**What the player sees:**

- Not paired: the dock shows **Pair with `<server>`**, which starts pairing.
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
| A. The game's place in the picture | `share` in the view; `GameWindow.frame`; the overlay places a window share on the frame; the warning (today's notice line until the dock) | nothing |
| B. No plugin pages | removing `web/index.html`, `Host.page()`, `G`, the interim frame, and every test and document that uses them (the list is in B's request); the log warning | web redesign parts 1 and 2 |
| C. The overlay connects to a server | pairing, the token, the WebSocket client and server end, the states above, displays ignoring unknown keys | A; the server's held part; the UI-parts child |

Players' own plugins, if they come back, start from the review's alternative: a Web Worker in the player's own browser
tab, with no network, so the server never runs players' code (decision 1).

### Criteria the parts must meet

- **A:** host tests: `share` is `{"surface": "window"}`, `"monitor"` or `"browser"` when the share page sends that
  value; `{"surface": "unknown"}` with a log line naming the value when a share page sends none, or sends `"surface"`
  as an unexpected value such as `"application"`; `null` only for the platform layer's own capture. A share-page test
  (or a check of the page's text, if no browser runs in the tests) shows `browser_share.html` sends
  `track.getSettings().displaySurface`. Platform tests: `GameWindow.frame` is `kCGWindowBounds` on the Mac and the
  visible frame on Windows. `leafpeek browser-check` records, on Windows, the picture's size beside
  `DWMWA_EXTENDED_FRAME_BOUNDS` and the drawing area's place within that frame, for the owner's later check. Overlay
  tests with a fake canvas (Mac numbers use a backing scale of 2, Windows numbers a scale of 1):
  - a 2732 x 1592 window share, frame at (50, 100) of 1366 x 796, scale 2: a box at picture (100, 156) is drawn at
    screen (100, 178);
  - full screen, frame (0, 0, 1920, 1100) at scale 1, with the drawing area as the title-bar rule misreads it
    (0, 20, 1920, 1080), and a 1920 x 1100 picture: a box at picture (10, 10) is drawn at screen (10, 10);
  - a `window` share whose picture does not match: that 1366 x 796 frame at scale 2 with a 2732 x 1536 picture (the
    title bar left out): no shapes, a card still drawn, the notice;
  - a border all round: frame 1366 x 796 at scale 1 and a 1380 x 803 picture (7 pixels left, right and bottom): no
    shapes and the notice;
  - just inside and just outside the tolerance: frame 1366 x 796 at scale 2 with 2734 x 1590 (2 pixels out on each
    side) draws, and with 2735 x 1592 (3 pixels out) does not;
  - an equal shrink: frame 1920 x 1080 at scale 2 and a 1920 x 1080 picture: no shapes, the shrinking notice;
  - backing scale unknown (`None`): no shapes, the notice;
  - a `monitor` share, a `browser` (tab) share and an `unknown` share, each with a picture that would otherwise match:
    no shapes, a card still drawn, and each one's own notice;
  - in the warning case, today's toolbar is placed on `GameWindow.screen`, not on the frame;
  - `share` `null`: as today (the existing tests unchanged).

  On the owner's Mac (QA) the drawings line up with Chrome's window share, windowed and in full screen, and a share of
  the whole screen, and of a tab, each show the notice and no drawings.
- **B:** behaviour and the removed interface, not spelling: `Host` has no `page` attribute; a host process sent `G` ends
  with 2 as for any unknown kind (`docs/displays.md`), and the malformed-number tests now sent through `G` pass through
  `M` instead; the shared web server serves no `/plugins/…` address (404) and its page has no `iframe`; a test plugin
  folder with `web/index.html` gives exactly one warning line, and its panel is drawn from its parts; `leafpeek run
  --page` and `leafpeek browser-app` both still serve the web app; the Market Analyzer's search works on the web app
  (web redesign criterion 5).
- **C:** tests of the server end:
  - a code is bound once and expires after 10 minutes; a press after expiry is refused and binds nothing; a pairing
    bound but not collected before expiry gives "expired" to the next poll; a poll with the code but not the secret gets
    nothing; two polls at once with the secret get one token between them; a second account's press on a bound code is
    refused;
  - the per-account (5) and per-address limits each refuse the next request, and two IPv6 addresses in the same /64
    count as one; past 100 wrong codes server-wide, the next wrong code is answered after the delay and an alert is
    raised, and a right code from another account still binds;
  - the token is accepted in the `Authorization` header and refused in the address;
  - a token cannot fetch a page, kept pictures or logs (each 403); its messages `input`, a picture and an unknown type are
    refused, and a `local` setting is refused by the host;
  - account A's token receives only A's views, and its clicks reach only A's host process;
  - a revoked token is refused at once, on an open connection too; a token unused for 90 days is refused (a clock set
    ahead);
  - a second overlay replaces the first, which receives "replaced" and does not reconnect.

  Tests of the overlay: unknown keys and part types are drawn as said above; a dropped connection hides cards and shapes
  and shows the notice; after "replaced" it waits for **Use this overlay**; after "expired" it shows **Pair with
  `<server>`**; `ws://` to another address is refused. QA: the owner's
  story on the Mac and on Windows.

## Decisions

From the owner (2026-12-08, in chat, after review round 1; and 2026-12-15):

1. **Players' own plugins are left out for now.** The request's sandbox and its fourth product change are postponed;
   every plugin runs beside the core.
2. **Windows from the start.** The overlay already runs on Windows (milestone 6); the overlay without Python is the
   downloads item's.
3. **No HTML from plugins.** This reverses, on purpose, the epic's "plugin authors' own pages are not affected"
   (2026-12-05) and design 12.5's approval of the Market Analyzer's page (2026-12-08).
4. **Assume Chrome on Windows works** (2026-12-15): readable pictures, as on the Mac, with the game's place given by
   the window's frame (part A). The owner's `leafpeek browser-check` on Windows is a later check and blocks nothing.

Made here, each with its reason:

5. **Adopt `foundation.md` section 6 and the UI-parts child as the contract**, not a list of our own: one list for the
   web app, the overlay and plugin authors. It also covers the review's finding 7 (coloured cells, second lines, buttons,
   several series, reference lines, suggestion buttons).
6. **Every plugin's data is per player on a server.** Each player has their own host process and folder, so a plugin
   cannot see another player's data. Pooling the Market Analyzer's scans needs its own consent and privacy design, so
   it is a later item of its own; the stub "Keep the Market Analyzer's scans on the public server" carries it. (Decided
   by the orchestrator on 2026-12-15: per player now, pooling later with a consent design.)
7. **The web app runs on one computer too**, prebuilt and shipped in the Python package (web redesign, decision 1). This
   answers the draft's open question 1, and so `leafpeek run` keeps the Market Analyzer's search (review finding 8).
8. **The overlay places a window share on the game window's whole frame**, which the system gives it exactly, only
   when the picture is the frame's size times the screen's scale (within 2 pixels a side), and the view says only what
   kind of share it is (`share`, with `unknown` for a browser that did not say). This replaces the draft's `game_area`, which the host worked out
   from the picture's size and which a full-screen picture can fool (review round of 2026-12-15, finding 1).
9. **Pairing by a code shown on the overlay and confirmed on the website**: no typing on the overlay, and the website,
   where the player is signed in, is the one that grants the token.
10. **The overlay's token is a display's and nothing more.** That is still a good deal: a stolen token can watch the
    player's views (their plugins' cards and values) while a share runs, click their plugins' buttons, start and stop
    their plugins and change their display settings. It cannot see pictures, logs, the account or other players, and
    **Disconnect** ends it at once. So the token is kept readable only by the player, and pairing is bound to a secret
    only the overlay holds.
11. **Hide drawings while disconnected**: a drawing that no longer follows the game marks the wrong place.
12. **Displays ignore what they do not know**, and the host stays strict: a downloaded overlay and a server are updated
    at different times (the comment of 2026-12-08 on `Drawing.of`).
13. **Plugin pages go at once, with a log warning, not after a period of both**: the interfaces are version 0.x and
    may change without notice (design 1.3), and the only known plugin page is the Market Analyzer's, which moves first.
14. **A replaced overlay stops until the player presses Use this overlay**, so two overlays on one account never take turns
    replacing each other.
15. **This item completes before its children.** It is a design item; its children carry the code and are tracked on
    their own. Its implement step removes the web-app child's blocker on this item, since part B, a child of this item,
    waits for the web-app child.

## If the Windows check fails

The owner's later `leafpeek browser-check` with Chrome on Windows may show unreadable pictures, black pictures with the
overlay in front, or a picture that is not the size of the window's frame. The check records, with part A's change to
`browser-check`, the picture's size beside `DWMWA_EXTENDED_FRAME_BOUNDS` and where the drawing area sits in the frame,
so each case below is seen rather than assumed. Then:

- **Chrome's picture of a window is not the visible frame** (it includes invisible borders, or leaves something out):
  the frame part A reads on Windows changes to what Chrome captures. Until then the picture does not match the frame
  (each side is compared with the frame at scale 1, so a border on any side, even on every side, is several pixels
  out), and the overlay draws nothing and says so, rather than drawing in the wrong place. A shape check alone would not
  have caught a border all round ("Where the game sits in the picture").
- **The picture is the frame's size but its contents are shifted** (one side's border in, the other side's out): no
  size check sees this. The recorded place of the drawing area in the picture shows it; part A then changes the frame
  it reads on Windows before Windows players are offered the overlay with a share.
- **Black or unreadable pictures:** the "local overlay only" and "server only" ways are not offered on Windows. Windows
  players use the all-local install (Windows capture, milestone 6), and this spec is revisited for another route, such
  as the overlay sending pictures to the server, which is a non-goal now.

Part C's Windows QA scenario waits for the check either way.

## Answers to the spec review (2026-12-08)

| Finding | Answer |
|---|---|
| 1. Alignment | Part A (revised on 2026-12-15: the window's frame, not `game_area`) |
| 2. Black pictures | None in 99 pictures on the Mac with the overlay in front (2026-12-08 test); Windows: decision 4 |
| 3. Delay | Measured: one picture a second, set by the share page; "Delay" above |
| 4. The overlay on Windows, and without Python | The overlay runs on Windows (milestone 6); without Python is the downloads item's |
| 5. The sandbox's data path | No sandbox (decision 1) |
| 6. Reversed decisions | Said in decision 3 |
| 7. Parts for the Market Analyzer | Decision 5 |
| 8. Local search without `--page` | Decision 7 |
| 9. Pairing details, and section 2 | "The overlay as a client of the server"; "Design section 2" |
| 10. Market data, and old risks | Decision 6; Risks below |

## Review round answers, 2026-12-15

The Codex review of 2026-12-15 (verdict NOT DONE); every finding was accepted.

| Finding | Where it is answered |
|---|---|
| 1. The picture's size cannot establish where the game is; full screen at 1920 x 1100 is misread | "Where the game sits in the picture" (no size rule: the share's kind and the window's frame); decision 8; part A's criteria; QA scenario 3 (revised QA plan) |
| 2. Pairing: no secret binding the overlay's polling to the code; how `/pair` gets the code; one-step issue; limits beyond one account | "Pairing", steps 1 to 4, and "Limits on asking and guessing" |
| 2. Decision 10's "at worst click" is wrong | Decision 10 rewritten; "The token" lists what it reaches |
| 2. Two overlays could take turns replacing each other | "One overlay at a time"; decision 14 |
| 2. No checks for other accounts, refused message types and the 90-day expiry | Part C's criteria |
| 3. Part B's list misses tests, `docs/displays.md` rows, and the two programs that use the shared web server | Part B's criteria; B's request, "What goes, and what changes with it" |
| 4. The web-app child and part B could wait on each other | Decision 15; plan step 4 removes the blocker; acceptance criterion 4 |
| 5. Design section 2 | No defect |
| 6. QA scenario 3 cannot pass with the size rule | Revised QA plan, scenario 3 |
| 6. Part B's grep on `"web" / "index.html"` | Part B's criteria check behaviour and the removed interface |
| 6. Part A promises a dock warning that does not exist yet | "Until the overlay layout child lands" (today's notice line) |
| Separate: the server's held child still keeps `Host.page()` and removes `panel.html` | A comment on that item (2026-12-15) says B and the web-app child replace that request |
| Separate: the Mac window list's title-bar rule has the same full-screen risk | Risks; the item `2026-12-15-the-mac-s-window-list-tells-a-full-screen-game-window-from-one-with-a-title-bar` |

## Review round answers, 2026-12-15 (second round)

The second review of 2026-12-15 (verdict NOT DONE); every finding was accepted after checking.

| Finding | Answer, and where |
|---|---|
| B1. A missing or unknown `displaySurface` became `null`, which maps as now: the silent 28-point error | Its own value, `{"surface": "unknown"}`, with the warning row; the share page sends what it got, `track.getSettings().displaySurface`; part A's criteria test an unknown surface reaching the overlay ("What was shared"; the placement table) |
| B2. A shape check cannot see a border on every side; "If the Windows check fails" claimed otherwise | The shape check is replaced by a per-side check against the frame times the expected scale (`backing_scale`), within 2 pixels; Chrome's shrinking is refused with its own notice; "If the Windows check fails" corrected, and the check records the picture size against `DWMWA_EXTENDED_FRAME_BOUNDS` ("The picture matches the frame") |
| S1. Say what the shape tolerance is measured against | Against the frame's size times the expected scale, per side, in picture pixels; the title-bar case is 28 to 56 pixels out |
| S2. Plan step 4's note to the server's held part | Now also asks for the share page sending the share kind, and pages saying "cannot see the game" while `status_bar` is `null`; posted as a comment on that item on 2026-12-15 |
| S3. A server-wide lockout of `/pair` | Replaced by a slowdown and an alert to the operator, with the reason ("Limits on asking and guessing") |
| S4. Part A's criteria lack the mismatched window, tab, tolerance-edge and unknown cases | Added to part A's criteria |
| Note: an expired code at redemption | Refused at press; a bound, uncollected pairing is never issued ("An expired code at the moment of redemption") |
| Note: IPv6 | Per-address limits count an IPv6 /64 as one address |
| Note: where the token goes | Only in the `Authorization` header, never the address; the pairing secret in a `POST` body |
| Note: two meanings of "Connect" | **Pair with `<server>`** / **Pair this overlay** for pairing; **Use this overlay** after "replaced" |
| Note: today's toolbar in the warning case | On the drawing area (`GameWindow.screen`), which cannot sit on the title bar ("Until the overlay layout child lands") |
| Note: a whole-screen share of a full-screen game | Keeps the warning for now, on purpose, with the reason |
| Note: the Mac window-list item | Named in Risks |

## Acceptance criteria

For this item (the design); the parts' own are above.

1. `docs/design.md`:
   - 12.5 no longer says a plugin may bring its own web page; `grep -n "may bring its own web page" docs/design.md`
     finds nothing.
   - 12.5 "The parts and where they run" names the three ways of deploying, the overlay connecting to a server, and
     this item.
   - Section 2 has the paragraph of "Design section 2" above.
   - 12.8 says the overlay places a browser's window share on the game window's whole frame, by the view's `share`.
   - Open question 10 is marked answered, naming this item.
   - Section 19 has a dated line for the review of 2026-12-08.
2. The epic's spec: its non-goals no longer exclude connecting the overlay to a server; its "Plugin pages" section says
   plugins send UI parts and no plugin page is served; criterion 10 (the page's security header) is replaced by part B's
   check; its decisions list records decisions 1 to 4 above.
3. `docs/plugins.md` ("On a web page, and for other programs") and `docs/displays.md` ("On a web page") each say, in
   one or two sentences naming this item, that plugin pages are going and new plugins should use UI parts.
4. Child items A, B and C exist under this item with the blockers in "The parts"; this item blocks nothing new; the
   web-app child is no longer blocked by this item (`tcw work show` on it lists its other blockers only). This item may
   complete while its children are open (decision 15).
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
- **The Mac's window list guesses the title bar from the size** (`leafpeek/platform/mac/windows.py:37-41`), so a
  full-screen game on a screen 1 to 40 points taller than a game size is taken to have a title bar, and the platform
  layer's own capture would cut off its top. Part A does not depend on it (it uses the whole frame), but the guess is
  wrong for native capture too: **a separate item**, `2026-12-15-the-mac-s-window-list-tells-a-full-screen-game-window-from-one-with-a-title-bar`.
- **A pairing link sent by someone else.** A player could be tricked into opening another person's `/pair` link and
  connecting that person's overlay to their own account. The page shows the code and when it was asked for, and asks the
  player to compare it with their overlay; the overlay list shows every connected overlay with Disconnect. RFC 8628
  names the same risk.
- **The level is not read from Chrome's pictures** today (epic comment of 2026-12-05), so the Progression Tracker counts
  no EXP from a browser until it is; that is the reading items', not this one's.

## Questions only the owner can answer

1. **The public server's address**, for the overlay download that is set up for it (downloads item). Nothing is built
   into the Python package either way.

Pooling the Market Analyzer's scans is no longer a question here: decision 6.
