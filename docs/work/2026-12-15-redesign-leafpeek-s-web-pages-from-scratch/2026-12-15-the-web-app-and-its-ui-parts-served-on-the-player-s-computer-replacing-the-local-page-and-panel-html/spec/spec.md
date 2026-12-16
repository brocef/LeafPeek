# Spec: the web app and its UI parts, served on the player's computer

Work item: part 1 of "Redesign LeafPeek's web pages from scratch". Written 2026-12-16 at the spec stage, and revised the same day
after review round 1 (comment 2026-12-16T20:03Z; what changed is listed at the end). The owner asked for autonomous work, so open
questions are settled here, each with its reason (section "Decisions"). Claims not checked in the code are marked
**(assumption)**.

What this item honours, besides its request:

- The parent's spec (`../spec/spec.md`): "The app", "UI parts on the web", "Where the code lives", and its acceptance
  criteria 1 to 4 and 6 to 8. Its approved mockups `overview.html` and `settings.html`.
- The overlay item's `foundation.md` section 6 (the parts), and the UI-parts item's spec, "The parts" and "Displays are lenient".
- Every comment on this item. The ones that change the parent's wording are listed in "What the comments changed", below.

## Capability changes

| Capability | Change |
|---|---|
| `apps/displays` (Show plugins on my own display) | changed: the view also says how reading goes (`reading`), what settings exist (`declarations`, with the choices of a setting that takes only some words), each plugin's setting values, and whether it has a page of its own (`own_page`); `/send` says why it refused a message |
| `tools/plugins-web-page` (See the plugins on a web page while LeafPeek runs; made by the item "`leafpeek run` shows the web page by default") | changed: the page is the new web app: a sidebar, an Overview, a page per plugin drawn from its UI parts, Settings, and plain connection states |
| `host/settings` | changed: every setting of the core and of each plugin, text included, can be changed on the web page |
| Taxonomy | new: `web-library` and `web-app` |

`host/process` is no longer changed: the `G` message keeps answering with `panel.html` (finding 5).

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

1. One **web library** in `web/library/`: the UI parts as React components, the pages (sidebar, Overview, a plugin's page,
   Settings), a lenient view reader and the value formats in TypeScript, and a `Connection` seam. The server's Next.js
   application in `server/` can import it as it is (owner, 2026-12-15), because both are packages of one npm workspace rooted at
   the repository's root.
2. One **local web app** in `web/local-app/`, built from the library into static files inside the Python package, served by
   `leafpeek/host/web_page.py` for `leafpeek run` and `leafpeek browser-app`. No Node is needed to play.
3. **Changing the look needs no Node.** The built app holds no copy of the look; it reads `/look.css` and `/look.json` from the
   Python server when it runs.
4. Every part in `foundation.md` section 6 drawn on the web, from the view's JSON, the same way for every plugin.
5. Every setting changed on the page, the core's and each plugin's, including text.
6. A plain sentence for each connection state, and the page recovers by itself.
7. Keyboard use and no state shown by colour alone.
8. The browser check's and the share's pages take their colours from `look.css`.

## Non-goals

These are close enough to drift in, so they are named:

- **The Market Analyzer's page as parts** (part 2). Here its own `web/index.html` keeps working, in a sandboxed frame in a
  card marked "Plugin's own page".
- **The server's pages**: sign-in, share, queue, session ending, account (part 3). The library leaves room for them (an
  account slot in the sidebar's foot, a `Connection` the server writes), and nothing more. `server/` itself is not made here;
  only the workspace leaves a place for it.
- **Removing `Host.page()`, `panel.html`, the `/plugins/…` addresses of `host-process`, the `G` message and the frame**: the
  plugin-architecture item's part B ("Plugins bring no web pages"), after part 2. Until then `G` keeps answering with
  `panel.html`, so `host-process` callers do not break early; only the local page stops using it (finding 5).
- **Item pictures in tables.** Filed as its own item:
  `2026-12-16-item-pictures-in-table-cells-a-picture-field-in-the-ui-parts-protocol-shown-by-the-overlay-and-the-web-app`.
- **Capture, Shut down, Open logs, Configure, View screenshots and Report issue on the page.** Filed as its own item:
  `2026-12-16-leafpeek-s-own-controls-on-the-web-page-capture-shut-down-open-logs-configure-view-screenshots-and-report`.
  Until it lands, a plain `leafpeek run` has no Capture or Shut down on the page; they stay on the overlay (`--overlay`).
