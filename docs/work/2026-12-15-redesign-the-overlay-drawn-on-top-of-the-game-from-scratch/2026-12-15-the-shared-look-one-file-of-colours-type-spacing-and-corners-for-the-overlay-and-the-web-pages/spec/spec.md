# Spec: the shared look

One data file holds LeafPeek's look. The overlay reads it through Python; the web pages read CSS custom properties
(CSS variables, named values a stylesheet can use) written from it. The values are the approved mockups'.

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
2. The overlay reads it through `leafpeek.look`; the web pages through `look.css`, written from it by a program.
3. A test fails when `look.css` and `look.json` differ, so the two sides cannot drift apart.
4. A test fails when a text colour falls below its stated contrast, so a later edit cannot make text unreadable.
5. A second set of values (a light theme) can be added later without changing the format or any caller.

## Non-goals

- Drawing anything with the new values: the parent's parts 2 to 6 and the web item's parts.
- The React components, and how the web library packages its files (web item, part 1). This spec only fixes what it
  receives.
- Old plugin colours mapped to tones: the parent's part 3.
- Layout sizes of single parts (card width 236, window 360, dock heights): they belong to the parts that draw them.
- A light theme: dark only for now (owner, 2026-12-15).
- The two browser tools' pages (`tools/browser_check.html`, `tools/browser_share.html`): neither redesign item names
  them; listed for the orchestrator.

## Design

### Decision 1. Format: JSON, read by Python, written out as CSS

- **JSON, not Python or YAML.** The Python side and the web side (TypeScript, a bundler) both read JSON with no extra
  library. YAML would need one in the browser build; a Python file could not be read by the web build at all.
- **`look.css` is generated** by `python -m leafpeek.look.build_css`, which writes `leafpeek/look/look.css`. It is
  committed (the local web server and the web build both need it without running Python), and starts with a line
  saying it is generated and from what.
- **Themes.** The file has a `themes` object with one entry, `dark`. Colours, tones and strengths live inside a theme;
  type, spacing, corners and sizes are shared by all themes. `leafpeek.look` reads `dark`, the only theme now. A light
  theme later is a second entry and a CSS selector; no caller changes.

### Decision 2. How each side reads it

- **Python (the overlay).** `leafpeek/look/__init__.py` loads the JSON once, from the package (`importlib.resources`),
  checks it, and offers small read-only functions:
  - `colour(name)`: a colour with its hex and its red, green, blue and opacity, for the canvases;
  - `tone(name, strength=3)`: the fill, the text colour on that fill, and the mark;
  - `step(name)`: an overlay type step's size, weight and line height;
  - `corners(kind)`: the large and small radius; and the spacing steps, hit target, border and opacities as constants.
  - A malformed file stops the import with a message naming the bad key.
