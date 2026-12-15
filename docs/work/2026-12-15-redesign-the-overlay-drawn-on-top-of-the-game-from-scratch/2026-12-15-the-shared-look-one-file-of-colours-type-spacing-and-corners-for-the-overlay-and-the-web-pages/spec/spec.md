# Spec: the shared look

One data file holds LeafPeek's look. The overlay reads it through Python; the web pages read CSS custom properties
(CSS variables, named values a stylesheet can use) written from it. The values are the approved mockups'.

Revised on 2026-12-15 after the spec and plan review (comment of 2026-12-15T16:39:51Z) and the owner's comment on the
icon (2026-12-15T16:56:04Z): Decisions 1, 3 and 4, tests 1 and 7 to 9, and criterion 4 changed.

## Capability changes

| Capability | Change |
|---|---|
| none | Nothing a player can do changes. Later parts use these values. |
| Taxonomy | new term `look`: LeafPeek's shared visual foundation (colours, tones, type, spacing, corners), kept in one file. |

## Problem

**Colours and fonts are written by hand in 16 files**, 71 hex values in all, each picked on its own.

- The overlay: `host/screen.py:26` (`RED`), `plugin.py:98` (the yellow default), `platform/win/drawing.py:28-31`
  (fonts, backings), `platform/mac/overlay.py:25-26` (65% black backing, monospaced font).
- The web pages: `host/web_page.py:15` (`#12171c`, 15 px), `host/web/panel.html:6-11` (`#202830`, monospace),
  the Market Analyzer's own page.
- The plugins: `plugins/debugger/main.py`, `plugins/market_analyzer/main.py`, `devtools/development/tasks.py`.

Nothing ties the overlay's colours to the pages'. The redesign gives both one look; without one source, the first
change to one side would split them again.

## Goals

1. One file, `leafpeek/look/look.json`, holds every value of the parent's `foundation.md` sections 2 to 5, as the
   approved mockups draw them.
2. The overlay will read it through `leafpeek.look`; the web pages through `look.css`, written from it by a program.
3. A test fails when `look.css`, the mark or `docs/look.md`'s tables differ from `look.json`, so nothing can drift.
4. A test fails when a text colour falls below its stated contrast, so a later edit cannot make text unreadable.
5. A second set of values (a light theme) can be added later as a second entry in the file, without changing its
   format. How a theme is then chosen is designed by the item that adds one (see Decision 1, "Themes").
6. LeafPeek's plain mark (the leaf outline and the eye, from the owner's icon) is packaged beside the look, so the
   overlay's dock and the web app draw it from one file.

## Non-goals

- Drawing anything with the new values: the parent's parts 2 to 6 and the web item's parts.
- The React components, and how the web library packages its files (web item, part 1). This spec only fixes what it
  receives.
- Old plugin colours mapped to tones: the parent's part 3.
- Layout sizes of single parts (card width 236, window 360, dock heights): they belong to the parts that draw them.
- A light theme: dark only for now (owner, 2026-12-15).
- The two browser tools' pages (`tools/browser_check.html`, `tools/browser_share.html`): the orchestrator moved them
  to the web app item (comment of 2026-12-15T16:38:17Z).
- The full icon as a tidied SVG. Only the plain mark is packaged here (Decision 4); the full icon stays in
  `docs/brand/`, and the item that first shows it large (the web app item, for its large icon) tidies it.

## Design

### Decision 1. Format: JSON, read by Python, written out as CSS

- **JSON, not Python or YAML.** The Python side and the web side (TypeScript, a bundler) both read JSON with no extra
  library. YAML would need one in the browser build; a Python file could not be read by the web build at all.
- **Three files are generated** by `python -m leafpeek.look.build`, from `look.json` only:
  - `leafpeek/look/look.css`, the CSS variables;
  - `leafpeek/look/mark.svg`, the plain mark, its colours taken from the file (Decision 4);
  - the value tables in `docs/look.md`, between two marker lines; the words around them are written by hand.

  The first two are committed and packaged (the local web server and the web build need them without running
  Python). Each generated file says it is generated, from what, and by which command. Run from an installed copy, the
  command has no `docs/` to write and says so.
- **Themes.** The file has a `themes` object with one entry, `dark`. Colours, tones, strengths and colours with
  opacity live inside a theme; type, spacing, corners and sizes are shared by all themes. `leafpeek.look` reads
  `dark`, and `look.css` puts it under `:root`. Nothing selects a theme yet, because there is only one: the item that
  adds a light theme also decides how it is chosen (a Python argument, a CSS selector) and tests that. The promise
  here is only that the file's format already has room for it.

### Decision 2. How each side reads it

