# At home, the overlay on the game's computer draws what LeafPeek on another computer reads, connecting at an address the player types

The owner was not in this session; the request was made to the Windows session ("Test suite speedup round 1") on 2026-12-21
and sent here. The owner's words are quoted; anything beyond them is marked **Assumption**, for spec to confirm or change.

## What and why

The owner wants a deployment style where the computer with the game runs only the browser's screen sharing and LeafPeek's
overlay, while the core and the plugins run on another computer:

> "We should also plan to make sure we can do the browser+overlay <-> server deployment style next. In other words, on the
> macine with the game client, we share the game screen with the browser but we also have an overlay running locally. The core
> and plugins run on another machine."

Why: the game's computer then does almost no LeafPeek work (reading pictures and running plugins happen elsewhere), yet the player
still sees the plugins' drawings on the game itself, not only on a web page.

**Assumption: this item is the home step.** At home today the other computer is the Mac running `browser-app`; later it is the
LeafPeek server. Connecting to the server (pairing, a sign-in token, a WebSocket) is already part C of the plugin-architecture
item (`2026-12-15-the-overlay`). This item connects the overlay to `browser-app` on the home network at an address the player
types, with no sign-in, as `browser-share --network` does for pictures, and so rehearses part C.

## Product changes

- A player at home can run the overlay on the game's computer, point it at LeafPeek running on another computer of theirs, and see
  the plugins' drawings on the game: status, rows, marks and panels, lined up with the game's window.
- The overlay's buttons and the plugins' own drawn parts work as they do beside a local core, except where the core's computer is
  needed (as docs/displays.md already says for a host elsewhere).
- **Assumption:** the overlay shows when it has lost its connection and comes back by itself when the other computer answers again.

## Out of scope

- Pairing, sign-in and anything specific to the LeafPeek server (part C).
- How the browser picture maps onto the game window (part A, `2026-12-15-the-game-s`), which this item relies on.
- Sharing pictures (the browser share and its pace: the faster-share, away-pace and HTTPS one-page items).
- The overlay's redesign.

## Constraints

- Design section 2: a connected overlay receives only views to draw, sends only display messages, and reads nothing of the game but
  its window's place. Only addresses the player typed are reached or let in.
- A new package (for example a WebSocket library) is asked for first, under the dependency rule; **assumption:** what `browser-app`
  already serves over HTTP is preferred if it is enough.
- Works with the game on Windows and the core on the Mac (today's home setup), and the other way round where it can.
- The delay between the game and what is drawn is measured: a view is about one picture old, plus the network. Drawings that follow
  the pointer may trail it.
- No fixed waits.

## References

- Part A, `leafpeek.work/2026-12-05-a-server-package-that-serves-leafpeek-to-many-users-through-their-browser-s-screen-sharing/2026-12-08-plugin-architecture-one-contract-beside-the-core-or-in-the-server-s-sandbox-plugin-ui-as-data-and-the/2026-12-15-the-game-s`:
  blocks this item; without it every drawing for a window share is off by the window's title bar.
- Part C, `…/2026-12-15-the-overlay`: the server's version; what this item settles about views, messages and delay should carry over.
- docs/displays.md, "The overlay for a host somewhere else": `leafpeek overlay` already reads views on standard input and writes
  messages on standard output; nothing connects it over a network yet.
- The completed home-network item (`…/2026-12-17-opt-in-home-network-listening-for-browser-share-and-browser-app-…`): today's
  `--network` rule for `browser-app`.
- The HTTPS one-page share item: if `browser-app` moves to HTTPS, the overlay must trust the same home certificate.
- The faster-share item: fresher views; its timing line measures part of the delay.
- The Windows session offers checks on the PC: the overlay against the Mac's `browser-app` with the game shared from Chrome,
  measuring how far drawings trail and whether they line up; checks with the owner playing become collection tasks.
- The Windows session's points for the spec (2026-12-21): home step first; where drawings go (part A); delay; which plugins'
  drawn parts assume a core beside them; checks on the PC.
- Not asked directly: the owner was reached only through the Windows session, and gave no other material.
