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
| `apps/displays` (Show plugins on my own display) | changed: the view gains `areas` (where each reader looked), `minimap_right` (where the minimap ends), `notices` (each with a tone), and each plugin's `short_title` |
| `reading/more-panels` (Read the minimap and party list) | changed: the minimap reader also gives `minimap_edge`, where the minimap ends, from the WORLD button it already finds; not announced as events |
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
3. With every built-in plugin on, in a 1366 × 768, 1280 × 720 or 1024 × 768 window at text sizes 100% and 150%,
   nothing LeafPeek places by default covers the status bar, the minimap's title, the gain messages or any area read in
   the current picture. The minimap's map picture below its title is kept clear only by an assumed height (Risks).
4. Notices are separate lines with their tone and mark; a countdown is a quiet chip in the dock.
5. Every width comes from the canvas's measure; nothing LeafPeek draws is narrower than its text.
6. No colour is written by hand in `leafpeek/host/`, `leafpeek/overlay.py` or the canvases, except the plugin
   protocol's own values (Design, "Colours").

## Non-goals

- **The settings window** (part 5). This part only places it, as today, below the dock, and opens it at a plugin.
- **The plugins' own content** (part 6). Built-in plugins still send converted old rows here; this part adds only the
  one-line `short_title` to their `plugin.yaml`.
- **New readings.** Keep-out uses only what the host already reads. The chat box, the minimap's map picture and game
  windows LeafPeek does not read are not known, and are not avoided (Risks). The one addition, `minimap_edge`, reports
  where the minimap reader already found the WORLD button; it reads nothing new.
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
- **The view** gains four things (next section). **The platform** gains one read-only call, `Canvas.pointer()`
  (Design, "Dimming").
- **The minimap reader** (`builtin/minimap.py`) also gives where the minimap ends (next section).

### What the view gains

| Key | What | Older peers |
|---|---|---|
| `areas` | `{reader name: [x, y, width, height]}`, every area in `engine.state.areas()`, in pixels of the picture | an overlay that finds none avoids only the status bar |
| `minimap_right` | the minimap's right edge, an x in pixels of the picture, or `null` when the minimap was not found | an overlay that finds none puts the dock at its fallback place |
| `notices` | `[{"text", "tone"}]`: the engine's problem (`warning`) and each settings report, `warning` or `info` by its log level (`host/host.py:313-318`, `:303`) | `notice` stays, the same texts joined; an overlay that finds no `notices` shows `notice` as one `warning` |
| plugin `short_title` | from `plugin.yaml`, at most 16 letters; else none | the title, cut to fit |

These are where the host already looks, not new readings: `areas` is the same data plugins get each step
(`host/plugins.py:118-120`). Rectangles carry no text from the game.

**Where the minimap ends.** The minimap's own area cannot say it: the panel's place is the WORLD button's x less 520,
held at 0 (`builtin/minimap.py:29-30`, `:85`), so with the minimap at the picture's left, as it usually is, the area is
560 wide from x 0 whatever the minimap's width. The minimap is as wide as the WORLD button's x plus 40 (the area's
`REACH + 40` ends exactly there when the place is not held at 0). So:

- `MinimapReader` also produces `minimap_edge`: the WORLD button's x plus 40, in pixels of the interface from its area's
  left edge, from the `_button` search it already makes (`:70-73`); `Reading.none` when the button is not found. Its
  `ValueDefinition` has `announced=False`, so it makes no events and plugins are not told of its changes.
- The host gives `minimap_right` = the `minimap` area's `x` + `minimap_edge` × that area's `scale`, or `null` when
  there is no such area or value.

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
| card body | padding `8t u` top, `10t u` sides and bottom; `8t u` between parts, but none between two `row` parts in a row (implement, 2026-12-15: a list of rows) |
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
- **`short_title`** longer than 16 letters, or not text, is ignored with one log line naming the plugin and the field;
  the plugin still starts, and its chip uses the title cut by measure.

### Cards

- **One surface**: a `RoundedBox` in `glass` with the surface corners (10 / 2 u) and a 1 u Bark border. Text on it is
  `backed=False`. No per-line backing.
- **The title bar** is one `Button` drawn from shapes: the title (label step, cut by measure) and a chevron (▾ open,
  ▸ folded). A click folds or unfolds; a drag moves the card. A folded card is its title bar alone.