- **A label or a list of choices in a plugin's setting declarations.** Both would change the plugin protocol. The one list of
  choices here (the core's `font_set`) is filled by the host, not declared by a plugin.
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
| "`web/` … npm workspaces" | the workspace's root is the repository's root, so `server/` can join it | review round 1, finding 1 |
| a part of an unknown type | one `unknown`-tone line, "Needs a newer LeafPeek" | plugin-architecture comment |
| letters | one Unicode code point (`[...text].length`, never `.length`) | comment 2026-12-15T20:34Z |
| icons | the owner's icon as app icon; the plain mark as favicon and in the sidebar | comment 2026-12-15T16:56Z |

## Design

### Where the code lives

```
package.json                 the npm workspace's root (private): workspaces web/library, web/local-app, web/next-check
package-lock.json            the one lock file, committed
web/
  library/                   package "@leafpeek/web" (private): what the server imports
    src/read/                the lenient reader, the formats, and panels.json (see "What is read")
    src/parts/               one component per UI part
    src/pages/               the sidebar, Overview, a plugin's page, Settings, connection states
    src/connection/          the Connection seam, and PollingConnection
    src/styles.css           the parts' and pages' layout; colours and sizes only as var(--…) from look.css
    look/                    look.css, look.json, mark.svg: copies written by python -m leafpeek.look.build
    dist/                    the compiled library (not committed; npm run build makes it)
  local-app/                 the local app: PollingConnection, routes, mounts the pages
  next-check/                a minimal Next.js application that imports the library (a test, never shipped)
server/                      later: the server's Next.js application (server epic), a workspace package too
leafpeek/host/web/app/       the built local app (committed), and built-from.json
leafpeek/host/web/panel.html kept for host-process's G message until part B
```

- **The workspace's root is the repository's root.** `server/` is a sibling of `web/`, so a workspace rooted at `web/` could
  not hold it. There is one `node_modules/` (ignored by Git) and one lock file, at the root.
- **The library** holds everything both places show: parts, pages, reader, formats, the `Connection` type and the polling
  connection. It assumes no single app: no route library, no global `fetch` at import time, nothing that touches `window` or
  `document` when a module loads.
- **The library ships compiled.** `npm run build` in `web/library` writes JavaScript modules and TypeScript declarations to
  `dist/`. A module whose component keeps state begins with `"use client"`, and the compiled module keeps it as its first line.
  `react` and `react-dom` are peer dependencies, so the server and the local app each bring their one copy. Its `exports` name
  the compiled entry, `./styles.css`, `./look.css`, `./look.json` and `./mark.svg`.
- **The local app** is a thin entry: it makes a `PollingConnection` for `/view` and `/send`, keeps the page shown in the
  address's `#` part (`#/`, `#/plugin/<name>`, `#/settings`, `#/settings/<owner>`), and mounts the library's app shell.
- **`web/next-check/`** is a Next.js application of one page that imports the library's app shell, its parts and its style
  sheets as the server will. It proves the "import it as it is" condition before the server exists. It is a workspace
  package so that it resolves the library as `server/` will; it is never built into the Python package.

### The look, read at run time

Changing the look must need no Node (finding 2). So the look is not an input of the build:

- The local app's `index.html` links `/look.css` (colours, type, spacing, corners, as CSS variables) and `/mark.svg` (the
  favicon). The Python server serves both from `leafpeek/look/`, as it already serves `/look.css` (`web_page.py:92-93`).
