# Redesign LeafPeek's web pages from scratch

Requested by the project owner on 2026-12-15, in chat with the orchestrator; written by a planning agent from that
request and the orchestrator's brief. The owner was not asked directly at this stage; assumptions are marked.

## What and why

The current web pages (the plugins' pages from `leafpeek run --page` and `leafpeek browser-app`, and the server's web app
as it grows) look poor and will not grow well. Redesign them completely.

The owner wants the web pages and the overlay to look like **one product**. So this item and its sibling, "Redesign the
overlay drawn on top of the game from scratch" (`2026-12-15-redesign-the-overlay-drawn-on-top-of-the-game-from-scratch`),
are planned together on one shared visual foundation.

## Product changes

- A look and a small set of shared building blocks (layout, type, colours, tables, buttons, forms) that every page and
  every plugin's page uses.
- A plugin describes its page as data and the new design draws it, with no markup of the plugin's own ("plugin UI as
  data", the 2026-12-08 plugin-architecture item).
- Pages for the server: sign-in, sharing the game, the waiting queue, settings, and each plugin.
- Mockups come first: the owner approves them before anything is built.

## Out of scope

- The overlay itself (the sibling item), except the shared foundation both use.
- The server's back end: accounts, the queue's rules, hosting (the server epic and its 2026-12-15 child).
- Phones and tablets.

## Constraints

- Desktop browsers only.
- Works whether the page is served on the player's computer or by the server.
- Fits the server epic's decisions: React, no plain HTML pages, and no HTML from plugins.
- Assumption: the server's pages are built when the server is; the local pages can come first.

## References

- `leafpeek/host/web_page.py`, `leafpeek/host/web/panel.html`, `examples/web_page.py`: today's local page.
- `leafpeek/plugins/market_analyzer/web/index.html`: the one plugin page of its own today.
- `docs/displays.md`: the view and the messages a page exchanges with the host.
- `docs/design.md` section 12: plugins, the host, and the parts and where they run.
- The server epic (`2026-12-05-a-server-package-…`), its spec's pages and decisions, and its children: the
  2026-12-08 plugin-architecture item ("plugin UI as data") and the 2026-12-15 public server with a waiting queue.
- Owner's notes beyond those: asked (through the orchestrator); none provided.
