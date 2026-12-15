# Spec: the canvases draw rounded surfaces, dashed lines, dots and measured text

Part 2 of the overlay redesign (parent's spec, "Text size, platforms and screens"; parent's plan, step 2). The two
canvases are the Mac's AppKit overlay (`leafpeek/platform/mac/overlay.py`) and Windows' pure NumPy drawing
(`leafpeek/platform/win/drawing.py`) with GDI text (`leafpeek/platform/win/overlay.py`, `GdiText`). This item gives
both what the new look needs, and gives the layout a measure of text. It draws nothing new on the game by itself: the
new layout (part 4) and the new settings window (part 5) use it.

Sizes follow the shared look's Decision 3 ("Units and who scales them", in that item's revised spec): the host applies
the game's interface scale and the player's text size; a canvas applies only its own screen scale; only the Windows
canvas rounds, once, at the end. This spec does not redefine that; it says where each canvas does its step.

## Capability changes

| Capability | Change |
|---|---|
| `apps/overlay` (Draw on top of the game) | changed: a developer can also draw filled surfaces with two corner radii and a border, dots and rings, dashed and thicker boxes and lines, see-through shapes, text in the system or the fixed-width face at a chosen weight, buttons and the settings window drawn from shapes, and can measure a text's width as the canvas will draw it |
| Taxonomy | none: `overlay` already covers these shapes |

## Problem

What the canvases cannot do today, each found in the code:

