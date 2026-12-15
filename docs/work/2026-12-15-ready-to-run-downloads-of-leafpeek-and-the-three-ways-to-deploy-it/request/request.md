## What and why
Today LeafPeek runs only from source (clone, Python, virtual environment). Players should be able to download it and run it without any of that.

## What to decide and plan
- Ready-to-run versions for Mac and Windows, needing no Python: which packaging tool, signing (Mac notarization, Windows signing), updates, and where downloads live (for example GitHub Releases).
- Which programs ship: the full program (`leafpeek run`), the overlay alone, and whatever else a player needs.
- Three ways to deploy, each with what runs where:
  1. **All local:** core, plugins and overlay on the player's computer (today's `leafpeek run`).
  2. **Local overlay only:** core and plugins on a server; the player shares the game through the browser web app; only the overlay runs locally.
  3. **Server only:** nothing installed; the player shares the game with the web app and uses the web UI alone.
- What already exists for 2 and 3 (docs/displays.md: the host, browser-share, browser-app, host-process, the overlay for a host elsewhere) and what is missing.

## Constraints
- Design section 2's rules hold in every mode.
- The Development plugin stays out of packaged releases (pyproject.toml already excludes leafpeek/devtools).

## Related
The server item (2026-12-05) covers the server side of modes 2 and 3.