- **Python (the overlay).** `leafpeek/look/__init__.py` loads the JSON once, from the package (`importlib.resources`),
  checks it, and offers small read-only functions:
  - `colour(name)`: a colour with its hex and its red, green, blue and opacity, for the canvases;
  - `tone(name, strength=3)`: the fill, the text colour on that fill, and the mark;
  - `step(name)`: an overlay type step's size, weight and line height;
  - `corners(kind)`: the large and small radius; and the spacing steps, hit target, border and opacities as constants;
  - `face(name)`: a family's name for the web, the Mac and Windows;
  - `text(name)`: the packaged text of `look.css`, `look.json` or `mark.svg`, for the local web server.
  - A malformed file stops the import with a message naming the bad key.
- **Nothing reads it yet.** Its future readers are the Mac's AppKit overlay (its drawing, button and dialog views)
  and Windows' drawing (`win/drawing.py`'s shapes, and GDI text for the controls). The parent's parts 2 to 6 connect
  them. Tk is not an overlay canvas (it draws only the developers' label window), so it will not read the look.
- **Weights** are kept as CSS numbers (500, 600, 650, 700). The canvases have named weights, so `leafpeek.look` maps
  them: 400 regular, 500 medium, 600 and 650 semibold, 700 and above bold. The test of that mapping proves only the
  policy. Neither canvas takes a weight per shape today (both draw medium); passing the weight to font creation and
  measurement, and keying Windows' font caches by it, belongs to the parent's part 2.
- **The web.** Components use only `var(--…)` from `look.css`, for SVG too. The web library's build copies
  `look.css`, `look.json` and `mark.svg` unchanged into its package, so the server's Next.js app gets the same files;
  the web item's own test compares each copy with the source in `leafpeek/look/`.

### Decision 3. Units and who scales them

A size in the file is a number with no unit. What it means depends on the side:

- **Web:** CSS pixels. The browser applies its zoom and the screen's pixel density; nothing in LeafPeek does.
- **Overlay:** interface pixels, the game's interface at 1× and the player's text size at 100%. A type step's `size`
  is the font's em size (a Mac point size, and the height Windows' `CreateFontW` is given as a negative number);
  its `line` is the line's height.

Each scale is applied by exactly one place, and only the canvas rounds:

| Step | Who | Multiplies by | Gives | Rounds |
|---|---|---|---|---|
| 1 | `leafpeek.look` | nothing | the number as written | no |
| 2 | the host (`host/screen.py`) | the interface scale (`view["scale"]`, how much the game enlarges its interface), and, for type and the spacing around text, the player's text size | pixels of the game's picture | no |
| 3 | the canvas | its own scale: screen units per pixel of the picture | screen units | Windows only |

- **Mac:** the canvas's screen units are points (`area.width / drawing.width`). AppKit then applies the Retina
  factor itself. LeafPeek never rounds there: AppKit draws fractional point sizes.
- **Windows:** LeafPeek is per-monitor DPI aware, so the canvas's scale is in physical pixels and already includes
  Windows' display scaling. The canvas rounds once, at the end (`win/drawing.py`'s `_pixels` and positions).
- So Retina and Windows' scaling are never applied by the host, the interface scale is never applied by a canvas,
  and nothing rounds before the last step.
- Borders, outlines, the focus ring and the hit target follow the interface scale only, never the text size; the hit
  target is at least 20 interface pixels whatever the text size.

### Decision 4. The mark

- The owner's icon (`docs/brand/`, commit 4cbf6e5) is a detailed picture; its SVG is a rough copy. What the overlay's
  dock (14 pixels) and a web page's favicon need is a plain mark: the leaf-corner outline and the eye.
- That mark is drawn by hand, from `leafpeek-icon.svg`'s shapes, as a template inside `leafpeek/look/build.py` that
  names look colours (canopy, good, vellum, lantern), never a hex. The command writes it as
  `leafpeek/look/mark.svg`, so its colours change with the look's. It is packaged with `look.json` and `look.css`.
- The full icon is not packaged here (Non-goals).

### Decision 5. CSS names

- Names the mockups use are kept, so the approved mockups' CSS ports as it is: `--canopy` … `--lantern`, `--good` …
  `--info`, `--glass`, `--leaf`, `--leaf-btn`, `--leaf-chip`, `--s1` … `--s8`, `--face`, `--mono`.
- New names: `--loam`; `--neutral`; for every tone `--<tone>-chip` and `--<tone>-chip-text`; `--good-1` …
  `--good-3` and `--bad-1` … `--bad-3` with `--good-1-text` and so on; `--line-soft`, `--chip-ring`,
  `--danger-edge`, `--band`; `--dimmed`; `--leaf-mark`; `--type-<step>-size`, `-weight`, `-line`, `-tracking` for
  the web column; `--border`, `--outline-1`, `--outline-2`, `--focus-width`, `--focus-offset`.