1. **Only square, unfilled shapes.** A `Box` is a 1-pixel outline (`win/drawing.py:72-95`; the Mac strokes a
   rectangle path, `mac/overlay.py:31-38`). Nothing fills a rounded rectangle, so a card cannot be one surface
   (parent's problem 1).
2. **No dashes, no widths, no dots.** Lines and boxes are solid and one width: the Mac strokes with AppKit's default
   1-point line (`mac/overlay.py:38`), Windows lays one pixel per step (`win/drawing.py:105-111`). The look's
   `remembered` outlines are dashed and its outlines come in widths 1 and 2; the dock's state marks are 7-pixel dots and
   rings (mockup `foundation.html`, `.dot`).
3. **One font each, one weight.** Text is always fixed-width and medium (`mac/overlay.py:26`; `win/drawing.py:28`,
   `win/overlay.py:56,172`); buttons are always the system face, medium (`mac/overlay.py:92`; `win/drawing.py:29`).
   The look's steps need regular, medium, semibold and bold in the system face.
4. **Weight is missing from Windows' font and picture caches.** `GdiText` keys its fonts by `(face, size)` and its
   letter pictures by `(text, face, size)` (`win/overlay.py:165-166,170,193`), so two weights of one text would share
   one picture (the shared look's review, comment of 2026-12-15T16:39:51Z on that item).
5. **Every text has a backing, every button and the settings window their own dark look.** A text without a background
   gets a 65% black strip (`mac/overlay.py:25`, `win/drawing.py:30,138`); buttons and the dialog paint `#202830` with a
   `#a0b0c0` border (`mac/overlay.py:85-88,132-135`, `win/drawing.py:31-33,148-153`). Text on a card, and a switch or a
   chip in the new look, need neither.
6. **Nothing is see-through except fixed backings.** Shapes have no opacity, so the look's glass surface (Canopy at 0.9)
   and a dimmed card (0.4) cannot be drawn.
7. **No measure for the layout.** The canvases measure text only to draw it (`win/drawing.py:125-130`,
   `mac/overlay.py:28,94`); `Canvas` offers no measure (`platform/base.py:143-164`), so the host guesses widths from
   letter counts (parent's problem 5).

### The sweep for guessed widths

Repository-wide, every width guessed from a letter count, and which part replaces it with the measure this item adds:

| Where | What | Replaced by |
|---|---|---|
| `host/screen.py:30,371-372` | `LETTER = 0.62` per letter for panel rows | part 4 |
| `host/screen.py:302` | toolbar buttons `12 + 7 × letters` | part 4 |
| `host/settings_window.py:80,139` | buttons `12 + 7 × letters`; room for a state from `LETTER` | part 5 |
| `plugins/market_analyzer/main.py:268,299-300` | the deal box's lines and its fit check from `LETTER` | part 6: a plugin runs in its own process and cannot reach the canvas; it places a `label` by a corner and the overlay keeps it inside the picture |

## Goals

1. Both canvases draw every new shape below, at any screen scale, with the same geometry within the tolerances in the
   acceptance criteria.
2. Text is drawn and measured in the face and weight asked for, and the measure is exactly what the canvas draws.
3. The same text measures the same width on both systems within 10% (the parent plan's bound).
4. Every shape and every call that exists today draws exactly as before, with one intended exception: on the Mac,
   digits in the system face (today's buttons) become equal-width digits (Risks, "Tabular digits"), which moves
   them by a fraction of a pixel.
5. Each canvas is tested on a computer without the other system; what needs Windows itself is listed, and waits for
   the owner's later check.

## Non-goals

- **The layout** (dock, cards, notices, keep-out areas): part 4. This item only offers the shapes and the measure.
- **Which windows the overlay makes, and how it takes the mouse.** No new window, no new window call; the controls
  window and the Mac's button windows take the mouse exactly where they do today (Design, "Buttons and the settings
  window drawn from shapes" says how that is kept).
- **Converting tones to colours** and the view's parts: part 3 and `leafpeek.look`. A canvas takes colours as hex
  and an opacity, as today.
- **Hover** (a dimmed card turning solid under the mouse): part 4 decides whether it is needed and how.
- **Drawing the mark from `mark.svg`.** Neither canvas reads SVG; part 4 draws the mark from the shapes here (a
  surface with the mark's corners and a 2-pixel border, and three dots).
- **Moving the old shapes' colours into `leafpeek.look`.** Old shapes keep their look (goal 4), so their hand-written
  colours in the canvases stay; part 4, which adds the canvases to the hex search, decides whether the old look changes
  then.
- **A release note.** Release notes are for players and plugin authors (`docs/release-notes/upcoming/README.md`);
  nothing either sees changes until part 4.

## Design

### New shapes and fields

All in `leafpeek/overlay.py`. New fields come after today's, with defaults that give today's drawing, so no call that
works today changes. Places and sizes are in pixels of the game's picture, as every shape's are today. Each shape checks
its fields where it is made, as today (`overlay.py:22-27`): colours as `#rrggbb`, opacities 0 to 1, sizes not negative,
`face` one of `system` and `mono`, `weight` a whole number from 100 to 900.

| Shape | New | Fields (defaults) |
|---|---|---|
| `RoundedBox` | yes | `x`, `y`, `width`, `height`, `fill` (hex or `None`), `opacity` (1), `large` (0), `small` (0), `border` (hex or `None`), `border_width` (1), `border_opacity` (1) |
| `Dot` | yes | `x`, `y` (its centre), `diameter`, `fill` (hex or `None`), `opacity` (1), `ring` (hex or `None`), `ring_width` (1) |
| `Box` | changed | adds `thickness` (`None`), `dash` (0), `opacity` (1) |
| `Line` | changed | adds `thickness` (`None`), `dash` (0), `opacity` (1) |
| `Text` | changed | adds `face` (`mono`), `weight` (500), `backed` (`True`), `line` (0), `opacity` (1) |
| `Button` | changed | adds `face` (`system`), `weight` (500), `drawn` (empty) |
| `Dialog` | changed | adds `framed` (`True`); its `contents` may hold the new shapes |

- **`RoundedBox`** is one surface: filled, then its border drawn over the fill, inside its edge. `large` is the radius
  of the top-left and bottom-right corners, `small` of the other two (the leaf corner, `foundation.md` section 5).
  Each radius is cut to half the shorter side. Either canvas draws both radii, so the parent's fallback (the large
  radius on all four corners) is not needed.
- **A surface's exact size.** A `RoundedBox` covers exactly `width` × `height` pixels of the game's picture, as a
  filled rectangle does on the Mac. On Windows it covers the pixels from `round(x × scale)` up to, but not including,
  `round((x + width) × scale)`, and the same down. This differs on purpose from today's `Box`, an outline through the
  corners that covers `width + 1` pixels (`win/drawing.py:85-88`), which stays as it is.
- **`Dot`** is a filled circle, a ring, or a ring round a fill (the mockups' on, off and folded dots).
- **`thickness`** `None` is today's line (1 point on the Mac, 1 pixel on Windows), so old boxes and lines are
  unchanged. Part 4 decides whether its 1-pixel outlines use `thickness=None` or `thickness=1`: they differ at
  scales other than 1 (`None` stays one screen pixel; `1` grows with the scale) (Risks). A number is a width in pixels of the game's picture, which the host gives as the look's outline width
  times the interface scale.
- **`dash`** is the length of each dash and of each gap, in pixels of the game's picture; 0 is solid. One length for
  both keeps the two canvases' patterns alike. The look has no dash value; part 4 picks it (the mockups draw CSS's
  `1px dashed`, about 3 pixels).
- **`face`, `weight`.** `system` is the system font with tabular digits, `mono` the fixed-width one, as `leafpeek.look`
  names them. Weights are CSS numbers, turned into the canvases' names by `leafpeek.look.weight_name` (400 regular, 500
  medium, 600 and 650 semibold, 700 and above bold). The defaults are today's: `Text` fixed-width medium, `Button`
  system medium.
- **`backed`** `False` draws the letters alone, for text on a surface. `True` is today's backing (dark, or
  `background`).
- **`line`**, when above 0, is the height of the text's line: its letters (ascent plus descent) are centred in it, and
  a backing fills it. So a body line (12 / 16) sits the same on both systems, whatever each font's own height. 0 is
  today's placement.
- **`opacity`** multiplies the shape's colours' own. Each shape is dimmed on its own: there is no group opacity (it would
  need a picture drawn off-screen per card on both canvases), so where a dimmed card's text lies over its dimmed
  surface, both are see-through. The mockups' dimmed state is drawn that way.

### Buttons and the settings window drawn from shapes

- **`Button.drawn`**: when given, the canvas draws these shapes (any of the drawing shapes, not buttons or dialogs), cut
  to the button's rectangle, in place of its own background, border and text. So a switch, a stepper, a plugin chip
  with its dot, or a leaf-cornered button is one button with its own drawing, and the canvas needs no idea of each.
- **`Dialog.framed`** `False` draws no background or border of its own; its contents (a `RoundedBox` first) draw them.
- **The mouse stays where it is.** On the Mac each button and the dialog is a window that takes every click in its
  rectangle (`_panel` sets `setIgnoresMouseEvents_(False)`, `mac/overlay.py:150`), whatever is drawn, even where every
  pixel is clear; a Mac test checks this (criterion 9). On Windows, the controls window takes the mouse only where its
  pixels are not fully see-through (`win/overlay.py:3-5`), so a rounded corner or a gap inside a `drawn` button would
  let a click through to the game. The Windows canvas therefore, after drawing a button or dialog, sets every pixel
  inside its rectangle whose alpha is 0 to exactly (0, 0, 0, 1), as the drag floor already does
  (`win/drawing.py:288-290`). Pixels with any alpha above 0 are left exactly as drawn: it is a replacement of empty
  pixels, never a blend over drawn ones. Both systems then take clicks in the same rectangles as today. A pixel at
  alpha 1 of 255 is invisible.
- **What a button looks like for redrawing.** The Windows canvas compares shapes by `_look`, which leaves out a
  button's action (`win/overlay.py:74-81`); it now includes `face`, `weight` and the `_look` of each `drawn` shape,
  and a dialog's `framed`, so a change inside a button is redrawn.

### Measuring text

- **`Canvas.measure(text, size, face, weight, scale) -> float`**: the width the canvas will draw the text at, in pixels
  of the game's picture. `size` is in pixels of the game's picture (the host has applied the interface scale and the
  text size); `scale` is the canvas's screen units per such pixel.
  - Mac: AppKit's `sizeWithAttributes_` of the font at `size × scale` points, divided by `scale`. No rounding.
  - Windows: GDI's text extent of the font at `max(1, round(size × scale))` physical pixels (today's `_pixels`,
    `win/drawing.py:120-122`), divided by `scale`. So the layout gets exactly the width drawn, at most one physical
    pixel off from rounding the place.
  - Not abstract: a canvas without it raises `NotImplementedError`, so fakes in tests (`tests/test_overlay.py:16`)
    keep working.
- **`Overlay.measure(text, size, *, face, weight) -> float`**: what the layout calls. It passes the scale the next
  drawing will use. `face` and `weight` have no defaults: `Text` keeps today's defaults (`mono`, 500) so old calls are
  unchanged, and a measure with different defaults would quietly measure another font than the one drawn; requiring
  them removes that mismatch.
- **Before a game window is found** `Overlay.measure` measures at scale 1. The layout runs inside `draw`, which comes
  only after a window is found, so this matters only to a caller outside a drawing (a test, the sample sheet).
- **One scale.** Today each canvas works out its scale itself (`mac/overlay.py:181`, `win/overlay.py:359`). A shared
  `canvas_scale(window)` in `platform/base.py` (the drawing area's width over the picture's, 1 when the picture's is
  0) is used by both canvases and by `Overlay.step`, which now works out the window to show before calling `draw`, so
  the layout measures at the scale it is drawn at. `draw` is called only when a game window is found, so a scale
  always exists.
- **Kept.** Each canvas keeps its last 2,000 measures (cleared when full, as `GdiText.KEPT`), keyed by text, size in
  screen units, face and weight, since the layout measures the same texts ten times a second.
- **Heights** are not measured: the layout uses the look's line heights, and `Text.line` centres letters in them.

### The Mac canvas

- Shapes are paths: `RoundedBox` by four arcs with its two radii; `Dot` an oval; dashes with
  `setLineDash_count_phase_`; widths with `setLineWidth_`, all at `scale` points per pixel of the picture, unrounded.
  A dashed box's path is built by hand from its top-left corner, clockwise, so its dashes fall where Windows' do (an
  AppKit rectangle path starts and turns its own way).
- Fonts: `system` is `monospacedDigitSystemFontOfSize_weight_` (tabular digits, `foundation.md` section 4), `mono`
  `monospacedSystemFontOfSize_weight_` (today's), with `NSFontWeightRegular`, `Medium`, `Semibold` or `Bold`. Letters
  missing from the font come from macOS's own fallback.
- `ButtonView` draws `drawn` shapes moved to its own corner, as `DialogView` draws its contents
  (`mac/overlay.py:138-140`); `DialogView` skips its background when not `framed`.

### The Windows canvas

- **Masks in NumPy**, as today's shapes (`win/drawing.py:50-63`). A rounded corner's coverage is worked out from each
  pixel centre's distance to the arc's centre, smoothed over one pixel; corner masks are kept by radius and width, so
  the inside of a surface is a plain rectangle fill. The border is the surface's mask less the mask inset by its
  width. A dot is a circle mask the same way.
- **Kept masks are capped.** The corner masks are kept up to 256 (radius, width) pairs and cleared when full, as
  `GdiText.KEPT` does for letter pictures. If the speed check (criterion 14) needs whole surface masks kept by size,
  that cache has the same limit of 256.
- **Radii, border widths and ring widths are not rounded.** They are multiplied by the scale and used as fractions:
  the coverage from a distance takes a fractional radius or width as easily as a whole one. So a 1.5-pixel ring is 1.5
  pixels wide on Windows as on the Mac (at scale 1, and 2.25 at scale 1.5), and criterion 4 compares like with like.
- **Line thickness and dash lengths are rounded once, half up.** A thicker line and a dash are laid in whole steps,
  so `thickness × scale` and `dash × scale` are rounded once each, to at least 1 pixel. The rounding is written
  `floor(v + 0.5)`, not Python's `round`, which rounds halves to the even number: at scale 1.5 a dash of 3 is 4.5,
  which `round` makes 4 and half-up makes 5, and a thickness of 3 is 4.5 likewise. Half-up treats every half the same way,
  so a length's rounding does not depend on whether its whole part is odd or even (with `round`, 1.5 becomes 2 but 4.5
  becomes 4, so at scale 1.5 a thickness of 1 grows by a third and a thickness of 3 shrinks). Places (`x`, `y`) and font sizes keep
  today's `round`, so today's drawing is unchanged (goal 4).
- **Thick and dashed lines.** A thicker line lays a square of its width at each step; a dashed one is on for a dash
  length of steps, then off as long. A dashed box walks its edge clockwise from the top-left corner.
- **Fonts by face and weight.** A pure table in `drawing.py` gives the GDI face and weight:

  | Face | Regular | Medium | Semibold | Bold |
  |---|---|---|---|---|
  | `system` | Segoe UI, 400 | Segoe UI, 500 (today's; draws as regular) | Segoe UI Semibold, 600 | Segoe UI, 700 |
  | `mono` | Consolas, 400 | Consolas, 500 (today's; draws as regular) | Consolas, 700 | Consolas, 700 |

  GDI groups a family as regular and bold only, so Segoe UI's semibold is its own family name; Consolas has no
  semibold. Neither Segoe UI nor Consolas has a medium face, so GDI draws weight 500 with the regular face: on Windows,
  medium looks the same as regular, and `system` shows three distinct weights, `mono` two. Medium stays at 500 rather
  than being moved to semibold, because every text and button drawn on Windows today asks for 500 and so draws regular;
  moving it would make today's drawing bolder and break goal 4. The look's medium step (labels, buttons) is one weight
  step from regular, so losing it on Windows costs little; part 4 may choose semibold for a step where the difference
  matters. `GdiText` keys its fonts by GDI face, weight and size, and its letter pictures by text, face, weight and
  size (problem 4).
- **Marks.** The look's marks and the mockups' signs (✓ ✕ ▲ ▼ ▸ ▾ − × ·) must draw. Whether GDI's font linking gives
  Segoe UI every one is not known here. `GdiText` asks GDI which letters the main font lacks (`GetGlyphIndicesW`), but
  that call looks only at the main font itself, while `TextOutW` also follows GDI's font linking (the system's list of
  fonts to borrow letters from, which is how Hangul and Chinese, Japanese and Korean letters draw in Segoe UI today).
  So "missing" from `GetGlyphIndicesW` does not mean "drawn as an empty box". A letter moves to Segoe UI Symbol only
  when the main font lacks it **and** Segoe UI Symbol has it (a second `GetGlyphIndicesW` on Segoe UI Symbol). Every
  other letter, Hangul and Chinese ones included, stays in the main run, where `TextOutW`'s font linking draws it as
  it does today. Moved letters are drawn and measured on the same baseline. The splitting into runs is a pure function,
  tested anywhere.
- **The Segoe UI Symbol fonts** are made at weight 400 whatever the main text's weight: the font has a regular face
  only, and asking GDI for a heavier one would make it thicken the letters artificially. One is made per size, kept in
  `GdiText._fonts` under (`Segoe UI Symbol`, 400, size) beside the main fonts, so `close()` deletes them with the rest.
- **No window calls.** Every new GDI call (`CreateFontW`, `GetGlyphIndicesW`, `GetTextMetricsW`, `GetTextFaceW`) works
  on LeafPeek's own drawing context in memory; `tests/test_win_act_only.py` (the message test, design section 2) is unchanged and
  passes.

### How each canvas is tested without the other system

| What | Where it runs | How |
|---|---|---|
| Shapes' field checks; `canvas_scale`; `Overlay.measure` passing the scale | any computer | plain tests with a fake canvas |
| Windows' pictures of every new shape | any computer | `win/drawing.py` is pure; text from today's fakes (`tests/test_win_drawing.py:15-22`) |
| Windows' fonts, caches, runs and the alpha-1 floor | any computer | fake GDI, as `tests/test_win_overlay_logic.py` does |
| The Mac's pictures | Mac | views drawn into a bitmap in memory, as `tests/test_mac_overlay.py:21-40` does |
| **The two canvases agree** | Mac | the Mac's picture of each new shape (no text) compared with `win/drawing.py`'s picture of it at the same scale |
| Mac's measure and weights | Mac | measure against the drawn letters' extent; semibold wider than regular |
| Real GDI: weights, faces, marks, measure, widths against the Mac's | Windows, skipped elsewhere ("needs Windows' GDI") | the owner's later check |

- The cross-check compares geometry, not fonts or colours, so it compares the **alpha channel only**: the Mac draws
  colours into the bitmap's device colours, which need not equal the hex values exactly. The Mac test's bitmap
  (`tests/test_mac_overlay.py:28-37`) is drawn without flipping, so its rows run bottom to top; the test flips it
  (reverses its rows) before comparing it with `drawing.picture`, whose rows run top to bottom. Then every pixel more
  than one pixel from an edge must have alpha equal within 2 of 255, and the summed alpha of each corner and dot must
  agree within 5% or within 0.5 of one pixel's full coverage, whichever is larger. The absolute floor is for small
  radii: a corner of radius 2 leaves out well under one pixel of area, where 5% of it is a few hundredths of a pixel,
  less than the two systems' smoothing differs by.
- The Mac's measured widths of a fixed list of texts are kept in `tests/data/canvas-widths.json`, written by a command
  on the Mac. The Mac test checks its widths are still those within 3% (a macOS update can change fonts; the failure
  says how to write the file again); the Windows test checks its own within 10% of them.
- A sample sheet, `python -m leafpeek.devtools.canvas_sample <file.png>`, draws every new shape, face and weight with
  the system's real canvas into a picture in memory and saves it, over a dark and a light ground. It needs no game and
  no window, so the owner can compare the Mac's and Windows' sheets side by side.

## Acceptance criteria

1. **Old drawings unchanged.** Every existing test of the canvases passes with its expected pixels unchanged
   (`tests/test_win_drawing.py`, `tests/test_mac_overlay.py`, `tests/test_overlay.py`); only fake text functions may
   gain arguments. One expected message changes: `tests/test_overlay.py:138` asserts the error that names every kind
   of shape ("is not a Box, Line, Text, Button or Dialog"); the message lists every kind so that an author sees what
   is allowed, so it gains `RoundedBox` and `Dot`, and the test is updated to the new list. The dialog contents'
   message (`overlay.py:132`) gains them too; no test asserts it.
2. **Rounded surface, Windows** (any computer): a `RoundedBox` of 100 × 40 with `large=10`, `small=2`, a fill and a
   1-pixel border, at scales 1, 1.5 and 2: it covers exactly `round(100 × scale)` × `round(40 × scale)` pixels; its
   four corner pixels are see-through; the top-left corner's covered area is smaller than the top-right's; the middle
   is the fill at its opacity; the border's summed coverage across each straight edge is `scale` pixels within 0.1 (it
   is not rounded); every pixel is premultiplied.
3. **Rounded surface, Mac**: the same shape drawn by `OverlayView` at scales 1 and 2 matches criterion 2's picture
   within the cross-check's tolerance.
4. **Dots and rings**: a 7-pixel `Dot` filled, ringed (width 1.5), and both, at scales 1, 1.5 and 2, on both
   canvases, pass the cross-check; the ring's width is not rounded on Windows (1.5 pixels at scale 1, its summed
   coverage across a row through the centre within 0.1 of 2 × 1.5 × scale); a ring's middle is see-through.
5. **Dashes and widths**: a `Box` with `dash=3` at scale 1 has runs of 3 drawn and 3 empty pixels along its top edge,
   starting drawn at its top-left, on both canvases; at scale 1.5 the same box's runs are 5 and 5 on Windows (4.5
   rounded half up); a `Line` with `thickness=2` is 2 pixels across at scale 1 and 4 at scale 2, and `thickness=3` is 5
   at scale 1.5; `thickness=None` draws exactly today's pixels.
