# Spec: the local web app, built and served

Child 3 of "The web app and its UI parts, served on the player's computer". Written 2026-12-17 at the spec stage.

The parent's spec (`../spec/spec.md`, accepted 2026-12-16T20:10Z) is the contract. This child takes its criteria 1 to 3, 5, 6,
13, 17 (the `ALLOWED` entry), 19, 21 to 27 and 29 to 33, criterion 28 in full (the app shell in `web/next-check/`), and 34 for
the whole item. The parent's plan, "Step 3" and its Decisions 4, 5, 9 and 10, says what this child delivers and which files it
touches. Nothing the parent settled is reopened here; this spec makes it exact against the code as it is on `main` at
`eba9bf34`, after children 1 and 2 and the run-by-default item merged.

Claims not checked in the code are marked **(assumption)**.

## Capability changes

| Capability | Change |
|---|---|
| `tools/plugins-web-page` (See the plugins on a web page while LeafPeek runs) | changed: the page is the new web app: a sidebar with each plugin's state, an Overview with "What is read", a page per plugin drawn from its UI parts (its own page in a framed card where it has one), Settings, and a plain sentence for how the connection and reading go. Run and Show on game replace the box per plugin. |
| `host/settings` (Change the core's and each plugin's settings) | changed: every setting of the core and of each plugin, text included, can also be changed on that web page, and is written to the same files |
| Taxonomy | new: `web-app` (the local web app in `web/local-app/`, built into `leafpeek/host/web/app/` and served by `leafpeek run`) |

`apps/displays` was changed by child 2. What this child adds for display authors (`/look.json`, `/mark.svg`, `/plugins/<name>`
for own pages only) is written in `docs/displays.md`, but changes no capability: the view and the messages are as child 2 left
them.

## Problem

What the code does today:

1. **The page players see is an inline string.** `leafpeek/host/web_page.py:14-65` (`PAGE`) is a page with its own colours
   (`:16`, `:18`), one 460 × 560 frame per plugin side by side, and a checkbox per plugin (`:26-37`). It has no navigation,
   no overview and no settings. `/` serves it (`:94-95`).
2. **Every plugin's panel is `panel.html` in a frame.** `/plugins/<name>` serves `Host.page(name)` (`web_page.py:100-106`),
   which is `panel.html` for every plugin without its own page (`leafpeek/host/host.py:292-295`). `panel.html` draws only
   rows, so the parts child 1 built (`web/library/src/parts/`) reach no player.
3. **The view's new keys are unused.** Child 2 added `reading`, `declarations`, each plugin's `settings` and `own_page`
   (`host.py:221-237`); nothing draws them, so the page still says "LeafPeek is not running." for every failure
   (`web_page.py:61`), and settings can only be changed in the files.
4. **The library's connection takes only status 200 as "taken"** (`web/library/src/connection/polling.ts:74`), but `/send`
   answers 204 when the host takes a message (`web_page.py:123`; `docs/displays.md:145`). Served as it is, every accepted
   click would show "LeafPeek did not answer." Its test checks 200 (`web/library/test/connection.test.ts:195-196`).
5. **The library has no pages.** `web/library/src/index.ts` exports parts, the reader, the look and the connection, but no
   sidebar, Overview, plugin page or Settings; `web/local-app/` does not exist, though the root `package.json` names it.
6. **Tests pin the old page.** `tests/test_host.py:498` looks for `iframe` in `/` and `postMessage` in
   `/plugins/progression_tracker`; `tests/test_web_page.py:169-173` checks `/` against `web_page.PAGE`;
   `tests/test_look.py:310` allows any hex colour in `host/web_page.py`.

The sweep for defects of the same kind (a page or a server that disagrees with what the host answers) was repository-wide
over `web/` and `leafpeek/host/`, `leafpeek/tools/`: Problem 4 is the only one found. The other inline pages
(`browser_check.html`, `browser_share.html`) are child 4's.

## Goals

1. The library gains the pages: an app shell, the sidebar, Overview with "What is read", a plugin's page laid out on the
   12-column grid, Settings, and the connection line and banners, all reading the view leniently.
2. A thin local app in `web/local-app/`, built by Vite into `leafpeek/host/web/app/`, committed with `built-from.json`, and a
   Python freshness test that needs no Node.
3. `web_page.py` serves the built app, `/look.json` and `/mark.svg`, and a plugin's own page only; `PAGE` goes.
4. The library's connection takes any 2xx answer from `/send` as "taken" (Problem 4).
5. Every check of criterion 34 passes for the whole item.