- **The canvases** are the Mac's AppKit overlay and Windows' GDI drawing. Tk is not an overlay canvas (it draws only
  the developers' label window), so it does not read the look.
- **Weights** are kept as CSS numbers (500, 600, 650, 700). The canvases have named weights, so `leafpeek.look` maps
  them: 400 regular, 500 medium, 600 and 650 semibold, 700 and above bold.
- **The web.** Components use only `var(--…)` from `look.css`, for SVG too. The web library's build copies
  `look.css` and `look.json` unchanged into its package, so the server's Next.js app gets the same files; the web
  item's own test checks the copies match.

### Decision 3. CSS names

- Names the mockups use are kept, so the approved mockups' CSS ports as it is: `--canopy` … `--lantern`, `--good` …
  `--info`, `--glass`, `--leaf`, `--leaf-btn`, `--leaf-chip`, `--s1` … `--s8`, `--face`, `--mono`.
- New names: `--loam`; `--good-1` … `--good-3` and `--bad-1` … `--bad-3` with `--good-1-text` and so on;
  `--neutral-chip`; `--line-soft`, `--chip-ring`, `--danger-edge`, `--band`; `--type-<step>-size`, `-weight`,
  `-line`, `-tracking` for the web column; `--focus-width`, `--focus-offset`.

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
- Overlay sizes are interface pixels; the canvas multiplies by scale and text size, then rounds to whole pixels.
- Other one-off sizes in the mockups (12.5, 13.5, 15, 16, 17 px) are snapped to the nearest step when those parts
  are built.

**Spacing, corners, sizes** (as `foundation.md` section 5): spacing 2, 4, 6, 8, 12, 16, 24, 32. Corners (large /
small): surface 10 / 2, button 6 / 2, chip 5 / 1, and the leaf mark 9 / 1 (its 14-pixel leaf). Border 1. Hit target
20. Outline widths 1 and 2. Focus ring 2, offset 2. No shadow value yet: the web item adds one when it draws a menu.

### Tests (`tests/test_look.py`)

1. **No drift:** `look.css` equals what `build_css` writes from `look.json`, byte for byte. The failure message gives
   the command that fixes it.
2. **Complete:** every colour, tone, strength, step, corner and spacing value in the tables above is present; every
   name a value refers to (such as `glass` → canopy) exists; every hex is six digits.
3. **The approved values:** the colours and tones equal the tables above, so a change to the look is a deliberate
   edit of the test too.
4. **Contrast** (WCAG's ratio) on canopy: vellum, lichen, lantern at least 4.5; every tone at least 6.0; moss at
   least 3.0 (faint text only). Every chip fill against its own text at least 4.5.
5. **Weights** map as Decision 2 says.
6. **No hand-written colour** in the covered Python files (`#` and six hex digits), the parent's criterion 2. It
   covers `leafpeek/look/` now; the parent's part 4 adds `leafpeek/host/`, `leafpeek/overlay.py` and the canvases.
7. **Documents agree:** every name and hex in `docs/look.md`'s colour and tone tables matches `look.json`.

### Records kept current

- Parent's `foundation.md`: strengths, the new steps, `display` 30, loam and the opacity colours, pointing to
  `docs/look.md` for the values from now on.
- `docs/look.md` (new): the tables above, what each tone means, how to change the look (edit the JSON, run the
  command, run the tests).
- `docs/design.md` 12.8: one paragraph on where the look lives. `CONTRIBUTING.md` and `AGENTS.md`: one line each,
  "never edit `look.css` by hand".
- `pyproject.toml`: `look/look.json` and `look/look.css` packaged.
- Taxonomy: the term `look`.
- No release note: nothing a player or plugin author sees changes until the parent's part 3.

## Acceptance criteria

1. `leafpeek/look/look.json` holds every value in "The values" above, under `themes.dark` where it is a colour.
2. `python -m leafpeek.look.build_css` writes `leafpeek/look/look.css`; running it twice changes nothing.
3. Tests 1 to 7 above pass; changing one hex in `look.json` without running the command fails test 1.
4. `from leafpeek.look import colour, tone, step, corners` works in a freshly installed wheel (the JSON is packaged),
   and `tone("bad", 2)` gives fill `#C56F61` with canopy text.
5. `docs/look.md` exists and the records in "Records kept current" are updated.
6. `.venv/bin/pytest`, `leafpeek check-rules leafpeek/` and `tcw validate` pass.

## Risks

- **Mockup values against `foundation.md`.** Three differ (strengths, display, the bad-2 contrast fix). The spec takes
  the mockups' side, except where text would be unreadable; the orchestrator should confirm.
- **A forgotten regeneration.** Test 1 catches it in this repository. The web library's copy is caught by the web
  item's own test, not here.
- **Test 3 freezes the palette.** Deliberate: changing the look takes two edits. The price is small; the look is
  meant to change rarely.
- **Weight 650** does not exist in the system fonts; it draws as semibold on the overlay and is matched by the
  browser to the nearest face on the web, so the two may differ slightly. Accepted.
