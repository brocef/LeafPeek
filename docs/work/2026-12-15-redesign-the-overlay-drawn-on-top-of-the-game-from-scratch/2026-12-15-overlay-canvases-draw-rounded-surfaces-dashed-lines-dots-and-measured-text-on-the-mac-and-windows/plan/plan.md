# Plan: the canvases draw rounded surfaces, dashed lines, dots and measured text

Spec: `../spec/spec.md`. Six steps; `.venv/bin/pytest` passes after each, on the Mac. Nothing draws the new shapes
until part 4, so a step that adds a shape before a canvas draws it leaves nothing broken.

## Step 0. Start from the shared look

- **Does:** waits until the shared look's item is merged into `main`, then merges `main` into this item's branch.
- **Checks:** `from leafpeek.look import weight_name, face` works, and `face("system").windows` is `Segoe UI` and
  `face("mono").windows` is `Consolas`. If its interface differs from the spec's references, stop and tell the
  orchestrator; do not redefine it here.
- **Done when:** the full suite passes on the merged branch.

## Step 1. The shapes, the one scale and the measure's entry points

- **Changes:** `leafpeek/overlay.py`:
  - new `RoundedBox` and `Dot`; new fields on `Box`, `Line`, `Text`, `Button` and `Dialog`, after today's, with the
    spec's defaults; field checks in `__post_init__` (faces, weights 100 to 900, opacities 0 to 1, sizes not negative,
    `drawn` holding only drawing shapes, a dialog's contents allowing the new shapes);
  - `Shape` includes the new shapes; both error messages that list the kinds (`overlay.py:132,181`) name them, and
    `tests/test_overlay.py:138` is updated to the new list (spec, criterion 1);
  - `Overlay.step` works out the window to show (with the picture's size) before calling `draw`, and keeps its
    `canvas_scale`; `Overlay.measure(text, size, *, face, weight)` (no defaults) calls the canvas with it, or with
    scale 1 before any window was found.
- **Changes:** `leafpeek/platform/base.py`: `canvas_scale(window)`; `Canvas.measure(...)`, not abstract, raising
  `NotImplementedError`; the `Canvas` docstring describes the new shapes and `drawn`.
- **Changes:** `leafpeek/platform/mac/overlay.py:181` and `leafpeek/platform/win/overlay.py:359` use `canvas_scale`
  (no other change yet).
- **Tests:** `tests/test_overlay.py`: field checks; old calls (positional) build the same shapes as before; with the
  `Remembering` canvas given a `measure`, `Overlay.measure` inside `draw` receives the scale that same drawing is shown
  at (criterion 12); before a window, it is given scale 1; calling it without `face` or `weight` is a `TypeError`; a
  canvas without `measure` raises `NotImplementedError`.
- **Done when:** criterion 12 has its test and every existing test passes unchanged.

## Step 2. Windows' pure drawing

- **Changes:** `leafpeek/platform/win/drawing.py`:
  - `font_for(face, weight) -> (gdi_face, gdi_weight)`, the spec's table, using `leafpeek.look.weight_name`; `Measure`
    and `Coverage` take that pair where they took a face name (the fakes ignore it, so their signature stays);
  - corner masks (kept by radius and width, at most 256, cleared when full), `RoundedBox` fill then border covering
    exactly `round(x × scale)` to `round((x + width) × scale)` (no `+ 1`), `Dot` fill and ring; radii, border widths and
    ring widths used unrounded, as fractions;
  - `thickness`, `dash` and `opacity` for boxes and lines, `thickness × scale` and `dash × scale` rounded once with a
    `half_up(v) = floor(v + 0.5)` helper (at least 1); `thickness=None` keeps today's code path untouched;
  - `Text`: `face`, `weight`, `backed`, `line`, `opacity`;
  - `_button` draws `drawn` shapes cut to the button in place of its own look; the dialog skips its background and
    border when not `framed`; after either is drawn, every pixel in its rectangle with alpha 0 is set to (0, 0, 0, 1),
    the drag floor's own code (`drawing.py:288-290`) applied to that rectangle, never a blend;
  - `bounds` for every new shape and field (a thick line and a thick box grow by half their width);
  - `runs(text, in_main, in_symbol) -> list[(text, in_fallback)]`, pure, for step 3: a letter goes to the fallback run
    only when `in_main` is false and `in_symbol` is true.
- **Tests:** `tests/test_win_drawing.py`, new tests only (old ones keep their expected pixels): criteria 2, 4 (Windows
  half), 5, 9 and 10 (Windows half); premultiplied pixels for every new shape; the redraw-only-where-changed property
  (`test_a_picture_drawn_again_only_where_it_changed_equals_one_drawn_whole`) extended with the new shapes in its random
  drawings; `font_for` against the table; `runs`, including a Hangul and a Chinese text that neither font has staying
  in the main run; `half_up` at 1.5, 2.5 and 4.5; the corner-mask cache emptying at its limit.
- **Speed:** a throwaway script times `picture` and `controls` for the worst-case view of criterion 14 at scale 1.5,
  drawn whole; the figure goes in the implement round, marked as a lower bound for Windows (fake text, the Mac). Over
  15 ms: cache whole surface masks by size (at most 256, cleared when full), then measure again.
- **Done when:** the tests above pass on the Mac (they run anywhere) and criterion 14 is met.

## Step 3. Windows' GDI text and the canvas

The riskiest step, since it cannot run on real Windows here. Everything is behind fakes; real GDI is only in tests
skipped off Windows.

- **Changes:** `leafpeek/platform/win/_own_windows.py`: declares `GetGlyphIndicesW`, `GetTextMetricsW` and
  `GetTextFaceW` in `gdi32()` (with `TEXTMETRICW` in `structures()`). `GetTextFaceW` is used only by the Windows-only
  test, to ask which face GDI chose.
- **Changes:** `leafpeek/platform/win/overlay.py`:
  - `GdiText` keys fonts by `(gdi_face, gdi_weight, size)` and kept pictures by `(text, gdi_face, gdi_weight, size)`;
    `CreateFontW` gets the weight;
  - a letter the main font lacks (`GetGlyphIndicesW` with `GGI_MARK_NONEXISTING_GLYPHS`) **and** Segoe UI Symbol has
    (the same call on that font) is measured and drawn from Segoe UI Symbol, joined on the baseline
    (`GetTextMetricsW`'s ascent), split with `drawing.runs`; every other letter stays in the main run, where
    `TextOutW`'s font linking draws it;
  - the Segoe UI Symbol fonts are made at weight 400, one per size, kept in `_fonts` under (`Segoe UI Symbol`, 400,
    size), so `close()` deletes them;
  - `WinCanvas.measure`, with its 2,000 kept measures;
  - `_look` includes a button's `face`, `weight` and `drawn`, and a dialog's `framed`.
- **Tests:** `tests/test_win_overlay_logic.py` (fake GDI, runs anywhere): criteria 6 (Windows half) and 11 (fake half);
  fonts and pictures keyed by weight; `close()` deletes every font made, of every weight, Segoe UI Symbol's included;
  the fake fonts' letter tables make a Hangul (`메이플`) and a Chinese (`枫叶`) text missing from both fonts, and they
  stay one main run; a changed `drawn` shape is redrawn; `measure` divides by the scale and keeps its results.
- **Tests:** `tests/test_win_text.py` (Windows only, skipped elsewhere with "needs Windows"): the face GDI chose
  (`GetTextFaceW`) and its weight for each table entry; semibold wider than regular; the letter picture is exactly the
  measured width (criterion 7, Windows half); each mark of criterion 11 has a glyph in the font finally used; the
  Hangul and Chinese texts draw letters in the main run (some pixel covered, measure above zero). Its existing calls
  pass `(face, weight)` pairs.
- **Done when:** the fake-GDI tests pass on the Mac; `tests/test_win_act_only.py` passes unchanged (criterion 13).

## Step 4. The Mac canvas

- **Changes:** `leafpeek/platform/mac/overlay.py`:
  - `_draw` handles `RoundedBox` (four arcs, two radii), `Dot`, `thickness` and `dash` (a dashed box's path built by
    hand from its top-left, clockwise), `opacity`, and `Text`'s `face`, `weight`, `backed` and `line`;
    `thickness=None` keeps today's stroke;
  - fonts: `system` with `monospacedDigitSystemFontOfSize_weight_`, `mono` with `monospacedSystemFontOfSize_weight_`,
    weights from `leafpeek.look.weight_name`;
  - `ButtonView` draws `drawn` shapes moved to its corner and nothing of its own; `DialogView` skips its background
    and border when not `framed`;
  - `MacCanvas.measure`, with its 2,000 kept measures.
- **Tests:** `tests/test_mac_overlay.py` (Mac only): criteria 3, 4 (cross-check), 5 (Mac half), 6 (Mac half), 7 (Mac
  half), 9 and 10 (Mac half). The cross-check draws each shape with `OverlayView` and with `drawing.picture` at the same
  scale, **flips the Mac's bitmap** (reverses its rows: `_pixels` draws without flipping, so its rows run bottom to
  top, `tests/test_mac_overlay.py:28-37`), and compares the **alpha channel only** as the spec says (colours are drawn
  in device RGB, so they are not compared). A cheap test checks that a button whose `drawn` shapes are all clear still
  gets a panel with `ignoresMouseEvents()` false.
- **Done when:** these pass on the Mac, and the old Mac tests keep their expected pixels.

## Step 5. Widths across systems and the sample sheet

- **Creates:** `leafpeek/devtools/canvas_sample.py`: `python -m leafpeek.devtools.canvas_sample <file.png>` draws the
  sheet (every new shape; each type step's face and weight; the marks; a Korean and a Chinese line) with the running system's canvas into a picture
  in memory, over a dark and a light ground, and saves it with `cv2.imwrite`; `--widths <file.json>` writes the fixed
  texts' measured widths per step. Makes no window and looks for no game.
- **Creates:** `tests/data/canvas-widths.json`, written on the Mac by that command; `tests/test_canvas_widths.py`: the
  Mac's widths within 3% of the file (Mac only, its failure gives the command); Windows' within 10% (Windows only)
  (criterion 8); the sample sheet runs into a temporary folder on the system at hand.
- **Done when:** both run on the Mac (the Windows half skipped with its reason), and the sheet's picture is looked at
  once by the implementer against `spec/mockups/foundation.html`.

## Documentation Sync

Every entry in the project's list was evaluated; only these fire:

- `docs/design.md` — **[Design-Decision]**: section 12.8's first paragraph names the new shapes, `drawn` buttons,
  `framed` dialogs and `Overlay.measure`, and says sizes are in pixels of the game's picture, scaled once by the
  canvas (pointing to `docs/look.md` for who applies which scale).
- Capabilities: `docs/capabilities/apps/overlay` statement says what a developer can now draw and measure; its gaps
  are unchanged.
- **Not firing, with the reason:** `README.md` [Public-Engine-API]: `Overlay` gains `measure`, but the README's Python
  section does not describe the overlay's shapes or methods, and no example uses them; [Public-Plugin-API] and
  [Public-Display-API]: plugins and displays send and read the view, which does not change; [User-Visible]: nothing a
  player or plugin author sees changes (spec, Non-goals); [Compatibility]: no system, window size or limit changes;
  `CONTRIBUTING.md` and `AGENTS.md`: the test commands are unchanged (the sample sheet is a developer's check, named in
  design 12.8).

## Verification

What the Mac's tests cannot check:

- **Windows, the owner's later check** (QA plan scenario 3): the Windows-only tests in `tests/test_win_text.py` and
  `tests/test_canvas_widths.py` run and pass; the sample sheet from Windows beside the Mac's shows the same shapes,
  three distinct weights in the system face (medium draws as regular on Windows) and two in the fixed-width face, every
  mark drawn, and Korean and Chinese text drawn (no empty boxes).
- **A person's review as a platform-layer change** (design section 2; request constraint): the review reads the diff of
  both canvases for any new window call or input to the game. `tests/test_win_act_only.py` and `leafpeek check-rules
  leafpeek/` are the automatic half.
- **The overlay over the game looks as before** on the Mac (QA plan scenario 1), since nothing uses the new shapes yet.

## Final check additions, 2026-12-15

- Step 3: the canvases keep widths in screen units and divide by the scale after the lookup. Its test measures the same
  screen size at two scales (size 12 at scale 1 and size 8 at scale 1.5 on the Mac; size 12 at scale 1 and size 11 at
  scale 1.1 on Windows) and checks each result in game-picture pixels.
- Step 2: today's path is kept for `thickness=None` with `dash=0` only.
