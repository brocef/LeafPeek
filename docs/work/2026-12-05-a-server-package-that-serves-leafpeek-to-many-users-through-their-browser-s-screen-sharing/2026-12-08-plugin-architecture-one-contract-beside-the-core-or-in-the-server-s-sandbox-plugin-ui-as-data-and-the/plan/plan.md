# Plan: one plugin contract, plugin UI as data, and the overlay as a client of the server

This item's own implement step changes documents only. The code is in its three child items, made at this stage
(spec, "The parts"):

| Part | Child item (folder under this item) | Blocked by |
|---|---|---|
| A | `2026-12-15-the-game-s`: the view's `share`, the window's `frame`, and the overlay places a window share on the frame | nothing |
| B | `2026-12-15-plugins-bring`: no plugin web pages | the web redesign's web-app child and Market Analyzer child |
| C | `2026-12-15-the-overlay`: the overlay connects to a server | A; the server's held part; the overlay redesign's UI-parts child |

Each child plans its own steps when it reaches plan. Steps 1 to 4 below can be done in any order; step 5 is last.
This item completes when its own steps do, while its children are still open (spec, decision 15).

## Step 1. The design document

- **Changes** `docs/design.md`:
  - 12.5, the paragraph on the plugins that come with LeafPeek: drop "A plugin may bring its own web page …"; say
    instead that a plugin's panel is UI parts (`foundation.md` section 6) drawn by the web app and the overlay, and
    that plugin pages go with part B (decided 2026-12-15, this item).
  - 12.5, "The parts and where they run": add the table of the three ways of deploying (spec, "Where things run"),
    web-first, and that the overlay connects to a player's sign-in on a LeafPeek server (part C).
  - Section 2, after "Nothing in LeafPeek can reach back to the game": the paragraph of the spec's "Design section 2".
  - 12.8, at "for other computers see open question 10": the overlay draws a server's view (part C) and places a
    browser's window share on the game window's whole frame, by the view's `share` (part A).
  - 18, open question 10: marked answered: one overlay, the host's, draws every plugin, on the game's computer or
    connected to a server (this item).
  - 19: a dated entry, "Plugin architecture, spec review (2026-12-08) and review round (2026-12-15)", listing what
    changed: no plugin HTML, the overlay as a server's client, a window share placed on the window's frame rather than
    guessed from the picture's size, pairing bound to a secret, per-player data.
- **Done when:** spec acceptance criterion 1 holds; `grep -n "may bring its own web page" docs/design.md` finds
  nothing; `grep -n "frame" docs/design.md` finds the new text in 12.8.

## Step 2. The server epic's spec

