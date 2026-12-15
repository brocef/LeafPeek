# Spec: LeafPeek's web pages, redesigned

The web pages and the overlay share one look, defined in the overlay item's
**`../../2026-12-15-redesign-the-overlay-drawn-on-top-of-the-game-from-scratch/spec/foundation.md`** (colours, type,
spacing, corners, tones, and the UI parts both draw). This spec says how the pages use it. Mockups are in `mockups/`;
open `mockups/index.html`. The look itself is shown in the overlay item's `mockups/foundation.html`. **The owner
approves the mockups before anything is built.**

## Capability changes

| Capability | Change |
|---|---|
| `apps/displays` (Show plugins on my own display) | changed: one web app with a sidebar, an overview, a page per plugin and settings, drawn from UI parts; served locally or by the server |
| `plugins/market-analyzer` | changed: its page becomes UI parts (search, figures, chart, tables) instead of its own HTML |
| `host/settings` | changed: every setting, text included, can be changed on the web page |
| Taxonomy | none new here; uses `look` and `ui-part` from the overlay item |

## Problem

The top five come first.

| # | Problem | Where |
|---|---|---|
| 1 | **Three pages, three looks.** The host's page (15 px `system-ui`, `#12171c`), the panel page (14 px monospace on `#202830`) and the Market Analyzer's page (13 px `system-ui`, its own buttons and table) share nothing. | `host/web_page.py:13-20`, `host/web/panel.html:6-11`, `plugins/market_analyzer/web/index.html:5-21` |
| 2 | **It does not scale past two plugins.** Every plugin is a fixed 460 × 560 frame placed side by side; there is no navigation, overview or empty state. | `host/web_page.py:16-17,24-36` |
| 3 | **A panel looks like a terminal**: rows in monospace with `white-space: pre`, yellow by default, colours as each plugin chose. | `host/web/panel.html:6-7,29`, `plugin.py:98` |
| 4 | **Plugins ship their own HTML**, which the owner ruled out (server epic, decisions; plugin-architecture item, decision 3). | `plugins/market_analyzer/web/index.html`, `docs/plugins.md` "On a web page" |
| 5 | **The server's pages do not exist yet**: sign-in, sharing the game, the waiting queue, kept pictures and the account need one design before the server's parts 3 and 4 are built. | server epic spec, "Parts"; its 2026-12-15 child |
| 6 | Only a checkbox per plugin: no settings, no "shown on the game", although the `setting` message exists. | `host/web_page.py:27-28`, `docs/displays.md` "The view and the messages" |
| 7 | Any failed request says "LeafPeek is not running."; there is no state for connecting, reconnecting or no game. | `host/web_page.py:60` |
| 8 | State is shown by colour alone (`.cheap`, `.dear`), and there are no focus styles. | `plugins/market_analyzer/web/index.html:16` |

## What players already know

The owner asked (2026-12-15) for four MapleStory Classic fan sites to be studied first. Only patterns are borrowed:
no branding, artwork, data or code. The fetch tools could not read most of them (blocked, or drawn by scripts), so
the orchestrator also looked at three in a real browser and passed on notes; what follows is only what was seen.

| Site | What it is; what was seen | What matters to us |
|---|---|---|
| meso.watch | A price tracker. Seen in a browser. | **Good:** a price table with item name and category under it, a short "typical" price (2.22M, 744K), a 24-hour change pill, volume with sales under it, sortable columns; choosing a row fills a detail panel beside the list: typical range, time-range tabs (1h to All), a chart with a median line and a shaded range band, and tiles for last sale, last 3 average, last 10 median; a "Live · 53s ago" freshness label; a "/" shortcut to search. **Less good:** a scrolling sales ticker and a busy, game-like cream and orange look. |
| cozy.markets | A market built from players' scans. Seen in a browser. | **Good:** one big search, category chips with counts (All 2475, Equip, Use…), sort and filters, and rows with a 7-day sparkline, a % change pill, a "~" usual price, listed and sold counts, and "last seen". **Less good:** seasonal decoration and a pop-up on arrival; a crowded top bar of nine pill links. Dark purple with pink and gold. |
| osmsdataexplorer.com | Game data (monsters, items, quests). Seen in a browser; its stylesheet was also read. | **Good:** plain and dense; category chips; groups that fold, with counts (Scrolls 218); one search across everything "by name, location or ID"; an "Updated <date>" line. Light parchment and orange by default, with a Dark Mode button. **Less good:** one long tab bar of a dozen sections. |
| meowdb.com (now NiaDB) | An item database. Read as text only; its live table did not appear. It later refused our fetch tool for asking too often, and reuse of its data needs its permission and a credit. | Category cards with a "Top this week" list and "Browse", an A–Z index, item pages addressed by item ID. LeafPeek must not use its data without permission. |