## Non-goals

- **The browser check's and the share's pages** (child 4, at qa).
- **The Market Analyzer drawn as parts** (part 2): its `web/index.html` stays, in the "Plugin's own page" card.
- **The server's pages and its `Connection`** (part 3). The shell leaves the sidebar's foot to its caller.
- **Capture, Shut down and LeafPeek's other controls on the page** (filed item, after this one).
- **`panel.html`, `Host.page()`, `standalone()` and the `G` message**: unchanged (parent Decision 17).
- **The wait on a body shorter than its `Content-Length`** (filed separately).
- **Any change to the view, the host's messages or the plugin protocol.** Everything the pages need is already in the view.
- **A browser driver in the tests** (such as Playwright). Pages are tested in jsdom with a fake `Connection`; what only a real
  browser shows is QA's (see Decision 9).

## Design

### The pages in the library

New in `web/library/src/pages/`, exported from the entry:

- **`App`**, the shell. It takes a `Connection`, the look (`Look | null`), the route to show, a function to go to another route,
  and an optional `foot` (the sidebar's foot; "On this computer" when none is given). It reads `window` and `document` nowhere,
  so Next.js can render it (criterion 28) and the server can route its own way.
- **A view reader** (`src/read/view.ts`) reads the parts of the view the pages need, leniently, as `read` does for a plugin's
  panel: `plugins` (name, title, `on`, `problem`, `own_page`, `shown`, `settings`, and the panel through `read`), `reading`,
  `declarations`, the core's `settings`, `notices` and `areas`. A missing or wrong key gives its empty value; it never throws.
  A plugin entry without a text `name` is left out. A `reading` that cannot be read counts as `waiting`.
- **Routes** are `{page: "overview"}`, `{page: "plugin", name}`, `{page: "settings", owner?}`. The local app writes them in the
  address's `#` part as `#/`, `#/plugin/<name>`, `#/settings`, `#/settings/<owner>`, with the name percent-encoded. Anything
  else shows the Overview. A plugin or owner the view does not have shows one line, "There is no plugin <name>.", with a link
  to the Overview.

### The sidebar and a plugin's state

The plain mark and "LeafPeek"; the connection line; Overview; "Plugins" with one entry per plugin in the view's order;
Settings; the foot. Each plugin's state is taken in this order: a non-empty `problem` is **Problem** (✕ in the `bad` tone);
else `on` true is **On** (a filled dot); else **Off** (a hollow ring). The word is the entry's accessible name suffix and its
tooltip, so the state never rests on colour alone. The entry for the page shown has `aria-current="page"`.

### Connection line and banners

The parent's table "Connection states" is followed word for word. Which row applies is decided in this order:

1. No look yet, or the connection is `connecting`: "Connecting to LeafPeek…".
2. The connection is `lost`: "LeafPeek is not running. Start it with leafpeek run."
3. The connection is `reconnecting`: "Reconnecting (N)…", N being the failed tries in a row.
4. Otherwise the view's `reading`: Reading, Waiting, or the `no_picture` row for its `reason`. A reason not in the table
   shows "No pictures of the game are arriving."

Every page shows the sentence as a banner at its top when it is not a Reading one, with the tone `warning` for rows 1, 3
and 4 and `bad` for row 2. While reconnecting or lost, the last view stays, dimmed, and every control that sends is
disabled (`Parts` without `send`, the switches and the settings fields).

The look and the first view: the local app fetches `/look.json` before it gives the shell a look, asking again each second
until it is answered, so the page recovers when LeafPeek starts after it. A `look.json` that cannot be read gives no marks
(`readLook`), never an error.

### Overview

A card per plugin, in the view's order, then "What is read".

- A plugin that is on draws, inside its card, its first `stat` or `section` (whichever comes first); when it has neither,
  its first 3 parts; when its panel is empty, the line "Nothing to show here." Each card's title links to its page.
- A plugin that is off says "Off" and has a Run switch.
- A plugin with a problem shows it as a `bad` line in its card, before anything else.
- "What is read" lists the seven panels of `panels.json` in its order: ✓ "in the picture" when any of the panel's keys is
  in `areas`, otherwise ? "not in the picture". A key in `areas` that no panel names adds nothing.

### A plugin's page

Its title; the switches **Run** (shows `on`; sends `{"type": "turn", "plugin", "on"}`) and **Show on game** (shows
`shown`; sends `{"type": "setting", "owner": <plugin>, "name": "shown", "value"}`); its `problem` as a `bad` banner; then its
parts on the 12-column grid as the parent's "Laying out a plugin's parts" says; then, when `own_page` is true, the card
"Plugin's own page".

- **Grid groups.** Top-level parts are grouped in order: each `notice` alone (a banner), each run of `stat`s (tiles, 3
  columns each), each `section` alone (a card titled with its title, 12 columns when it holds a `table` or `chart` at any
  depth, otherwise 6), and each run of the other types (one untitled card, 12 columns).
- **A part keeps what it holds across views** (open rows, a sort, a chosen range, unfolded sections, typed text) by the same
  key `Parts` uses today, its place among the plugin's top-level parts, its type and its id (`web/library/src/parts/Parts.tsx`,
  `partKey`). Grouping must not renumber places, so a group is keyed by its first part's key.