- **Changes** `../spec/spec.md` (the epic's):
  - Non-goals: "Plugins that players upload" gains "postponed by the owner, 2026-12-08"; the bullet excluding the
    overlay for a server is replaced by a pointer to this item's part C.
  - "Plugin pages": a plugin's panel is UI parts drawn by the web app's components; no plugin page is served; the
    iframe and `Content-Security-Policy` text goes.
  - Acceptance criterion 10: replaced by "no plugin page is served (this item's part B, its criteria)".
  - "Decisions confirmed by the owner": the last bullet's "Plugin authors' own pages are theirs to write and are not
    affected" gains "reversed on 2026-12-08: no HTML from plugins (plugin-architecture item, decision 3)"; add the
    owner's 2026-12-08 decisions 1 and 2 and the 2026-12-15 Windows assumption, each with its date.
- **Done when:** spec acceptance criterion 2 holds, read against the epic's spec section by section.

## Step 3. The guides for plugin authors and display makers

- **Changes** `docs/plugins.md` "On a web page, and for other programs" and `docs/displays.md` "On a web page": one or
  two sentences each, naming this item, saying that `web/index.html` and `host.page()` are going and that new plugins
  should describe their UI with UI parts.
- **Done when:** spec acceptance criterion 3 holds. Nothing else in either guide changes now; parts A to C change
  them when they are built.

## Step 4. Notes on related items

Each as a comment (`tcw work comment <item>`), so the other items' owners see it:

- **The web-app child** (web redesign): the UI-parts contract is this spec's "The plugin contract"; the interim
  "Plugin's own page" frame is removed by part B. **This step removes its blocker on this item** (the spec, which holds
  the contract, is accepted by then): `tcw work edit leafpeek.work/2026-12-15-redesign-leafpeek-s-web-pages-from-scratch/2026-12-15-the-web-app-and-its-ui-parts-served-on-the-player-s-computer-replacing-the-local-page-and-panel-html
  --unblocked-by leafpeek.work/2026-12-05-a-server-package-that-serves-leafpeek-to-many-users-through-their-browser-s-screen-sharing/2026-12-08-plugin-architecture-one-contract-beside-the-core-or-in-the-server-s-sandbox-plugin-ui-as-data-and-the`.
  Its other blockers (the shared look and the UI-parts child) stay. The comment says why: part B, a child of this item,
  waits for the web-app child, so the two must not wait on each other.
- **The UI-parts child** (overlay redesign): `Host.send` accepts `input` (`plugin`, `id`, `text`); displays ignore
  unknown keys and draw an unknown part type as one `unknown` line (spec, "Displays ignore what they do not know"),
  so its overlay parsers should be written that way; part C tests it across versions.
- **The server's held part**: what part C needs from it (the WebSocket, `/pair` and the pairing records, the overlay
  list with Disconnect, `/settings` and `/logs`); what part A needs from it: (a) its share page sends the share kind it
  actually got (`track.getSettings().displaySurface`) to the host with every share, and (b) its pages say "LeafPeek
  cannot see the game" while the view's `status_bar` stays `null`; and that its notes of 2026-12-08 on the overlay's token are answered
  by the spec's "The token". Its request's "Added 2026-12-05" (keep `Host.page()` for plugins' own pages; this part
  removes `panel.html`) was already answered by a comment of 2026-12-15, made at the spec's review round: part B removes
  `Host.page()`, and the web-app child replaces `panel.html`.
- **The Market Analyzer stub** ("Keep the Market Analyzer's scans on the public server"): decision 6, per player
  for now; pooling is a later item of its own with a consent design.
- **The downloads item**: the overlay download carries its server's address in a file beside the program; "local
  overlay only" on Windows waits for the owner's browser check (spec, "If the Windows check fails").
  Points (a) and (b) were posted as a comment on the held part on 2026-12-15, at the spec's second review round; this
  step's comment repeats them with the rest.
- **Done when:** each comment is listed by `tcw work show` on its item, and `tcw work show` on the web-app child no
  longer lists this item among its blockers.

## Step 5. Checks

- **Runs** `tcw validate` and `.venv/bin/pytest`.
- **Done when:** spec acceptance criteria 4 (the children and their blockers, already made; the web-app child's
  blocker removed in step 4) and 5 hold: 0 errors, and the tests pass.

## Documentation Sync

Every entry checked for this item's own steps:

- `docs/design.md` [Design-Decision]: fires; step 1.
- `docs/plugins.md` [Public-Plugin-API] and `docs/displays.md` [Public-Display-API]: fire only as notices of what is
  coming; step 3. Their real changes are parts A, B and C's.
- `README.md` [Public-API], [Public-CLI-API], [Public-Engine-API]: do not fire now; part C adds `leafpeek overlay
  --server` and updates "Commands" then.
- `examples/`, `examples/web_page.py`: do not fire now; part B changes the web page that `examples/web_page.py`
  shows (`leafpeek/host/web_page.py:93` calls `host.page()`).
- `docs/compatibility.md` [Compatibility]: does not fire now; parts A and C change how browser pictures line up and
  add the overlay connected to a server.
- `docs/release-notes/upcoming/` [User-Visible]: does not fire now, since nothing a player or author uses changes;
  parts B and C write theirs.
- `CONTRIBUTING.md`, `AGENTS.md`, `docs/recordings.md`, `docs/game-data.md`, `docs/items.md`: do not fire.
- Capabilities and taxonomy (`../capabilities.yaml`): written by the parts that build each (A: `frame/shared-surface`,
  `apps/overlay`, `apps/displays`; B: `apps/displays`, `host/process`; C: `server/overlay-connection`,
  `overlay/overlay-pairing`, `overlay`).

## Verification

Tests cannot judge a design. The orchestrator's spec review of this spec and plan checks it; the owner answers the
spec's one question. What the parts' tests cannot check (drawings lining up on the real game, the owner's story on
Windows) is in the QA plan comment, scenarios 3 to 5.
