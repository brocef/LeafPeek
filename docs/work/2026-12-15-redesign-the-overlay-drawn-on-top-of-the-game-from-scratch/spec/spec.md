# Spec: the overlay, redesigned

The overlay and the web pages share one look, defined in **`foundation.md` beside this file** (colours, type, spacing,
corners, tones, and the UI parts). This spec says how the overlay uses it. The sibling item
`2026-12-15-redesign-leafpeek-s-web-pages-from-scratch` does the same for the web pages. Mockups are in `mockups/`;
open `mockups/index.html`. **The owner approves the mockups before anything is built.**

## Capability changes

| Capability | Change |
|---|---|
| `apps/overlay` (Draw on top of the game) | changed: cards, dock, notices, tones, measured text; old shapes still drawn |
| `tools/settings-window` | changed: switches in each plugin's row; on/off and number settings changed in the window, closing the gap "No settings are edited inside the window" for those types |
| `tools/overlay` (the Debugger) | changed: its drawings use tones; "remembered" is dashed |
| `plugins/progression-tracker`, `plugins/market-analyzer` | changed: their panels become UI parts; deal labels become chips |
| Taxonomy | new terms `look` (the shared visual foundation) and `ui-part` (a piece of a plugin's panel, as data) |

## Problem

What is wrong today, found in the code and the earlier items. The top five come first.

| # | Problem | Where |
|---|---|---|
| 1 | **No real panels.** A plugin's panel is lines of text, each on its own 65% black strip, with ragged right edges, no title and no padding. Nobody can tell which plugin drew what. | `platform/mac/overlay.py:25`, `platform/win/drawing.py:30`, `host/screen.py:329-372` |
| 2 | **Colours mean different things in each plugin.** Green is "read" in the Debugger (`#00ff00`), "good deal" and a shop's heading in the Market Analyzer (`#40ff80`), and a result in the Development plugin (`#60d060`); every row is yellow by default; every notice is red, even a countdown. | `plugins/debugger/main.py:17`, `plugins/market_analyzer/main.py:43,198`, `devtools/development/tasks.py:21`, `plugin.py:98`, `host/screen.py:26,269` |
| 3 | **Panels spread across the top of the play area and collide.** They start beside the minimap and line up to the right; a long one becomes several columns reaching the status bar; with more plugins they run off the picture and are pushed back on top of each other. Nothing folds. | `host/screen.py:27,317-327,340-346` |
| 4 | **The settings window is cramped and indirect.** A 300-pixel window with a 5-row list scrolled by ▴ ▾ buttons; a plugin must be chosen before its buttons act; Shut down sits among ordinary buttons; settings are changed only by editing a file; every message in it is red. | `host/settings_window.py:17-19,133-145,151-157,177-179` |
| 5 | **Sizes are guessed from letter counts.** Buttons are `12 + 7 × letters` wide and text `0.62 × size` per letter, so labels overflow or leave gaps, and panels never shrink back. | `host/screen.py:30,302,352-353`, `host/settings_window.py:18,78-80` |
| 6 | Monospaced text with space padding stands in for columns, so panels look like a terminal. | `plugins/progression_tracker/main.py:295-302` |
| 7 | All notices (problems, countdowns, reports) are joined with spaces into one red line beside the toolbar, which can run across the game. | `host/screen.py:269,312-314` |
| 8 | The Market Analyzer's deal labels are the only white-backed text, unlike everything else. | `plugins/market_analyzer/main.py:49-53,302` |
| 9 | Hiding one plugin takes Settings, choosing it, then Hide; the drag handle is a 12-pixel ⠿. | `host/settings_window.py:151-154`, `host/screen.py:32` |
| 10 | Panel order depends on whether a panel has buttons, so a panel jumps when a plugin adds its first. | `host/screen.py:322` |

## Goals

1. Every overlay part follows `foundation.md`: one surface per panel, tones instead of free colours, measured text.
2. A player can tell which plugin drew a panel, fold it, hide it, and move it, each in one click or drag.
3. With every built-in plugin on, nothing covers the status bar, the minimap, the gain messages, or an open shop's or
   inventory's rows, at text sizes up to 150%, in a 1366 × 768 window.
4. The settings window changes on/off and number settings directly, and never takes the keyboard.
5. Plugins written for today's shapes and rows keep working unchanged, and have a documented way to move.

## Non-goals

- What is read, or what any plugin works out.
- Text settings edited on the overlay (they need the keyboard): Configure still opens the file for those.
- Charts and text boxes on the overlay; the web page shows them.
- The overlay connecting to a server (plugin-architecture item); exclusive full screen (still unsupported).
- Animation. The overlay redraws about 10 times a second and stays still.

## Design

### Where things go

```
┌──────────────────────────────────────────────────────────────────────────────┐
│ [minimap]   ⟨dock: leaf · Tracker ● · Market ● · Debugger ○ · ⚙ · Hide⟩      │
│             ⟨notices, under the dock⟩                                        │
│ ┌card─────┐                                                                  │
│ │Tracker ▾│                                                                  │
│ │ ...     │           (play area: nothing placed here by default)            │
│ └─────────┘                                                                  │
│ ┌Market ▸─┐                                                                  │
│ [chat box]                                               [gain messages]     │
│ [status bar ───────────────────────────────────────────────────────────────] │
└──────────────────────────────────────────────────────────────────────────────┘
```

- **Dock** (replaces the toolbar): top, beside the minimap as now, movable by its leaf mark.
- **Cards** (replace panels): one column on the left under the minimap, ending above the chat box. Each card can be
  dragged anywhere; its place is kept per picture size in `overlay.json`, as now.
- **Notices**: a short stack under the dock.

### The dock

- The leaf mark (the drag handle, 20 × 20), then one **plugin chip** per running plugin with a panel: its short title
  and a dot (on, folded, problem). A click folds or unfolds that plugin's card; a problem dot opens the settings window
  at that plugin.
- Then **Settings** and **Hide** (Hide hides every drawing and reads Show, as now).
- A capture countdown is a neutral chip in the dock ("Capture in 3"), not a red notice.

### Cards

- One Canopy surface with the leaf corners; a title bar with the plugin's title, a fold chevron, and the card's own
  drag area (the whole title bar, not a 12-pixel handle).
- The body draws the plugin's UI parts (`foundation.md` section 6). A card shows at most 14 lines; more becomes a
  "N more" row that unfolds the rest once clicked.
- Width is measured from what it holds, between 180 and 360 interface pixels; it shrinks again 3 seconds after its
  content does, so buttons do not jump while a value changes.
- Order is fixed: the order plugins are listed in, never by content.

### Notices

- Each notice is its own line with a tone stripe and mark: problems (`bad`), warnings, and information (`info`).
- At most three show; more becomes "2 more" that opens the settings window.
- Reports of opening a place stay 10 seconds, as now; a plugin's problem stays until it is solved.

### Drawings on the game

| Today | New | Look |
|---|---|---|
| `Box` | `Outline`, with a tone | 1 or 2 pixels, tone colour; `remembered` is dashed |
| `Text` | `Label`, with a tone and a style | `chip`: filled with the tone, Canopy text; `plain`: on a Canopy backing, tone text |
| `Text(background=…)` | `Label(style="chip")` | |
| `Line` | `Line`, with a tone | |

Labels can be placed by any of their four corners. Chips with a strength (`good` or `bad`, 1 to 3) show deal scales,
replacing the Market Analyzer's white labels; 0% is neutral.

### Keep-out areas

- The host already knows where the status bar starts and where each value is read (`view["status_bar"]`,
  `state.areas`). The overlay treats as **keep-out**: the status bar, the minimap and its title, the gain messages'
  box, and every area read in the current picture (an open shop's or inventory's rows included).
- Cards and notices are placed by default outside every keep-out area. A card the player dragged over one is drawn at
  40% opacity, until the mouse is over it, so the game shows through.
- Plugin drawings on the game are the plugin's choice, as now, since many of them mark those very areas.
- The overlay is not in LeafPeek's own pictures (design 12.8), so this is about what the player sees, and about a
  browser that shares the whole screen instead of the window.

### The settings window

- Movable by its title bar, 360 wide, two tabs: **Plugins** and **LeafPeek**. Mockups `settings-plugins.html` and
  `settings-leafpeek.html`.
- **Plugins**: one row per plugin with a state dot, its title, a **Run** switch and a **Show** switch. A chevron
  unfolds the row: its problem, its own settings (switches for on/off, − and + steppers for numbers; text settings
  read-only with Configure), Open logs and Report issue. 7 rows show; more are paged with "Next 7".
- **LeafPeek**: text size (− 100% +), Capture with its delay, View screenshots, the core's on/off and number
  settings, Configure, Open logs, Report issue. **Shut down** stands alone at the bottom right, in `bad`, and asks
  for a second click as now.
- The text size applies to the window too; its − and + stay at the same place at the top of the tab, so they stay
  under the mouse while the window grows.
- A window message has the tone of what it says.

### Text size, platforms and screens

- Every size is interface pixels × scale × text size; hit targets never shrink below 20 × 20 interface pixels.
- Both canvases gain: filled rounded rectangles with the two corner radii, a 1-pixel border, dashed lines, small
  circles (dots), and text width measured by the system (the Mac's string size, Windows' GDI text extent, which
  `win/drawing.py` already uses to draw) and given to the layout, which stops estimating.
- Mac and Windows; a window and borderless full screen (the Mac's overlay already joins full-screen spaces,
  `platform/mac/overlay.py:153`). Section 2 holds: these are changes to LeafPeek's own windows only.

### How plugins move

- **Nothing breaks.** `panel` items without a `type` are old rows and are drawn as `row` parts in the monospaced
  face, so their space-padded columns still line up. Old `Box`, `Text` and `Line` are drawn as `Outline`, `Label`
  (`plain`, or `chip` when it has a `background`) and `Line`.
- **Old colours map to tones** where they match the built-in ones (`#ff5050` → `bad`; `#ffe060`, the default → `neutral`;
  `#00ff00`, `#40ff80`, `#60d060` → `good`; `#60c0ff` → `info`; `#e080ff` → `remembered`; `#c0c0c0` → `unknown`). Any
  other colour is drawn as given.
- **New plugins** use parts and tones (`from leafpeek.plugin import Pairs, Stat, Table, Notice, …`); `docs/plugins.md`
  shows the Kill Counter written both ways.
- The four plugins in the repository move to parts in child item 6. Old rows stay supported until the 1.0 freeze
  (design 1.3), when a decision is taken to keep or drop them.

## Decisions

1. **The look lives in one data file** (`leafpeek/look/look.json`), read by Python and written out as CSS, so the
   overlay and the pages cannot drift apart.
2. **Tones, not colours, for plugins.** It is the only way four authors' plugins share a meaning for green.
3. **Cards in a left column, not across the top**: the top is where the minimap, map name and buffs are; the left
   side under the minimap is the plainest part of most maps. The player can move any card.
4. **The system font, not a shipped one**: the canvases draw with system fonts, and the web pages make no outside
   requests; one font on both is what makes them look like one product.
5. **Old rows drawn in monospace**: keeps every existing plugin's alignment without asking its author to change.
6. **Numbers and switches in the settings window, text still in the file**: everything except typing.

## Acceptance criteria

1. `leafpeek/look/look.json` holds every value in `foundation.md` sections 2 to 5; `look.css` is generated from it, and
   a test fails when the two differ.
2. No colour hex appears in `leafpeek/host/`, `leafpeek/overlay.py` or the canvases except through `leafpeek.look`
   (a test searches for `#` followed by six hex digits).
3. Each card is one surface: in a test view with the three built-in plugins, the canvas receives one rounded rectangle
   per card and no per-line backing.
4. With the three built-in plugins on and a test view of 1366 × 768 at scale 1, no card or notice placed by default
   overlaps the status bar, the minimap, the gain messages' box or any area in `state.areas`, at text sizes 100% and
   150%.
5. A card's fold chevron folds it to its title bar; the dock's chip does the same; both are kept after a restart.
6. In the settings window, a plugin's boolean setting is switched and an integer setting stepped by one click each,
   and the setting file changes (a `setting` message is sent, as today).
7. No button, chip or window of the overlay is narrower than its text: widths come from the canvas's measure, tested
   on both canvases with a long title.
8. A plugin sending today's rows and shapes (the Kill Counter in `docs/plugins.md`, unchanged) draws: its rows
   monospaced, `#ff5050` as `bad`, an unknown colour as given.
9. The QA plan's scenarios pass on a Mac and on Windows, windowed and in borderless full screen.
10. `leafpeek check-rules leafpeek/` exits 0, and the Windows overlay's message test (design section 2) still passes.

## Risks

- **Two corner radii on both canvases.** The Mac draws paths; Windows builds alpha masks in NumPy
  (`win/drawing.py`), so both can, but at a cost per drawing. Fallback: the large radius on all corners.
- **Measured text from the canvas into the layout** crosses a boundary that is one-way today (layout → canvas). A
  measuring function must be fast and the same on both systems, or cards will differ in size between them.
- **Keep-out from `state.areas`** only knows what is read now; a window the game opens that LeafPeek does not read
  is not avoided.
- **More button windows on the Mac** (each switch is one): more windows to order at each drawing.
- **Plugin-architecture item overlap.** That item (at spec, paused) lists five UI parts; `foundation.md` section 6
  adds five (pairs, stat, progress, notice, chips) and tones. That item should adopt section 6 as its list.

## Questions for the owner

1. **The leaf corner** (two large, two small corners) as LeafPeek's mark, or plain equal corners? Recommended: the
   leaf corner.
2. **Cards on the left** under the minimap by default, or on the right? Recommended: left.
3. **Dark only**, no light theme on the overlay or the pages? Recommended: dark only.

## Parts, in order

Each is a child item of this one (the plan makes them):

1. The shared look file (`look.json`, `leafpeek.look`, `look.css`, `docs/look.md`). First; the web item needs it too.
2. Canvas drawing: rounded surfaces, borders, dashes, dots and measured text, on the Mac and on Windows.
3. UI parts and tones in the plugin protocol and kit, with old rows and shapes converted. The web item needs it too.
4. The new overlay layout: dock, cards, notices and keep-out placement. After 1 to 3.
5. The new settings window. After 2 and 3; can go beside 4.
6. The built-in plugins move to parts and tones. After 3 and 4.
