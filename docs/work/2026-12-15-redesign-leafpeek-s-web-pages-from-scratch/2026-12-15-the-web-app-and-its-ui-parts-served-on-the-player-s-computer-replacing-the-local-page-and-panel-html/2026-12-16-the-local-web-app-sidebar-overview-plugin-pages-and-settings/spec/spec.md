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
6. **Tests pin the old page.** `tests/test_host.py:499` looks for `iframe` in `/` and `postMessage` in
   `/plugins/progression_tracker`, and `:500` asks three paths that must stay 404; `tests/test_web_page.py:169-173` checks `/` against `web_page.PAGE`;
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
5. Every check of criterion 27 (the parent's 34) passes for the whole item.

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
  so Next.js can render it (criterion 26) and the server can route its own way.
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

The parent's table "Connection states" is followed word for word. Which row applies is decided in this order, the
connection's own state first, so a page opened while LeafPeek is stopped says so rather than "Connecting…" for ever:

1. The connection is `lost`: "LeafPeek is not running. Start it with leafpeek run."
2. The connection is `reconnecting`: "Reconnecting (N)…", N being the failed tries in a row.
3. The connection is `connecting`, or there is no look yet: "Connecting to LeafPeek…".
4. Otherwise the view's `reading`: Reading, Waiting, or the `no_picture` row for its `reason`. A reason not in the table
   shows "No pictures of the game are arriving."

Every page shows the sentence as a banner at its top when it is not a Reading one, with the tone `bad` for row 1 and
`warning` for rows 2, 3 and 4. While reconnecting or lost, the last view stays, dimmed, and every control that sends is
disabled (`Parts` without `send`, the switches and the settings fields).

The look and the first view: the local app fetches `/look.json` before it gives the shell a look, asking again each second
until it is answered, so the page recovers when LeafPeek starts after it. After 3 fetches in a row that fail (no answer, a
status other than 200, or text that is not JSON), it gives the shell `readLook({})` (no marks, the words still shown) and keeps
asking each second; the first good answer replaces it. A `look.json` that is JSON but cannot be read gives no marks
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
  columns each), each `section` alone (a card, 12 columns when it holds a `table` or `chart` at any depth, otherwise 6; the
  card has no title of its own, as the `Section` part's heading, its fold button, is its title), and each run of the other types (one untitled card, 12 columns).
- **A part keeps what it holds across views** (open rows, a sort, a chosen range, unfolded sections, typed text) by the same
  key `Parts` uses today, its place among the plugin's top-level parts, its type and its id (`web/library/src/parts/Parts.tsx`,
  `partKey`). Grouping must not renumber places, so a group is keyed by its first part's key, and `PartList`
  (`Parts.tsx:40-47`, which numbers its parts from 0 today) gains a starting place, so a group's parts keep their top-level
  places.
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
  checks it and its reason is shown. An integer field whose text is beyond ±(2^53 − 1) is not sent, whatever the limits, since
  JavaScript cannot hold it exactly; the field says "Too large for this page; change it in the settings file."
- **After sending.** "Saving…" until the view holds the sent value, then "Saved"; a refusal shows the host's reason instead.
  If no view holds the sent value within 5 seconds of the host taking it, the field says "Not saved; see the notices.". That
  is a message taken but never applied: the host logs it (`host.py:346-347`), and any problem it reported shows as a notice
  for 10 seconds (`host.py:34`, `:377`). "Saved" and "Not saved" stay until the field is changed again.
