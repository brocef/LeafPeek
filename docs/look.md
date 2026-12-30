# LeafPeek's look

LeafPeek's look is its colours, tones, type, spacing and corners. They live in one file,
`leafpeek/look/look.json`, so that the overlay on the game and the web pages look like one product.

- **The overlay** takes it from the Rust package `rust/look`, which turns the file into names and values while it is built. A name that is not there does not compile.
- **The web pages** read `leafpeek/look/look.css`: CSS variables (named values a stylesheet uses with `var(--…)`),
  written from the JSON.
- **The mark**, `leafpeek/look/mark.svg`, is LeafPeek's plain icon (the leaf outline and the eye), for the overlay's
  dock and a web page's tab. The full icon and banner are in `docs/brand/`.

What draws with the look today: the overlay on the game (its layout, cards and tones, and the fonts its drawing uses), the
plugins' panels on the local web page, and the pages of `leafpeek browser-check` and `leafpeek browser-share`; those pages
load `look.css` from their own server at `/look.css`. The rest of the web pages take it up in the later parts of the web
redesign.

## Tones, for plugin authors

A tone is a meaning, not a colour. From a later version, a plugin names a tone (`good`, `bad` …) and LeafPeek picks the
colour, on the overlay and on the web alike. Every tone but `info`, `remembered` and `neutral` also has a mark,
so that colour is not the only signal; a whole part in `info` or `remembered` shows that word instead. The tone table below says what each means.

- **Change is not a deal.** How a price moved over time is shown `neutral`: a rising price is good for a seller and bad
  for a buyer. `good` and `bad` are for a price against the usual one.
- **Strength** 1 to 3 is for `good` and `bad` on a scale, such as how good a deal is; 3 is the tone's own colour.
- **Chips** (small labels on the game) are filled with the tone's colour and carry dark text, so they stay readable on
  any part of the game.

## Units

A size in the file is a number with no unit.

- **On the web** it is CSS pixels. The browser applies its zoom and the screen's pixel density.
- **On the overlay** it is interface pixels: the game's interface at 1× and the player's text size at 100%. A type
  step's size is the font's em size; its line is the line's height.

Each scale is applied in exactly one place, and only the last step rounds:

1. `leafpeek.look` gives the number as written.
2. The host multiplies by the interface scale (how much the game enlarges its interface) and, for type and the spacing
   around text, by the player's text size. Borders, outlines and the hit target take the interface scale only.
3. The canvas multiplies by its own scale, screen units per pixel of the game's picture. On a Mac those are points,
   and macOS applies Retina itself; nothing rounds. On Windows they are physical pixels, which already include
   Windows' display scaling; the canvas rounds there, once.

