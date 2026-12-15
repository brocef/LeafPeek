# Implement round 1: the overlay canvases

The first implement round. It follows the spec and the plan, with the spec's "Final check answers" and the plan's "Final
check additions" taking precedence where they differ.

Branch and worktree: `worktree-agent-a15eb83a22faafee3`, in `.claude/worktrees/agent-a15eb83a22faafee3`, started from
`main` at 3bb56df (which has the shared look, `leafpeek/look/`). Not merged and not pushed.

**This change is to the platform layer, and a person reviews it later.** There is no Windows computer here: every test that
needs Windows was skipped, and nothing that only Windows can show is claimed to pass (see "Not run here").

## What was built, step by step

### Step 0. Start from the shared look

The branch was moved forward to `main`, which has `leafpeek/look/`. Both canvases read faces, weights and sizes from it.

### Step 1. The shapes, the one scale and the measure (f45702d)

- `leafpeek/overlay.py`: new `RoundedBox` (fill and its opacity, large and small corner radii, a border with its width and
  opacity) and `Dot` (a fill, or a ring with its width). `Box` and `Line` gain `thickness`, `dash` and `opacity`. `Text`
  gains `face`, `weight`, `backed`, `line` and `opacity`. `Button` gains `face`, `weight` and `drawn` (the shapes it is drawn
  from). `Dialog` gains `framed`. Each new field is checked when the shape is made.
- `canvas_scale(window)` in `leafpeek/platform/base.py` is now the one scale both canvases use. `Overlay.measure(text, size,
  face=, weight=)` asks the canvas, at the scale of the drawing being made (1 before there is a window).
- The plugin protocol is unchanged: `leafpeek/plugin.py` has a `FIELDS` table of the fields each shape sends, and the host
  refuses any other field. Without this, the new fields would have leaked into the messages plugins send.

### Step 2. Windows' drawing (42370c9, later a073655 and cd6db5f)

`leafpeek/platform/win/drawing.py` draws with NumPy only, and is tested on the Mac:

- Rounded surfaces. Each pixel's coverage comes from its centre's distance to the arc, smoothed over one pixel. Straight
  edges cover exactly the part of a pixel inside them. Radii and border widths are not rounded.
- Dots and rings, with their centre not rounded, as the Mac draws them.
- Lines and boxes that are thicker or dashed: a square at each step, or at the steps of each dash. The thickness and dash
  are rounded half up, to at least 1. Today's path is kept for `thickness=None` with `dash=0`.
- Text by face and weight: Segoe UI at 400 and 500, "Segoe UI Semibold" at 600, Segoe UI 700; Consolas for `mono`. The text
  is centred in its `line` height, and the backing is drawn only when `backed` is true.
- Buttons from shapes. The shapes are cut to the button, and empty pixels get alpha 1 so that the controls window still takes
  clicks across the whole rectangle. A dialog without a frame draws only its contents, and gets the same floor of alpha 1.
- Speed. Blending is done in place in 32-bit floats. A plain fill with nothing beneath it is drawn without blending. A large
  surface is drawn as its four corner squares, its edge strips and a plain middle. Corner masks are kept (up to 256). The
  masks of corners and edges are kept up to a million pixels in all, read-only, and cleared when over (a073655).

### Step 3. Windows' GDI text and the canvas (250b3c3)

`GdiText` in `leafpeek/platform/win/overlay.py` makes one font per face, weight and size. It keeps layouts and coverages, and
`close()` clears them all.

A mark (✓, ▲, ×, and so on) that the main font lacks, and that Segoe UI Symbol has, is measured and drawn from Segoe UI
Symbol on the same baseline. `GetGlyphIndicesW` decides this. Every other letter stays with the main font, so GDI's font
linking still draws Korean and Chinese.

`WinCanvas.measure` keeps up to 2000 widths in screen units and divides by the scale after the lookup. This follows the
plan's final check addition. The test measures size 12 at scale 1 and size 11 at scale 1.1, and checks each result in
game-picture pixels.

### Step 4. The Mac canvas (29244ee)

`leafpeek/platform/mac/overlay.py` draws the same shapes. A few details make it match Windows:

- Fonts are the system font with tabular digits, or the monospaced system font, at the look's weight.
- Dashes use `setLineDash` with phase 0.5. A path that is thicker or dashed is moved by half a pixel when its whole width is
  odd, and not moved when it is even, so that it covers the same squares as Windows.
- A border is stroked on the path inset by half its width.
- A button with `drawn` shapes draws them moved to its corner. Otherwise it keeps today's look, using the table's font. A
  dialog that is not framed skips its frame.
- `MacCanvas.measure` keeps its widths the same way Windows does.

The default text path is unchanged.

### Step 5. Widths across systems and the sample sheet (f5ef02e, cd6db5f)

`python -m leafpeek.devtools.canvas_sample sheet.png [--scale S] [--widths widths.json]` draws a sample sheet into memory,
over a dark ground (canopy) and a light one (vellum). It makes no window and looks for no game.

`tests/data/canvas-widths.json` holds the Mac's widths for five type steps. `tests/test_canvas_widths.py` checks that the Mac
still gives them, and that Windows gives widths within a tenth of them (on Windows only).

The sheet draws and measures through a new `leafpeek.platform.drawing_in_memory()`, which returns this system's canvas module
with `sample_picture` and `text_widths`. It saves with `leafpeek.frames.pictures.write`. This keeps AppKit, `sys.platform`
and OpenCV's file calls out of `leafpeek/devtools/`, as `tests/test_os_boundary.py` requires.

### Documentation (ddd42a2)

`docs/design.md` 12.8 and `docs/capabilities/apps/overlay/description.md` now say what the canvases draw and measure. The
overlay capability stays Partial.