- Units in CSS: sizes in `px`, web line heights with no unit, tracking in `em` (`0` when none), colours as
  `#RRGGBB` in capitals, colours with opacity as `rgba(r, g, b, a)`, weights as plain numbers.

### The values

**Colours** (as `foundation.md` section 2, plus one the web mockups use):

| Name | Hex | Use |
|---|---|---|
| canopy | `#17211E` | the surface |
| understory | `#1F2C28` | a raised surface |
| bark | `#34463F` | borders and dividers |
| vellum | `#ECE7D8` | main text |
| lichen | `#A8B3A5` | secondary text |
| moss | `#6E7C72` | faint text |
| lantern | `#9FB7FF` | the accent |
| loam (new) | `#121A17` | the web app's ground under its cards; text fields and tiles (mockups' `.app`, `.field`, `.tile`) |

**Tones:**

| Tone | Colour | Mark | Chip fill | Chip text |
|---|---|---|---|---|
| good | `#7FD68A` | ✓ (▼ for a low price) | the colour | canopy |
| bad | `#FF7A66` | ✕ (▲ for a high price) | the colour | canopy |
| warning | `#F2C14E` | ! | the colour | canopy |
| unknown | `#97A09A` | ? | the colour | canopy |
| remembered | `#C9A6F5` | an age | the colour | canopy |
| info | `#9FB7FF` | none | the colour | canopy |
| neutral | vellum | none | lichen (as drawn, `.lchip.n`) | canopy |

