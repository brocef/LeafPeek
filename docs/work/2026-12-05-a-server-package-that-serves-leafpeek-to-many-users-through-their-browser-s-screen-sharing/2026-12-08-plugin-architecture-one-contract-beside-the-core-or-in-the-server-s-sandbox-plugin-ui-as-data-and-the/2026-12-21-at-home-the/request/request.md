# At home, the overlay on the game's computer draws what LeafPeek on another computer reads, connecting at an address the player types

The owner wants a deployment style where the computer with the game runs only the browser's screen sharing and LeafPeek's overlay,
while the core and the plugins run on another computer: today the Mac's `browser-app` at home, later the LeafPeek server. This item
is the home step: the overlay connects to `browser-app` on the home network, at an address the player types, with no sign-in. The
server's version (pairing, a sign-in token, a WebSocket) is part C, `2026-12-15-the-overlay`, and this step rehearses it.

## What the owner said (2026-12-21, to the Windows session, relayed)

"We should also plan to make sure we can do the browser+overlay <-> server deployment style next. In other words, on the macine
with the game client, we share the game screen with the browser but we also have an overlay running locally. The core and plugins
run on another machine."

## What exists

- `leafpeek overlay` already runs on the game's computer and draws views from a core elsewhere: it reads views on standard input and
  writes display messages on standard output (docs/displays.md, "The overlay for a host somewhere else"). Nothing connects it over
  the network yet; no `--connect` option exists (cli.py, tools/overlay.py, browser_app.py).
- `browser-app` already serves its view and takes display messages over HTTP for its own page, and listens on the home network only
  for the addresses given with `--network` (the completed home-network item).
- Design section 2 already says how a connected overlay behaves: it receives only views to draw, sends only display messages, and
  reads nothing of the game but its window's place.

## Points for the spec (from the Windows session, and the orchestrator)

1. **The home step first,** like `browser-share --network`: the overlay connects to `browser-app` on the Mac at an address the user
   types, no sign-in; pairing and sign-in stay with part C.
2. **Where things go on screen.** The core reads places in the browser's picture; the overlay draws on the real game window. Part A
   (`2026-12-15-the-game-s`) makes the view say what was shared and maps a window share onto the game window's frame; every
   drawing (shop rows, inventory hover) must use it.
3. **Delay.** The overlay draws a view from about one picture ago plus the network; drawings that follow the pointer may trail it.
   The faster-share item helps; measure it on the PC.
4. **Plugins' own overlay parts and settings** (the Market Analyzer's row marks, the progression panel) come as views from the remote
   host: check which drawings assume they run beside the core.
5. **Prefer what exists:** `browser-app`'s HTTP view and messages may be enough at home, with no new package; a new package is
   asked for first (design section 2's dependency rule).
6. **Checks on the PC:** the Windows session can run the overlay against the Mac's `browser-app` with the game shared from Chrome,
   measuring how far drawings trail and whether they line up. Checks that need the owner playing become collection tasks.

## Origin

The owner's request of 2026-12-21 through the Windows session ("Test suite speedup round 1"): plan this deployment style next.

## References

- Blocked by `2026-12-15-the-game-s` (part A, at request): without the mapping from the browser's picture to the game window,
  everything the overlay draws for a window share is off by the window's title bar.
- Part C, `2026-12-15-the-overlay`: the server's version of this; what this step settles (how views and messages travel, how
  delay is handled) should carry over.
- The HTTPS one-page share item (`2026-12-21-share-the-game-from-the-mac-s-own-leafpeek-page-at-home-over-https-…`): if
  `browser-app` moves to HTTPS, the overlay's connection must trust the same home certificate.
- The faster-share item: fewer stale views; its timing line measures part of the delay.
- docs/displays.md, docs/design.md section 2, `leafpeek/tools/overlay.py`, `leafpeek/tools/browser_app.py`.