- **The own page's frame** loads `/plugins/<name>` with `sandbox="allow-scripts"` exactly, and talks the messages of
  `docs/displays.md` ("On a web page"): on `ready` it posts `{"type": "view", "plugin": <the plugin's entry>}`, and again on each
  new view; a `click` from that frame (told by `event.source`) is sent as `{"type": "click", "plugin", "id"}`.

### Settings

Owners are listed as "LeafPeek" (the core) and then each plugin by title, in the view's order. The form for one is built
from its `declarations` and its values (the core's `settings`, or the plugin's `settings`), as the parent's "Settings on the
page" says, with these details settled:

- A plugin's form begins with Run and Show on game, which send what the plugin page's switches send. Its declarations
  `started` and `shown` are not drawn a second time.
- The label is the name with `_` as spaces and a capital first letter; the description is under it; a `restart` setting adds
  "Applies when LeafPeek next starts."
- `boolean` is a switch and a setting with `choices` a list; both send when changed. `integer` and `number` are number fields
  with their limits; other `text` is a text field. A field sends on Enter or when it is left, only when its text differs from
  the value shown.
- **The page's own check.** An integer field takes an optional minus and digits only, a number field a decimal number
  JavaScript reads as finite; either must lie within the limits. When it does not fit, nothing is sent and the field says
  "Must be " and the words of `Setting.allowed` (`leafpeek/host/settings.py:201-211`), such as "Must be a whole number from 0
  to 30". A limit that is not a safe integer (beyond ±(2^53 − 1), child 2's Risks) is not checked by the page; the host still
  checks it and its reason is shown.
- **After sending.** "Saving…" until the view holds the sent value, then "Saved"; a refusal shows the host's reason instead.
  "Saved" stays until the field is changed again.
- A value changed elsewhere appears in the field unless the field has focus or holds unsent text.

### Serving

`leafpeek/host/web_page.py` keeps `listen`, `start` and `serve` and their checks (`Host` header on every request, `Origin`
on `POST`), so `leafpeek run` (`leafpeek/tools/run.py:155-162`), `leafpeek browser-app` (`leafpeek/tools/browser_app.py:41-54`)
and `examples/web_page.py` do not change. What a `GET` answers, with the path matched exactly as sent (no decoding, no query
taken off):

| Path | Answer |
|---|---|
| `/` | `index.html` of the build |
| one of `built-from.json`'s `outputs`, with a leading `/` | that file, its type from its extension (`.html`, `.js`, `.css`, `.svg`, `.png`, `.json`, else `application/octet-stream`) |
| `/view` | the view, as today |
| `/look.css`, `/look.json`, `/mark.svg` | `leafpeek.look.text(name)` as UTF-8, as `text/css`, `application/json`, `image/svg+xml` |
| `/plugins/<name>` | that plugin's own `web/index.html` with `Content-Security-Policy: sandbox allow-scripts`, only when `Host.page(name)` is not `PANEL`; otherwise 404 |
| anything else | 404 |

- The output list is read from `leafpeek/host/web/app/built-from.json` once, when the module first needs it. If it is missing
  or cannot be read, `/` and the app's files answer 500 with one sentence ("The web app is missing from this copy of
  LeafPeek; reinstall it, or rebuild it with npm run build:app."), and `/view`, `/send` and the look still answer.
- The app's files are sent with the parent's Content-Security-Policy (parent plan, Decision 10), word for word:
  `default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; frame-src 'self';
  frame-ancestors 'none'; base-uri 'none'; object-src 'none'; form-action 'none'`. `index.html` has no inline script, no
  `<style>` and no `style` attribute.
- `PAGE` is deleted. `POST /send` does not change.

### Building, and the freshness test

