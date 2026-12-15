## What and why
Part 1 of the web redesign (parent's spec, "Where the code lives"): one React app in `web/`, with a component per UI part, the sidebar, Overview, plugin pages and Settings, built to static files shipped in the Python package and served by `leafpeek/host/web_page.py`.

## Product changes
`leafpeek run --page` and `leafpeek browser-app` show the new app; settings can be changed on the page; the old inline page and `leafpeek/host/web/panel.html` go.

## Out of scope
The Market Analyzer's page (part 2); the server's own pages (part 3).

## Constraints
No Node needed to play, only to build; a plugin's own `web/index.html` still shown in a sandboxed frame inside a card; polling `/view` behind a `Connection` interface.

## References
- Parent: `spec/spec.md` (The app, UI parts on the web, Where the code lives, acceptance criteria 1 to 4, 6 to 8); `spec/mockups/overview.html`, `settings.html`.
- The overlay item's `spec/foundation.md` section 6.
