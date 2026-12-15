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
  - `Shape` includes the new shapes; `Overlay._shapes`' error message names them;
  - `Overlay.step` works out the window to show (with the picture's size) before calling `draw`, and keeps its
    `canvas_scale`; `Overlay.measure(text, size, face="system", weight=400)` calls the canvas with it.
- **Changes:** `leafpeek/platform/base.py`: `canvas_scale(window)`; `Canvas.measure(...)`, not abstract, raising
  `NotImplementedError`; the `Canvas` docstring describes the new shapes and `drawn`.
- **Changes:** `leafpeek/platform/mac/overlay.py:181` and `leafpeek/platform/win/overlay.py:359` use `canvas_scale`
  (no other change yet).
- **Tests:** `tests/test_overlay.py`: field checks; old calls (positional) build the same shapes as before; with the
  `Remembering` canvas given a `measure`, `Overlay.measure` inside `draw` receives the scale that same drawing is shown
  at (criterion 12); a canvas without `measure` raises `NotImplementedError`.
- **Done when:** criterion 12 has its test and every existing test passes unchanged.

## Step 2. Windows' pure drawing

- **Changes:** `leafpeek/platform/win/drawing.py`:
  - `font_for(face, weight) -> (gdi_face, gdi_weight)`, the spec's table, using `leafpeek.look.weight_name`; `Measure`
    and `Coverage` take that pair where they took a face name (the fakes ignore it, so their signature stays);
  - corner masks (kept by radius and width), `RoundedBox` fill then border, `Dot` fill and ring;
  - `thickness`, `dash` and `opacity` for boxes and lines; `thickness=None` keeps today's code path untouched;
  - `Text`: `face`, `weight`, `backed`, `line`, `opacity`;
  - `_button` draws `drawn` shapes cut to the button in place of its own look; the dialog skips its background and
    border when not `framed`; before either, black at alpha 1 under its whole rectangle;
  - `bounds` for every new shape and field (a thick line and a thick box grow by half their width);
  - `runs(text, has_letter) -> list[(text, in_fallback)]`, pure, for step 3.
- **Tests:** `tests/test_win_drawing.py`, new tests only (old ones keep their expected pixels): criteria 2, 4 (Windows
  half), 5, 9 and 10 (Windows half); premultiplied pixels for every new shape; the redraw-only-where-changed property
  (`test_a_picture_drawn_again_only_where_it_changed_equals_one_drawn_whole`) extended with the new shapes in its random
  drawings; `font_for` against the table; `runs`.
- **Speed:** a throwaway script times `picture` and `controls` for the worst-case view of criterion 14 at scale 1.5,
  drawn whole; the figure goes in the implement round. Over 15 ms: cache whole surface masks by size, then measure
  again.
- **Done when:** the tests above pass on the Mac (they run anywhere) and criterion 14 is met.

## Step 3. Windows' GDI text and the canvas

The riskiest step, since it cannot run on real Windows here. Everything is behind fakes; real GDI is only in tests
skipped off Windows.

- **Changes:** `leafpeek/platform/win/_own_windows.py`: declares `GetGlyphIndicesW` and `GetTextMetricsW` in `gdi32()`
  (with `TEXTMETRICW` in `structures()`).
- **Changes:** `leafpeek/platform/win/overlay.py`:
  - `GdiText` keys fonts by `(gdi_face, gdi_weight, size)` and kept pictures by `(text, gdi_face, gdi_weight, size)`;
    `CreateFontW` gets the weight;
  - letters the font lacks (`GetGlyphIndicesW` with `GGI_MARK_NONEXISTING_GLYPHS`) are measured and drawn from Segoe
    UI Symbol, joined on the baseline (`GetTextMetricsW`'s ascent), split with `drawing.runs`;
  - `WinCanvas.measure`, with its 2,000 kept measures;
  - `_look` includes a button's `face`, `weight` and `drawn`, and a dialog's `framed`.
- **Tests:** `tests/test_win_overlay_logic.py` (fake GDI, runs anywhere): criteria 6 (Windows half) and 11 (fake half);
  fonts and pictures keyed by weight; `close()` deletes every font made, of every weight; a changed `drawn` shape is
  redrawn; `measure` divides by the scale and keeps its results.
- **Tests:** `tests/test_win_text.py` (Windows only, skipped elsewhere with "needs Windows"): the face GDI chose
  (`GetTextFaceW`) and its weight for each table entry; semibold wider than regular; the letter picture is exactly the
  measured width (criterion 7, Windows half); each mark of criterion 11 has a glyph in the font finally used. Its
  existing calls pass `(face, weight)` pairs.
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
  scale, turns both into straight (not premultiplied) alpha, and compares as the spec says.
- **Done when:** these pass on the Mac, and the old Mac tests keep their expected pixels.

## Step 5. Widths across systems and the sample sheet

- **Creates:** `leafpeek/devtools/canvas_sample.py`: `python -m leafpeek.devtools.canvas_sample <file.png>` draws the
  sheet (every new shape; each type step's face and weight; the marks) with the running system's canvas into a picture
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
  `tests/test_canvas_widths.py` run and pass; the sample sheet from Windows beside the Mac's shows the same shapes, the
  four weights distinct, and every mark drawn (no empty boxes).
- **A person's review as a platform-layer change** (design section 2; request constraint): the review reads the diff of
  both canvases for any new window call or input to the game. `tests/test_win_act_only.py` and `leafpeek check-rules
  leafpeek/` are the automatic half.
- **The overlay over the game looks as before** on the Mac (QA plan scenario 1), since nothing uses the new shapes yet.