**Items' icons** in tables are the game's pictures, not part of the look, so their size is not in `look.json`. On the web page an icon has a place of 36 by 36
CSS pixels (`.lp-item-icon` in the web library's `styles.css`) and keeps its own size in it, with sharp pixels; a larger one is made to fit.
On the overlay the place is 20 by 20 interface pixels and grows with the text size (`rust/overlay/src/sizes.rs`). Most icons are made
smaller to fit. None is drawn larger than the game draws it. The canvas makes the picture for the screen's own pixels (`Picture.at`), so it stays sharp at every scale.

**Scroll bars** on the web take the look's colours: the bar is moss, and the track is the ground behind it. The library colours them on
its own elements only (`styles.css`), so a site it is used in keeps its own; the local app also colours the window's (`page.css`).

## How to change the look

1. Edit `leafpeek/look/look.json`.
2. Run `cargo dev look` in `rust/`. It writes `look.css`, `mark.svg`, the tables below, and the web library's
   copies of `look.css`, `look.json` and `mark.svg` in `web/library/look/`, and the colours for plugins in JavaScript, `web/plugin-kit/src/look.ts`. Never edit those by hand. When a value in
   `look.json` is wrong, it writes nothing and names the value's key. It runs only in a copy of the LeafPeek repository.
3. Run the tests (`cargo dev test look overlay dev`). They fail when a file that is made from `look.json` was not written again. They also check that text stays readable: at least 4.5:1 against canopy for text,
   6:1 for a tone, and 4.5:1 for every chip's text on its fill. The overlay's answer book holds the look as it was in version 0.3, so a new colour shows there too (CONTRIBUTING.md, "Answer books").

There is one theme, `dark`. The file has room for a second one under `themes`; the change that adds one also decides
how it is chosen.

## The values

<!-- The tables below are generated from leafpeek/look/look.json by cargo dev look; do not edit. -->

### Colours

| Name | Hex | Use |
|---|---|---|
| canopy | `#17211E` | the surface |
| understory | `#1F2C28` | a raised surface |
| bark | `#34463F` | borders and dividers |
| vellum | `#ECE7D8` | main text |
| lichen | `#A8B3A5` | secondary text |
| moss | `#6E7C72` | faint text, at caption size or larger |
| lantern | `#9FB7FF` | the accent: what can be clicked, what is chosen, the player's own |
| loam | `#121A17` | the web app's ground under its cards; text fields and tiles |

### Tones

| Tone | Colour | Mark | Chip fill | Chip text | Means |
|---|---|---|---|---|---|
| `good` | `#7FD68A` | ✓ or ▼ for a price | `#7FD68A` | canopy (`#17211E`) | read well; a good deal |
| `bad` | `#FF7A66` | ✕ or ▲ for a price | `#FF7A66` | canopy (`#17211E`) | failed; a bad deal; a problem |
| `warning` | `#F2C14E` | ! | `#F2C14E` | canopy (`#17211E`) | needs attention but works |
| `unknown` | `#97A09A` | ? | `#97A09A` | canopy (`#17211E`) | not read, not known |
| `remembered` | `#C9A6F5` | an age | `#C9A6F5` | canopy (`#17211E`) | shown from memory, not read now |
| `info` | lantern (`#9FB7FF`) | none | lantern (`#9FB7FF`) | canopy (`#17211E`) | neutral news; the player's own |
| `neutral` | vellum (`#ECE7D8`) | none | lichen (`#A8B3A5`) | canopy (`#17211E`) | the default |

### Strengths

For `good` and `bad` on a scale, such as a deal. Each is a chip's fill and its text; 3 is the tone's own colour.

| Tone | 1 | 2 | 3 |
|---|---|---|---|
| `good` | `#3E6A47`, `#ECE7D8` text | `#5EA56A`, `#17211E` text | `#7FD68A`, `#17211E` text |
| `bad` | `#7A4038`, `#ECE7D8` text | `#C56F61`, `#17211E` text | `#FF7A66`, `#17211E` text |

### Colours with opacity

| Name | Is | Use |
|---|---|---|
| glass | canopy at 0.9 | overlay surfaces |
| line-soft | bark at 0.55 | table row lines on the web |
| chip-ring | canopy at 0.55 | the 1-pixel ring round a chip on the game |
| danger-edge | bad at 0.45 | the border of Shut down |
| band | lantern at 0.22 | a chart's usual range |

| Opacity | Value | Use |
|---|---|---|
| dimmed | 0.4 | a card over a keep-out area |

### Type

| Face | Web | Mac | Windows |
|---|---|---|---|
| system | `system-ui, -apple-system, "Segoe UI", sans-serif` | the system font, with monospaced digits | Segoe UI |
| mono | `ui-monospace, "SF Mono", Consolas, monospace` | the monospaced system font | Consolas |

| Step | Overlay size / line | Web size / line | Weight | Tracking (web) | Face | Use |
|---|---|---|---|---|---|---|
| caption | 10 / 14 | 12 / 1.45 | 500 | 0 | system | ages, units, hints |
| small | 11 / 14 | 13 / 1.45 | 400 | 0 | system | setting notes, states, notices' second line |
| body | 12 / 16 | 14 / 1.45 | 400 | 0 | system | rows, cells |
| label | 12 / 16 | 14 / 1 | 600 | 0 | system | buttons, card titles |
| chip | 11 / 15 | 12 / 1 | 650 | 0 | system | chips on the game and in tables |
| title | 14 / 18 | 18 / 1.45 | 650 | 0 | system | window titles, sections |
| figure | 18 / 22 | 28 / 1.15 | 650 | −0.015em | system | one big number |
| display | none (web only) | 30 / 1.1 | 700 | −0.02em | system | a page's main heading |
| mono | 11.5 / 15 | 13 / 1.45 | 400 | 0 | mono | old rows, raw identifiers |

### Spacing, corners and sizes

Spacing steps: 2, 4, 6, 8, 12, 16, 24, 32.

| Corners | Large / small | CSS | Use |
|---|---|---|---|
| surface | 10 / 2 | `--leaf` | panels, windows, cards |
| button | 6 / 2 | `--leaf-btn` | buttons and inputs |
| chip | 5 / 1 | `--leaf-chip` | chips |
| mark | 9 / 1 | `--leaf-mark` | the leaf mark's 14-pixel leaf |

| Size | Value | CSS | Use |
|---|---|---|---|
| border | 1 | `--border` | every border, in bark |
| outline-1 | 1 | `--outline-1` | a thin outline drawn on the game |
| outline-2 | 2 | `--outline-2` | a thick outline drawn on the game |
| focus-width | 2 | `--focus-width` | the focus ring |
| focus-offset | 2 | `--focus-offset` | the focus ring's gap |
| hit-target | 20 | none | the smallest thing to click on the overlay, whatever the text size |

<!-- End of the generated tables. -->