As the parent's "Building, and keeping the build current" and plan Decision 4 say. Settled here:

- **One command builds the app**: `npm run build:app` at the root (it builds the library, then the local app). The build
  empties `leafpeek/host/web/app/`, writes Vite's output there (`index.html`, `assets/…`, the app icon copied from
  `docs/brand/leafpeek-icon-256.png`), and last writes `built-from.json` from `web/local-app/built-from-rules.json`.
- **`built-from.json`** is `{"rules": <the rules file's hash>, "inputs": {path: sha256}, "outputs": {path: sha256}}`, paths with
  `/`, inputs from the repository's root, outputs from `leafpeek/host/web/app/`, both sorted. Text files are hashed with `\r\n`
  made `\n`, as the parent says.
- **The freshness test** (`tests/test_built_app.py`, no Node) recomputes both lists in the repository, and fails, naming
  `npm run build:app`, on any of the six differences the parent lists. Its failing cases run in a copy made in `tmp_path`.
- The committed build stays at most 600 KB (parent plan, "Measured"); over that, implement reports to the orchestrator before
  committing.

### The test plugin with every part

`tests/plugins/every_part/` (parent plan, Decision 5): a plugin that draws all ten part types, including a paged table with
`total` and `offset`, a row with `detail`, a chart with `ranges` and `clip`, chips with one `chosen`, and an input. A boolean
setting `many_rows` (off by default) adds an unpaged table of 1,500 rows, for timing a view at the limits. For QA the owner
copies the folder into `~/LeafPeekData/plugins/`.

### Documents changed in the same work

`docs/displays.md` (the web app and the library; `/look.json`, `/mark.svg`; `/plugins/<name>` for own pages only),
`docs/plugins.md` ("On a web page, and for other programs"), `docs/design.md` (`:1714` and `:1872`, the lines the parent named
as `:1714` and `:1858`), `docs/compatibility.md` (the browsers the app is checked in; Windows untested until its QA),
`CONTRIBUTING.md` (building the app, the freshness test, a conflicted build is cured by rebuilding, the look needs only
Python), `AGENTS.md` (never edit `leafpeek/host/web/app/` by hand), `README.md` (`:207`, what the page shows), and a release
note in `docs/release-notes/upcoming/` named after this item's folder.

### Tests that change

| Test | What happens |
|---|---|
| `tests/test_host.py:498` | `/` is the built app (its `index.html`); `/plugins/progression_tracker` is 404; `/view` as today |
| `tests/test_web_page.py:169-173` | `/` is compared with the built `index.html`, not `web_page.PAGE` |
| `tests/test_look.py:310` | `("host/web_page.py", ANY)` removed from `ALLOWED` |
| `web/library/test/connection.test.ts:195-196` | 204 is taken, as 200 is; 300 is not |
| `web/next-check/app/page.tsx` | also draws the app shell (criterion 28) |
| `tests/test_host.py:224`, `:442`; `tests/test_ui_parts_host.py:450-471`; `tests/test_host_process.py:90-91` | unchanged and passing |

## Decisions

1. **Run shows `on`, not `started`.** `turn` changes `started` (`host.py:340-341`), but a plugin turned off after crashing has
   `on` false and `started` true (`leafpeek/host/plugins.py:740-741`). Showing `on` tells the truth, and turning it on starts it.
2. **The state order is Problem, then On, then Off.** A plugin may be on and have a problem (a refused drawing,
   `plugins.py:569-571`); the problem is what the player needs to see.
3. **The connection's state comes before `reading`.** A `reading` from a view that is no longer arriving says nothing about now.
4. **`/send`'s 204 is fixed in the library, not the server.** `docs/displays.md:145` and three tests already promise 204; the
   library accepting any 2xx is the smaller change and matches what other displays were told.
5. **A view reader in the library, beside `read`.** The pages and the server need the same lenient reading of the view's
   other keys; putting it with `read` keeps one place to change.
6. **Paths matched as sent.** Nothing is decoded or joined, so `%2e%2e` and `..` cannot name a file (parent Decision 9).
   `/plugins/<name>` looks the name up in the host's plugins only.
7. **`look.json` is retried each second by the local app**, so a page opened before LeafPeek starts recovers by itself, as the
   view does.
8. **"Saving…" between taken and held.** The host writes a value on its next step (`host.py:342-343`), so "Saved" from the
   `/send` answer alone could show before the file holds it.
