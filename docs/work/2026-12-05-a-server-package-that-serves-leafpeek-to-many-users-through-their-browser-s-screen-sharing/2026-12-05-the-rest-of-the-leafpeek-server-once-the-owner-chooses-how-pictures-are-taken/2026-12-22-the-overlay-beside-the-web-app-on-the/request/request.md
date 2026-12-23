# The overlay beside the web app, on the same computer

## What and why
LeafPeek's overlay draws the plugins on the game itself. The owner's story of 2026-12-08: sign in on the site, share the game, run the overlay, and see the plugins on the game.
The browser reads the game now, so the page and the overlay are on the same computer. The page can hand its views straight to the overlay, and nothing passes through our server.

## Product changes
A player who installs the overlay sees on the game what the site shows. The settings that concern the game's window get a use on the site.

## Out of scope
An overlay on another computer than the browser; pairing through the server; the home overlay for `browser-app`, which is an item of its own.

## What must hold
The parent's spec has no criterion for this part. Its own spec brings them. Criterion 5 goes on holding: nothing read from the game reaches the server.

## Its own spec settles
- **First step: Chrome's rules for a page that speaks to `127.0.0.1`.** Since version 142 it asks the player.
- **The other way,** which needs nothing installed: a small window of the browser that stays on top of the game. The spec compares both and recommends one to the owner.
- How the overlay knows that it speaks with this page and no other program or site, and what a second overlay does.
- **Where to draw:** a browser's picture of a window holds its title bar. Part A of the plugin-architecture item ("The game's place in a browser's picture") settles that. Without it
  every drawing is too low, so this part needs it.
- What "Configure" and "Open logs" on the overlay do, since the site has no pages `/settings` and `/logs`.
- What is left of part C of the plugin-architecture item, by which the overlay was to connect to the server.

## Constraints
- Design section 2: the overlay reads only the place of the game's window, and sends nothing to the game. A change under `leafpeek/platform/` or a new package waits for the owner's review.
- No agent starts a real share on the owner's Mac. No player's name and no picture of the game goes into the repository.
- Documents: `docs/displays.md` ("The overlay for a host somewhere else"), `docs/compatibility.md`, `README.md`, a release note.

## References
- The parent's spec, `../spec/spec.md`, "Around the children".
- Parts A and C of the plugin-architecture item: `2026-12-15-the-game-s` and `2026-12-15-the-overlay`.