- What the components need in script, not in CSS (each tone's `mark` and `price_mark`, and sizes a chart measures with), is in
  `look.json` (`themes.<theme>.tones`; checked in `leafpeek/look/look.json`). The app shell takes it as an argument. The local
  app fetches `/look.json` from the Python server before mounting; the server passes the library's copy. Until it arrives the
  page shows "Connecting to LeafPeek…"; if it cannot be fetched, the connection states below apply to it as to `/view`.
- `python -m leafpeek.look.build` also writes `web/library/look/look.css`, `look.json` and `mark.svg`, the copies the server
  imports. It is Python, so changing the look and running it needs no Node, and the built local app does not change.
- `src/styles.css` names no colour and no size of the look; only `var(--…)` names that `look.css` defines.

So after editing `look.json` and running `python -m leafpeek.look.build`, the local page shows the new look at its next load,
and every Python test passes without a rebuild (criterion 13).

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
| `reading` | `{"state": "waiting" \| "reading" \| "no_picture", "reason": a capture reason or null, "per_second": a whole number or null}` | the connection line and the Overview need to say "no game window" or "sharing stopped", and how many pictures a second are read (Problem 3) |
| `declarations` | `{"core": [...], "<plugin name>": [...]}`, each `{"name", "type", "default", "description", "minimum", "maximum", "restart"}`, and `choices` where the host knows the setting takes only some words | Settings builds its form from them (Problem 4) |
| a plugin's `settings` | the values of all its settings, `started` and `shown` included | the form shows the current values |
| a plugin's `own_page` | `true` when the plugin has its own `web/index.html` (`Host.page()` gives something other than `panel.html`) | the app frames only those; removed with the frame in part B |

- `reading.reason` is one of the capture reasons in `leafpeek/platform/base.py:72-81` (`window_gone`, `minimized`,
  `off_screen`, `permission_missing`, `timed_out`, `failed`, `stream_lost`).
- **`reading.per_second`** (finding 4) is a whole number: the pictures read in the last 5 seconds, divided by 5 and rounded
  half up (`(count + 2) // 5`). So while the rate holds steady the view's text does not change, and an unchanged view stays
  byte for byte the same, which lets the connection skip drawing it. It is `null` whenever `state` is not `reading`, and
  while fewer than 5 seconds of reading have passed. How the host counts is the plan's choice.
- What the page shows for it: "Reading · N a second" when it is 1 or more; "Reading · less than 1 a second" when it is 0;
  "Reading" alone when it is `null`.
- `declarations` holds only the settings that exist on this host: a `local` setting is left out where the host was made without
  `local=True`, as `send` already refuses it there (`docs/displays.md`, "The view and the messages").
- **`choices`** (finding 6) is filled by the host, never declared by a plugin. Today it is on one setting: the core's
  `font_set`, whose choices are `auto`, `crossover` and `windows` (`leafpeek/engine/glyphs.py:35`, `CHOICES`, which
  `leafpeek/host/host.py:51-55` already checks against). The host takes the list from `CHOICES`, so it cannot drift.

### The app

As in the parent's spec, "The app", and the approved mockups:

- **Sidebar**: the plain mark and "LeafPeek"; the connection line; Overview; "Plugins" with one entry per plugin, each with
  its state; Settings; at the foot "On this computer" (local) or the server's account slot.
- **A plugin's state**, shown by shape and word as well as colour: on (filled dot, "On"), off (hollow ring, "Off"), a problem
  (✕ in the `bad` tone, "Problem"). The word is the entry's accessible name and its tooltip.
- **Notices**: the view's `notices` are banners at the top of every page, each with its tone's mark.
- **Overview**: a card per plugin, then "What is read" (below). A running plugin's card draws its first `stat` or `section`;
  when it has neither, its first 3 parts; with a link to its page. An off plugin's card says "Off" and has a Run switch.
- **A plugin's page**: its title; **Run** (sends `turn`) and **Show on game** (sends `setting` `shown`) switches; its
  `problem` as a `bad` banner; then its parts laid out as below; then, when `own_page` is true, a full-width card
  "Plugin's own page" holding `/plugins/<name>` in a frame with `sandbox="allow-scripts"`, talking the messages in
  `docs/displays.md` ("On a web page") as today's page does (`web_page.py:39-47`).
- **Settings**: a list of owners (LeafPeek, then each plugin), and a form for the one chosen (see "Settings on the page").
- **Icons**: the favicon is the plain mark (`/mark.svg`, served from `leafpeek/look/`); the app icon is the owner's icon
  (`docs/brand/leafpeek-icon-256.png`), copied by the build. The banner is not used here.

### What is read (the Overview's list)

The view's `areas` (`host.py:219`) is keyed by **reader** name, not by panel, and an entry is written only when that reader's
panel was found in the last picture (`leafpeek/engine/analysis.py:202-209`; `loop.py:65` leaves it empty without a picture).
So an entry means "this panel was found in the picture", not "it was read without a problem": a reading that failed still has
its area. The Overview says it that way.

The seven panels and the readers that stand for them (each built-in reader's `panel` and `name`, from
`leafpeek/engine/loop.py:30` `BUILT_IN_EXTENSIONS`, listed on 2026-12-16):

| Shown as | Panel | `areas` keys |
|---|---|---|
| Status bar | `status_bar` | `level_badge`, `exp_text`, `hp_text`, `mp_text`, `name_text`, `name_folded_text`, `job_text` |
| Minimap | `minimap` | `minimap` |
| Gain messages | `gain_messages` | `gain_lines` |
| Inventory | `inventory` | `inventory` |
| NPC shop | `shop` | `shop` |
| Player shop | `player_shop` | `player_shop` |
| Item descriptions | `descriptions` | `descriptions` |

- A panel shows ✓ "in the picture" when any of its keys is in `areas`, and ? "not in the picture" otherwise. Keys not in the
  table are ignored.
- The table is `web/library/src/read/panels.json`, so a Python test can read it without Node: it fails when a built-in reader
  is missing from the table or named under the wrong panel, so a new reader cannot be forgotten.
- Nothing is added to the view for this.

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
  an age kept current each second; a clock in the browser's time zone; `hint` on hover; a tone's mark (from `look.json`) shown
  beside every toned value, row, series and chip, except where the part says `mark: "none"`.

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
- `boolean` is a switch, sent at once. A setting with `choices` is a list to choose from, sent at once. `integer` and `number`
  are number fields with the limits; any other `text` is a text field. Fields are sent on Enter or when the field is left,
  after the page checks the value against the declaration and, when it does not fit, says what fits ("a whole number from 0
  to 30", the words of `Setting.allowed`, `settings.py:201-211`).
- A sent value shows "Saved" once the view holds it, or the host's reason when `/send` refuses it.
- A `restart` setting says "Applies when LeafPeek next starts."
- A value changed elsewhere (the file, the overlay's window) appears in the form, unless that field is being edited.
- A plugin's form begins with its Run and Show on game switches, which send what the plugin page's switches send.

**Text settings that take only some values** (finding 6). Searched on 2026-12-16: the core's `settings.yaml` has two `text`
settings, `data_folder` (`:4-11`) and `font_set` (`:25-31`); no built-in plugin declares a `text` setting
(`leafpeek/plugins/*/plugin.yaml`, `leafpeek/devtools/development/plugin.yaml`).

- `font_set` takes only `auto`, `crossover` or `windows`: it is offered as a list, from the view's `choices`.
- `data_folder` takes any folder. Its description ends with advice for the YAML file only ("On Windows write it with / or in
  single quotes, not in double quotes", `settings.yaml:11`), which means nothing in a text field. It is reworded to advice true
  in both places: "On Windows, write it with / between folders." A path with `/` needs no quotes in YAML, and Python takes `/`
  on Windows, so the file keeps its protection against `\` in double quotes, and the page says nothing false. The two tests
  that look for the old words change with it (see "Tests that change").

### Connection states

One sentence each, in the sidebar's connection line, and as a banner on every page when it is not "Reading":

| State | When | Sentence |
|---|---|---|
| Connecting | no answer yet, within the first 3 seconds | "Connecting to LeafPeek…" |
| Reading | `reading.state` is `reading` | "Reading · N a second" (or the forms in "What the view gains") |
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

- `/` is the app's `index.html`; `/assets/…` and the app icon are the built files, and only output files listed in
  `built-from.json` are served (no path is joined from the request, so `..` cannot leave the folder).
- `/look.css`, `/look.json` and `/mark.svg` are served from `leafpeek/look/` through `leafpeek.look.text`, which reads only
  those files. `/look.css` is there today; the other two are new.
- `/view` and `/send` stay. `/send` answers 400 with the reason as text.
- `/plugins/<name>` serves only a plugin's own page (`own_page`), with `Content-Security-Policy: sandbox allow-scripts` as
  today; for a plugin without one (where `Host.page()` gives `panel.html`) and for any unknown name it is 404.
- The app is sent with a Content-Security-Policy that allows only its own address for scripts, styles, pictures, frames and
  requests, no inline script, and no other site framing it.
- `PAGE` (the inline page) is deleted.
- **`panel.html`, `Host.page()` and the `G` message do not change** (finding 5). `host-process` callers keep getting
  `panel.html` with the look inside it (`process.py:115-125`, `:177`) until part B removes `G`. Only the local page stops
  framing it.

### Building, and keeping the build current

- The built app is **committed** in `leafpeek/host/web/app/`, so the owner and the Windows PC play from a checkout without
  Node, and the Python package ships it. `pyproject.toml`'s package data covers its folders (`pyproject.toml:51`; today
  `host/web/*` takes no sub-folder).
- The build **empties `leafpeek/host/web/app/` first**, so a file the build no longer makes does not stay behind.
- The build writes **`built-from.json`** (finding 3), with two lists:
  - **inputs**: each input file's path from the repository's root and its own SHA-256 hash;
  - **outputs**: each file it wrote in `leafpeek/host/web/app/` (all but `built-from.json`) and its own SHA-256 hash.
- **What counts as an input**: every file under `web/library/` and `web/local-app/`, except their `node_modules/`, the
  library's `dist/` and `look/`, and the system's clutter files `.DS_Store` and `Thumbs.db`; and the root's `package.json` and
  `package-lock.json`, and `docs/brand/leafpeek-icon-256.png`. `node_modules` is never an input. The look is not an input (see
  "The look, read at run time"); `web/next-check/` is not one either, as nothing of it is built into the app.
- **Line endings**: text files (`.ts`, `.tsx`, `.js`, `.mjs`, `.cjs`, `.json`, `.css`, `.html`, `.svg`, `.md`, `.txt`) are
  hashed with `\r\n` made `\n` first, both inputs and outputs. Everything else is hashed as it is. No `.gitattributes` is added:
  the hash does not depend on how each checkout's Git is set, and a `.gitattributes` would change only files checked out after
  it is added.
- **A Python test** (`.venv/bin/pytest`, no Node) recomputes both lists and fails, naming the command to rebuild, when:
  an input's hash differs; a file under the input folders is not listed; a listed input is missing; an output's hash differs;
  a file in `leafpeek/host/web/app/` is not listed; or a listed output is missing.
- **A Python test** compares `web/library/look/`'s three files with `leafpeek/look/`'s, each against the source, byte for
  byte (comment 2026-12-15T16:39Z); `tests/test_look.py`'s check that what `look.build` writes is current covers them too.
- The web tests (`npm test` at the root, which runs each workspace's tests) need Node. CONTRIBUTING.md says when to run them
  and how to rebuild.
- npm, with its lock file committed at the root, and the Node major version pinned in the root `package.json` (`engines`).
- The size of the committed build is measured in the plan (finding note), against the estimate in "Not settled here".

### The browser check's and the share's pages

`leafpeek/tools/browser_check.html` and `browser_share.html` take their colours, type and corners from `look.css`. Their layout
and wording do not change.

Their servers gain a `/look.css` route each (finding 8), served through `leafpeek.look.text` under the checks they already
have (`Host` header): `leafpeek/tools/browser_check.py`'s `do_GET` (`:141-147` today serves only `/`) and
`leafpeek/tools/browser_share.py`'s `do_GET` (`:62-71` today serves `/` and `/latest`).

### Documents changed in the same work

- `docs/displays.md`: the view's new keys (`reading`, `declarations` with `choices`, a plugin's `settings` and `own_page`);
  the web app and the library; `/send`'s reason; the local page's `/plugins/<name>` for a plugin's own page only. The `G` row
  (`:155`) and "On a web page" (`:119-121`) stay true, since `G` keeps `panel.html`.
- `docs/plugins.md`: "On a web page, and for other programs" (the page is drawn from parts; old rows shown monospaced).
- `docs/design.md`: `:1714` says the web app is "served by `leafpeek run --page`": it becomes a plain `leafpeek run`, built
  in the repository by Node and played without it; `:1858` ("the local page serves `/look.css`; the web redesign's parts draw
  the web pages with it") says the app reads the look at run time.
- `docs/compatibility.md`: which browsers the web app is checked in, on which system (its "Keeping this current").
- `CONTRIBUTING.md`: Node to build, the workspace at the root, `npm test`, rebuilding, the freshness test, and that changing
  the look needs only `python -m leafpeek.look.build`.
- `README.md`: what the page shows.

### Tests that change

Named by the review (finding 9), each checked against finding 5's decision:

| Test | What happens |
|---|---|
| `tests/test_host.py:498-499` (`b"iframe" in ask("/")`, `postMessage` in `/plugins/progression_tracker`) | rewritten: `/` is the built app; `/plugins/progression_tracker` is 404; a plugin with its own page is served with the sandbox header |
| `tests/test_host.py:224`, `:442` (`Host.page()` gives `panel.html`, and a plugin's own page) | kept as they are: `Host.page()` does not change |
| `tests/test_ui_parts_host.py:450-464` (`/look.css` served; `panel.html` names no colour) | kept, since `panel.html` stays; a test is added beside it for `/look.json` and `/mark.svg` |
| `tests/test_ui_parts_host.py:466-471` (`panel.html` wraps rows) | kept, since `panel.html` stays |
| `tests/test_host_process.py:90-91` (`G` answers with `panel.html` and the look inside it) | kept as it is: `G` does not change |
| `tests/test_host_settings.py:100`, `tests/test_settings.py:191` (look for "double quotes" in `data_folder`'s comment) | changed to look for the new words, "with / between folders" |
| `tests/test_look.py:300` (`("host/web_page.py", ANY)` in `ALLOWED`) | removed (comment 2026-12-16T00:40Z) |
| `tests/test_look.py:332` (`READERS`) | gains `tools/browser_check.py` and `tools/browser_share.py`, which now read the look |

## Decisions

1. **The library holds the pages, not only the parts.** The server shows the same sidebar, Overview, plugin pages and
   Settings (parent, "The app"). Keeping them in the library is what makes "the local page is one consumer" true.
2. **Routes in the address's `#` part, no route library.** The Python server then serves one page, a refresh keeps the page
   shown, and the server's Next.js keeps its own routing: the shell takes the page to show and a way to go elsewhere.
3. **The built app is committed.** The owner plays from a checkout on both computers; the Windows PC may have no Node. A
   build kept only for releases would leave the checkout with no page. The freshness test stops a stale build.
4. **Freshness by hashes of the inputs and outputs, not by file times.** Git does not keep file times, so "older than
   `web/src`" cannot be checked from a checkout. Hashing each file, rather than one hash of all, lets the test name the file
   that differs.
5. **Settings declarations travel in the view.** One form for every consumer: the local page, `host-process`'s `V`
   messages and the server. They are a few kilobytes; a separate request would need a new message kind for `host-process`.
6. **`reading` is added to the view** rather than guessed from `picture`, which is never cleared (Problem 3).
7. **Labels made from names.** The protocol has no label for a setting; adding one is a plugin-protocol change with its
   own review. Names are already lowercase words joined with `_` (`settings.py:234`).
8. **npm.** It comes with Node; nothing else to install. The server epic uses npm too.
9. **Capture, Shut down and the rest are a separate item** (now filed). They act on `leafpeek run`'s computer and need new
   messages and their own safety checks (a page that can shut LeafPeek down).
10. **Unpaged tables show every row.** The host caps a panel at 1,500 entries (UI-parts spec, "Limits"), and paging is the
    plugin's choice (comment 2026-12-15T19:19Z).
11. **The workspace's root is the repository's root** (finding 1, the orchestrator's decision). The server's `server/` can
    then be a workspace package and import `@leafpeek/web` with no publishing and no path tricks.
12. **The library is compiled to `dist/`, and `dist/` is not committed.** Committing it would give a second built copy to keep
    current. The server's build builds the library first (a workspace build does this in order); the local app's build does
    the same. Only the local app's output is committed, because only it must run without Node.
13. **A Next.js check inside the workspace, `web/next-check/`.** A test that only renders with `react-dom/server` does not show
    that Next.js accepts the library's `"use client"` markers, its CSS exports and its peer dependencies. `next build` of one
    small page does. It is not part of `npm test`, which stays quick; it is its own command, `npm run check:next`, in
    criterion 28.
14. **The look is read at run time** (finding 2, the orchestrator's decision): `/look.css` for CSS, `/look.json` for the tone
    marks in script. Fetching `look.json` costs one small request at load, and keeps every look change to Python alone.
15. **Line endings made `\n` in the hash**, not fixed by `.gitattributes` (finding 3 asks to say which): see "Building".
16. **`per_second` is a whole number, rounded half up over 5 seconds** (finding 4): see "What the view gains".
17. **`G` keeps `panel.html`** (finding 5, the orchestrator's decision). So `Host.page()`, `standalone()` and `LOOK_LINK` stay,
    and `host/process` is not a changed capability.
18. **`choices` is filled by the host, on the core's `font_set` only** (finding 6). It is in the view, not in plugin
    declarations, so the plugin protocol does not change; and it comes from `glyphs.CHOICES`, the list the host checks against.
19. **`data_folder`'s description is reworded rather than hidden on the page** (finding 6). Hiding part of a description
    would need a second description field; one sentence true in both places is simpler and keeps the file's protection.
20. **The panels table is a JSON file in the library, checked by a Python test** (review note). The view stays as it is, and a
    new built-in reader without an entry fails the tests.

## Acceptance criteria

Each is checked as written. "The fake host" is a `Host` in a test with plugins made for the test.

**Serving**

1. `leafpeek run` and `leafpeek browser-app` serve the built app at `/`: its `index.html` names only files that are served
   with status 200. Neither command, nor anything they start, runs `node` or `npm` (checked by a test that puts a `node` on
   `PATH` that fails when run).
2. `PAGE` in `web_page.py` no longer exists. On the local page, `/plugins/<name>` is 404 for a plugin without `web/index.html`
   and for an unknown name, and serves that file with `Content-Security-Policy: sandbox allow-scripts` for one with it.
   `leafpeek/host/web/panel.html` still exists, and `Host.page()` still gives it for a plugin without its own page.
3. A request for a path outside the build's output list (including any with `..` or `%2e%2e`) is 404; a wrong `Host` header
   is 403; a `POST` without the page's `Origin` is 403.
4. `POST /send` with a message the host refuses answers 400 with the host's reason as the body.
5. `G` is unchanged: for a plugin without its own page it answers its `html` (`panel.html` with the look inside it); for the
   Market Analyzer its own page. `tests/test_host_process.py:90-91` passes unchanged.
6. `/look.css`, `/look.json` and `/mark.svg` are served with status 200 and are byte for byte `leafpeek/look/`'s files.
7. `leafpeek browser-check`'s and `leafpeek browser-share`'s servers answer `/look.css` with `leafpeek/look/look.css`, and
   each page links it; a wrong `Host` header is 403 there too.

**The view**

8. `view()` has `reading` with `state`, `reason` and `per_second`. With the fake host: before any picture `waiting` and
   `per_second` `null`; after 5 seconds of pictures `reading` with `per_second` a whole number above 0 (`type(...) is int`);
   after a `window_gone` capture result `no_picture` with that reason and `per_second` `null`. Two views taken while nothing
   changes and the rate is steady are equal as text.
9. `view()` has `declarations` for `core` and each plugin, each setting with the seven fields listed in "What the view
   gains"; the core's `font_set` also has `choices` equal to `["auto", "crossover", "windows"]`, and no other setting has
   `choices`. A host made without `local=True` lists no `local` setting. Each plugin has `settings` and `own_page`.
10. `data_folder`'s description no longer says "double quotes" and says "with / between folders"; the file's comment above it
    says the same.

**The library and the workspace**

11. The root `package.json` is private, names the workspaces `web/library`, `web/local-app` and `web/next-check`, and pins the
    Node major version in `engines`; `package-lock.json` is at the root and no other lock file exists in the repository.
12. `npm run build` in `web/library` writes JavaScript and `.d.ts` files to `dist/`; every compiled module made from a source
    that begins with `"use client"` begins with it too; `react` and `react-dom` are in `peerDependencies`, not
    `dependencies`. `dist/` is ignored by Git.
13. After changing a colour in `leafpeek/look/look.json` and running `python -m leafpeek.look.build`, with no `node` on `PATH`:
    `.venv/bin/pytest` passes, `built-from.json` and the files in `leafpeek/host/web/app/` are unchanged, and `/look.css`
    serves the new colour (a Python test does this in a copy of the look files, not in the repository's).
14. The TypeScript reader gives exactly each case's `read` in `tests/ui_parts/display.json`, and the formats exactly each
    case's `text` in `tests/ui_parts/formats.json` (a web test reads both files from `tests/ui_parts/`, so there is no copy).
15. Each of the ten part types has a component and a web test that draws it from JSON and checks its text, marks and controls.
    Each also renders with `react-dom/server` with no DOM present.
16. A test imports every module of the library in Node with no `window` and no `document`, and none fails.
17. No colour in hex (`#` and 3, 4, 6 or 8 hex digits) appears under `web/library/` or `web/local-app/` outside
    `node_modules/`, `dist/` and the whole copied look folder `web/library/look/` (finding 7), nor in `browser_check.html` or
    `browser_share.html` (a Python test searches). `("host/web_page.py", ANY)` is no longer in `tests/test_look.py`'s
    `ALLOWED`, and that test passes.
18. `web/library/look/`'s `look.css`, `look.json` and `mark.svg` equal `leafpeek/look/`'s, byte for byte (a Python test), and
    `python -m leafpeek.look.build` writes them.
19. The freshness test passes on the committed build, and fails, naming the command to rebuild, in each of these cases (each
    made in a copy, not in the repository): a file in `web/library/src` changed; a new file added under `web/local-app/`; the
    root `package-lock.json` changed; a file in `leafpeek/host/web/app/` changed; a file added to `leafpeek/host/web/app/`. It
    passes when a text input's line endings are changed to `\r\n`.
20. `web/library/src/read/panels.json` names every reader in `BUILT_IN_EXTENSIONS` under its `panel`, and nothing else (a
    Python test).

**The app** (web tests with a fake `Connection`, unless said)

21. With three plugins (one on, one off, one with a problem), the sidebar lists them in the view's order, each with its word
    "On", "Off" or "Problem" as its accessible name and a mark that is not only a colour.
22. On a plugin's page, Run sends `{"type": "turn", "plugin", "on"}` and Show on game sends
    `{"type": "setting", "owner": <plugin>, "name": "shown", "value"}`. With the fake host and `serve`, each changes
    `settings/plugins/<name>.yaml` (a Python test posting what the app sends).
23. A plugin that sends only old rows (the Kill Counter in `docs/plugins.md`) shows one card with its rows in the monospaced
    face, in order, with spaces kept, and its button sends `click`. The plugin is not changed.
24. A paged table shows "51–100 of 1,240" for `offset` 50, 50 rows and `total` 1240; Later sends `page` with offset 100;
    its header does not re-sort it. An unpaged table sorts by a header click, and keeps that sort when the next view arrives.
25. A table row with `detail` unfolds on click and stays open when a new view with the same row `id` arrives.
26. An `input` sends `{"type": "input", "plugin", "id", "text"}` on Enter and on its button; a chip sends `click` with its id.
27. Settings shows every declared setting of the core and of a plugin with a declared integer, number, boolean and text
    setting. Changing each sends a `setting` message with a value of the right kind; an integer outside its limits is not
    sent and the field says what fits; a refused message shows the host's reason; "Saved" shows once the view holds the
    value. The core's `font_set` is a list of exactly its three choices, and choosing one sends it. With the fake host and
    `serve`, each change reaches the settings file (a Python test).
28. `npm run check:next` runs `next build` in `web/next-check/`, whose one page imports the library's app shell, a part
    component and its style sheets, and the build passes.
29. Each connection state in the table shows its sentence: by a fake `Connection` for each; and in a Python-served run, by
    stopping the server (Reconnecting, then Not running), starting it with no pictures (Waiting), and delaying `/view` by
    3 seconds (Reconnecting). Each recovers to Reading when the cause goes. `per_second` of `null`, 0 and 7 shows "Reading",
    "Reading · less than 1 a second" and "Reading · 7 a second".
30. Overview shows a card per plugin (first `stat` or `section`, else first 3 parts; "Off" and a Run switch for an off one)
    and "What is read" with the seven panels in the order of the table in "What is read": ✓ "in the picture" for a panel
    with any of its keys in `areas` (for example the status bar with only `hp_text`), ? "not in the picture" for the others,
    and no line for a key not in the table.
31. Keyboard: in a page with every part type, Tab reaches every button, switch, field, chip, table header, pager button,
    foldable row and chart range, in reading order, and each shows a focus ring 2 pixels wide with a 2-pixel gap (from
    `look.css`). Every toned value, row, chip and dot shows a mark or word beside its colour, except a part sent with
    `mark: "none"`.
32. Notices and a plugin's `problem` show as banners with their tone's mark, taken from the `look.json` the app was given.
33. A plugin with `own_page` shows the card "Plugin's own page" with a frame whose `sandbox` is exactly `allow-scripts`, and
    a `click` it posts is sent as the plugin's `click`.

**Checks**

34. `.venv/bin/pytest`, `npm test` at the root, `npm run check:next`, `leafpeek check-rules leafpeek/` and `tcw validate` pass.

## Risks

- **A stale build.** Covered by criterion 19. A merge of two branches that both rebuilt leaves a conflicted build; the cure is
  to rebuild, and CONTRIBUTING.md says so.
- **Line endings on Windows** could change a hash. The hash reads text with `\n` endings (Design, criterion 19); the Windows QA
  step checks the freshness test passes on a Windows checkout.
- **A view at the limits is about 1 MB** (UI-parts spec, "Measured at implement"). Read 5 times a second, it may make the page
  slow. The connection skips an unchanged view; the plan measures the time to read and draw a view at the limits in Chrome
  and, if it is over 100 ms, polls less often while the view is that large.
- **The blocker "UI parts and tones in the plugin protocol" is at qa for the owner.** If the owner's check changes the
  contract, the shared cases change and criterion 14 follows them. Implement checks its state again before building on it.
- **The item "`leafpeek run` shows the web page by default" is at implement.** This item builds on its `--port` and its
  always-served page; implement starts after it merges, or rebases on it.
- **Node in the repository.** A Python project gains a root `package.json`, `web/` and `node_modules/` (ignored by Git). The
  rules check (`leafpeek check-rules`) covers `leafpeek/`, not `web/`; the web code never talks to the game, only to the host.
- **Next.js as a development dependency** makes `node_modules` large, for `web/next-check/` alone until the server exists.
  Accepted: the server needs it anyway, and it is never needed to play.
- **Two readers of one contract.** The TypeScript reader can drift from Python's. The shared cases are the guard; a new case
  goes in the JSON files, never in one reader's tests only.
- **The app depends on `/look.json` at load.** If a later change renames a key in `look.json` that the library reads, the page
  breaks without a rebuild failing. The library reads `look.json` through the lenient path (a missing mark is drawn as none, not
  thrown), and a web test loads the real `leafpeek/look/look.json`.

## Proposed split

This is too large for one item: a new build system, a TypeScript reader that must match Python's case by case, ten part
components, four pages, host changes and the serving. The plan should make children:

1. **The workspace and the web library**: the root `package.json` and lock file, `web/library/` compiled to `dist/`, the reader
   and formats, the part components, the `Connection` type and `PollingConnection`, `panels.json` and its test, `look.build`
   writing `web/library/look/` and its test, and `web/next-check/` (criteria 11, 12, 14 to 18 for `web/`, 20, 28). No change to
   what is served.
2. **The view's additions**: `reading`, `declarations` with `choices`, each plugin's `settings` and `own_page`, `/send`'s
   reason, `data_folder`'s description (criteria 4, 8 to 10), and `docs/displays.md` for them. Python only; can run beside 1.
3. **The local web app**: the pages (21 to 27, 29 to 33), the build into the package with `built-from.json` (19), serving it
   with `/look.json` and `/mark.svg`, `PAGE` deleted, the local page's `/plugins/<name>` for own pages only (1 to 3, 5, 6,
   13), the hex allowance removed (17), the tests in "Tests that change", and the documents. After 1 and 2.
4. **The browser check's and the share's pages on `look.css`**, with their `/look.css` routes (7, and 17 for those files).
   Small and independent.

The two items outside this one are filed (commit 70d5c68f): item pictures in table cells, before part 2; and LeafPeek's own
controls on the page, after child 3.

## Not settled here, for the owner

Nothing blocks the work. One thing the owner may want to know: the built app (minified JavaScript and CSS, estimated a few
hundred kilobytes, **assumption**; the plan measures it) is committed to the repository, and changes in it appear in every web
change's diff.

## Revised after review round 1

The review round is the comment of 2026-12-16T20:03Z. Every finding was accepted; the orchestrator's decision was followed.

1. **Workspace root.** The npm workspace's root is now the repository's root (`package.json`, `package-lock.json` there;
   workspaces `web/library`, `web/local-app`, `web/next-check`, later `server/`). The library ships compiled JavaScript with
   type declarations in `dist/`, keeps `"use client"`, and has React as a peer dependency. New: `web/next-check/` and criterion
   28 (`next build` passes); criteria 11 and 12; Decisions 11 to 13. Settled here: `dist/` is not committed (Decision 12);
   the Next.js check is its own command, not part of `npm test`.
2. **Changing the look needs no Node.** New section "The look, read at run time": the app links `/look.css` and `/mark.svg`
   and fetches `/look.json` (for tone marks) from the Python server; `look.build` writes the library's copies to
   `web/library/look/`. The look is no longer a build input. New Goal 3, criteria 6 and 13, Decision 14. Settled here:
   `/look.json` is fetched at run time because the tone marks are in `look.json`, not `look.css`.
3. **The build check.** `built-from.json` now lists each input and each output with its own hash; the test fails on an unlisted
   file in the input folders or in the build folder. The root lock file is an input; `node_modules` never is. Line endings are
   made `\n` in the hash, and no `.gitattributes` is added (Decision 15). The build empties `leafpeek/host/web/app/` first.
   Criterion 19 replaces the old criterion 13.
4. **`reading.per_second`** is a whole number, rounded half up over 5 seconds, `null` when not reading or in the first 5
   seconds; the page shows "Reading", "Reading · less than 1 a second" or "Reading · N a second". Criteria 8 and 29.
5. **`G` keeps `panel.html`.** `panel.html`, `Host.page()`, `standalone()` and `LOOK_LINK` stay; only the local page stops
   framing `panel.html`. `host/process` left the capability changes and `capabilities.yaml`. Criteria 2 and 5 rewritten.
6. **Settings.** `font_set` is offered as a list, from a `choices` key the host fills in the view's declarations from
   `glyphs.CHOICES` (no plugin protocol change). `data_folder`'s YAML-only advice is reworded to "On Windows, write it with /
   between folders", true on the page and in the file. No other text setting takes only some values (searched: the core has
   two text settings, the built-in plugins none). Criteria 9, 10 and 27; Decisions 18 and 19.
7. **Criterion 11 (now 17)** exempts the whole copied look folder `web/library/look/`, and `node_modules/` and `dist/`.
8. **The browser check's and the share's servers** each gain a `/look.css` route, named with their files and lines; criterion 7.
9. **Documents and tests.** `docs/design.md:1714` and `:1858` added. New section "Tests that change". Narrowed after finding 5:
   `tests/test_host.py:224` and `:442`, `tests/test_ui_parts_host.py:450-471` and `tests/test_host_process.py:90-91` stay as
   they are, because `panel.html`, `Host.page()` and `G` no longer change; `tests/test_host.py:498-499` is rewritten. Added:
   the two tests of `data_folder`'s words, and `tests/test_look.py`'s `READERS`.

Notes the review asked to settle:

- **`areas` and the seven panels**: new section "What is read". `areas` is keyed by reader; an entry means the panel was found
  in the picture, not that it was read well. The map is `panels.json` in the library, checked against `BUILT_IN_EXTENSIONS`
  by a Python test (criteria 20 and 30, Decision 20).
- **The committed build's size** is measured in the plan ("Building", "Not settled here").