## How the two canvases were checked against each other

`tests/test_mac_overlay.py` draws the same shapes on the Mac canvas and with `drawing.picture`, and compares alpha only. The
Mac bitmap's rows are reversed first. The comparison allows:

- inside pixels within 2/255;
- each region's total within 5%, or within half a pixel;
- each region's centre of mass within 0.25 pixels. This check was added because a dot moved one pixel still passed the first
  two.

Each check was shown to fail on purpose before it was trusted:

- a dot moved by one pixel (the centre check);
- the dash phase changed;
- the large and small radii swapped;
- a part's mask taken from the wrong place;
- the step-2 tests against step 1's `drawing.py`.

## Speed (criterion 14)

`drawing.picture` and `drawing.controls` were timed for the parent's worst case at scale 1.5, using the tests' fake text:

- the dock, with eight chips;
- six cards of 14 lines;
- three notices;
- the settings window open, with twelve switches;
- four buttons.

That is 230 drawing shapes and 5 controls.

- **Before the cache was changed, on an idle Mac**: picture about 10.5 ms and controls about 4.2 ms with masks kept; about
  12 ms the first time.
- **Final code, today**: picture best 26.8 ms (median 30.7 ms), controls best 9.6 ms (median 11 ms). Other sessions were
  running tests on this Mac at the time, with a load average near 8. The earlier version, timed in turns with the final one
  under the same load, gave 27.9 ms and 10.1 ms. So the final code is as fast as the version that measured 10.5 ms when the
  Mac was idle.

The under-15-ms figure on an idle Mac comes from the earlier version. The final code was not timed on an idle Mac; a reviewer
can rerun the timing when the Mac is quiet. As the spec says, this is a lower bound for Windows, and part 4's QA looks at the
real speed.

## Tests

- Full suite on the Mac, on the final code (a073655): 3611 passed, 62 skipped, none failed.
- `leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors, 0 warnings.
- New and changed tests: `tests/test_overlay.py`, `tests/test_win_drawing.py`, `tests/test_win_overlay_logic.py` (its fake
  GDI now has fonts, extents, `GetGlyphIndicesW` and `GetTextMetricsW`), `tests/test_mac_overlay.py`,
  `tests/test_canvas_widths.py`, `tests/test_win_text.py` (rewritten), `tests/test_look.py`.

### Not run here (they need Windows)

These need Windows and are pending the owner or the Windows session. None of them is claimed to pass:

- `tests/test_win_text.py`, all of it: GDI picks the table's face and weight (read back with `GetTextFaceW`); semibold and
  bold are wider than regular; the letter picture is exactly the measured width; each mark has a letter in the font
  finally used; Korean and Chinese stay with the main font and are drawn; `close()` leaves no font or drawing context
  behind.
- `tests/test_canvas_widths.py::test_windows_widths_are_within_a_tenth_of_the_mac_s`.
- The sample sheet on Windows (`python -m leafpeek.devtools.canvas_sample`), and a look at it next to the Mac's.
- The live overlay tests in `tests/platform_contract/` (`LEAFPEEK_LIVE=1`).

## Where this differs from the spec or plan

1. **Corner pixels at scale 1 (criterion 2).** "The corner pixels are see-through" is not exactly true at scale 1 with a
   radius of 2: about a third of the corner pixel is covered. The test asserts partial coverage there, and zero for large
   corners and for scales above 1.
2. **A ring over a fill.** Comparing alpha alone mixes up the ring and the fill. The test compares the covered area only,
   and a dot's area is allowed to differ by 2%.
3. **The centre-of-mass check** was added to the comparison between the canvases (see above).
4. **The protocol guard** (`FIELDS` in `leafpeek/plugin.py`, the refusal in `leafpeek/host/plugins.py`) is not in the plan.
   Without it, the plugin protocol would have changed.
5. **`tests/test_look.py`.** `test_nothing_reads_the_look_yet` became `test_only_the_canvases_read_the_look_yet`. It now
   lists `platform/win/drawing.py`, `platform/mac/overlay.py` and `devtools/canvas_sample.py` as the only readers. That test
   belongs to the shared-look item, and the canvases are its first readers.
6. **Mask caching.** The plan's cache of whole surfaces was replaced by masks of parts. A large surface needs masks only for
   its corners and edges, so the cache holds few pixels for it. The cache is bounded by a total pixel count.
7. **A one-pixel offset on today's Mac boxes.** A plain `Box` on the Mac is drawn one pixel up and left of Windows'. Today's
   path is kept for `thickness=None, dash=0`, as the final check addition says. The new thicker and dashed paths follow
   Windows' pixels.
8. **The Mac's sample sheet** renders with `cacheDisplayInRect_toBitmapImageRep_`, and the sheet goes through
   `platform.drawing_in_memory()` (see step 5).
9. **`tests/data/`** is a new folder, holding `canvas-widths.json`.
10. **Buttons' digits.** A Mac button's label now uses the table's font with tabular digits. This small visible change is
    intended.

## Overlap with the UI-parts item

The UI-parts item, which another agent is building in parallel, touches some of the same places:

- `leafpeek/plugin.py`: here, `FIELDS` and `shape_message` filtering.
- `leafpeek/host/plugins.py`: here, `_shape` refuses fields outside `FIELDS`.
- `leafpeek/overlay.py`: here, `Line` gains `thickness`, `dash` and `opacity`. UI-parts also adds `thickness` and a tone to
  `Line`, so the two need to be reconciled at merge.
- `tests/test_look.py`: the list of readers.

## Unsure

- Whether GDI's real widths stay within a tenth of the Mac's, and whether "Segoe UI Semibold" is picked by name on every
  Windows 10 and 11. Both are tested only on Windows.
- The speed on an idle Mac for the final code (see "Speed").
