# LeafPeek's look: the shared visual foundation

This is the one place that defines how LeafPeek looks, for the overlay on the game and for every web page. Both specs
build on it: this item's `spec.md` (the overlay) and the sibling item's `spec.md` (the web pages). Its mockup is
`mockups/foundation.html`.

Once built, it lives in the code as **one data file**, `leafpeek/look/look.json`, read by the overlay through
`leafpeek/look/__init__.py` and turned into CSS variables (`look.css`, written from the JSON, never by hand) for the web
pages. `docs/look.md` explains it for plugin authors. Child item 1 of this item builds it.

## 1. Direction

- **Subject.** A read-only lens over a bright, cheerful 2D game. LeafPeek should feel like a naturalist's field notes
  laid over the world: calm, exact, and clearly not part of the game.
- **One bold thing: the leaf corner.** Every surface (panels, windows, cards, chips, buttons) has two large rounded
  corners, top-left and bottom-right, and two small ones. It reads as a leaf, and it is how a player tells LeafPeek's
  drawings from the game's own windows at a glance. Everything else stays quiet.
- **Dark surfaces, always.** Over the game, LeafPeek is light text on a dark, slightly see-through surface. The web
  pages use the same surfaces, solid. There is no light theme (see Questions in each spec).

## 2. Colours

| Name | Hex | Use |
|---|---|---|
| Canopy | `#17211E` | the surface: panels, windows, page background |
| Understory | `#1F2C28` | a raised surface: a card on a page, a row being pointed at |
| Bark line | `#34463F` | borders and dividers |
| Vellum | `#ECE7D8` | main text |
| Lichen | `#A8B3A5` | secondary text, labels |
| Moss | `#6E7C72` | faint text: units, ages, placeholders |
| Lantern | `#9FB7FF` | the accent: what can be clicked, what is chosen, and "yours" (the player's own shop) |

Over the game, surfaces are Canopy at 90% opacity (see-through enough to keep the game's place, solid enough for
text). Contrast against solid Canopy (WCAG's ratio, 4.5:1 being the usual floor for text): Vellum 13.3:1, Lichen
7.6:1, Lantern 8.4:1; every tone below is at least 6.1:1. Moss (3.8:1) is only for text that repeats something said
elsewhere, at caption size or larger.

## 3. States

A state is a meaning, not a colour. Plugins name the state (a **tone**); LeafPeek picks the colour. Each tone also has
a mark, so colour is never the only signal.

| Tone | Colour | Mark | Means |
|---|---|---|---|
| `good` | Fern `#7FD68A` | ✓ or ▼ for a low price | read well; a good deal |
| `bad` | Ember `#FF7A66` | ✕ or ▲ for a high price | failed; a bad deal; a problem |
| `warning` | Pollen `#F2C14E` | ! | needs attention but works |
| `unknown` | Stone `#97A09A` | ? | not read, not known (6.1:1) |
| `remembered` | Dusk `#C9A6F5` | an age, "12 s ago" | shown from memory, not read now |
| `info` | Lantern `#9FB7FF` | none | neutral news; the player's own |
| `neutral` | Vellum | none | the default |

**Strength.** `good` and `bad` take a strength from 1 to 3 for scales such as deal percentages: 1 is the colour mixed
40% into Canopy, 2 is 70%, 3 is the full colour. Zero is neutral.

**Change is not a deal.** How a price moved over time is shown neutral (an arrow, Lichen on Understory), never
`good` or `bad`: a rising price is good for a seller and bad for a buyer. `good` and `bad` are for a price against
the usual one. (Fan price sites colour change green and red; this is a deliberate difference, web spec "What players
already know".)

**Chips** (small labels on the game) are filled with the tone's colour and use Canopy text, so they stay readable on
any part of the game, white chat boxes included.

## 4. Type

- **One family: the system's interface font** (SF Pro on a Mac, Segoe UI on Windows, `system-ui` on the web), so the
  overlay and the pages show the same letters. No web fonts: pages make no outside requests.
- **Figures are tabular** (all digits one width) wherever numbers change, so columns and counters do not jitter
  (`font-variant-numeric: tabular-nums`; the Mac's monospaced-digit system font; Segoe UI's digits already are).
- **Monospace only for raw data**: the Debugger's identifiers and reason codes (SF Mono, Consolas).
- No all-capitals labels. Sentence case everywhere.
- **Prices in short form** where space is tight (tables, chips, the overlay): three significant figures with K, M or
  B (744K, 1.38M, 2.22M), as players read them on fan price sites; `~` before a price worked out from few sales.
  Exact, with thousands separators, in details, figures and on hover (1,380,000).

| Step | Overlay (interface pixels at text size 100%) | Web (CSS pixels) | Weight | Use |
|---|---|---|---|---|
| caption | 10 | 12 | 500 | ages, units, hints |
| body | 12 | 14 | 400 | rows, table cells |
| label | 12 | 14 | 600 | buttons, card titles |
| title | 14 | 18 | 650 | window titles, page sections |
| figure | 18 | 28 | 650 | one big number (EXP per hour) |
| display | – | 40 | 700 | a page's main heading (web only) |

The overlay multiplies every step by the player's text size and the interface scale.

## 5. Spacing and corners

- **Spacing** steps: 2, 4, 6, 8, 12, 16, 24, 32. Overlay sizes are in interface pixels, times the scale and text size.
- **Corners** (large / small): surfaces 10 / 2; buttons and inputs 6 / 2; chips 5 / 1. Large on top-left and
  bottom-right. Where a canvas cannot draw two radii, it draws the large one on all four corners (overlay spec, Risks).
- **Borders**: 1 pixel of Bark line. No shadows over the game; on the web, only menus and dialogs have one.
- **Hit targets** on the overlay: at least 20 × 20 interface pixels, whatever the text size.

## 6. Shared parts

The overlay and the web pages draw the same **UI parts**, the data a plugin sends for its panel (the 2026-12-08
plugin-architecture item's "plugin UI as data", extended here). Each part is plain JSON with a `type`.

| Part | What it holds | Overlay | Web |
|---|---|---|---|
| `row` | text pieces and buttons, a tone | yes | yes |
| `pairs` | label and value lines, values right-aligned | yes | yes |
| `stat` | a label, one big figure, an optional unit and note | yes | yes |
| `progress` | a label, a fraction 0 to 1, a text | yes | yes |
| `notice` | a line with a tone and mark | yes | yes, as a banner |
| `table` | column titles; rows of cells (text, number, price, tone, second line, button, sparkline); a row may carry a `detail` of parts, shown under it when the row is clicked | first 8 rows, "N more"; no details | yes, sortable; details unfold in place |
| `section` | a title and parts, open or folded | title and open parts | yes |
| `chart` | series of (time, number), title, unit, reference lines, a shaded range band, time-range choices | a line "Open the page for the chart" | line chart |
| `chips` | choices with counts (categories), one chosen; a click sends its id | not drawn | yes |
| `input` | a text box and a button | not drawn (it needs the keyboard) | yes |

The set grows by changing LeafPeek, never by a plugin. Every part may carry a `tone`; free hex colours remain only for
shapes drawn on the game (overlay spec, "How plugins move").

## 7. Rules for anything new

1. Name a tone, not a colour.
2. One surface per thing: a panel is one Canopy surface, never a stack of separate text backings.
3. Never cover what the readers read (overlay spec, "Keep-out areas").
4. Never ask for the keyboard on the overlay.
5. Measure text; never estimate its width from a letter count.