- **Height**: at most 14 lines (a line is one body line; a `stat` is two, a `progress` one, a wrapped notice one per
  line). When the card's column has less room than that (from where the card starts to the column's end), the cap is
  the lines that fit there, but never fewer than 4. Past the cap, a "N more ▾" button counts the hidden lines and
  unfolds them, down to the picture's bottom keep-out; "Fewer ▴" folds them back. Unfolded "more" is not kept after a
  restart. *Review round 1, 2026-12-15:* the card stays where it was when "N more" was clicked (its place is found by its
  closed height), and shows the lines that fit below that place, down to the band or the first keep-out area or item
  under it; lines that still do not fit are not shown, and "Fewer ▴" stays. *Review round 2:* "N more" counts as open, and
  "Fewer ▴" is drawn and given room, only while the card has more lines than it shows closed at that place; a card whose
  lines have dropped since it was opened is drawn as a closed card, and opens again if its lines grow back.
  *The mid-column line cap item, 2026-12-16:* the room above a keep-out area or item in the middle of the column also caps
  the lines, never below 4 ("Each card in order"); above an area, an open "N more" shows no more lines than the card shows
  closed.
- **Width and height held**: both are measured each drawing, between the bounds. Each grows at once; each shrinks only
  after the content has been smaller for 3 seconds (parent's spec), so buttons do not jump while a value changes.
  Placement uses these held sizes, not the sizes of the moment (Steady places). *Review round 3:* a card's height is held
  by whether the player opened its "N more", not by whether it is drawn open: lines going back and forth across its
  closed cap then change what it shows, not its height. A held height never carries a card onto what lies below it,
  whether drawn open or closed; there it is cut back to the height of the moment.
  *Review round 4:* when the player opens or closes "N more", the height held from before is dropped, so it neither
  goes on deciding where the card fits nor shows again for 3 s the next time "N more" is toggled.
- **Order**: the view's plugin order, never by content (today's sort by buttons, `host/screen.py:322`, goes).

### What a card draws

| Part | On a card |
|---|---|
| `row` | pieces left to right, buttons as leaf-cornered buttons; `mono` rows in the mono step (old rows keep their padded columns); its mark before the text |
| `pairs` | label in Lichen at the left, value right-aligned |
| `stat` | label (caption, Lichen), figure (figure step), unit (caption, Moss); two stats in a row share it, as `.stat-row` |
| `progress` | label and text (caption), a 4 u track in Bark filled in Lantern; `null` fraction draws an empty track |
| `notice` | drawn like a notice (below), inside the card, but with the part's own mark by part 3's rule: none for `info` |
| `table` | its title; column titles in Lichen when any is not empty; the first 8 rows of the page sent; "N more rows" (caption, not a button: N is `total` less the rows shown when the table is paged, else the rows sent less the rows shown; nothing is drawn when N is 0 or less); a row with an `id` is a button; no details |
| `section` | its title (label step), then its parts unless `folded` |
| `chart` | one line, "Open the web page for the chart" (caption) |
| `chips`, `input` | nothing |

- **Values** are formatted by part 3's formatter (`formats.json`): numbers with separators, short prices, ages kept
  current. A value with a tone has its mark before it (▼ ▲ ✓ ✕ ! ?); `chip: true` draws it as a chip.