6. **Faces and weights**: on the Mac, `Overlay.measure` gives a semibold text wider than its regular, and `system`
   differs from `mono`; on Windows (fake GDI), `CreateFontW` is called with the table's face and weight, and two
   weights of one text are two fonts and two kept pictures.
7. **Measure equals drawing**: on the Mac, the drawn letters of each listed text lie within its measure times the scale,
   plus one pixel, at scales 1 and 2; on Windows (real GDI) the letter picture is exactly the measured width.
8. **Widths across systems**: `tests/data/canvas-widths.json` holds the Mac's widths of the listed texts in the
   `body`, `label`, `chip`, `title` and `mono` steps; on Windows each width is within 10% of the Mac's.
9. **Buttons and dialogs from shapes**: a `Button` with `drawn` paints those shapes cut to its rectangle and none of its
   own background, border or text (both canvases); on Windows every pixel of its rectangle has alpha at least 1, the
   pixels that were empty are exactly (0, 0, 0, 1) and the drawn ones are unchanged by the floor, and a change to one
   of its `drawn` shapes is redrawn; on the Mac, a button whose `drawn` shapes leave every pixel clear still has a
   window that takes the mouse (`ignoresMouseEvents()` is false); a `Dialog` with `framed=False` paints no background
   or border.
10. **Text options**: `backed=False` paints no backing; `line=16` centres the letters' ascent and descent in a
    16-pixel line within one pixel; `opacity=0.4` gives 40% of the alpha of the same text at 1.
