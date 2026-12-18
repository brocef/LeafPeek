# The local web app, built and served

Child 3 of the web app (part 1 of the web redesign). The parent's spec is the contract: `../spec/spec.md`, sections "The
app", "What is read", "Laying out a plugin's parts", "Settings on the page", "Connection states", "Serving it", "Building, and
keeping the build current", "Documents changed in the same work" and "Tests that change"; the parent's plan, "Step 3", says
what this child delivers and which files it touches.

## What and why

The pages in the library (sidebar, Overview, a plugin's page, Settings, connection states), the thin local app in
`web/local-app/`, its build committed in `leafpeek/host/web/app/` with `built-from.json` and the freshness test, and
`leafpeek/host/web_page.py` serving it (with `/look.json` and `/mark.svg`) in place of the inline `PAGE`.

Why: this is the step players see. Children 1 and 2 built the parts and the view's keys; this child puts them together into
the page `leafpeek run` shows, so the redesigned look reaches the player and settings can be changed without editing files.

## Product changes

- `leafpeek run` and `leafpeek browser-app` show the new app: a sidebar, an Overview with "What is read", a page per plugin
  laid out on a 12-column grid, a Settings page, and a line and banners saying how the connection goes.
- Settings can be changed on the page (they are written to the settings files as before).
- The old inline page goes. `panel.html` and the `G` message stay (the parent spec removes them later).

## Out of scope

- The browser check's and the share's pages (child 4).
- The Market Analyzer's page (part 2) and the server's own pages (part 3).
- The separately filed wait on a body shorter than its `Content-Length`.

## Constraints

- No Node is needed to play, only to build: the built files are committed in the package, and a test fails when they are
  older than their sources.
- A plugin's own `web/index.html` is still shown, sandboxed in a frame inside a card.
- The app reads `/view` through the `Connection` interface child 1 defined.

## Acceptance

The parent spec's criteria 1 to 3, 5, 6, 13, 17 (the `ALLOWED` entry), 19, 21 to 27 and 29 to 33, and 34 for the whole item.

## References

- Parent spec and plan (above): the contract; product direction was given by the owner when the parent was planned, and no
  further input was asked for at this stage (the owner asked for autonomous work, 2026-12-08).
- The parent's `spec/mockups/overview.html` and `settings.html`: what the pages look like.
- Child 1 (`2026-12-16-the-web-workspace-and-the-web-library-ui-part-components-the`, completed): the library this builds on.
- Child 2 (`2026-12-16-the-view-s-additions-for-the-web-app-how-reading-goes-the`, merged, at qa): the view keys it reads.
- `2026-12-16-leafpeek-run-shows-the-web-page-by-default-and-draws-the-overlay-only-when-asked-with-overlay` (merged, at
  qa): it restructured the `web_page.py` this child rewrites.

## Blockers

Child 1, child 2 and the "`leafpeek run` shows the web page by default" item. All three are merged on main as of
2026-12-17 (06e70996), so the work can start; the last two still wait for the owner's qa.