9. **Criterion 29's "Python-served run" is checked in two halves, with no browser in the tests.** A Python test checks what the
   server gives in each case (`reading` is `waiting` with no pictures; a stopped server refuses the connection; a `/view`
   held 3 seconds is not answered within the connection's 2 seconds), and a web test gives `PollingConnection` a fake `fetch`
   that does each of those and checks the sentence shown. QA step 9 sees it in a real browser. A browser driver would add a
   large dependency for one criterion.
10. **The build is run with `npm run build:app`**, a root script, so CONTRIBUTING.md and the freshness test's message name
    one command.
11. **`many_rows` on the every-part plugin** gives the 1 MB view the parent plan's "Verification" times, without a second
    plugin.

## Acceptance criteria

Numbers in brackets are the parent's. "The fake host" is a `Host` with `PushInput` and test plugins, served by `serve(host, 0)`.

**Serving**

1. [1] With the fake host served and a `node` and an `npm` on `PATH` that each write a file when run: `/` answers 200 with the
   built `index.html`, every `src` and `href` in it is answered 200, and neither file was written.
2. [2] `web_page.PAGE` does not exist. `/plugins/<name>` is 404 for a plugin without `web/index.html` and for an unknown name,
   and for a plugin with one answers that file with `Content-Security-Policy: sandbox allow-scripts`. `Host.page()` still gives
   `panel.html` for a plugin without its own page.
3. [3] `/x`, `/built-from.json`, `/assets/../index.html`, `/%2e%2e/web_page.py` and `/plugins/../plugin.yaml` are 404; a wrong
   `Host` header is 403 on `GET`; a `POST /send` without the page's `Origin` is 403.
4. [5] `tests/test_host_process.py:90-91` passes unchanged.
5. [6] `/look.css`, `/look.json` and `/mark.svg` answer 200 with `leafpeek.look.text(name)` encoded as UTF-8, with the types in
   "Serving".
6. Every app file is answered with the Content-Security-Policy in "Serving", word for word, and the built `index.html` has no
   `<script>` without `src`, no `<style>` and no `style=`.
7. With `built-from.json` removed (in a copy of the package folder), `/` answers 500 with the sentence in "Serving", and `/view`
   still answers 200.

**The build**

8. [13] In a copy of the `leafpeek` package in `tmp_path`, with one colour changed in its `look/look.json` and its
   `python -m leafpeek.look.build` run (its outputs inside the copy) with no `node` on `PATH`: the copy's `host/web/app/`,
   `built-from.json` included, is byte for byte the repository's, and a server run from the copy (a program started with the
   copy first on `PYTHONPATH`) answers `/look.css` with the new colour.
9. [19] The freshness test passes on the committed build, and, in a copy, fails naming `npm run build:app` when: a file in
   `web/library/src` changed; a file added under `web/local-app/`; the root `package-lock.json` changed; a file in
   `leafpeek/host/web/app/` changed; a file added there; a listed input or output removed. It passes when a text input's line
   endings are changed to `\r\n`.
10. [17] `("host/web_page.py", ANY)` is not in `tests/test_look.py`'s `ALLOWED`, and that test passes; `tests/test_web_library.py`'s
    hex search covers `web/local-app/` and passes.
11. `leafpeek/host/web/app/` holds at most 600 KB, and `pyproject.toml`'s package data takes every file in it.

**The app** (web tests with a fake `Connection` and the real `leafpeek/look/look.json`, unless said)

12. [21] With three plugins (on; off; on with a problem), the sidebar lists them in the view's order with the words "On",
    "Off", "Problem" in each entry's accessible name, and a dot, a ring and ✕ beside them.
13. [22] Run sends `{"type": "turn", "plugin": "<name>", "on": false}` for a plugin that is on; Show on game sends
    `{"type": "setting", "owner": "<name>", "name": "shown", "value": false}`. A Python test posts both to the fake host's
    `/send`, and `settings/plugins/<name>.yaml` then holds `started: false` and `shown: false`.
14. [23] `tests/plugins/kill_counter_rows`'s panel (as `docs/plugins.md` gives it) shows one untitled card of `lp-mono` rows in
    order, with their spaces kept, and its button sends `{"type": "click", "plugin", "id"}`.
15. [24] A paged table with `offset` 50, 50 rows and `total` 1240 shows "51–100 of 1,240"; Later sends `{"type": "page",
    "plugin", "id", "offset": 100}`; a header click does not re-sort it. An unpaged table sorts by a header click and keeps the
    sort when the next view arrives.
