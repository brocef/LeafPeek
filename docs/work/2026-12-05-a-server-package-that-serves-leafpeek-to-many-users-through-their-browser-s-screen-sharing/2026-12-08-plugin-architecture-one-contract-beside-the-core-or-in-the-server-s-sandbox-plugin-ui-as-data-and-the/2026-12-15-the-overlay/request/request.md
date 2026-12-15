## What and why
Part C of the plugin-architecture item, and the owner's story of 2026-12-08: a player signs in on the website, shares the game, runs the overlay, and sees their plugins from the server drawn on the game.

## Product changes
- The overlay connects to a LeafPeek server by a code confirmed on the website, and draws the player's view.
- Pairing is bound to a secret only the overlay holds, the token is issued once, and guessing is limited per account and per network address (an IPv6 /64 counts as one), and slowed across the whole server with an alert to the operator, never locked out. The token travels only in a header.
- A second overlay on the same account replaces the first, which stops and offers **Use this overlay** rather than reconnecting by itself. Pairing's buttons are **Pair with `<server>`** and **Pair this overlay**; nothing is called "Connect".
- The web app lists the account's overlays and can disconnect each.
- The overlay's Configure and Open logs open the server's pages in the browser.

## Constraints
- Design in the parent's spec, "The overlay as a client of the server", "Displays ignore what they do not know" and "Design section 2"; criteria there, C.
- The token reaches the account's views and the display messages, which is more than clicks (the parent's decision 10); tests cover other accounts, refused message types and the 90-day expiry.
- Needs the server's skeleton and WebSocket (the server's held part), part A, and UI parts in the protocol.
- The WebSocket package for the overlay is a new dependency: reviewed by a person against design section 2.
- Windows QA waits for the owner's `leafpeek browser-check` on Windows.

## References
- Parent: `spec/spec.md`. `docs/displays.md` "The overlay for a host somewhere else"; `leafpeek/tools/overlay.py`.
- Held part's comments of 2026-12-08 (logs and settings pages; the overlay's token and `setting` messages).