- **"Needs a newer LeafPeek"** arrives from `read` as an `unknown` notice part and is drawn as one.
- **Too wide**: any text is cut with "…" where the measure says it no longer fits.
- **At most 30 buttons in all, across the whole overlay**, from the plugins' parts (row and value buttons, clickable
  table rows). This is part 3's "30 in all" (its Risks): each button is a window on the Mac. They are shared out in card
  order (the view's plugin order), and within a card in drawing order: each card takes what it needs from what is
  left, so the first cards keep all theirs and a later card may get some or none. A folded card, or a part under
  "N more", uses none. Past the 30, a button is drawn as its text in the same place, without a button, and a clickable
  row as a plain row.
- **LeafPeek's own buttons are outside the 30**: the dock's grip, chips, countdown, Settings and Hide; each card's
  title bar and its "N more" or "Fewer"; the notices' "N more in Settings". They grow only with the number of plugins.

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

- **Sources and tones**: each plugin's `problem` (`bad`), drawn as it is: the host already starts it with the
  plugin's title (`host/plugins.py:580`), so nothing is put before it; the view's `notices` (`warning` or `info`);
  the caller's notice (`tools/run.py:81`: a failed save `bad`, "saved" or "saving" `info`); the screen's own reports
  (`host/screen.py:87,133,245`: opening a place `info`, `overlay.json` trouble `warning`); part A's share warning
  (`warning`, below).
- **Each is its own line group**: Glass surface (button corners), a 3 u stripe in its tone, its mark (✕ for `bad`, !
  for `warning`, i for `info`), text in the small step, wrapped by measure at word breaks to 3 lines at most, then "…".
- **The "i" mark is LeafPeek's own.** It is drawn only on these notices, which LeafPeek writes. A plugin's `info` tone
  (a `notice` part inside a card, a value, a label) has no mark, as the shared look and part 3 say (part 3's `mark`
  table: none for `info`).
- **Seconds left** ("10 s", in Moss) show only on the screen's own reports, whose end the screen knows. The host's
  `info` notices have none: the host drops them from the view when its own time is up (`_told_until`,
  `host/host.py:200`), and that time is not in the view and would mean nothing on another computer.
- **Order**: `bad`, then `warning`, then `info`; within a tone, as listed above. At most three show; then a button
  "N more in Settings" opens the settings window.
- **How long**: the screen's reports 10 seconds (as `REPORT_KEPT`, `host/screen.py:36`); the rest while their source
  shows them.
- **Place**: a stack under the dock, its left edge at the dock's, 4 u below it; placed by the keep-out rule below.
- **While the settings window is open**, notices still show, and treat the window as a place to keep clear: they take
  the first free place that avoids it. Cards do not move for it: the player opened it and closes it with a click.

### Keep-out areas

What the overlay keeps clear, from the view only:

| Keep-out | From |
|---|---|
| the status bar band: the whole width, from `status_bar − 24 u` to the picture's bottom | `view["status_bar"]` (`host/host.py:201`), with today's 24-pixel margin (`host/screen.py:324`) |
| the band when the status bar is not found: from the picture's bottom − 55 u | where the band starts when it is found at 1× (the badge at bottom − 24, `builtin/status_bar.py:43-45`; the EXP area 7 above it, `:75`; the 24 margin: 24 + 7 + 24) |
| every area in `view["areas"]`, grown by 4 u on each side | the readers' own areas: the minimap's title (`builtin/minimap.py:29-30`), the gain messages (`builtin/gain_messages.py:41`), the shop, player shop and inventory windows when open (`builtin/shop.py:85`, `player_shop.py:203`, `inventory.py:56`), the status bar's values, any plugin extension's readers |
| the `minimap` area is first cut at `minimap_right` | the area runs 520 columns left of the WORLD button and, held at x 0, past the minimap's right edge (What the view gains); only the part up to the edge is the minimap |

**The description under the mouse** (`builtin/descriptions.py:314`) is in `areas` too, but it follows the mouse. It is
the only area that dims rather than moves: a card it meets is dimmed (below), not moved, so cards do not hop while the
player looks over items (Decision 6). Every other area, a plugin extension's included, moves cards. The description's
area is 480 × 380 u, cut at the picture's edge, and the description drawn in it is often smaller, so a card can be
dimmed where it does not quite touch the description itself; accepted, since dimming is undone by moving the mouse
over the card.

### Placement

Default places, in `u` (a dragged item keeps its dragged place and is never moved, except to stay inside the picture).

**Order and what each avoids.** Items are placed in this order, and each avoids the keep-out areas and every item
placed before it:

1. items the player dragged, at their kept places (they avoid nothing; they are dimmed where they meet a keep-out);
2. the dock;
3. the notices (and the open settings window, which they avoid as well);
4. the cards, in the view's plugin order.

**The rules:**

- **The dock**: `y` 6; `x` = `minimap_right` + 10 u when the minimap was found (the minimap's real right edge, never
  the 560-wide area's), else 182 (the mockups'). Moved right past any keep-out or item it would meet. With no free
  place on its row it stays at its first place and is dimmed.
- **The card column**: `x` 8; it starts at 142 (the mockups', under the minimap: an assumption, since the map picture
  under the title is not read; Risks) or below any keep-out area or item that reaches lower in the column's width,
  whichever is lower; it ends at the status bar band's top less a 150 u allowance for the chat box (the mockups' chat
  box: 560 to 706 in 768), never above its start plus one title bar. *Implement, 2026-12-15:* the allowance applies only
  to a column that starts within the chat box's width (the mockups' 500 u); a column right of it ends at the band.
