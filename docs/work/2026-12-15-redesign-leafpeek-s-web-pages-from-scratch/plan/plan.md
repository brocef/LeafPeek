# Plan: LeafPeek's web pages, redesigned

This item is carried out through three child items, in the order below. Each child plans its own steps when it
reaches plan. Spec: `../spec/spec.md`; the shared look is in the overlay item's `spec/foundation.md`.

## Step 0. The owner approves the mockups

- **Does:** the owner opens `spec/mockups/index.html` and answers the spec's two questions (dark only, sidebar),
  together with the overlay item's step 0.
- **Done when:** a comment on this item records the approval. No child moves past request before it.

## Step 1. The web app, served locally (child 1)

Blocked by the overlay item's child 1 (the look file) and child 3 (UI parts in the protocol).

- **Files:** new `web/` (TypeScript, React, a Vite build, Vitest tests): `web/package.json`, `web/src/parts/*` (one
  component per part), `web/src/pages/*` (Overview, Plugin, Settings), `web/src/connection.ts`, `web/src/look.css`
  (copied from `leafpeek/look/look.css` by the build); the built files in `leafpeek/host/web/app/`;
  `leafpeek/host/web_page.py` (serves them, drops `PAGE`); `leafpeek/host/web/panel.html` deleted;
  `leafpeek/host/host.py` `page()` (a plugin's own `web/index.html` still served, for the frame inside a card);
  `pyproject.toml` (packages the built app); a check, run by the tests, that fails when the built app is older than
  `web/src`; tests: a new `tests/test_web_page.py` and `web/src/**/*.test.tsx`.
- **Done when:** spec criteria 1 to 4 and 6 to 8 pass; `leafpeek run --page` works on a computer with no Node.

## Step 2. The Market Analyzer's page as parts (child 2)

- **Files:** `leafpeek/plugins/market_analyzer/main.py` (sends `input`, `stat`, `chart`, `table`, `section` parts;
  answers `input` messages), `leafpeek/plugins/market_analyzer/web/index.html` deleted, its tests.
- **Done when:** spec criterion 5 passes; its overlay drawings are unchanged.

## Step 3. The server's pages (child 3)

Blocked by step 1, the server epic's part "the rest of the LeafPeek server" and the queue item.

- **Files:** in the server's Next.js app (`server/`, planned by the server epic): the sign-in, share, queue and
  account pages, importing the components from `web/`.
- **Done when:** spec criterion 9 passes in the owner's QA; if the queue item's decisions change the queue page, its
  mockup is revised and approved first.

## Documentation Sync

- `docs/displays.md` "On a web page" and `docs/plugins.md` "On a web page, and for other programs" — step 1 (the app,
  parts on the page, a plugin's own page kept in a frame) and step 2 (no built-in plugin brings HTML).
- `docs/design.md` 12.5 (the page; the Market Analyzer's page) — steps 1 and 2.
- `CONTRIBUTING.md` — how to build the web app (Node for building only); step 1. Owned by another agent today: hand
  the paragraph to whoever owns it then.
- Capabilities records named in `../capabilities.yaml` — steps 1 and 2.
- The server epic's spec, "Plugin pages" — step 3, with the server's own documentation.

## Verification

What the tests cannot check, done by the owner in QA (the QA plan comment on this item):

- The look in Chrome and Safari next to the overlay on the same screen: one product.
- The Market Analyzer's search against the owner's real database.
- The server's pages, when the server part ships.

## Coordination

- Decision 1 of the spec answers the plugin-architecture item's open question 1 (a prebuilt app on one computer);
  the orchestrator records it on that item.