**Common to them:** a small item picture beside every name; prices in short form; change as a coloured pill; category
chips with counts; one prominent search; a freshness label; a chosen item opening a detail panel with range, chart
and recent sales. Two of the three seen are warm and game-flavoured; one is dark.

**Adopted** (shown in `mockups/market.html`):

- **Short prices** in tables, chips and the overlay's verdict (1.38M, 744K, `foundation.md` section 4), with the exact
  number on hover and in details. It is how players read prices on all of these sites.
- **List and detail side by side**: choosing an item fills a panel with its usual range, time-range choices, a chart
  with a median line and a shaded usual range, tiles for the last sale and recent averages, and its listings.
- **A 7-day sparkline, listed and sold counts** per row; **category chips with counts** above the list.
- **A freshness label** ("Last shop scanned 53 s ago") and **"/" to search**.
- **Rows and groups that fold** (a `table` row's `detail`), as in the data explorer.

**Changed my mind:**

- **Change over time is neutral**, an arrow on a quiet pill, not green or red as on the fan sites: a rising price is good
  for a seller and bad for a buyer. Green and red stay reserved for deals, a price against the usual one
  (`foundation.md` section 3).

**Not adopted:**

- **Item pictures**: they are the game's artwork, and LeafPeek reads no game files (design section 2). Names carry a
  category line instead.
- **Tickers, seasonal decoration, pop-ups on arrival**: motion and noise beside a game that already has plenty.
- **A long tab or pill bar across the top**: the sidebar stays (decision 2), since the number of plugins varies.
- **A warm, game-flavoured palette** as the default: over the game the overlay must look unlike the game's windows, and
  the pages match it. Two of the three sites are warm and one offers a light theme, so this is an owner question.
- **A favourite star**: a watch list is a feature for the Market Analyzer's own item, not part of the redesign.

## Goals

1. One web app, following `foundation.md`, that draws every plugin from its UI parts; no plugin writes markup.
2. It runs the same served by `leafpeek run --page` and `leafpeek browser-app` on the player's computer, with no Node
   needed there, and inside the LeafPeek server.
3. It stays clear with ten plugins: a sidebar lists them; each has its own page.
4. The server's own pages (sign-in, share, queue, account, kept pictures) use the same parts and look.
5. Every setting can be changed on the page, including text, since a browser has a keyboard.

## Non-goals

- Phones and tablets; a light theme (Questions).
- The server's back end and the queue's rules (server epic and its 2026-12-15 child); this item draws them.
- Drawing the plugins' shapes over a picture of the game.

## Design

### The app

```
┌─ sidebar ─────────┬─ main ───────────────────────────────────────────────┐
│ LeafPeek (leaf)   │  Market Analyzer           [Run ●] [Show on game ●]  │
│ ● Reading · 4/s   │  ┌ problem banner, when there is one ─────────────┐   │
│                   │  parts, laid out in a grid of cards                │
│ Overview          │  ┌stat┐ ┌stat┐ ┌stat┐                              │
│ Progression       │  ┌chart──────────────┐ ┌table──────────┐          │
│ Market ●          │  └───────────────────┘ └───────────────┘          │
│ Debugger ○        │                                                      │
│ Settings          │                                                      │
│ ─────             │                                                      │
│ you · Sign out    │                                                      │
└───────────────────┴──────────────────────────────────────────────────────┘
```

- **Sidebar**: the leaf mark, the connection line (reading, how many pictures a second, or what is wrong), Overview,
  one entry per plugin with its state dot, Settings, and at the foot the account (server) or "On this computer"
  (local).
- **Overview**: one card per running plugin with its first `stat` or `section`, and the core's status: game found,
  pictures per second, which panels are read.
- **A plugin's page**: a header with its title, **Run** and **Show on game** switches, and its problem as a `bad`
  banner; then its parts in a grid. A `section` is a card; a `stat` is a figure; a `table` sorts by its headers.
- **Settings**: the core's settings and, per plugin, its own, as a form built from the declarations (switch, number
  field with its limits, text field). Changes send the `setting` message, as today.
- **Connection states**: connecting, reading, no game window, sharing stopped, reconnecting (with a count), and
  LeafPeek not running. Each has one sentence and, where there is one, the action that fixes it.

### UI parts on the web

All parts in `foundation.md` section 6. On the web, `table` sorts, shows every row (in pages of 50) and unfolds a
row's `detail` in place when it is clicked, and a cell may be a sparkline (a short series); `chart` is a
line chart drawn as SVG (no chart library), `input` is a text field and button that sends
`{"type": "input", "id", "text"}`, and `notice` is a banner. Mockup `market.html` shows the Market Analyzer's page
made only of parts.