16. [25] A row with `detail` opens on click and stays open when a new view with the same row `id` arrives.
17. [26] An `input` sends `{"type": "input", "plugin", "id", "text"}` on Enter and on its button; a chip sends
    `{"type": "click", "plugin", "id"}` with its id.
18. [27] Settings for the core and for `tests/plugins/settings` (integer, number, boolean, text) shows every declared setting
    but a plugin's `started` and `shown`, which are its Run and Show on game. Each change sends a `setting` message whose
    `value` is a JSON number, `true`/`false` or text as declared; `capture_delay` 99 is not sent and the field says "Must be
    a whole number from 0 to 30"; a refused message shows the host's reason; "Saved" shows once the view holds the value.
    `font_set` is a list of exactly `auto`, `crossover`, `windows`, and choosing one sends it. A Python test posts one change
    of each kind to the fake host's `/send` and finds it in the settings file.
19. [29] Each row of the connection table shows its sentence, by a fake `Connection` for each; `per_second` `null`, 0 and 7
    show "Reading", "Reading · less than 1 a second" and "Reading · 7 a second"; each recovers to Reading when the next
    snapshot is connected and reading. Decision 9's two halves pass: the Python test of what the server gives, and the web
    test of `PollingConnection` with a fake `fetch` that refuses, holds an answer for 3 seconds, and answers `waiting`.
20. [30] Overview shows a card per plugin as in "Overview", and "What is read" with the seven panels in `panels.json`'s order:
    with `areas` holding only `hp_text` and `nonsense`, the status bar is ✓ "in the picture", the other six ? "not in the
    picture", and there is no line for `nonsense`.
21. [31] On a plugin page drawn from a panel holding every part type (a JSON fixture of the web tests), Tab reaches every button, switch, field, chip, table header, pager button,
    foldable row and chart range in document order. `styles.css` gives every focusable control in `.lp-app` an outline of
    `var(--focus-width)` with offset `var(--focus-offset)`, and `look.css` sets both to `2px`. Every toned value, row, chip
    and state dot has a mark or word beside its colour, except a part sent with `mark: "none"`.
22. [32] The view's `notices` and a plugin's `problem` show as banners with their tone's mark from the look given.
23. [33] A plugin with `own_page` shows the card "Plugin's own page" with a frame whose `sandbox` is exactly `allow-scripts`;
    on `ready` from that frame it posts the plugin's entry; a `click` it posts is sent as `{"type": "click", "plugin", "id"}`,
    and a `click` from any other window is not.
24. `PollingConnection.send` gives `{taken: true}` for 200 and 204, and the host's reason for 400.
25. A view with every key missing or of the wrong type draws the shell without throwing; an unknown route shows the Overview;
    `#/plugin/nobody` shows "There is no plugin nobody."
26. [28] `npm run check:next` passes with `web/next-check/app/page.tsx` drawing the app shell over a connection holding one
    fixed view.

**Checks**

27. [34] `.venv/bin/pytest`, `npm test` at the root, `npm run check:next`, `.venv/bin/leafpeek check-rules leafpeek/` and
    `tcw validate` pass.

## Risks

- **A view at the limits (about 1 MB) read 5 times a second.** Implement times reading and drawing it in Chrome with
  `many_rows` on, and writes the time in its review round. Over 100 ms, `PollingConnection` asks less often while the view is
  that large (parent's "Risks"); under it, nothing changes.
- **A stale or conflicted build.** The freshness test catches it; CONTRIBUTING.md says to rebuild rather than merge the files.
- **Hydration in Next.js.** The shell must render the same on the server and in the browser; it takes the route and the look
  as arguments and reads no browser global, and criterion 26 builds it.
- **A long text setting.** `/send` refuses a body over 10,000 bytes with "Not a message LeafPeek understands."
  (`web_page.py:68-69`); a text setting that long is not expected and gets that reason. Accepted.
- **CSP and React's styles.** React sets `style` through the DOM, which `style-src 'self'` allows, unlike a `style` attribute
  written in HTML **(assumption, checked at implement in Chrome and Safari)**.
- **Windows.** The freshness test on a Windows checkout and the Windows QA steps wait for the Windows session;
  `docs/compatibility.md` marks the web app untested on Windows until then.

## For the orchestrator

No product decision of the parent is changed. Two narrowings were decided here and can be overruled:

- **Criterion 29's "Python-served run"** is checked as two halves with no browser in the tests (Decision 9); a real browser
  sees it only in QA step 9.
- **Problem 4 (`/send`'s 204)** is fixed in the library, which child 1 delivered and is completed; its connection test
  changes with it (Decision 4).