- **Each card in order** takes the next free place: start at the column's cursor; while its rectangle meets a keep-out
  area or an item, move below it; when it would pass the column's end even at its smallest line cap (4 lines), start a
  new column 8 u right of the widest card in the last one. With no free place left in the picture it goes back to its
  first slot and is dimmed. *Implement, 2026-12-15:* a column that holds no card (the card it was opened for did not fit)
  is followed 8 u right of what kept that card out of it, between the column's top and the band; and a card with no free
  place from its column rightwards first takes the first free place in an earlier column (the cards after it go on from
  where they were), before it is dimmed.
  *Review round 1, 2026-12-15 (the orchestrator's decision):* a card with no free place anywhere is **folded to its title
  bar** rather than dimmed in its first slot, and the title bar takes the first free place by the same rules. A title bar
  alone is small, so it usually finds one. Only when even the title bar has none is it drawn dimmed in its first slot,
  folded. It unfolds again once the open card has fitted for 3 seconds, so it does not fold and unfold with each picture.
  *Review round 2:* while it is folded for want of room its open height is not held (it shows no lines that could jump),
  so "fitted" means fitted at the lines it would show there, not at the taller height it had before it was folded.
  *Review round 3:* the same holds while the player has it folded, so a card the player unfolds after its room shrank
  opens at once at the lines that fit. The dimmed card with no place at all shows "Fewer ▴" by the same rule as any other.
  The player can unfold it from its title bar or its chip; it is then placed open by these rules for the rest of the run
  (dimmed in its first slot if there is still no room), and the fold is not written to `overlay.json`. Its chip shows the
  folded dot meanwhile. The reason: dimmed cards at 150% were left over the status bar band and over each other, and the
  review showed that a smaller line cap does not fix it.
  Also from review round 1: a column too narrow for a card before the picture's right edge is never used for it (kept
  inside the picture, the card would be slid onto what the place was chosen to avoid), and a card that would still meet a
  keep-out area or another item where it is drawn is dimmed.
  *The mid-column line cap item, 2026-12-16:* the room above something a card meets in its column counts as a place. A
  card that meets a keep-out area or item whose top lies below its own is placed above it when its fewest lines (4, or all
  it has) fit before 8 u above that thing or the column's end, whichever comes first going down, showing as many lines as
  fit there; otherwise it moves on. Whether it fits is judged by its fewest-lines height, held like its other sizes (and
  dropped while it is folded); how many lines it shows, by their heights now, so an area opening over the column makes the
  card above it shorter in place. That room always ends at the column's end, with the column hold too. From that item's
  code review round 1, the column's end follows the same rule: where nothing is in the way the room ends at the column's
  end, so a card whose room shrinks there gets shorter in place, down to its fewest lines, rather than folding for 3 s. A
  card that meets two things at once moves below the one that ends highest, not the first one listed. See that item's spec.
- **Notices** take the first free place going down from under the dock, at the dock's left edge, then moving right
  the same way the cards' columns do. With no free place, they go to their first place under the dock and are dimmed
  (a notice can still be read at 0.4, and turns solid under the mouse).