11. **Marks**: on Windows (fake GDI), a text with a letter the main font lacks and Segoe UI Symbol has is split into
    runs and that run is measured and drawn in Segoe UI Symbol; a letter both lack stays in the main run; a Hangul text
    (`메이플`) and a Chinese one (`枫叶`), which the fake main font lacks and the fake Segoe UI Symbol lacks, stay one
    main run. On real Windows, each of ✓ ✕ ▲ ▼ ▸ ▾ − × · has a glyph in the font finally used, and the same Hangul and
    Chinese texts draw with letters (not empty boxes) in the main run and measure wider than zero.
12. **One scale**: both canvases and `Overlay.step` use `canvas_scale`; a test shows `Overlay.measure` during `draw` is
    given the scale the same drawing is shown at.
13. **Rules**: `tests/test_win_act_only.py` passes unchanged; `leafpeek check-rules leafpeek/` exits 0; no new window,
    and no call that changes one, appears in either canvas.
14. **Speed**: on the Mac, `drawing.picture` and `drawing.controls` of a test view at the parent's worst case (a dock,
    six cards of 14 lines, three notices, the settings window open) at scale 1.5 take under 15 ms each when drawn whole;
    the figure is written in the implement round. It is a lower bound for Windows: it uses the tests' fake text, not
    real GDI, on the owner's Mac, and the Windows PC may be slower; part 4's QA looks at the real speed.
