# Spec: the new overlay layout (dock, cards, notices, and placement that keeps clear of what is read)

Part 4 of the overlay redesign. It replaces today's toolbar, panels and notice line (`leafpeek/host/screen.py`) with the
dock, cards and notices of the parent's spec ("Where things go" to "Keep-out areas") and its approved mockups
(`../spec/mockups/play.html`, `shop.html`, `states.html`).

It builds on three settled parts:

- **The shared look** (part 1): colours, tones, type steps, corners and `mark.svg` from `leafpeek.look`. Sizes follow
  its Decision 3: the host multiplies interface pixels by the interface scale (and type, and the space around text, by
  the text size); the canvas applies its own scale; only Windows rounds.
- **The canvases** (part 2): `RoundedBox`, `Dot`, dashed and thicker `Box` and `Line`, `Text` with `face`, `weight`,
  `backed`, `line` and `opacity`, `Button.drawn`, and `Overlay.measure`.
- **UI parts and tones** (part 3): the view holds only parts and the shapes `outline`, `label` and `line`; the
  overlay reads each plugin with `read`, which never raises.

## Capability changes

| Capability | Change |
|---|---|
| `apps/overlay` (Draw on top of the game) | changed: the dock with a chip per plugin, one card per plugin that folds and moves, notices one per line with a tone and mark, and placement that keeps clear of what LeafPeek reads (a card dragged over it turns faint until the mouse is over it) |
| `apps/displays` (Show plugins on my own display) | changed: the view gains `areas` (where each reader looked), `notices` (each with a tone), and each plugin's `short_title` |
| `apps/connect` (Write a plugin in any language) | changed: `plugin.yaml` may give a `short_title` for the dock; the overlay draws every UI part and the tones' marks |
| Taxonomy | new `overlay/keep-out-area` (a place on the game's picture that LeafPeek reads, which its own cards and notices stay off); `overlay` reworded (dock, cards, notices) |

## Problem

Today's layout, in the code:

1. **Panels are lines, not cards.** Each row is a `Text` on its own backing or a `Button`, with a 12-pixel ⠿ handle
   (`host/screen.py:329-368`, `:32`, `:182-183`). Nothing folds; the only way to hide one is in the settings window.
2. **Panels spread and collide.** They start at (470, 32) and line up rightwards, a long one becoming columns down to
   the status bar (`host/screen.py:27`, `:317-327`, `:337-347`); panels with buttons are sorted first, so a panel jumps
   when its plugin adds a button (`:322`).
3. **Widths are guessed.** Toolbar buttons are `12 + 7 × letters` wide (`:302`), panel text `0.62 × size` a letter
   (`:30`, `:371-372`), and a panel never shrinks back (`:352-353`).
4. **One red notice line.** The countdown, the host's notice, the caller's notice, reports and every plugin's problem
   are joined with spaces into one `RED` text beside the toolbar (`:26`, `:269`, `:312-314`), whatever they mean.
5. **Only the status bar is avoided, and only roughly.** The view gives the status bar's top alone
   (`host/host.py:201`); panels stop 24 pixels above it (`host/screen.py:324`). The host already knows every place it
   reads (`engine.state.areas()`, `engine/loop.py:64-66`, passed to plugins at `host/host.py:267`), but the overlay is
   never told, so a panel can cover the minimap's title, the gain messages or an open shop's rows.
6. **Hand-written colours** remain in the host and the canvases: `host/screen.py:26`, `overlay.py:191`, and the
   canvases' own backing, button and dialog colours (`platform/win/drawing.py:30-34`, `platform/mac/overlay.py:25,
   85-91, 132-134`), which part 2 left to this part (its Non-goals).

## Goals

1. Every plugin with a panel gets one card, one surface, in the look's colours, drawn from its UI parts with marks.
2. A player can fold a card from its chevron or its dock chip, and move it by its title bar; both are kept after a
   restart.
3. With every built-in plugin on, in a 1366 × 768 window at text sizes 100% and 150%, nothing LeafPeek places by
   default covers the status bar, the minimap's title, the gain messages or any area read in the current picture.
4. Notices are separate lines with their tone and mark; a countdown is a quiet chip in the dock.
5. Every width comes from the canvas's measure; nothing LeafPeek draws is narrower than its text.
6. No colour is written by hand in `leafpeek/host/`, `leafpeek/overlay.py` or the canvases, except the plugin
   protocol's own values (Design, "Colours").

## Non-goals

- **The settings window** (part 5). This part only places it, as today, below the dock, and opens it at a plugin.
- **The plugins' own content** (part 6). Built-in plugins still send converted old rows here; this part adds only the
  one-line `short_title` to their `plugin.yaml`.
- **New readings.** Keep-out uses only what the host already reads. The chat box, the minimap's map picture and game
  windows LeafPeek does not read are not known, and are not avoided (Risks).
- **Paging tables on the overlay.** The overlay shows the page the plugin sent and sends no `page` messages.
- **Charts, `chips` and `input` on the overlay**: a chart is one line; chips and inputs are not drawn (`foundation.md`
  section 6).
- **A card's summary when folded.** The mockups show one ("1,204 listings"), but no part or field carries it; adding a
  field to the protocol is its own change (Risks).
- **The server connection** (plugin-architecture part C) and the share check itself (part A).

## Design

### Where the work is done

- **`leafpeek/host/overlay_layout.py`** (new, pure): sizes, keep-out rectangles, placement, steady places, and turning
  a card's parts and the notices into shapes. It takes a `measure` function and a clock, so every rule is tested
  without a canvas.
- **`leafpeek/host/screen.py`**: keeps its role (reads the view, owns `overlay.json`, the buttons' actions, the
  settings window) and draws through the layout. `Screen` gains `measure` and `pointer`, set by its caller from the
  `Overlay` (`tools/run.py:81`, `tools/overlay.py:34-35`).
- **The view** gains three things (next section). **The platform** gains one read-only call, `Canvas.pointer()`
  (Design, "Dimming").

### What the view gains

| Key | What | Older peers |
|---|---|---|
| `areas` | `{reader name: [x, y, width, height]}`, every area in `engine.state.areas()`, in pixels of the picture | an overlay that finds none avoids only the status bar |
| `notices` | `[{"text", "tone"}]`: the engine's problem (`warning`) and each settings report, `warning` or `info` by its log level (`host/host.py:313-318`, `:303`) | `notice` stays, the same texts joined; an overlay that finds no `notices` shows `notice` as one `warning` |
| plugin `short_title` | from `plugin.yaml`, at most 16 letters; else none | the title, cut to fit |

These are where the host already looks, not new readings: `areas` is the same data plugins get each step
(`host/plugins.py:118-120`). Rectangles carry no text from the game.

### Sizes

`u` below is one interface pixel times the view's `scale`; `t` is the text size. Type and the space around text are
`× t`; borders, outlines, corners of the mark and hit targets are not. Every clickable thing is at least 20 u by 20 u.
Type steps and corners are `leafpeek.look`'s.

| Thing | Size |
|---|---|
| dock | height `max(20, 16t + 4) u` plus 3 u above and below; padding 6 u left, 4 u right; 4 u between items |
| chip, Settings, Hide | the label step; width = measure + `16t u` (+ dot 7 u and 5 u gap for chips) |
| the mark | in a square grip as high as a chip; the leaf 0.7 of it |
| card | width `180t u` to `360t u`, from the widest measured line plus `20t u` padding; title bar `24t u` |
| card body | padding `8t u` top, `10t u` sides and bottom; `8t u` between parts |
| notice | width up to `400t u`; padding `5t u` by `10t u`; 3 u stripe; 4 u between notices |

### The dock

- **Order**: the grip with the mark; one chip per plugin that has a card, is off, or has a problem, in the view's
  plugin order; a 1 u divider; the countdown chip while a delayed capture waits ("Capture in 3", neutral on
  Understory; a click cancels it); **Settings**; **Hide**.
- **A chip** shows `short_title` (else the title, cut with "…" to `96t u` by measure) and a dot:

  | Dot | When | A click |
  |---|---|---|
  | `bad` | the plugin has a problem | opens the settings window at that plugin |
  | ring (Moss) | off | opens the settings window at that plugin |
  | Lichen | its card is folded, or its `shown` setting is off | folds or unfolds its card; opens the window when not shown |
  | `good` | on, card open | folds its card |

- **The mark** is `mark.svg` drawn from shapes: a `RoundedBox` (Canopy fill, a 2/32 border of `good`, large and small
  radii from the leaf's path), then three `Dot`s (Vellum, Canopy, Lantern) at the circles' centres and sizes. The
  numbers are kept in the layout, and a test reads `mark.svg` and fails when they differ. The grip drags the dock.
- **Hidden**: only the grip and **Show**. When a `bad` or `warning` notice is waiting, Show carries a dot in that tone.

### Cards

- **One surface**: a `RoundedBox` in `glass` with the surface corners (10 / 2 u) and a 1 u Bark border. Text on it is
  `backed=False`. No per-line backing.
- **The title bar** is one `Button` drawn from shapes: the title (label step, cut by measure) and a chevron (▾ open,
  ▸ folded). A click folds or unfolds; a drag moves the card. A folded card is its title bar alone.
- **Height**: at most 14 lines (a line is one body line; a `stat` is two, a `progress` one, a wrapped notice one per
  line). Past that, a "N more ▾" button counts the hidden lines and unfolds them, down to the picture's bottom
  keep-out; "Fewer ▴" folds them back. Unfolded "more" is not kept after a restart.
- **Width**: measured each drawing, between the bounds. It grows at once; it shrinks only after the content has been
  narrower for 3 seconds (parent's spec), so buttons do not jump while a value changes.
- **Order**: the view's plugin order, never by content (today's sort by buttons, `host/screen.py:322`, goes).

### What a card draws

| Part | On a card |
|---|---|
| `row` | pieces left to right, buttons as leaf-cornered buttons; `mono` rows in the mono step (old rows keep their padded columns); its mark before the text |
| `pairs` | label in Lichen at the left, value right-aligned |
| `stat` | label (caption, Lichen), figure (figure step), unit (caption, Moss); two stats in a row share it, as `.stat-row` |
| `progress` | label and text (caption), a 4 u track in Bark filled in Lantern; `null` fraction draws an empty track |
| `notice` | as a notice (below), inside the card |
| `table` | its title; column titles in Lichen when any is not empty; the first 8 rows of the page sent; "N more rows" (caption, not a button: N is `total − 8` when paged, else rows − 8); a row with an `id` is a button; no details |
| `section` | its title (label step), then its parts unless `folded` |
| `chart` | one line, "Open the web page for the chart" (caption) |
| `chips`, `input` | nothing |

- **Values** are formatted by part 3's formatter (`formats.json`): numbers with separators, short prices, ages kept
  current. A value with a tone has its mark before it (▼ ▲ ✓ ✕ ! ?); `chip: true` draws it as a chip.
- **"Needs a newer LeafPeek"** arrives from `read` as an `unknown` notice part and is drawn as one.
- **Too wide**: any text is cut with "…" where the measure says it no longer fits.
- **At most 30 buttons per card** from its parts (row and value buttons, clickable table rows, "N more"), in drawing
  order; past 30, a button is drawn as its text without a button, and a clickable row as a plain row. The title bar is
  the card's own and not counted. This is part 3's "30 in all" (its Risks): each is a window on the Mac.

### Shapes on the game

| View shape | Drawn as |
|---|---|
| `outline` | `Box` in its tone's colour (or `colour`), `thickness` = its width (1 or 2) × the view's scale; `remembered` is dashed, `dash` = 3 × the thickness |
| `line` | `Line`, the same rules |
| `label`, `plain` | a `RoundedBox` in `glass` (chip corners) and `Text(backed=False)` in the tone's colour, mark first |
| `label`, `chip` | a `RoundedBox` filled with the tone at its strength (or `background`), a 1 u `chip-ring`, text in the tone's chip text (or `colour`), mark first |

A label's `size` is the plugin's, in pixels of the picture (plugins already get the text size, `host/host.py:268`). Its
width is measured; `anchor` picks the corner at (`x`, `y`); it is moved as little as needed to stay inside the
picture. A plugin whose `shown` is off draws no shapes, as today.

### Notices

- **Sources and tones**: each plugin's `problem` (`bad`, its title first); the view's `notices` (`warning` or `info`);
  the caller's notice (`tools/run.py:81`: a failed save `bad`, "saved" or "saving" `info`); the screen's own reports
  (`host/screen.py:87,133,245`: opening a place `info`, `overlay.json` trouble `warning`); part A's share warning
  (`warning`, below).
- **Each is its own line group**: Glass surface (button corners), a 3 u stripe in its tone, its mark (✕, !, i for
  `info`), text in the small step, wrapped by measure at word breaks to 3 lines at most, then "…". An `info` report
  shows its seconds left in Moss ("10 s").
- **Order**: `bad`, then `warning`, then `info`; within a tone, as listed above. At most three show; then a button
  "N more in Settings" opens the settings window.
- **How long**: reports 10 seconds (as `REPORT_KEPT`, `host/screen.py:36`); the rest while their source shows them.
- **Place**: a stack under the dock, its left edge at the dock's, 4 u below it; placed by the keep-out rule below.

### Keep-out areas

What the overlay keeps clear, from the view only:

| Keep-out | From |
|---|---|
| the status bar band: the whole width, from `status_bar − 24 u` to the picture's bottom | `view["status_bar"]` (`host/host.py:201`), with today's 24-pixel margin (`host/screen.py:324`) |
| the band when the status bar is not found: from the picture's bottom − 55 u | where the band starts when it is found at 1× (the badge at bottom − 24, `builtin/status_bar.py:43-45`; the EXP area 7 above it, `:75`; the 24 margin: 24 + 7 + 24) |
| every area in `view["areas"]`, grown by 4 u on each side | the readers' own areas: the minimap's title (`builtin/minimap.py:29-30`), the gain messages (`builtin/gain_messages.py:41`), the shop, player shop and inventory windows when open (`builtin/shop.py:85`, `player_shop.py:203`, `inventory.py:56`), the status bar's values, any plugin extension's readers |

**The description under the mouse** (`builtin/descriptions.py:314`) is in `areas` too, but it follows the mouse. A card
it meets is dimmed (below), not moved, so cards do not hop while the player looks over items (Decision 6).

### Placement

Default places, in `u` (a dragged item keeps its dragged place and is never moved):

- **The dock**: `y` 6; `x` 10 right of the minimap area when it is found, else 182 (the mockups'). Moved right past any
  keep-out it would meet.
- **The card column**: `x` 8; it starts at 142 (the mockups', under the minimap) or below any keep-out area that
  reaches lower in the column's width, whichever is lower; it ends at the status bar band's top less a 150 u
  allowance for the chat box (the mockups' chat box: 560 to 706 in 768), never above its start plus one title bar.
- **Each card in order** takes the next free place: start at the column's cursor; while its rectangle meets a keep-out
  area, move below that area; when it would pass the column's end, start a new column 8 u right of the widest card in
  the last one. With no free place left in the picture it goes back to its first slot and is dimmed.
- **Notices** take the first free place going down from under the dock, at the dock's left edge.
- **The settings window** opens below the dock's left end, as today (`host/screen.py:285`).

### Steady places

Areas come and go as windows open, so placement uses a steadied set of areas (by reader name, with a clock):

- an area moves things only once it has been in the view for **0.5 seconds**;
- once gone, it keeps holding its last rectangle for **3 seconds**, so cards go back only after it stays closed;
- a default-placed item is placed again only when its place meets a steadied area, when it can go back nearer its
  default place, or when the picture's size changes.

### Dimming and the pointer

- A card or dock the player dragged over a keep-out area (or a default card left with no free place, or met by the
  description) is drawn with every shape at `opacity` 0.4 (`look`'s `dimmed`), until the pointer is over it.
- **`Canvas.pointer()`** gives the mouse's place on the screen, or `None`; `Overlay.pointer()` turns it into pixels
  of the picture. The Mac reads `NSEvent.mouseLocation()`; Windows `GetCursorPos`. Both only read where the mouse is:
  nothing is sent, no window is changed, and the game is not touched (design section 2). It is platform code, so a
  person reviews it.

### Places and folds kept

- `overlay.json` keeps today's form (`host/screen.py:136-144`) and gains `"folded": [plugin names]`, kept for every
  picture size. An older file without it reads as nothing folded; an older LeafPeek ignores the key (its reader takes
  only `places`, `:118`).
- Groups keep today's names: the dock is the toolbar's `""` (so a toolbar moved by the player before keeps its place),
  a card its plugin's name, the settings window `"core"`.

### The share warning (plugin-architecture part A)

Part A puts its warning (a window share that cannot be placed) on today's notice line until this part brings the
stack. This part takes it over either way:

- **Part A first**: its warning moves from the notice line into the stack as a `warning` notice, passed to
  `Screen.shapes` by the overlay with the caller's notices; its test "in the warning case, today's toolbar is placed on
  `GameWindow.screen`" becomes the same for the dock and cards.
- **This part first**: the notice line is gone, so part A adds its warning as a `warning` notice through that same
  argument. A comment on part A says so.

### Colours

- `leafpeek/host/screen.py` and `leafpeek/overlay.py` (its error line, `:191`) take colours from `leafpeek.look`.
- **The canvases' own defaults** move to the look: a backed `Text` without a background on `glass`, a plain `Button`
  on Understory with a Bark border and Vellum text, a framed `Dialog` on `glass` with a Bark border
  (`platform/win/drawing.py:30-34`, `platform/mac/overlay.py:25,85-91,132-134`). Nothing LeafPeek draws for plugins
  uses them any more; until part 5 they give today's settings window the new colours.
- **The hex search** (parent's criterion 2, shared look's test 6) covers `leafpeek/host/`, `leafpeek/overlay.py`,
  `leafpeek/platform/mac/overlay.py` and `leafpeek/platform/win/`. It allows only these, each listed in the test with
  its reason, and fails when a listed one is no longer there:
  - the plugin protocol's values, which plugins send and LeafPeek never draws as such: part 3's colour map in
    `host/ui_parts.py`, the old shapes' defaults `#00ff00` and `#ffffff` in `overlay.py`, and the example in the
    colour error messages (`overlay.py:25`, `host/plugins.py:216`);
  - `host/settings_window.py` until part 5, and `host/web_page.py` until the web app replaces it.

### Today's guessed widths

`LETTER`, `TEXT_ROW`, `BUTTON_ROW`, `HANDLE` and the `12 + 7 × letters` buttons leave `host/screen.py`. The settings
window's own guesses (`host/settings_window.py:80,139`) are part 5's; the Market Analyzer's (`plugins/market_analyzer/
main.py:268,299-300`) are part 6's (part 2's sweep, "The sweep for guessed widths").

## Decisions

1. **Keep-out comes from the view's `areas`**, the readers' own rectangles: they exist already and are exactly what is
   read, so nothing is guessed and a plugin's reader is avoided too.
2. **Default places avoid; dragged places dim.** The player's choice is never undone, and the game still shows
   through.
3. **Steady areas (0.5 s in, 3 s out)**: a shop flickering in a frame or two must not make cards jump, and cards
   should not come back while the player is still between windows.
4. **The dock keeps the toolbar's group** in `overlay.json`, so every saved place still applies (request's
   constraint).
5. **Folds are kept for all picture sizes**: folding is about the plugin, not the window size.
6. **The description dims rather than moves cards**: it follows the mouse, so moving away from it would make cards
   hop under the player's hand. This narrows the parent's criterion 4 by that one area.
7. **Hover through a read-only pointer call** rather than dropping hover: the approved mockup's dimmed card needs it,
   and reading the mouse's place touches neither the game nor its windows.
8. **`short_title` in `plugin.yaml`**: the mockups' chips ("Tracker", "Market") cannot come from the titles by any
   rule; without one the title is cut by measure.
9. **Outlines use `thickness` = width × scale, never `None`** (part 2 left this choice here): one rule for every size,
   as the look's Decision 3 says, so an outline grows with the game's interface like what it marks.
10. **Dash = 3 × the thickness**: CSS's `dashed` in the mockups draws about that.
11. **The overlay never pages a table**: it is a glance; long lists belong to the web app, and one view feeds both.
12. **Chat allowance as a fixed 150 u**, not a reading: the chat box is not read (design section 18), and the parent's
    layout asks that the column end above it.
13. **The canvases' old look takes the look's colours** rather than being frozen: after this part only the settings
    window (until part 5) and the error line use it.

## Acceptance criteria

All with generated views and fakes; nothing needs the game.

1. **Keep-out (parent's 4).** A test view of 1366 × 768 at scale 1 with the three built-in plugins' drawings (made by
   their own test fakes and converted by the host), a fourth plugin with 30 lines, and `areas` at the readers' usual
   places (status bar values, minimap title, gain messages, an open player shop and inventory), the steadied areas
   settled: at text sizes 1 and 1.5, no rectangle of the dock, a card or a notice placed by default meets the status
   bar band or any area in `areas` (grown by 4 u), except the description's (criterion 3).
2. **Steady places.** An inventory area put over the column moves the card it meets clear after 0.5 s and not before;
   once removed, the card returns after 3 s and not before; an area present for one view moves nothing.
3. **Dimming.** A card dragged onto the status bar band, and a card met by the description's area, draw every shape at
   opacity 0.4; with the fake pointer over the card, at 1; a card off every area, at 1.
4. **One surface (parent's 3).** In criterion 1's view, each card is exactly one `RoundedBox` with the surface corners,
   and no `Text` in a card has `backed=True`.
5. **Folding (parent's 5).** The title bar's click and the dock chip's click each fold a card to its title bar and
   unfold it; `overlay.json` then holds `folded`; a new `Screen` on that file starts with it folded. Today's
   `overlay.json` (no `folded`, a place for `""`) is read: nothing folded, the dock at that place.
6. **Widths (parent's 7).** Every `Button` (chips, Settings, Hide, title bars, card buttons) is at least the measure of
   its text plus its padding, and at least 20 u by 20 u; a 200-letter title is cut with "…" to fit the card's widest
   bound. Run with the Mac canvas's real measure on the Mac, and with the Windows canvas's measure on fake GDI
   anywhere; real GDI waits for the owner's Windows check. A card whose content narrows keeps its width for 3 s, then
   shrinks.
7. **Notices.** Five notices (one `bad` problem, two `warning`, two `info`) give three lines in that order and an
   "2 more in Settings" button that opens the window; each line has its stripe and mark; an `info` report is gone after
   10 s; a delayed capture shows "Capture in N" as a dock chip and no notice. An older view with only `notice` shows it
   as one `warning`.
8. **Dock.** Chips appear by the rule above with their dots; a problem or off chip's click opens the settings window at
   that plugin; hidden, the dock is the grip and Show only; the mark's numbers equal `mark.svg`'s.
9. **Parts.** A card with each part type draws them as the table says: marks before toned values and rows, none on
   converted rows; old rows in the mono face; a table of 20 rows shows 8 and "12 more rows"; a 30-line card shows 14
   lines and "N more", which unfolds; `chips` and `input` draw nothing; an unknown part draws "Needs a newer
   LeafPeek".
10. **Buttons.** A card whose parts hold 40 buttons draws 30 `Button`s from them (and its title bar); the rest as text.
11. **Shapes.** An `outline` at scale 2 is a `Box` with thickness 2; a `remembered` one has dash 6; a `chip` label
    anchored `bottom-right` at the picture's corner stays inside the picture; a `plain` label is a glass `RoundedBox`
    and a `Text(backed=False)`.
12. **Colours (parent's 2).** The hex search over the files named in "Colours" finds only the listed values, and fails
    when one listed is gone. Canvas tests expect the look's colours for backings, buttons and dialogs.
13. **Text size.** At text sizes 0.6, 1, 1.5 and 2.5, every text lies inside its button or card by the measure, and
    every hit target is at least 20 u.
14. **The share warning.** Given a `warning` notice from the overlay, it shows in the stack; with part A merged, its
    tests pass with the dock and cards placed on the drawing area.
15. **The view.** `Host.view()` holds `areas` equal to `engine.state.areas()`'s rectangles, `notices` with tones, and
    each plugin's `short_title` (or none); a `plugin.yaml` with a `short_title` over 16 letters is refused with a
    message, as other wrong fields are.
16. **The pointer.** `Overlay.pointer()` maps a fake canvas's screen point into the picture; on the Mac it reads the
    real mouse; `tests/test_win_act_only.py` passes unchanged; `leafpeek check-rules leafpeek/` exits 0.
17. **Speed.** `Screen.shapes` for part 2's worst case (a dock, six cards of 14 lines, three notices) takes under 10 ms
    on the Mac with measures already kept, written in the implement round.
18. `.venv/bin/pytest` and `tcw validate` pass.

## Risks

- **What is not read is not avoided**: the chat box (a fixed allowance), the minimap's map picture below its title (the
  column starts at 142 u), and game windows LeafPeek does not read. A card over one stays at full strength. The player
  can drag it away.
- **The first frames** before areas settle: cards may sit over a window for half a second. Accepted for steadiness.
- **More button windows on the Mac**: up to six cards of 31, the dock and the settings window. Part 2's speed figure
  is the guard; QA watches the Mac's ordering.
- **Dimmed cards are see-through shape by shape** (part 2's Risks, no group opacity).
- **The pointer call is new platform code**; if review refuses it, the fallback is a dimmed card turning solid for 5
  seconds after its title bar is clicked.
- **The settings window is part 5's.** Opening it "at a plugin" needs `open_at(name)` on today's window and on part
  5's; a comment on part 5 asks for it, and for every notice to be listed there ("N more in Settings").
- **Separate changes, not made here:**
  - a `summary` field for a folded card's title (the mockups' "1,204 listings");
  - `leafpeek/tools/overlay.py`'s view replaced between two reads (part 2's Risks), which now also covers `areas`.

## Questions for the owner

None needs the owner; every choice above has its reason. The owner may wish to know two differences from the approved
mockups: a folded card shows no summary yet, and the description under the mouse dims cards instead of moving them.
