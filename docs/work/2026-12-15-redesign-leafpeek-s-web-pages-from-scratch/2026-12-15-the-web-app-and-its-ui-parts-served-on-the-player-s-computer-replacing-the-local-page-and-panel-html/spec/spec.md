# Spec: the web app and its UI parts, served on the player's computer

Work item: part 1 of "Redesign LeafPeek's web pages from scratch". Written 2026-12-16 at the spec stage. The owner asked for
autonomous work, so open questions are settled here, each with its reason (section "Decisions"). Claims not checked in the code
are marked **(assumption)**.

What this item honours, besides its request:

- The parent's spec (`../spec/spec.md`): "The app", "UI parts on the web", "Where the code lives", and its acceptance
  criteria 1 to 4 and 6 to 8. Its approved mockups `overview.html` and `settings.html`.
- The overlay item's `foundation.md` section 6 (the parts), and the UI-parts item's spec, "The parts" and "Displays are lenient".
- Every comment on this item. The ones that change the parent's wording are listed in "What the comments changed", below.

## Capability changes

| Capability | Change |
|---|---|
| `apps/displays` (Show plugins on my own display) | changed: the view also says how reading goes (`reading`), what settings exist (`declarations`) and each plugin's setting values; `panel.html` is gone, so only a plugin with a page of its own has one; `/send` says why it refused a message |
| `tools/plugins-web-page` (See the plugins on a web page while LeafPeek runs; made by the item "`leafpeek run` shows the web page by default") | changed: the page is the new web app: a sidebar, an Overview, a page per plugin drawn from its UI parts, Settings, and plain connection states |
| `host/settings` | changed: every setting of the core and of each plugin, text included, can be changed on the web page |
| `host/process` | changed: the `G` message answers with a `problem` for a plugin without a page of its own, since `panel.html` is gone |
| Taxonomy | new: `web-library` and `web-app` |

## Problem

The parent's "Problem" table holds. What this part fixes, from the code:

1. **The local page is a string of HTML inside Python.** `leafpeek/host/web_page.py:14-65` is one inline page with its own
   colours (`#12171c` behind, `#dde` text, `:16`) and a 460 × 560 frame per plugin, side by side (`:18`). It has no navigation, no
   overview and no settings: only a checkbox per plugin that sends `turn` (`:26-29`).
2. **Every plugin's panel is a page in a frame.** Each frame loads `/plugins/<name>` (`:33`), which is `panel.html` for any
   plugin without a page of its own (`leafpeek/host/host.py:32`, `:264-267`). `panel.html` draws only `row` parts; every other
   part is the line "Needs a newer LeafPeek" (`leafpeek/host/web/panel.html:29-37`). So tables, stats, charts, chips and
   inputs, which the protocol now carries, cannot be seen on the page at all.
3. **One sentence for every failure.** Any failed request shows "LeafPeek is not running." (`web_page.py:61`). The view cannot
   say more: its `picture` is the size of the last picture, set on each picture and never cleared
   (`leafpeek/engine/loop.py:59`, `:186-187`), so "no game window" looks like "reading".
4. **Settings cannot be changed on the page.** The view carries the core's values (`host.py:221`) and each plugin's `started`
   and `shown` (`:222-223`), but not what settings exist, their kinds or their limits (`leafpeek/host/settings.py:174-182`),
   so no page can build a form.
5. **A refused message is silent.** `/send` answers 400 with an empty body (`web_page.py:107-110`), so a page cannot say why.
6. **The browser check's and the share's pages have their own colours** (`leafpeek/tools/browser_check.html:5,10`,
   `leafpeek/tools/browser_share.html:5`). This was added to this item's scope on 2026-12-15.

## Goals