**Strengths** (deal scales; 3 is the tone's own colour):

| | 1 | 2 |
|---|---|---|
| good | `#3E6A47`, vellum text | `#5EA56A`, canopy text |
| bad | `#7A4038`, vellum text | **`#C56F61`**, canopy text |

- These are the mockups' hand-picked values, not the 40% and 70% mix `foundation.md` gives. The mockups were approved
  as drawn, so they win.
- **One change from the mockups:** bad strength 2 is drawn `#BF6152`, where canopy text is 3.97:1, below the 4.5:1
  floor for small text. `#C56F61` is the same hue, lightened until it reaches 4.57:1.
- Strength 1 has vellum text, as drawn: canopy on it would be too dark.

**Colours with opacity** (a named colour and an opacity, never a new hex):

| Name | Is | Use |
|---|---|---|
| glass | canopy at 0.9 | overlay surfaces |
| line-soft | bark at 0.55 | table row lines on the web |
| chip-ring | canopy at 0.55 | the 1-pixel ring round a chip on the game |
| danger-edge | bad at 0.45 | the border of Shut down |
| band | lantern at 0.22 | a chart's usual range |

Also: `dimmed` opacity 0.4 (a card over a keep-out area).

**Type.** Families: the system face (web `system-ui, -apple-system, "Segoe UI", sans-serif`; Mac's system font, with
monospaced digits; Windows `Segoe UI`) and the mono face (web `ui-monospace, "SF Mono", Consolas, monospace`; Mac's
monospaced system font; Windows `Consolas`). Those are the fonts the canvases use today (`win/drawing.py:28-29`).

| Step | Overlay size / line | Web size / line | Weight | Tracking (web) | Use |
|---|---|---|---|---|---|
| caption | 10 / 14 | 12 / 1.45 | 500 | 0 | ages, units, hints |
| small (new) | 11 / 14 | 13 / 1.45 | 400 | 0 | setting notes, states, notices' second line |
| body | 12 / 16 | 14 / 1.45 | 400 | 0 | rows, cells |
| label | 12 / 16 | 14 / 1 | 600 | 0 | buttons, card titles |
| chip (new) | 11 / 15 | 12 / 1 | 650 | 0 | chips on the game and in tables |
| title | 14 / 18 | 18 / 1.45 | 650 | 0 | window titles, sections |
| figure | 18 / 22 | 28 / 1.15 | 650 | −0.015em | one big number |
| display | none | 30 / 1.1 | 700 | −0.02em | a page's main heading |
| mono | 11.5 / 15 | 13 / 1.45 | 400 | 0 | old rows, raw identifiers |

- `small` and `chip` are new steps: the mockups use 11 px (overlay) and 13 px (web) more than any other size, and
  no step held them.
- `display` is 30, as drawn (`.page-head h2`), not `foundation.md`'s 40. The sign-in page's 56-pixel word mark is a
  one-off of that page, not a step.
- Overlay sizes are interface pixels; Decision 3 says who scales them and where they are rounded.
- Other one-off sizes in the mockups (12.5, 13.5, 15, 16, 17 px) are snapped to the nearest step when those parts
  are built.

**Spacing, corners, sizes** (as `foundation.md` section 5): spacing 2, 4, 6, 8, 12, 16, 24, 32. Corners (large /
small): surface 10 / 2, button 6 / 2, chip 5 / 1, and the leaf mark 9 / 1 (its 14-pixel leaf). Border 1. Hit target
20. Outline widths 1 and 2. Focus ring 2, offset 2. No shadow value yet: the web item adds one when it draws a menu.

### Tests (`tests/test_look.py`)

1. **No drift:** `look.css`, `mark.svg` and `docs/look.md`'s generated tables equal what the command writes from
   `look.json`, byte for byte. The failure message gives the command that fixes it. Since every value in the
   document's tables comes from the file, a wrong strength, size, weight, line, tracking, corner, spacing or opacity
   there fails this test, not only a wrong colour.
2. **Complete:** every colour, tone, strength, step, corner and spacing value in the tables above is present; every
   name a value refers to (such as `glass` → canopy) exists; every hex is six digits.
3. **The approved values:** the colours and tones equal the tables above, so a change to the look is a deliberate
   edit of the test too.
4. **Contrast** (WCAG's ratio) on canopy: vellum, lichen, lantern at least 4.5; every tone at least 6.0; moss at
   least 3.0 (faint text only). Every chip fill against its own text at least 4.5.
5. **Weights** map as Decision 2 says.
6. **No hand-written colour** in the covered Python files (`#` and six hex digits), the parent's criterion 2. It
   covers `leafpeek/look/` now; the parent's part 4 adds `leafpeek/host/`, `leafpeek/overlay.py` and the canvases.
7. **The CSS, checked by hand:** a list of declarations written out in the test, not produced by the generator
   (such as `--glass: rgba(23, 33, 30, 0.9);`, `--leaf: 10px 2px 10px 2px;`, `--type-figure-size: 28px;`,
   `--type-figure-weight: 650;`, `--type-figure-line: 1.15;`, `--type-figure-tracking: -0.015em;`, `--s8: 32px;`,
   `--bad-2: #C56F61;`, `--dimmed: 0.4;`), each found in `look.css`. This catches a generator that maps a unit or a
   value wrongly, which test 1 cannot: it would compare the same mistake with itself.
8. **The mark:** `mark.svg` is well-formed SVG and every colour in it is a look colour.
9. **The packaged files:** `pyproject.toml` lists `look.json`, `look.css` and `mark.svg`, and `text()` reads each.
   The installed wheel is checked by hand once (Acceptance criterion 4), since building one in a test is slow.

### Records kept current

- Parent's `foundation.md`: strengths, the new steps, `display` 30, loam and the opacity colours, pointing to
  `docs/look.md` for the values from now on.
- `docs/look.md` (new): the tables above (generated), what each tone means, the units and who scales them, how to
  change the look (edit the JSON, run the command, run the tests).
- `docs/design.md` 12.8: one paragraph on where the look lives. `CONTRIBUTING.md` and `AGENTS.md`: one line each,
  "never edit `look.css` by hand".
- `pyproject.toml`: `look/look.json`, `look/look.css` and `look/mark.svg` packaged.
- `docs/brand/README.md`: where the plain mark lives now.
- Taxonomy: the term `look`.
- No release note: nothing a player or plugin author sees changes until the parent's part 3.

## Acceptance criteria

1. `leafpeek/look/look.json` holds every value in "The values" above, under `themes.dark` where it is a colour.
2. `python -m leafpeek.look.build` writes `look.css`, `mark.svg` and `docs/look.md`'s tables; running it twice
   changes nothing.
3. Tests 1 to 9 above pass; changing one hex in `look.json` without running the command fails test 1.
4. In a fresh virtual environment with only the built wheel installed, and run from a folder outside the source tree:
   `leafpeek.look.__file__` is inside that environment's `site-packages`, `from leafpeek.look import colour, tone,
   step, corners` works, `tone("bad", 2)` gives fill `#C56F61` with canopy text, and `text()` reads `look.json`,
   `look.css` and `mark.svg`. Recorded in the implement round with the commands' output.
5. `docs/look.md` exists and the records in "Records kept current" are updated.
6. `.venv/bin/pytest`, `leafpeek check-rules leafpeek/` and `tcw validate` pass.

## Risks

- **Mockup values against `foundation.md`.** Three differ (strengths, display, the bad-2 contrast fix). The spec takes
  the mockups' side, except where text would be unreadable; the orchestrator confirmed the bad-2 change
  (comment of 2026-12-15T16:38:17Z).
- **A forgotten regeneration.** Test 1 catches it in this repository. The web library's copies are caught by the web
  item's own test, not here; that test must compare both copied files with the source in `leafpeek/look/`, not only
  with each other, or a stale pair would pass.
- **Test 3 freezes the palette.** Deliberate: changing the look takes two edits. The price is small; the look is
  meant to change rarely.
- **Weight 650** does not exist in the system fonts; it draws as semibold on the overlay and is matched by the
  browser to the nearest face on the web, so the two may differ slightly. Accepted.