- **Inside the picture**: the dock, every card and every notice, dragged or not, is moved as little as needed to lie
  inside the picture (a place kept from an earlier session can lie outside it after the game's window changed).
- **The settings window** opens below the dock's left end, as today (`host/screen.py:285`).

### Steady places

Areas come and go as windows open, so placement uses a steadied set of areas (by reader name and rectangle, with a
clock):

- an area moves things only once it has been in the view for **0.5 seconds**;
- once gone, it keeps holding its last rectangle for **3 seconds**, so cards go back only after it stays closed;
- **a rectangle that changes under the same reader name** (the player drags the inventory) is a new area: the new
  rectangle waits its 0.5 seconds, and the old one is held for its 3 seconds, so for a moment both are kept clear. A
  rectangle that moves by 2 pixels or less is the same area (a window found a pixel apart in one picture does not
  restart the wait);
- a default-placed item is placed again only when its place meets a steadied area, when it can go back nearer its
  default place, or when the picture's size changes.

**Sizes that change with content.** A card's held width and height (Cards) grow at once and shrink after 3 seconds.
On top of that, **a card changes column at most once every 3 seconds**: a card that a growing neighbour pushed into
the next column stays there until it has fitted back in the earlier one for 3 seconds. So a value that changes every
picture can move a card at most once in 3 seconds, never back and forth each frame.
*The mid-column line cap item's code review round 1, 2026-12-16:* the hold never keeps a card past its column's end. A
card that no longer fits in its column before the end moves on at once; it still goes back to an earlier column only after
it has fitted there for 3 seconds and 3 seconds after its last change of column. So it still never moves back and forth
each frame, but a move back can be followed at once by a move on, where it used to be held past the column's end for 3 s.

### Dimming and the pointer

- A card or dock the player dragged over a keep-out area (or a default card's title bar, dock or notice left with no free
  place, or a card met by the description) is drawn with every shape at `opacity` 0.4 (`look`'s `dimmed`), until the pointer
  is over it.
- **`Canvas.pointer()`** gives the mouse's place on the screen, or `None`; `Overlay.pointer()` turns it into pixels
  of the picture. The Mac reads `NSEvent.mouseLocation()`; Windows `GetCursorPos`, declared in
  `platform/win/_system.py` (whose functions each ask about a window or the screen and send nothing). Both only read
  where the mouse is: nothing is sent, no window is changed, the mouse is not moved, and the game is not touched. Design
  section 2's list of allowed things gains a sentence saying so (plan step 2). It is platform code, so a person reviews
  it.
- **If review refuses the pointer call**, the fallback uses LeafPeek's own windows only: a dimmed card turns solid
  while the mouse is over its title bar's own button window (each button is LeafPeek's window, so the canvas is told
  when the mouse enters and leaves it, with no call about the whole screen). The title bar's click still only folds;
  hover, not a click, is the trigger, so solidifying never folds a card.

### Places and folds kept

- `overlay.json` keeps today's form (`host/screen.py:136-144`) and gains `"folded": [plugin names]`, kept for every
  picture size. An older file without it reads as nothing folded.
- **A malformed `folded`** (not a list, or holding something other than text) is ignored with one log line: nothing is
  folded, and the file's places are still read and kept. Only a malformed `places` costs the places, as today. Entries
  naming a plugin that is not loaded are kept, so a plugin turned off and on again keeps its fold.
- **An older LeafPeek** ignores the key when it reads the file (its reader takes only `places`, `:118`), and drops it
  when it next writes the file (its writer writes only `places`). So going back to an older LeafPeek and forward again
  loses the folds, never the places.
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
  `leafpeek/platform/mac/overlay.py` and `leafpeek/platform/win/`. It allows only the (file, value) pairs below, each
  listed in the test with its reason, never by line number, and fails when a listed pair is no longer found:

  | File | Value | Why it stays |
  |---|---|---|
  | `leafpeek/overlay.py` | `#00ff00` | the default colour of `Box` and `Line` in the plugin protocol, and the example in the colour error message |
  | `leafpeek/overlay.py` | `#ffffff` | the default colour of `Text` in the plugin protocol |
  | `leafpeek/overlay.py` | `#000000` | the placeholder `Button` and `Dialog` pass to `_check`, which then checks only their numbers; never drawn (part 2 does not remove it) |
  | `leafpeek/host/plugins.py` | `#00ff00` | the example in the colour error message |
  | `leafpeek/host/ui_parts.py` | each value of part 3's protocol colour map, one pair per value | values plugins send, mapped to the look; never drawn as written |
  | `leafpeek/host/settings_window.py` | any | until part 5 replaces the window |
  | `leafpeek/host/web_page.py` | any | until the web app replaces it |

  `overlay.py`'s error line colour (`#ff5050`) is not listed: it moves to the look's `bad`.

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
14. **The dock sits at the minimap's real right edge**, from a value the minimap reader already finds, never at the
    edge of its 560-wide area, which with the minimap at the left lies far past it.
15. **A tall card shrinks its line cap to its column (at least 4 lines)** rather than overflowing or always starting a
    new column, so one long plugin does not push the others across the picture.
16. **30 plugin buttons in all, shared in card order**: the Mac's cost is per window, whatever card it is in; card
    order is stable, so which buttons become text does not change from picture to picture.
17. **Seconds left only on the screen's own reports**: the host's notices have no end time in the view, and a time
    from the host's clock would be wrong on another computer. A view field for it is not worth a protocol change.
18. **Criterion 1's rectangles are written in the spec** rather than taken from a recording: the repository holds no
    whole recorded frame (design section 14.5), and fixed numbers make the test's meaning plain.
19. **A bad `folded` or `short_title` is ignored, not fatal**: neither is worth a player's places or a plugin.

## Acceptance criteria

All with generated views and fakes; nothing needs the game.

1. **Keep-out (parent's 4).** A test view at scale 1 with the three built-in plugins' drawings (made by their own test
   fakes and converted by the host), a fourth plugin with 30 lines of at most 20 letters each, one `warning` and one
   `info` notice, and these `areas`, written in the test as numbers (Decision 18), the steadied areas settled:

   | Area | 1366 × 768 | 1280 × 720 | 1024 × 768 |
   |---|---|---|---|
   | `level_badge` | 329, 744, 34, 13 | 286, 696, 34, 13 | 158, 744, 34, 13 |
   | `job_text` | 363, 738, 128, 11 | 320, 690, 128, 11 | 192, 738, 128, 11 |
   | `name_text` | 363, 752, 128, 11 | 320, 704, 128, 11 | 192, 752, 128, 11 |
   | `hp_text` | 520, 737, 90, 12 | 477, 689, 90, 12 | 349, 737, 90, 12 |
   | `mp_text` | 631, 737, 90, 12 | 588, 689, 90, 12 | 460, 737, 90, 12 |
   | `exp_text` (so `status_bar` is its `y`) | 747, 737, 106, 12 | 704, 689, 106, 12 | 576, 737, 106, 12 |
   | `gain_lines` | 1060, 536, 300, 82 | 1017, 488, 300, 82 | 889, 536, 300, 82 |
   | `minimap`, with `minimap_right` 172 | 0, 0, 560, 66 | 0, 0, 560, 66 | 0, 0, 560, 66 |
   | `inventory` | 650, 110, 174, 276 | 650, 110, 174, 276 | 650, 110, 174, 276 |
   | `player_shop` | 840, 110, 512, 400 | not open | not open |

   The status bar's and gain messages' rectangles are those the readers give with the status bar found at `expected_place`
   (`builtin/status_bar.py:43-45`, `:74-75`; `builtin/gain_messages.py:41`); the minimap's is its area held at x 0
   with the WORLD button at x 132. At every size and at text sizes 1 and 1.5: no rectangle of the dock, a card or a
   notice meets the status bar band, the minimap cut at `minimap_right`, or any other area grown by 4 u; every item
   lies inside the picture; and no item is dimmed for want of room. If the built-in drawings do not fit at 1.5, the
   implement round reports it as a finding against the placement rule rather than changing these numbers.
2. **Steady places.** An inventory area put over the column moves the card it meets clear after 0.5 s and not before;
   once removed, the card returns after 3 s and not before; an area present for one view moves nothing. The inventory
   moved 100 u to the right under the same name: the card stays clear of both rectangles until the old one's 3 s have
   passed; moved 2 u, nothing waits again. A card whose content grows and shrinks every view, pushing the next card
   between columns, moves that card at most once in 3 s.
3. **Dimming.** A card dragged onto the status bar band, and a card met by the description's area, draw every shape at
   opacity 0.4; with the fake pointer over the card, at 1; a card off every area, at 1. The description is the only
   area that dims: a plugin extension's area moves cards like the built-ins' do.
4. **One surface (parent's 3).** In criterion 1's view, each card is exactly one `RoundedBox` with the surface corners,
   and no `Text` in a card has `backed=True`.
5. **Folding (parent's 5).** The title bar's click and the dock chip's click each fold a card to its title bar and
   unfold it; `overlay.json` then holds `folded`; a new `Screen` on that file starts with it folded. Today's
   `overlay.json` (no `folded`, a place for `""`) is read: nothing folded, the dock at that place. A file whose
   `folded` is a number, or a list holding a number, is read with nothing folded and every place kept, and one log
   line.
6. **Widths (parent's 7).** Every `Button` (chips, Settings, Hide, title bars, card buttons) is at least the measure of
   its text plus its padding, and at least 20 u by 20 u; a 200-letter title is cut with "…" to fit the card's widest
   bound. Run with the Mac canvas's real measure on the Mac, and with the Windows canvas's measure on fake GDI
   anywhere; real GDI waits for the owner's Windows check. A card whose content narrows keeps its width for 3 s, then
   shrinks.
7. **Notices.** Five notices (one `bad` problem, two `warning`, two `info`) give three lines in that order and an
   "2 more in Settings" button that opens the window; each line has its stripe and mark; a plugin's problem is drawn
   exactly as its text (no title added); a screen report shows its seconds left and is gone after 10 s; a host `info`
   notice shows no seconds left; a `notice` part with the `info` tone inside a card has no mark. A delayed capture
   shows "Capture in N" as a dock chip and no notice. An older view with only `notice` shows it as one `warning`. With
   the settings window open, no notice meets it. With no free place for notices, they are drawn under the dock and
   dimmed.
8. **Dock.** Chips appear by the rule above with their dots; a problem or off chip's click opens the settings window at
   that plugin; hidden, the dock is the grip and Show only. Its `x` is `minimap_right` + 10 u when given, and 182 u when
   `minimap_right` is `null` or absent. The mark's leaf radii (large and small, from the path), its border and its
   three circles' centres, radii and colours equal `mark.svg`'s.
9. **Parts.** A card with each part type draws them as the table says: marks before toned values and rows, none on
   converted rows; old rows in the mono face; a table of 20 rows shows 8 and "12 more rows"; a paged table with
   `total` 8 and 8 rows shows no "more rows"; a 30-line card shows 14 lines and "N more", which unfolds; in a column
   with room for 6 lines, the same card shows 6 lines, and with room for 2, it shows 4 and starts a new column; `chips`
   and `input` draw nothing; an unknown part draws "Needs a newer LeafPeek".
10. **Buttons.** Two cards whose parts hold 25 buttons each: the first draws 25 `Button`s from them, the second 5 and
    the rest as text in the same places; folding the first gives the second all 25. The dock's, title bars' and
    "N more" buttons are drawn whatever the count.
11. **Shapes.** An `outline` at scale 2 is a `Box` with thickness 2; a `remembered` one has dash 6; a `chip` label
    anchored `bottom-right` at the picture's corner stays inside the picture; a `plain` label is a glass `RoundedBox`
    and a `Text(backed=False)`.
12. **Colours (parent's 2).** The hex search over the files named in "Colours" finds only the listed (file, value)
    pairs, and fails when one listed is gone. Canvas tests expect the look's colours for backings, buttons and dialogs.
13. **Text size.** At text sizes 0.6, 1, 1.5 and 2.5, every text lies inside its button or card by the measure, and
    every hit target is at least 20 u.
14. **The share warning.** Given a `warning` notice from the overlay, it shows in the stack; with part A merged, its
    tests pass with the dock and cards placed on the drawing area.
15. **The view.** `Host.view()` holds `areas` equal to `engine.state.areas()`'s rectangles, `minimap_right` from the
    `minimap` area and `minimap_edge` (and `null` without them, and correct at scale 2), `notices` with tones, and each
    plugin's `short_title` (or none). A `plugin.yaml` with a `short_title` over 16 letters, or not text, loads the
    plugin with no `short_title` and logs one line naming the field. `MinimapReader` gives `minimap_edge` on the
    minimap tests' pictures, and `Reading.none` where it gives no `map` because the button is not found.
16. **The pointer.** `Overlay.pointer()` maps a fake canvas's screen point into the picture; on the Mac it reads the
    real mouse; `tests/test_win_act_only.py` passes unchanged; `leafpeek check-rules leafpeek/` exits 0; design
    section 2 says reading the mouse's place is allowed.
17. **Speed.** `Screen.shapes` for part 2's worst case (a dock, six cards of 14 lines, three notices) with the settings
    window open, at the interface scale 1.5, takes under 10 ms on the Mac with measures already kept, written in the
    implement round.
18. `.venv/bin/pytest` and `tcw validate` pass.

## Risks

- **What is not read is not avoided**: the chat box (a fixed allowance), the minimap's map picture below its title (the
  column starts at 142 u, the mockups' guess, not a reading), and game windows LeafPeek does not read. A card over one
  stays at full strength. The player can drag it away.
- **This narrows the parent's criteria on the minimap.** The parent's criterion 4 asks that nothing placed by default
  overlap "the minimap"; this part keeps clear its title (read) and its map picture only by the 142 u start, which a
  tall minimap can pass. Criterion 1 checks the title alone. A reading of the minimap's height would be its own
  change.
- **The first frames** before areas settle: cards may sit over a window for half a second. Accepted for steadiness.
- **More button windows on the Mac**: 30 from plugins, plus LeafPeek's own (the dock's, one or two per card, one for
  notices) and the settings window. Part 2's speed figure is the guard; QA watches the Mac's ordering.
- **Dimmed cards are see-through shape by shape** (part 2's Risks, no group opacity).
- **The pointer call is new platform code**; if review refuses it, the fallback is hover over the title bar's own
  button window (Dimming and the pointer).
- **The settings window is part 5's.** Opening it "at a plugin" needs `open_at(name)` on today's window and on part
  5's; a comment on part 5 asks for it, and for every notice to be listed there ("N more in Settings").
- **Whole-screen sharing can loop.** When a browser shares the whole screen, the picture holds LeafPeek's own overlay.
  A card placed over a panel's anchor (the part a reader finds the window by, such as the inventory's title) hides it,
  so the reader loses the window and its area leaves the view; 3 seconds later the card goes back, the window is found
  again, and half a second later the card moves away: a cycle of about 3.5 seconds. Not fixed here; a comment on
  plugin-architecture part A names it, since its share check decides when such pictures arrive.
- **Separate changes, not made here:**
  - a `summary` field for a folded card's title (the mockups' "1,204 listings");
  - `leafpeek/tools/overlay.py`'s view replaced between two reads (part 2's Risks), which now also covers `areas`;
  - the whole-screen-sharing loop above;
  - a reading of the minimap's height, to replace the 142 u start.

## Questions for the owner

None needs the owner; every choice above has its reason. The owner may wish to know two differences from the approved
mockups: a folded card shows no summary yet, and the description under the mouse dims cards instead of moving them.

## Review round answers

Review round 1 (of commit 7a4e2b0): NOT DONE. Every finding was accepted.

| Finding | Answer |
|---|---|
| Question: the dock's `x` | The minimap's real right edge: the minimap reader gives `minimap_edge` (the WORLD button's x + 40), the view `minimap_right`; the `minimap` area is cut there for keep-out; fallback 182 u (What the view gains, Placement, Keep-out areas; Decision 14; criteria 8 and 15) |
| Question: inside the picture, and other window sizes | The dock, cards and notices, dragged or not, are moved to lie inside the picture; criterion 1 adds 1280 × 720 and 1024 × 768, supported in `docs/compatibility.md`'s window table (Placement; Goal 3; criterion 1) |
| Question: a card taller than its column | The line cap shrinks to fit the column, never below 4 lines, with "N more" for the rest (Cards; Decision 15; criterion 9) |
| Question: 30 buttons | 30 in all across the overlay, shared in card order then drawing order; the rest drawn as text; LeafPeek's own buttons outside the count (What a card draws; Decision 16; criterion 10) |
| B2. The colour allow-list misses `overlay.py`'s `_check("#000000", …)`; entries named by line | The list is (file, value) pairs, never lines, and includes (`overlay.py`, `#000000`): part 2 does not remove it (Colours; criterion 12) |
| B3. Steady places by reader name miss a moved window; content-driven size changes make cards jump | A changed rectangle under the same name is a new area, old and new both kept clear for their times (2 pixels or less is the same); held widths and heights, and a card changes column at most once in 3 s (Steady places; criterion 2) |
| B4. The pointer fallback used the title-bar click, which folds | The fallback is hovering the title bar's own button window; the click still only folds (Dimming and the pointer) |
| S1. The minimap's map picture is assumed, not read | Said in Goal 3 and Risks, as a narrowing of the parent's criterion 4; a minimap height reading listed as a separate change |
| S2. Placement order and fallbacks for the dock and notices | Dragged items, dock, notices, cards, each avoiding the earlier ones; the dock and notices dimmed at their first places when no free place exists (Placement; criterion 7) |
| S3. Design section 2 and where `GetCursorPos` goes | Plan step 2 adds a sentence to design section 2; `GetCursorPos` goes in `platform/win/_system.py`, whose functions only ask (Dimming and the pointer; criterion 16) |
| S4. The "i" mark on plugins' `info` | Only on LeafPeek's own notices; plugins' `info` has no mark, as the look and part 3 say (Notices; What a card draws; criterion 7) |
| S5. Countdowns on host notices whose end is not in the view | Seconds left only on the screen's own reports; no expiry sent (Notices; Decision 17; criterion 7) |
| S6. The plugin's title put before a problem that already starts with it | The problem is drawn as it is (Notices; criterion 7) |
| S7. Criterion 1's rectangles unspecified | Fixed in the spec for three sizes (criterion 1; Decision 18) |
| S8. Malformed `folded`, older LeafPeek, long `short_title` | A malformed `folded` is ignored with a log line and places kept; an older LeafPeek drops `folded` on writing; a long `short_title` is ignored with a log line (Places and folds kept; The dock; Decision 19; criteria 5 and 15) |
| N1. "N more rows" | Total less rows shown when paged, else rows sent less rows shown; nothing at 0 or less (What a card draws; criterion 9) |
| N2. The mark test | Compares the leaf's large and small radii from `mark.svg`'s path too (criterion 8) |
| N3. Criterion 17's worst case | Adds the settings window open at scale 1.5 |
| N4. Which areas only dim | Only the descriptions reader's; its 480 × 380 cut area dims more than the description itself, accepted (Keep-out areas; criterion 3) |
| N5. Notices while the settings window is open | They still show and keep clear of it; cards do not move for it (Notices; criterion 7) |
| Risk: whole-screen sharing feedback loop | Named in Risks as a separate change; a comment on plugin-architecture part A |

## Final check answers, 2026-12-15

The last review round (after 770edc5) found three gaps; they are settled here and take precedence over earlier text.

- **The minimap's edge is held too.** While the `minimap` area is held (its 3 seconds after it was last seen), the last
  `minimap_right` is held with it, so the area stays cut at the minimap's edge and the dock does not jump when the WORLD
  button is missed for a picture. Criterion 2 adds a sequence where the edge is missing for one picture.
- **Only settled rectangles are held.** A rectangle is held for its 3 seconds when it is replaced or gone only if it had
  settled (been seen for 0.5 s). The 2-pixel comparison is made against the settled rectangle. A drag therefore leaves held
  only the places where the player paused for at least 0.5 s. Criterion 2 adds a drag sequence (the inventory moved 300 u
  over ten pictures without a pause), after which only the start and end are kept clear.
- **Criterion 1 at text size 1.5.** At 1280 x 720 and 1366 x 768 it must pass. At 1024 x 768 with text size 1.5 the
  built-in cards may not all fit beside the fixed rectangles; there, a card left with no room is reported in the implement
  round as a finding (which card, and by how much), and the orchestrator decides. It does not by itself block "done". Plan
  step 4's "Done when" says the same. *Review round 1:* with cards folded for want of room (Placement), a folded card is
  neither dimmed nor over anything, so criterion 1 holds at all three sizes; at 150% the Debugger's and the long plugin's
  cards are folded there. Every text then lies on its surface, which the test checks.
- **Smaller points.** `MinimapReader.produces` stays in the order `("map", "minimap_edge")`, because an area's reason is taken
  from the first output listed with no value; `Reading.none` for the edge uses the reason `not_open`, as `read_title` does.
  On Windows, every button sits in one controls window, so the hover fallback needs `WM_MOUSEMOVE` and, to see the mouse
  leave, `TrackMouseEvent` (a new platform call, reviewed by a person). A dimmed notice has no title-bar button, so under the
  fallback it stays dimmed; that is accepted.
- **Separate change (Risks).** When the 30-button share-out leaves a later card's buttons as plain text, nothing tells the
  player why, and a click there goes to the game. A visible cue (a caption on that card) is a later change.