15. `.venv/bin/pytest`, `tcw validate` and the sample sheet run on the Mac; `docs/design.md` 12.8 and the `apps/overlay`
    record say what can be drawn.

## Risks

- **Windows is not tested on Windows until the owner's later check.** The pure drawing and the fake-GDI tests cover the
  logic; real GDI (font choice for weight 600, font linking for marks, real widths) is only checked there. If Segoe UI
  Semibold is missing (very old systems), GDI picks a near font and the width test still holds; the face test reports
  it.
- **Fixed-width faces differ in width.** SF Mono's letters are 0.6 of their size, Consolas' 0.55, about 9% apart, close
  to the 10% bound. The bound stays (it is the parent's), and old rows are padded with spaces so each system lines its
  own columns up; a failure there is reported to the orchestrator rather than loosened.
- **Tabular digits on the Mac's system face** change the width of digits in today's buttons by a fraction of a pixel.
  It is the one intended difference from today's drawing (foundation section 4 asks for tabular figures); no existing
  test depends on it.
- **No group opacity.** A dimmed card's text and surface are see-through one by one; overlapping shapes inside a card
  show each other faintly. Accepted for part 4's 40% state.
- **More pixels per drawing on Windows.** Filled surfaces touch their whole inside where today's boxes touched only
  their edges (`win/drawing.py:72-74`). Only changed areas are drawn again (`win/drawing.py:214-239`), and criterion 14
  measures the worst case.
- **Separate change: a view replaced between two reads.** In `leafpeek/tools/overlay.py`, the overlay reads the
  picture's size (`picture=lambda: self._view["picture"]`) and the shapes (`self._screen.shapes(self._view)`) in two
  steps, while another thread may replace `self._view` between them, so a drawing's size and shapes can come from
  different views. This item makes `Overlay.step` read the picture before `draw`, which does not close the gap. It is
  outside this item and is to be its own work item.
- **Separate change: `thickness 1` outlines at other scales.** Part 4 chooses whether its 1-pixel outlines are
  `thickness=None` (one screen pixel at every scale) or `thickness=1` (1.5 pixels at scale 1.5, 2 at scale 2). This
  item offers both and decides neither.
- **The shared look is not merged yet.** This item uses its interface only (`weight_name`, the face names); it starts
  after that item is merged, as its blocked-by says.

## Decisions

1. **Shapes stay colours, not tones.** The canvas is the lowest layer; tones are turned into colours by the host with
   `leafpeek.look` (part 3), so a canvas never needs to know a tone.
2. **New fields default to today's drawing** (`thickness=None`, `face="mono"` on `Text`, `backed=True`, `framed=True`),
   so old shapes and every existing call are untouched (goal 4).
3. **Buttons draw shapes, rather than the canvas knowing switches, chips and steppers**: one rule on both canvases, and
   part 5 can add a control without changing a canvas.
4. **The alpha-1 floor on Windows** keeps clicks in a button's whole rectangle, as on the Mac, rather than letting
   see-through corners pass to the game: the request forbids changing how the overlay takes the mouse.
5. **One dash length for dash and gap**: the only pattern the look uses, and the simplest to match on both canvases.
6. **Measure in pixels of the game's picture**, so the layout never sees screen units and the shared look's units hold.
7. **The Windows drawing is the Mac test's reference picture**: it is pure, so the Mac can check that both canvases draw
   the same geometry without a Windows computer.
8. **Widths kept from the Mac in a file** so the cross-system bound is checked by Windows' own test run, with nothing to
   copy by hand.
9. **Fractional ring and border widths on Windows; half-up rounding for line widths and dashes** (B2 of review round
   1). Fractional widths match the Mac exactly and cost nothing in a coverage mask; lines and dashes are laid in whole
   pixels, and rounding halves up treats every half alike, where Python's `round` goes up or down by the odd or even
   whole part.
10. **Weight 500 stays regular on Windows** rather than moving to semibold, so today's drawing is unchanged (S1).
11. **A letter moves to Segoe UI Symbol only when the main font lacks it and Segoe UI Symbol has it** (B1), so GDI's
    font linking keeps drawing Hangul and Chinese letters as it does today.

## Questions for the owner

None needs the owner. One thing waits on the owner's Windows PC: running the Windows-only tests and the sample sheet
there (QA plan, scenario 3).

## Review round answers

Review round 1 (of commit 271d5b6). Every finding was accepted.

| Finding | Answer |
|---|---|
| B1. `GetGlyphIndicesW` ignores font linking; Hangul and Chinese would become empty boxes | Design, "The Windows canvas", Marks: a letter moves to Segoe UI Symbol only when the main font lacks it and Segoe UI Symbol has it; criterion 11 adds a Hangul and a Chinese text to the fake-GDI and Windows-only tests; decision 11 |
| B2. A 1.5-pixel ring rounds to 2 on Windows; half-to-even rounding; small corners | Ring and border widths and radii are fractional on Windows; line thickness and dashes round once, half up, with the scale-1.5 effect written out; the cross-check gains an absolute floor of 0.5 pixel for small corners; criteria 2, 4 and 5; decision 9 |
| B3. The Mac bitmap is upside down; colours are device RGB | Design, "How each canvas is tested": the Mac test flips its rows and compares alpha only; plan step 4 |
| S1. No medium face on Windows | The weight table says 500 draws as regular; 500 is kept (today's drawing unchanged); QA scenario 3 expects three weights in `system`, two in `mono`; decision 10 |
| S2. Caches without a limit | Corner masks, and whole-surface masks if added, are capped at 256 and cleared when full |
| S3. Segoe UI Symbol's weight and deletion | Made at weight 400, one per size, kept in `_fonts` so `close()` deletes them |
| S4. `GetTextFaceW` not declared | Plan step 3 declares it; listed with the new GDI calls |
| S5. `Overlay.measure` and `Text` defaults differ | `Overlay.measure` takes `face` and `weight` as required keywords |
| S6. `RoundedBox`'s pixel size on Windows | Design, "A surface's exact size": exactly `width` × `height`, unlike `Box`'s `width + 1`; criterion 2 |
| Wording: the alpha-1 floor | It sets only alpha-0 pixels to (0, 0, 0, 1) after drawing, never a blend; criterion 9 checks drawn pixels are untouched |
| Criterion 1 and goal 4 | Criterion 1 names the one message test that changes and why; goal 4 names the equal-width digits exception |
| Note: `Overlay.measure` before a window | Measures at scale 1 |
| Note: 15 ms on Windows | Criterion 14 says it is a lower bound for Windows |
| Note: clear Mac button takes clicks | Criterion 9 adds a cheap Mac test; plan step 4 |
| Note: separate changes | Risks name the view-replaced race in `leafpeek/tools/overlay.py` and part 4's `thickness 1` choice as separate changes |

## Final check answers, 2026-12-15

The last review round (after 45b3480) found one defect; it is settled here and takes precedence over earlier text.

- **Kept measures.** A canvas keeps each measured width in screen units (Mac points, or Windows pixels at the rounded pixel
  size), keyed by text, screen size, face and weight, and divides by the current scale only after the lookup. A kept value
  therefore never carries one scale's width into another: size 12 at scale 1 and size 8 at scale 1.5 share an entry and
  both get the right width in game-picture pixels.
- **Wording.** "`thickness=None` keeps today's code path" means with `dash=0`; a `Box(dash=3)` with no thickness takes the
  new dashed one-pixel path (criterion 5).
