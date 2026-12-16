# The local web app, built and served

Child 3 of the web app (part 1 of the web redesign). The parent's spec is the contract: `../spec/spec.md`, sections "The
app", "What is read", "Laying out a plugin's parts", "Settings on the page", "Connection states", "Serving it", "Building, and
keeping the build current", "Documents changed in the same work" and "Tests that change"; the parent's plan, "Step 3", says
what this child delivers and which files it touches.

## What and why

The pages in the library (sidebar, Overview, a plugin's page, Settings, connection states), the thin local app in
`web/local-app/`, its build committed in `leafpeek/host/web/app/` with `built-from.json` and the freshness test, and
`leafpeek/host/web_page.py` serving it (with `/look.json` and `/mark.svg`) in place of the inline `PAGE`. `leafpeek run` and
`leafpeek browser-app` then show the new app, and settings can be changed on the page. `panel.html` and the `G` message stay.

## Acceptance

The parent spec's criteria 1 to 3, 5, 6, 13, 17 (the `ALLOWED` entry), 19, 21 to 27 and 29 to 33, and 34 for the whole item.

## Blockers

Child 1 (the library) and child 2 (the view's additions), and the item "`leafpeek run` shows the web page by default" (this
child rewrites the `web_page.py` that item restructures).