### The server's pages

| Page | Holds | Mockup |
|---|---|---|
| Sign in | what LeafPeek is in one sentence, "Sign in with Discord", what is read and kept | `sign-in.html` |
| Share the game | three steps (choose the window, check, start), a live check of what is read, and the privacy note | `share.html` |
| Waiting queue | place in line, estimated wait, the session's time limit, "keep this tab open", Leave the queue | `queue.html` |
| Session ending | a `warning` banner 5 minutes before the time limit, in every page | `queue.html`, second state |
| Account | kept pictures (consent, list, delete), delete account | part 3 builds it from the same parts |

### Where the code lives

- **One React app**, in TypeScript, in a new top-level `web/` folder: the UI parts as components, the pages, and a
  `Connection` that hides how views arrive (polling `/view` locally, as now; the WebSocket on the server).
- **Locally**, the app is built to static files at release and shipped inside the Python package
  (`leafpeek/host/web/app/`); `host/web_page.py` serves them in place of its inline page and `panel.html`. Node is
  needed only to build, never to play.
- **On the server**, Next.js imports the same components; its own pages (sign-in, share, queue, account) are written
  with them.
- Colours and sizes come from `look.css`, generated from `leafpeek/look/look.json` (overlay item, part 1).

### How plugins move

- A plugin that sends only a `panel` gets a page with no change: old rows are drawn as `row` parts in the monospaced
  face, as on the overlay.
- A plugin that sends parts gets them laid out as cards.
- A plugin's own `web/index.html` keeps working in a sandboxed frame inside a card marked "Plugin's own page", until
  the plugin-architecture item removes it; the built-in Market Analyzer stops using one in part 2.
- `data` stays for programs that read views; no page reads it.

## Decisions

1. **A static React app for local use**: it honours "React, no plain HTML pages" and keeps the player free of Node.
   It answers the plugin-architecture item's open question 1 ("the web app on one computer?") with "yes, prebuilt";
   that item should record it.
2. **A sidebar, not tabs or frames side by side**: it holds ten plugins and the server's pages in one place.
3. **Parts for everything, including the server's pages**: one set of components to keep right.
4. **Polling stays locally** (every 200 ms) behind `Connection`; a WebSocket there is not needed for one player.
5. **No chart library**: one line chart in SVG covers the Market Analyzer and keeps the bundle small.

## Acceptance criteria

1. `leafpeek run --page` and `leafpeek browser-app` serve the built app; `panel.html` and the inline page in
   `host/web_page.py` are gone; no Node is run by either command.
2. With the three built-in plugins, the sidebar lists them with state dots; each page shows its parts; Run and Show on
   game send `turn` and `setting` messages that change the setting files.
3. Every part type in `foundation.md` section 6 has a component and a test that renders it from JSON.
4. A plugin sending only old rows (the Kill Counter in `docs/plugins.md`) shows its rows, monospaced, with no change
   to the plugin.
5. The Market Analyzer's search, figures, history chart and listings work with no `web/index.html` in its folder.
6. No colour hex appears in `web/src` outside the generated `look.css` (a test searches for it).
7. Each connection state shows its sentence when the test server is stopped, started without a game, or slowed.
8. Keyboard: every control is reachable with Tab and shows a focus ring; no state is shown by colour alone (a mark
   or word goes with it).
9. The server's pages match their mockups (checked by the owner in QA, when the server part ships).

## Risks

- **A build step in a Python project**: releases need Node to build the app; a forgotten build ships an old app. The
  release check must fail when the built app is older than `web/src`.
- **The plugin-architecture item is paused at spec.** Its UI parts, and the removal of plugin HTML, must match
  `foundation.md` section 6; if that item changes them, part 1 here follows.
- **The server's pages depend on parts of the server not yet built**; their mockups may need a second round when the
  queue item is specified.

## Questions for the owner

1. **Dark only** for the web pages too (matching the overlay)? Two of the three fan sites seen are warm and light, and
   one offers a dark mode. Recommended: dark only now; a warm light theme could come later as a second set of values in
   the same look file.
2. **Sidebar navigation** as in the mockups, or a top bar? Recommended: sidebar.

## Parts, in order

Each is a child item of this one (the plan makes them):

1. The web app and its parts, served locally, replacing the local page and `panel.html`. Blocked by the overlay item's
   parts 1 (the look file) and 3 (UI parts in the protocol).
2. The Market Analyzer's page as parts. After 1.
3. The server's pages: sign-in, share, queue, session ending, account. After 1, and blocked by the server epic's
   parts 3 and 4 and the queue item.