- **"Saved" means the view holds the value, not that the file does.** When writing the file fails, the host keeps the value
  until it ends and says so in a notice ("… could not be saved (…); its values hold until LeafPeek ends",
  `settings.py:477-483`, `:575`), so the field says "Saved" and the notice beside it says the file was not written. Telling
  those apart needs the view to say which values are unsaved, a view change this child does not make (see "For the
  orchestrator").
- A value changed elsewhere appears in the field unless the field has focus or holds unsent text.

### Serving

`leafpeek/host/web_page.py` keeps `listen`, `start` and `serve` and their checks (`Host` header on every request, `Origin`
on `POST`), so `leafpeek run` (`leafpeek/tools/run.py:155-162`), `leafpeek browser-app` (`leafpeek/tools/browser_app.py:41-54`)
and `examples/web_page.py` do not change. What a `GET` answers, with the path matched exactly as sent (no decoding, no query
taken off), except the name part of `/plugins/<name>`:

| Path | Answer |
|---|---|
| `/` | `index.html` of the build |
| one of `built-from.json`'s `outputs`, with a leading `/` | that file, its type from its extension (`.html`, `.js`, `.css`, `.svg`, `.png`, `.json`, else `application/octet-stream`) |
| `/view` | the view, as today |
| `/look.css`, `/look.json`, `/mark.svg` | `leafpeek.look.text(name)` as UTF-8, as `text/css`, `application/json`, `image/svg+xml` |
| `/plugins/<name>` | `<name>` percent-decoded (`urllib.parse.unquote`, strict UTF-8; one that does not decode is 404) and looked up among the host's plugins by name, never joined to a path; that plugin's own `web/index.html` with `Content-Security-Policy: sandbox allow-scripts`, only when `Host.page(name)` is not `PANEL`; otherwise 404 |
| anything else | 404 |

- The output list is read from `leafpeek/host/web/app/built-from.json` **on every request** for `/` or for an app file, and
  nothing of it is kept. If it is missing or cannot be read, that request answers 500 with one sentence ("The web app is
  missing from this copy of LeafPeek; reinstall it, or rebuild it with npm run build:app."), and the next request reads it
  again; `/view`, `/send` and the look still answer. A list that is JSON of the wrong shape (such as `null`, or
  `{"outputs": null}`; anything but an object whose `outputs` maps paths to text) is treated as missing, with the same 500
  and sentence, never an unhandled exception. A file the list names that is missing or unreadable on disk answers 500
  with the same sentence, never an unhandled exception (Decision 12).
- The app's files are sent with the parent's Content-Security-Policy (parent plan, Decision 10), word for word:
  `default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; frame-src 'self';
  frame-ancestors 'none'; base-uri 'none'; object-src 'none'; form-action 'none'`. `index.html` has no inline script, no
  `<style>` and no `style` attribute.
- `PAGE` is deleted. `POST /send` does not change.

### Building, and the freshness test

As the parent's "Building, and keeping the build current" and plan Decision 4 say. Settled here:

- **One command builds the app**: `npm run build:app` at the root, which runs the local app's own `build`. That script builds
  the library (`@leafpeek/web`) first, so no way of building the app bundles an old `web/library/dist/`. The build
  empties `leafpeek/host/web/app/`, writes Vite's output there (`index.html`, `assets/…`, the app icon copied from
  `docs/brand/leafpeek-icon-256.png`), and last writes `built-from.json` from `web/local-app/built-from-rules.json`.
- **`built-from.json`** is `{"rules": <the rules file's hash>, "inputs": {path: sha256}, "outputs": {path: sha256}}`, paths with
  `/`, inputs from the repository's root, outputs from `leafpeek/host/web/app/`, both sorted. Text files are hashed with `\r\n`
  made `\n`, as the parent says.
- **Inputs are files Git tracks.** Both the build's recording (`record-build.mjs`) and the freshness test take the inputs from
  `git ls-files` (the files in Git's index, so a new file counts once it is added) under the parent's input folders and files,
  less the parent's exclusions. An untracked file, such as an editor's scratch file, is never an input (Decision 13).
- **Every file Vite bundled from the repository is an input.** A tracked file can import an untracked one, which Vite would
  bundle and the record would leave out. So the build fails, naming the file, if any module Vite bundled from the repository's
  own files is not among the recorded inputs. Modules under `node_modules` are covered by `package-lock.json`, and modules
  under `web/library/dist/` by `web/library`'s inputs, from which the build has just made them; every other bundled file
  must be a recorded input itself.
- **Every input's kind is known.** The rules list the text extensions (the parent's eleven, and `.snap`, `.mts`, `.cts`,
  `.yml`) and the binary ones (`.png`). An input whose extension is in neither list fails the freshness test and the build,
  naming the file, so a new kind of file is never hashed the wrong way silently.
- **The freshness test** (`tests/test_built_app.py`, no Node) recomputes both lists in the repository, and fails, naming
  `npm run build:app`, on any of the six differences the parent lists. Its failing cases run in a copy made in `tmp_path`.
- The committed build stays at most 600 KB (parent plan, "Measured"). The test of criterion 11 enforces it, so a larger
  build fails `.venv/bin/pytest`; raising the limit is the orchestrator's decision, and implement reports to it before
  committing.

### The test plugin with every part

`tests/plugins/every_part/` (parent plan, Decision 5): a plugin that draws all ten part types, including a paged table with
`total` and `offset`, a row with `detail`, a chart with `ranges` and `clip`, chips with one `chosen`, and an input. For QA the
owner copies the folder into `~/LeafPeekData/plugins/`.

**`many_rows`**, a boolean setting (off by default), fills the drawing to just under every limit of a drawing at once, for
timing a view at the limits. A table of 1,500 rows would be refused: `MOST_PANEL` (1,500, `leafpeek/host/plugins.py:57`)
counts table rows and their cells together, with every other part, piece and range. With it on, the whole drawing (the
every-part parts included) holds:

- **panel entries** between 1,470 and 1,500 (`MOST_PANEL`): an unpaged table of five columns adds 6 entries a row (the row and
  its five cells, each a number cell with every field that holds no text). The every-part parts already use part of the limit (the paged table's rows and their cells among them), so
  the table's number of rows is not estimated here: implement counts the whole drawing with `check_panel` and a `Count` and
  gives the table as many rows as bring the total into the range;
- **letters** between 19,600 and 19,800, 200 under `MOST_LETTERS` (20,000), mostly Hangul, as players' names are, almost all in
  the ids, so the view's size approaches the worst case the parts item measured (992,352 bytes, `plugins.py:52-55`). The 200
  left over are for a search's notice, the input's value and later pages' longer names (implement round 3);
- **chart points** between 3,920 and 4,000 (`MOST_POINTS`), in one more chart, almost all in its band (three numbers a point);
- **ids** between 196 and 200 (`MOST_IDS`), on the table's first rows;
- **data** under 200,000 bytes (`MOST_DATA`), of Hangul.

With ids as long as the letters allow and numbers at their widest, the view is at least 900,000 bytes, and the line the plugin
writes stays under the 1,000,000 bytes the host reads of one message (review round 1). The view's JSON writes every letter
outside ASCII as `\uXXXX`, six bytes for Hangul, not three; the worst case above had 2,000 shapes, for which the data stands in
here, as shapes would cover the game.

The numbers are fixed in its `main.py`; a Python test checks each count against the real limits (criterion 28), so a change of
a limit that the plugin does not follow fails a test.

### Documents changed in the same work

`docs/displays.md` (the web app and the library; `/look.json`, `/mark.svg`; `/plugins/<name>` for own pages only),
`docs/plugins.md` ("On a web page, and for other programs"), `docs/design.md` (`:1714` and `:1872`, the lines the parent named
as `:1714` and `:1858`), `docs/compatibility.md` (the browsers the app is checked in; Windows untested until its QA),
`CONTRIBUTING.md` (building the app, the freshness test, a conflicted build is cured by rebuilding, the look needs only
Python, and a change under `web/library/` changes an input, so a change only to its tests, in `web/library/test/`, still needs
`npm run build:app`), `AGENTS.md` (never edit `leafpeek/host/web/app/` by hand), `README.md` (`:207`, what the page shows), and a release
note in `docs/release-notes/upcoming/` named after this item's folder.

### Tests that change

| Test | What happens |
|---|---|
| `tests/test_host.py:499-500` | `/` is the built app (its `index.html`); `/plugins/progression_tracker` is 404; `/view` as today; `:500`'s three 404s stay |
| `tests/test_web_page.py:169-173` | `/` is compared with the built `index.html`, not `web_page.PAGE` |
| `tests/test_look.py:310` | `("host/web_page.py", ANY)` removed from `ALLOWED` |
| `web/library/test/connection.test.ts:195-196` | 204 is taken, as 200 is; 300 is not |
| `web/next-check/app/page.tsx` | also draws the app shell (criterion 26) |
| `tests/test_ui_parts_host.py:450-464` | gains criterion 5's `/look.json` and `/mark.svg` beside its `/look.css` (the one file for criterion 5's test) |
| `tests/test_host.py:224`, `:442`; `tests/test_ui_parts_host.py:465-471`; `tests/test_host_process.py:90-91` | unchanged and passing |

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
6. **Paths matched as sent.** Nothing is decoded or joined, so `%2e%2e` and `..` cannot name a file (parent Decision 9). The
   one exception is `/plugins/<name>`'s name, which is percent-decoded because the page percent-encodes it in the frame's
   address (a plugin's name is its folder's name, `plugins.py:112`, and may hold a space); the decoded name is only looked up
   among the host's plugins, so it never names a file either.
7. **`look.json` is retried each second by the local app**, so a page opened before LeafPeek starts recovers by itself, as the
   view does. After 3 failures the page is drawn with no marks rather than waiting, since words carry every state.
8. **"Saving…" between taken and held.** The host writes a value on its next step (`host.py:342-343`), so "Saved" from the
   `/send` answer alone could show before the file holds it.
9. **Criterion 29's "Python-served run" is checked in two halves, with no browser in the tests.** A Python test checks what the
   server gives in each case (`reading` is `waiting` with no pictures; a stopped server refuses the connection; a `/view`
   held 3 seconds is not answered within the connection's 2 seconds), and a web test gives `PollingConnection` a fake `fetch`
   that does each of those and checks the sentence shown. QA step 9 sees it in a real browser. A browser driver would add a
   large dependency for one criterion.
10. **The build is run with `npm run build:app`**, a root script, so CONTRIBUTING.md and the freshness test's message name
    one command.
11. **`many_rows` on the every-part plugin** gives the view at the limits that the parent plan's "Verification" times, without
    a second plugin. It fills every limit at once, not only rows, since the limits are counted together; the view's real size
    is measured, not assumed to be 1 MB.
12. **`built-from.json` is read on every request for the app, not once.** A developer who runs `npm run build:app` while
    `leafpeek run` is running gets the new build on the next reload, without restarting; a page already open keeps working,
    as its script and styles are already loaded. The list is a few kilobytes and is read only when the page loads, never for
    `/view`. Holding one copy of every file from the first read was the other choice; it was not taken because a rebuild would
    then show nothing until a restart, and a missing list at the first request would need its own retry rule anyway. During a
    rebuild the list is missing (it is written last), and those requests answer 500 until it is back. A rebuild between a
    browser loading `/` and fetching the hashed files that `index.html` names can make that one load fail, since the old
    files are gone; a reload fixes it. This is accepted: rebuilding while playing is a developer's action, not a player's.
    JSON of the wrong shape is treated as a missing list, as "Serving" says.
13. **Inputs come from Git.** A build made in a working folder with an untracked file in `web/local-app/` would otherwise
    record a file that no other checkout has, and the freshness test would fail everywhere else.

## Acceptance criteria

Numbers in brackets are the parent's. "The fake host" is a `Host` with `PushInput` and test plugins, served by `serve(host, 0)`.

**Serving**

1. [1] With the fake host served and a `node` and an `npm` on `PATH` that each write a file when run: `/` answers 200 with the
   built `index.html`, every `src` and `href` in it is answered 200, and neither file was written.
2. [2] `web_page.PAGE` does not exist. `/plugins/<name>` is 404 for a plugin without `web/index.html` and for an unknown name,
   and for a plugin with one answers that file with `Content-Security-Policy: sandbox allow-scripts`; a plugin with its own
   page in a folder named `own page` (with a space) is answered at `/plugins/own%20page`. `Host.page()` still gives
   `panel.html` for a plugin without its own page.
3. [3] `/x`, `/built-from.json`, `/assets/../index.html`, `/%2e%2e/web_page.py` and `/plugins/../plugin.yaml` are 404; a wrong
   `Host` header is 403 on `GET`; a `POST /send` without the page's `Origin` is 403.
4. [5] `tests/test_host_process.py:90-91` passes unchanged.
5. [6] `/look.css`, `/look.json` and `/mark.svg` answer 200 with `leafpeek.look.text(name)` encoded as UTF-8, with the types in
   "Serving".
6. Every app file is answered with the Content-Security-Policy in "Serving", word for word, and the built `index.html` has no
   `<script>` without `src`, no `<style>` and no `style=`.
7. With the module's app folder pointed at a copy: with `built-from.json` removed, `/` answers 500 with the sentence in
   "Serving" and `/view` still answers 200; with it put back, the next `/` answers 200 (nothing was kept); with it holding text
   that is not JSON, `/` answers 500; with it holding `null`, and then `{"outputs": null}`, `/` answers 500 with the same
   sentence each time; with a listed asset deleted, that asset answers 500 with the same sentence and the server
   still answers `/view`.

**The build**

8. [13] In a copy of the `leafpeek` package in `tmp_path`, with one colour changed in its `look/look.json` and its
   `python -m leafpeek.look.build` run (its outputs inside the copy) with no `node` on `PATH`: the copy's `host/web/app/`,
   `built-from.json` included, is byte for byte the repository's, and a server run from the copy (a program started with the
   copy first on `PYTHONPATH`) answers `/look.css` with the new colour.
9. [19] The freshness test passes on the committed build, and, in a copy, fails naming `npm run build:app` when: a file in
   `web/library/src` changed; a file added under `web/local-app/`; the root `package-lock.json` changed; a file in
   `leafpeek/host/web/app/` changed; a file added there; a listed input or output removed; a file with the extension `.xyz`
   added and staged under `web/local-app/` (failing as an unknown kind, naming the file). It passes when a text input's line
   endings are changed to `\r\n`; when an untracked file is added under `web/local-app/`; and when
   `web/library/look/look.css` differs (the look is not an input). The copies are Git repositories made in `tmp_path`, and
   "added" means added and staged there.
10. [17] `("host/web_page.py", ANY)` is not in `tests/test_look.py`'s `ALLOWED`, and that test passes; `tests/test_web_library.py`'s
    hex search covers `web/local-app/` and passes.
11. `leafpeek/host/web/app/` holds at most 600 KB (a test fails over it), and `pyproject.toml`'s package data takes every
    file in it.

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
    a whole number from 0 to 30"; an integer field holding `9007199254740992` is not sent and says "Too large for this page;
    change it in the settings file."; a refused message shows the host's reason; "Saved" shows once the view holds the value,
    and "Not saved; see the notices." shows when the host took it and no view holds it 5 seconds later (on a fake clock).
    `font_set` is a list of exactly `auto`, `crossover`, `windows`, and choosing one sends it. A Python test posts one change
    of each kind to the fake host's `/send` and finds it in the settings file.
19. [29] Each row of the connection table shows its sentence, by a fake `Connection` for each; `per_second` `null`, 0 and 7
    show "Reading", "Reading · less than 1 a second" and "Reading · 7 a second"; each recovers to Reading when the next
    snapshot is connected and reading. Decision 9's two halves pass: the Python test of what the server gives, and the web
    test of `PollingConnection` with a fake `fetch` that refuses, holds an answer for 3 seconds, and answers `waiting`. A
    snapshot that is `lost` or `reconnecting` with no look shows its own sentence, not "Connecting to LeafPeek…"; after 3
    failed `/look.json` fetches the local app draws the shell with `readLook({})`, and with the real look once one is answered.
    And the shared case file `tests/web_cases/answers.json` (below) passes on both sides.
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

**Added after the spec review**

28. With `many_rows` on, the every-part plugin's drawing passes `Drawing.of` with no problem, and its counts lie in the ranges of
    "The test plugin with every part" (entries 1,470 to 1,500, letters 19,600 to 19,800, points 3,920 to 4,000, ids 196 to
    200), checked against `plugins.py`'s constants; after a search and on the last full page, with and without a search, it
    still passes every limit; served by the fake host, its view entry has an empty `problem`.
29. **The server's answers, shared.** `tests/web_cases/answers.json` states, for each case, the request (method, path, body,
    and whether the page's `Origin` is sent) and the answer (status and exact body): `/view` 200 with a JSON object; `/send`
    with a message the host takes, 204 with an empty body; with `capture_delay` 99, 400 with the host's exact reason; with the
    body `[1`, 400 with "Not a message LeafPeek understands."; without the page's `Origin`, 403. Each case also states what
    `PollingConnection` makes of that answer (`{taken: true}`, the reason, or "LeafPeek did not answer."; a view). A Python
    test posts each case to the real server over the fake host and checks status and body; a web test answers each case's
    status and body to `PollingConnection` through a fake `fetch` and checks what it makes of it. Both read the one file from
    where it is, as `tests/ui_parts/` is read; there is no copy.
30. **The hand copies match their sources.** A Python test compares the web tests' copy of the core's declarations (a JSON
    file beside `views.ts`, which imports it) with `host.view()`'s, and `web/library/test/pages/kill-counter.json` with the
    panel `tests/plugins/kill_counter_rows` draws in the fake host.

**Checks**

27. [34] `.venv/bin/pytest`, `npm test` at the root, `npm run check:next`, `.venv/bin/leafpeek check-rules leafpeek/` and
    `tcw validate` pass.

## Risks

- **A view at the limits read 5 times a second.** Implement measures the view's real size in bytes with `many_rows` on, and
  times reading and drawing it, and writes both in its round. `PollingConnection` asks every 1,000 ms instead of 200 while the
  last view's text is over 300,000 bytes of UTF-8, whatever the timing (review round 1's decision, replacing "over 100 ms, while
  the view is over 500 KB"); a usual view is a few kilobytes, so players see no change.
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

No product decision of the parent is changed. Every place where this spec checks less than, or other than, the parent's
criterion says is named here, and each can be overruled.

### Narrowings of the parent's criteria

- **Parent criterion 1** (here 1). The parent says `leafpeek run` and `leafpeek browser-app` serve the app and never run Node.
  This child checks `serve()` over the fake host, which both commands call unchanged (`run.py:155-162`,
  `browser_app.py:41-54`), not the two commands themselves. Its `node` and `npm` write a file when run rather than fail, so a
  call whose failure is swallowed is still caught.
- **Parent criterion 6** (here 5). The parent says the look's files are served "byte for byte". This child compares the answer
  with `leafpeek.look.text(name)` as UTF-8, which is what the server sends. `text()` reads with Python's newline handling, so
  on a checkout whose files have `\r\n` endings the answer has `\n` and differs from the file's bytes; on the repository's
  checkouts (`\n`) they are the same.
- **Parent criterion 13** (here 8 and 9). The parent says `.venv/bin/pytest` passes after a look change with no Node. This child
  runs the freshness check and the server in a copy instead of the whole test run in the repository, and adds the case that
  the freshness check passes when `web/library/look/look.css` differs, which is what a look change does to the inputs' folders.
- **Parent criterion 29** (here 19 and 29). The parent asks for a Python-served run. This child checks it in two halves with
  no browser in the tests (Decision 9), held together by the shared case file of criterion 29, whose two sides would have
  caught `/send`'s 204 (Problem 4). A real browser sees it only in QA step 9.
- **Parent criterion 31** (here 21). The parent asks that Tab follow reading order and that each control "shows" a 2-pixel
  ring. jsdom draws nothing, so this child checks document order, and checks the ring by reading the rule in `styles.css` and
  the two sizes in `look.css`; the ring as drawn is QA step 12's.

Also decided here: **Problem 4 (`/send`'s 204)** is fixed in the library, which child 1 delivered and is completed; its
connection test changes with it (Decision 4).

### The review's questions

1. *Does "Saving…" ever end when no view holds the value?* Yes. After 5 seconds of the host having taken it, the field says
   "Not saved; see the notices." ("Settings", "After sending"). One case it does not cover: when the file cannot be written,
   the host still holds the value, so the view has it and the field says "Saved", with the host's notice that it could not be
   saved beside it. Showing "Not saved" there needs the view to name unsaved values; that is a change to the view (child 2's
   area) and is left for the orchestrator to file or decline.
2. *Does criterion 11 enforce 600 KB itself?* Yes: its test fails over 600 KB, so a larger build cannot pass
   `.venv/bin/pytest`; raising the limit is the orchestrator's decision.
3. *Does a section's card add a second title over `Section`'s fold button?* No. The card is a frame with no title of its own;
   the `Section` part draws the only title, its heading with the fold button (`web/library/src/parts/Section.tsx:13-17`).