1. One **web library** in `web/`: the UI parts as React components, the pages (sidebar, Overview, a plugin's page, Settings),
   a lenient view reader and the value formats in TypeScript, and a `Connection` seam. The server's Next.js application can
   import it as it is (owner, 2026-12-15).
2. One **local web app**, built from the library into static files inside the Python package, served by
   `leafpeek/host/web_page.py` for `leafpeek run` and `leafpeek browser-app`. No Node is needed to play.
3. Every part in `foundation.md` section 6 drawn on the web, from the view's JSON, the same way for every plugin.
4. Every setting changed on the page, the core's and each plugin's, including text.
5. A plain sentence for each connection state, and the page recovers by itself.
6. Keyboard use and no state shown by colour alone.
7. The browser check's and the share's pages take their colours from `look.css`.

## Non-goals

These are close enough to drift in, so they are named:

- **The Market Analyzer's page as parts** (part 2). Here its own `web/index.html` keeps working, in a sandboxed frame in a
  card marked "Plugin's own page".
- **The server's pages**: sign-in, share, queue, session ending, account (part 3). The library leaves room for them (an
  account slot in the sidebar's foot, a `Connection` the server writes), and nothing more.
- **Removing `Host.page()`, the `/plugins/…` addresses, the `G` message and the frame**: the plugin-architecture item's part
  B ("Plugins bring no web pages"), after part 2.
- **Item pictures in tables.** The owner chose them on 2026-12-15 (parent's comments). They need a new field in a value,
  checked by the host and read by both readers, and the shared cases changed: a protocol change. Proposed as an item of its
  own before part 2 (see "Proposed split").
- **Capture, Shut down, Open logs, Configure, View screenshots and Report issue on the page.** They act on the computer
  (`leafpeek run`'s own controls), not on the host's view, and need new messages. Proposed as an item of its own (see
  "Proposed split"). Hide is not needed on a page.
- **A light theme, phones and tablets** (parent's non-goals).
- **The built-in plugins drawing with parts.** That is the overlay item's child "the built-in plugins draw with UI parts and
  tones" (at request). Today they send old rows, and this item shows those well.
- **Publishing the library to npm.** The server lives in this repository (`docs/displays.md:5-6`), so it imports the library
  as a workspace package. No npm release, so the global "Publishing Changes" steps do not apply.

## What the comments changed

| Parent's wording | Now | Source |
|---|---|---|
| "`table` … shows every row (in pages of 50)" | a paged table (`id`, `total`, `offset`) shows a pager and sends `page`; it is not re-sorted. An unpaged table shows every row and sorts by its headers | comment 2026-12-15T19:19Z |
| "`input` … sends `{"type": "input", "id", "text"}`" | `{"type": "input", "plugin", "id", "text"}`, at most 200 letters | plugin-architecture comment, 2026-12-15T18:18Z; `docs/displays.md` |
| "`leafpeek run --page`" | what a plain `leafpeek run` serves (`--page` stays accepted, hidden; `--port` new) | comment 2026-12-16T18:38Z |
| the view the page reads | also `areas`, `minimap_right`, `notices` (`{"text", "tone"}`) and each plugin's `short_title` | comment 2026-12-16T00:40Z |
| UI parts as one app | a library the server imports as it is; the local page is one consumer | owner, comment 2026-12-15T16:33Z |
| a part of an unknown type | one `unknown`-tone line, "Needs a newer LeafPeek" | plugin-architecture comment |
| letters | one Unicode code point (`[...text].length`, never `.length`) | comment 2026-12-15T20:34Z |
| icons | the owner's icon as favicon and app icon; the plain mark in the sidebar | comment 2026-12-15T16:56Z |

## Design

### Where the code lives

```
web/                         npm workspaces; Node only here
  library/                   package "@leafpeek/web" (private): what the server imports
    src/read/                the lenient reader and the formats (TypeScript)
    src/parts/               one component per UI part
    src/pages/               the sidebar, Overview, a plugin's page, Settings, connection states
    src/connection/          the Connection seam, and PollingConnection
    src/look/                look.css, look.json, mark.svg: copies of leafpeek/look/, made by the build
  local-app/                 the local app: PollingConnection, routes, mounts the pages
leafpeek/host/web/app/       the built local app (committed), and built-from.json
```

- **The library** holds everything both places show: parts, pages, reader, formats, the `Connection` type and the polling
  connection. It assumes no single app: no route library, no global `fetch` at import time, nothing that touches `window` or
  `document` when a module loads, and the components that keep state are marked as client components for Next.js.
- **The local app** is a thin entry: it makes a `PollingConnection` for `/view` and `/send`, keeps the page shown in the
  address's `#` part (`#/`, `#/plugin/<name>`, `#/settings`, `#/settings/<owner>`), and mounts the library's app shell.
- **Colours and sizes** come only from `look.css`. The library's build copies `look.css`, `look.json` and `mark.svg` from
  `leafpeek/look/` unchanged (shared look spec, "The web").

### The Connection seam

A `Connection` gives the app three things, and the app knows nothing else about where views come from:

- the newest view, or none yet;
- its state: `connecting`, `connected`, `reconnecting` (with the number of failed tries in a row), or `lost`;
- `send(message)`, which answers either "taken" or "refused" with the host's reason.

`PollingConnection` (local):

- asks `/view` every 200 ms while answers come, and once a second while they do not;
- asks again only after the previous answer has been read, and skips drawing when the view's text is the same as the last;
- counts a request not answered within 2 seconds as failed;
- is `reconnecting` from the first failure after a success, and `lost` after 10 seconds of failures, or after 3 seconds when
  it has never had an answer; it keeps asking in every state, so the page recovers by itself;
- sends with `POST /send`, whose 400 answer now carries the host's reason as plain text.

The server writes its own `Connection` over its WebSocket (server epic). Nothing in the library depends on which one it gets.

### What the view gains

Each is a new key; displays ignore keys they do not know, so the overlay and older programs are unaffected.

| Key | Holds | Why |
|---|---|---|
| `reading` | `{"state": "waiting" \| "reading" \| "no_picture", "reason": a capture reason or null, "per_second": a number or null}` | the connection line and the Overview need to say "no game window" or "sharing stopped", and how many pictures a second are read (Problem 3) |
| `declarations` | `{"core": [...], "<plugin name>": [...]}`, each `{"name", "type", "default", "description", "minimum", "maximum", "restart"}` | Settings builds its form from them (Problem 4) |
| a plugin's `settings` | the values of all its settings, `started` and `shown` included | the form shows the current values |
| a plugin's `own_page` | `true` when the plugin has its own `web/index.html` | the app frames only those; removed with the frame in part B |

- `reading.reason` is one of the capture reasons in `leafpeek/platform/base.py:72-81` (`window_gone`, `minimized`,
  `off_screen`, `permission_missing`, `timed_out`, `failed`, `stream_lost`).
- `declarations` holds only the settings that exist on this host: a `local` setting is left out where the host was made without
  `local=True`, as `send` already refuses it there (`docs/displays.md`, "The view and the messages").
- `per_second` is counted over the last 5 seconds. How the host counts it is the plan's choice.

### The app

As in the parent's spec, "The app", and the approved mockups:

- **Sidebar**: the plain mark and "LeafPeek"; the connection line; Overview; "Plugins" with one entry per plugin, each with
  its state; Settings; at the foot "On this computer" (local) or the server's account slot.
- **A plugin's state**, shown by shape and word as well as colour: on (filled dot, "On"), off (hollow ring, "Off"), a problem
  (✕ in the `bad` tone, "Problem"). The word is the entry's accessible name and its tooltip.
- **Notices**: the view's `notices` are banners at the top of every page, each with its tone's mark.
- **Overview**: a card per plugin, then "What is read". A running plugin's card draws its first `stat` or `section`; when it
  has neither, its first 3 parts; with a link to its page. An off plugin's card says "Off" and has a Run switch.
  "What is read" lists the main panels (status bar, minimap, gain messages, inventory, NPC shop, player shop, item
  descriptions) with ✓ when the view's `areas` has them in the last picture, and ? "not in the picture" otherwise.
- **A plugin's page**: its title; **Run** (sends `turn`) and **Show on game** (sends `setting` `shown`) switches; its
  `problem` as a `bad` banner; then its parts laid out as below; then, when `own_page` is true, a full-width card
  "Plugin's own page" holding `/plugins/<name>` in a frame with `sandbox="allow-scripts"`, talking the messages in
  `docs/displays.md` ("On a web page") as today's page does (`web_page.py:39-47`).
- **Settings**: a list of owners (LeafPeek, then each plugin), and a form for the one chosen (see "Settings on the page").
- **Icons**: the favicon is the plain mark (`mark.svg`); the app icon is the owner's icon
  (`docs/brand/leafpeek-icon-256.png`), copied by the build. The banner is not used here.

### Laying out a plugin's parts

Top-level parts keep their order and are placed in a 12-column grid:

| Part | Placed as |
|---|---|
| `notice` | a banner across the page, in its place |
| a run of `stat`s | figure tiles, 3 columns each, so four to a line |
| `section` | a card with its title, folded when `folded` is true (a click unfolds it); 12 columns when it holds a `table` or `chart`, otherwise 6 |
| any other run of parts (`row`, `pairs`, `progress`, `table`, `chart`, `chips`, `input`) | one untitled card, 12 columns, holding the run in order |

So a plugin that sends only old rows gets one card of monospaced rows, in their order and colours, as on the overlay
(parent's "How plugins move").

### The parts on the web

Every part in `foundation.md` section 6, with every field in the UI-parts spec, "The parts" and "Values":

- **`row`**: text pieces and buttons; `mono` in the monospaced face; `wrap` breaks at the card's width, otherwise one line
  (`white-space: pre`, so old rows padded with spaces still line up); a converted row's `colour` kept as given.
- **`pairs`**, **`stat`**, **`progress`** (`fraction: null` is an empty bar with "Not known"), **`notice`** (a banner).
- **`table`**: a sortable header for an unpaged table (numbers, prices and times sort before text, as the spec says); a pager
  for a paged one ("51–100 of 1,240", Earlier, Later), which sends `page`; a row with an `id` sends `click`; a row with
  `detail` unfolds it in place and folds it on a second click; cells hold every kind of value, sparklines included.
- **`section`**: a card, nested sections drawn inside it.
- **`chart`**: a line chart in SVG, no chart library: `line` and `dots` series, the `band` shaded, `references` as lines,
  `ranges` as buttons (choosing one sends nothing), `clip` with ▲ or ▼ at the edge for a point outside it, `empty` text,
  a legend with each series' mark, and the value of the nearest point on hover and on keyboard focus.
- **`chips`**: buttons with counts, `chosen` marked by more than colour (a check mark and `aria-pressed`); a click sends
  `click`.
- **`input`**: a text field and its button; the button or Enter sends `input`; at most 200 letters can be typed.
- **Values**: written exactly as `tests/ui_parts/formats.json` says; a price in short form with the exact figure on hover;
  an age kept current each second; a clock in the browser's time zone; `hint` on hover; a tone's mark shown beside every
  toned value, row, series and chip, except where the part says `mark: "none"`.

**State the app keeps across views**, since a view arrives 5 times a second: which table rows are open (by `id` where there
is one), each table's sort, each chart's chosen range, which sections are unfolded, and what is being typed in an input or a
setting. A button that is drawn again with the same text in the same place is the same element, so a click during an update
is not lost.

### The lenient reader and formats

The library's reader does in TypeScript what `leafpeek.host.ui_parts.read` does in Python, and its formats what
`formats.json` says. They must give exactly the `read` of each case in `tests/ui_parts/display.json` and the `text` of each
case in `formats.json`. The comment of 2026-12-15T20:34Z holds: numbers beyond ±(2^53 − 1), `1e400` and a 401-digit whole
number read as missing and never throw; rounding is half away from zero on the number's shortest decimal text; a letter is a
code point. Where the files and the Python reader disagree, the files are right.

### Settings on the page

- The form for an owner lists its declared settings, from the view's `declarations`, with their values from `settings`
  (core) or the plugin's `settings`.
- The label is the setting's name with `_` as spaces and a capital first letter ("Capture delay"); the description is
  under it. A label field in declarations would change the plugin protocol, so it is not added here.
- `boolean` is a switch, sent at once. `integer` and `number` are number fields with the limits; `text` is a text field.
  Both are sent on Enter or when the field is left, after the page checks the value against the declaration and, when it
  does not fit, says what fits ("a whole number from 0 to 30", the words of `Setting.allowed`, `settings.py:201-211`).
- A sent value shows "Saved" once the view holds it, or the host's reason when `/send` refuses it.
- A `restart` setting says "Applies when LeafPeek next starts."
- A value changed elsewhere (the file, the overlay's window) appears in the form, unless that field is being edited.
- A plugin's form begins with its Run and Show on game switches, which send what the plugin page's switches send.

### Connection states

One sentence each, in the sidebar's connection line, and as a banner on every page when it is not "Reading":

| State | When | Sentence |
|---|---|---|
| Connecting | no answer yet, within the first 3 seconds | "Connecting to LeafPeek…" |
| Reading | `reading.state` is `reading` | "Reading · N a second" |
| Waiting | `reading.state` is `waiting` | "Waiting for the first picture of the game" |
| No game window | `no_picture`, `window_gone` | "No game window. Open the game, and LeafPeek finds it." |
| Minimised or off the screen | `no_picture`, `minimized` or `off_screen` | "The game is minimised or off the screen. Bring it back to read it." |
| No permission | `no_picture`, `permission_missing` | "LeafPeek may not record the screen. Allow it in the system's settings, then start LeafPeek again." |
| Sharing stopped | `no_picture`, `stream_lost` | "Sharing stopped. Share the game again on the share's page." |
| No pictures | `no_picture`, `timed_out` or `failed` | "No pictures of the game are arriving." |
| Reconnecting | the connection is `reconnecting` | "Reconnecting (N)…" |
| Not running | the connection is `lost` | "LeafPeek is not running. Start it with leafpeek run." |

While reconnecting or lost, the last view stays on the page, dimmed, and controls that send are disabled.

### Serving it

`leafpeek/host/web_page.py` keeps its function `serve(host, port)`, so `leafpeek run`, `leafpeek browser-app` and
`examples/web_page.py` need no change, and keeps its checks (`Host` header, `Origin` on `POST`):

- `/` is the app's `index.html`; `/assets/…` and the icons are the built files, and only files the build listed in
  `built-from.json` are served (no path is joined from the request, so `..` cannot leave the folder).
- `/view`, `/send` and `/look.css` stay. `/send` answers 400 with the reason as text.
- `/plugins/<name>` serves only a plugin's own page (`own_page`), with `Content-Security-Policy: sandbox allow-scripts` as
  today; any other name is 404.
- The app is sent with a Content-Security-Policy that allows only its own address for scripts, styles, pictures, frames and
  requests, no inline script, and no other site framing it.
- `PAGE` (the inline page) and `leafpeek/host/web/panel.html` are deleted. `Host.page()` gives a plugin's own page and raises
  `KeyError` for a plugin without one; so the `G` message of `leafpeek host-process` answers that plugin with its `problem`
  (`process.py:173-184` already turns a `KeyError` into one), and `standalone()` and `LOOK_LINK` (`process.py:115-125`) go.

### Building, and keeping the build current

- The built app is **committed** in `leafpeek/host/web/app/`, so the owner and the Windows PC play from a checkout without
  Node, and the Python package ships it. `pyproject.toml`'s package data covers its folders (today `host/web/*` takes no
  sub-folder).
- The build writes `built-from.json`: a hash of every input (the library's and the local app's sources and package files,
  the lock file, the look's three files and the icon), with text files' line endings made `\n` first, so a Windows checkout
  hashes the same.
- A Python test recomputes that hash and fails when it differs, naming the command to rebuild. So a change to `web/` without a
  rebuild fails `.venv/bin/pytest`, which needs no Node.
- A Python test compares the library's copies of `look.css`, `look.json` and `mark.svg` with `leafpeek/look/`, each against
  the source, not only against each other (comment 2026-12-15T16:39Z).
- The web tests (`npm test` in `web/`) run with Node. CONTRIBUTING.md says when to run them and how to rebuild.
- npm, with its lock file committed, and the Node major version pinned in `web/package.json` (`engines`).

### The browser check's and the share's pages

`leafpeek/tools/browser_check.html` and `browser_share.html` take their colours, type and corners from `look.css`, which
their servers serve at `/look.css` as the local page does. Their layout and wording do not change.

### Documents changed in the same work

- `docs/displays.md`: the view's new keys; the web app and the library; `/send`'s reason; "On a web page" for a plugin's own
  page only; the `G` answer for a plugin without one.
- `docs/plugins.md`: "On a web page, and for other programs" (the panel is drawn from parts; old rows shown monospaced).
- `docs/compatibility.md`: which browsers the web app is checked in, on which system (its "Keeping this current").
- `CONTRIBUTING.md`: Node to build, `npm test`, rebuilding, the freshness test.
- `README.md`: what the page shows.
- `tests/test_look.py`: `("host/web_page.py", ANY)` leaves `ALLOWED` (comment 2026-12-16T00:40Z); the readers list follows
  the files that read the look.

## Decisions

1. **The library holds the pages, not only the parts.** The server shows the same sidebar, Overview, plugin pages and
   Settings (parent, "The app"). Keeping them in the library is what makes "the local page is one consumer" true.
2. **Routes in the address's `#` part, no route library.** The Python server then serves one page, a refresh keeps the page
   shown, and the server's Next.js keeps its own routing: the shell takes the page to show and a way to go elsewhere.
3. **The built app is committed.** The owner plays from a checkout on both computers; the Windows PC may have no Node. A
   build kept only for releases would leave the checkout with no page. The freshness test stops a stale build.
4. **Freshness by a hash of the inputs, not by file times.** Git does not keep file times, so "older than `web/src`" cannot be
   checked from a checkout.
5. **Settings declarations travel in the view.** One form for every consumer: the local page, `host-process`'s `V`
   messages and the server. They are a few kilobytes; a separate request would need a new message kind for `host-process`.
6. **`reading` is added to the view** rather than guessed from `picture`, which is never cleared (Problem 3).
7. **Labels made from names.** The protocol has no label for a setting; adding one is a plugin-protocol change with its
   own review. Names are already lowercase words joined with `_` (`settings.py:234`).
8. **npm.** It comes with Node; nothing else to install.
9. **Capture, Shut down and the rest are a separate item.** They act on `leafpeek run`'s computer and need new messages and
   their own safety checks (a page that can shut LeafPeek down). This item is already large.
10. **Unpaged tables show every row.** The host caps a panel at 1,500 entries (UI-parts spec, "Limits"), and paging is the
    plugin's choice (comment 2026-12-15T19:19Z).

## Acceptance criteria

Each is checked as written. "The fake host" is a `Host` in a test with plugins made for the test.

**Serving**

1. `leafpeek run` and `leafpeek browser-app` serve the built app at `/`: its `index.html` names only files that are served
   with status 200. Neither command, nor anything they start, runs `node` or `npm` (checked by a test that puts a `node` on
   `PATH` that fails when run).
2. `leafpeek/host/web/panel.html` and `PAGE` in `web_page.py` no longer exist. `/plugins/<name>` is 404 for a plugin without
   `web/index.html`, and serves that file with `Content-Security-Policy: sandbox allow-scripts` for one with it.
3. A request for a path outside the build's list (including any with `..` or `%2e%2e`) is 404; a wrong `Host` header is 403;
   a `POST` without the page's `Origin` is 403.
4. `POST /send` with a message the host refuses answers 400 with the host's reason as the body.
5. `G` for a plugin without its own page answers `{"id", "plugin", "problem"}`; for the Market Analyzer it answers its `html`.

**The view**

6. `view()` has `reading` with `state`, `reason` and `per_second`. With the fake host: before any picture `waiting`; after
   pictures `reading` with `per_second` above 0; after a `window_gone` capture result `no_picture` with that reason.
7. `view()` has `declarations` for `core` and each plugin, each setting with the seven fields listed in "What the view
   gains"; a host made without `local=True` lists no `local` setting. Each plugin has `settings` and `own_page`.

**The library**

8. The TypeScript reader gives exactly each case's `read` in `tests/ui_parts/display.json`, and the formats exactly each
   case's `text` in `tests/ui_parts/formats.json` (a web test reads both files from `tests/ui_parts/`, so there is no copy).
9. Each of the ten part types has a component and a web test that draws it from JSON and checks its text, marks and controls.
   Each also renders with `react-dom/server` with no DOM present, which shows the server can import it.
10. A test imports every module of the library in Node with no `window` and no `document`, and none fails.
11. No colour in hex (`#` and 3, 4, 6 or 8 hex digits) appears in `web/library/src` or `web/local-app/src` outside the copied
    `look.css`, nor in `browser_check.html` or `browser_share.html` (a Python test searches). `("host/web_page.py", ANY)` is no
    longer in `tests/test_look.py`'s `ALLOWED`, and that test passes.
12. The library's `look.css`, `look.json` and `mark.svg` equal `leafpeek/look/`'s, byte for byte (a Python test).
13. `built-from.json`'s hash equals a hash computed by a Python test from the inputs; changing any file in `web/library/src`
    without rebuilding makes that test fail with the command to rebuild.

**The app** (web tests with a fake `Connection`, unless said)

14. With three plugins (one on, one off, one with a problem), the sidebar lists them in the view's order, each with its word
    "On", "Off" or "Problem" as its accessible name and a mark that is not only a colour.
15. On a plugin's page, Run sends `{"type": "turn", "plugin", "on"}` and Show on game sends
    `{"type": "setting", "owner": <plugin>, "name": "shown", "value"}`. With the fake host and `serve`, each changes
    `settings/plugins/<name>.yaml` (a Python test posting what the app sends).
16. A plugin that sends only old rows (the Kill Counter in `docs/plugins.md`) shows one card with its rows in the monospaced
    face, in order, with spaces kept, and its button sends `click`. The plugin is not changed.
17. A paged table shows "51–100 of 1,240" for `offset` 50, 50 rows and `total` 1240; Later sends `page` with offset 100;
    its header does not re-sort it. An unpaged table sorts by a header click, and keeps that sort when the next view arrives.
18. A table row with `detail` unfolds on click and stays open when a new view with the same row `id` arrives.
19. An `input` sends `{"type": "input", "plugin", "id", "text"}` on Enter and on its button; a chip sends `click` with its id.
20. Settings shows every declared setting of the core and of a plugin with a declared integer, number, boolean and text
    setting. Changing each sends a `setting` message with a value of the right kind; an integer outside its limits is not
    sent and the field says what fits; a refused message shows the host's reason; "Saved" shows once the view holds the
    value. With the fake host and `serve`, each change reaches the settings file (a Python test).
21. Each connection state in the table shows its sentence: by a fake `Connection` for each; and in a Python-served run, by
    stopping the server (Reconnecting, then Not running), starting it with no pictures (Waiting), and delaying `/view` by
    3 seconds (Reconnecting). Each recovers to Reading when the cause goes.
22. Overview shows a card per plugin (first `stat` or `section`, else first 3 parts; "Off" and a Run switch for an off one)
    and "What is read" with ✓ for each main panel in `areas` and ? for the others.
23. Keyboard: in a page with every part type, Tab reaches every button, switch, field, chip, table header, pager button,
    foldable row and chart range, in reading order, and each shows a focus ring 2 pixels wide with a 2-pixel gap (from
    `look.css`). Every toned value, row, chip and dot shows a mark or word beside its colour, except a part sent with
    `mark: "none"`.
24. Notices and a plugin's `problem` show as banners with their tone's mark.
25. A plugin with `own_page` shows the card "Plugin's own page" with a frame whose `sandbox` is exactly `allow-scripts`, and
    a `click` it posts is sent as the plugin's `click`.

**Checks**

26. `.venv/bin/pytest`, `npm test` in `web/`, `leafpeek check-rules leafpeek/` and `tcw validate` pass.

## Risks

- **A stale build.** Covered by criterion 13. A merge of two branches that both rebuilt leaves a conflicted build; the cure is
  to rebuild, and CONTRIBUTING.md says so.
- **Line endings on Windows** could change the hash. The hash reads text with `\n` endings (Design); the Windows QA step checks
  the freshness test passes on a Windows checkout.
- **A view at the limits is about 1 MB** (UI-parts spec, "Measured at implement"). Read 5 times a second, it may make the page
  slow. The connection skips an unchanged view; the plan measures the time to read and draw a view at the limits in Chrome
  and, if it is over 100 ms, polls less often while the view is that large.
- **The blocker "UI parts and tones in the plugin protocol" is at qa for the owner.** If the owner's check changes the
  contract, the shared cases change and criterion 8 follows them. Implement checks its state again before building on it.
- **The item "`leafpeek run` shows the web page by default" is at implement.** This item builds on its `--port` and its
  always-served page; implement starts after it merges, or rebases on it.
- **Node in the repository.** A Python project gains `web/` with `node_modules` (ignored by Git) and a lock file. The rules
  check (`leafpeek check-rules`) covers `leafpeek/`, not `web/`; the web code never talks to the game, only to the host.
- **Two readers of one contract.** The TypeScript reader can drift from Python's. The shared cases are the guard; a new case
  goes in the JSON files, never in one reader's tests only.

## Proposed split

This is too large for one item: a new build system, a TypeScript reader that must match Python's case by case, ten part
components, four pages, host changes and the serving. The plan should make children:

1. **The web library**: `web/` with npm, the reader and formats (criterion 8), the part components (9, 10, 11 for `web/`),
   the `Connection` type and `PollingConnection`, the look copies and their test (12). No change to what is served.
2. **The view's additions**: `reading`, `declarations`, each plugin's `settings` and `own_page`, `/send`'s reason
   (criteria 4, 6, 7), and `docs/displays.md` for them. Python only; can run beside 1.
3. **The local web app**: the pages (14 to 25), the build into the package with `built-from.json` (13), serving it, deleting
   `PAGE` and `panel.html`, `Host.page()` and `G` (1, 2, 3, 5), the hex allowance removed, and the documents. After 1 and 2.
4. **The browser check's and the share's pages on `look.css`** (11 for those files). Small and independent.

And two items outside this one, for the orchestrator to file:

- **Item pictures in table cells** (owner's decision 2026-12-15): a value field naming an item, checked by the host, read by
  both readers, added to the shared cases, the pictures served with their CC BY 4.0 credit. Before part 2, which needs it.
- **LeafPeek's own controls on the page**: Capture with its delay, Shut down, Open logs, Configure, View screenshots, Report
  issue, which today only the overlay's settings window has (comment 2026-12-16T18:38Z). After child 3.

## Not settled here, for the owner

Nothing blocks the work. One thing the owner may want to know: the built app (minified JavaScript and CSS, estimated a few
hundred kilobytes, **assumption**) is committed to the repository, and changes in it appear in every web change's diff.
