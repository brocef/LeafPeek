# Plan: the new overlay layout

Spec: `../spec/spec.md`. Starts once parts 1 to 3 are merged (this item's blockers): it uses `leafpeek.look`, the
canvases' new shapes and `Overlay.measure`, and `read` with the view's parts. Each step leaves `.venv/bin/pytest`
passing.

The riskiest change, rewriting `Screen`, is step 4: by then the view has what it needs (step 1), the pointer exists
(step 2), and every rule of the layout is written and tested in a pure module (step 3).

## Step 1. The view gains `areas`, `minimap_right`, `notices` and `short_title`

- **Changes:** `leafpeek/builtin/minimap.py`: `MinimapReader` also produces `minimap_edge` (the WORLD button's x + 40
  from `_button`, in pixels of the interface from its area's left; `Reading.none` without the button); `EXTENSION`
  gains `ValueDefinition("minimap_edge", announced=False)`.
- **Changes:** `leafpeek/host/host.py`: `view()` adds `areas` (each `engine.state.areas()` entry as
  `[x, y, width, height]`), `minimap_right` (the `minimap` area's `x` + `minimap_edge` × its `scale`, else `null`) and
  `notices` (the engine's problem as `warning`; each `_report` text as `warning`, or `info` for the `logging.INFO`
  report at `:303`); `notice` stays as it is. `_report` keeps each text with its level.
- **Changes:** `leafpeek/host/plugins.py`: `Manifest` gains `short_title` (optional text, at most 16 letters; longer,
  or not text, is ignored with one log line naming the plugin and the field, and the plugin still loads); the view's
  plugin entry carries it.
- **Changes:** `leafpeek/host/diagnostics.py`: `Watcher.notice` gives `(text, tone)`: a failed save `bad`, "saved" and
  "saving" `info`.
- **Changes:** `leafpeek/plugins/progression_tracker/plugin.yaml` (`short_title: Tracker`),
  `leafpeek/plugins/market_analyzer/plugin.yaml` (`Market`), `leafpeek/plugins/debugger/plugin.yaml` (`Debugger`).
- **Tests:** `tests/test_host.py` (the view's `areas` equal the engine's; `minimap_right` at scales 1 and 2 and `null`
  without the area or the value; `notices` tones; an older display reading `notice` still works),
  `tests/test_minimap.py` (`minimap_edge` on its pictures, none without the button), `tests/test_plugins.py`
  (`short_title` read, ignored with a log line past 16 letters or when not text, absent is none), the
  Watcher's tests where `notice` is read (`tests/test_record_and_doctor.py`, `tests/test_run.py`).
- **Done when:** spec criterion 15 passes. `Screen` still reads only what it read before, so nothing drawn changes.

## Step 2. The pointer

- **Changes:** `leafpeek/platform/base.py` (`Canvas.pointer() -> tuple[float, float] | None`, not abstract: `None`
  by default, so fake canvases keep working); `leafpeek/platform/mac/overlay.py` (`NSEvent.mouseLocation()`, flipped to
  top-left screen points); `leafpeek/platform/win/overlay.py`
  (`GetCursorPos`, declared in `leafpeek/platform/win/_system.py`, beside the other calls that only ask);
  `leafpeek/overlay.py` (`Overlay.pointer()`: the screen point less the drawing area's
  corner, divided by `canvas_scale`, or `None` with no window).
- **Tests:** `tests/test_overlay.py` (the mapping with a fake canvas, at scales 1 and 2, and `None` without a window),
  `tests/test_win_overlay_logic.py` (fake `GetCursorPos`), `tests/test_mac_overlay.py` (a point is returned on the
  Mac), `tests/test_win_act_only.py` unchanged.
- **Changes:** `docs/design.md` section 2, "Ordinary things the framework does for itself, which are allowed": a
  sentence that reading where the mouse pointer is on the screen is allowed (it reads only; the pointer is never moved
  and nothing is sent to the game).
- **Done when:** criterion 16 passes and `.venv/bin/leafpeek check-rules leafpeek/` exits 0. **A person reviews this
  step** as platform code (design section 2): it only reads the mouse's place. If the review refuses it, the step
  instead lets each canvas tell when the mouse enters and leaves one of LeafPeek's own button windows (spec, "Dimming
  and the pointer"), and the design sentence is not added.

## Step 3. The layout, as a pure module

- **Creates:** `leafpeek/host/overlay_layout.py`, with no platform import, taking `measure(text, size, face, weight)`
  and a `now` value:
  - `Sizes(scale, text_size)`: every size in the spec's "Sizes" table, from `leafpeek.look`'s steps and corners;
  - `MARK`: the mark's leaf radii, border and three circles in its 32-unit box, and `mark_shapes(x, y, side)`;
  - `keep_out(view, sizes)`: the status bar band (or the 55 u band) and each area grown by 4 u, the `minimap` area
    cut at `minimap_right`, the descriptions reader's area alone marked as "dims only";
  - `Steady`: areas by reader name and rectangle with first-seen and last-seen times (0.5 s in, 3 s out; a rectangle
    moved more than 2 pixels is a new one, the old held);
  - `Held`: each card's width and height (grow at once, shrink after 3 s) and its column (changed at most once in
    3 s);
  - `place(view, items, sizes, now)`: the spec's "Placement" in its order (dragged, dock, notices, cards), each
    avoiding the earlier ones, the line cap shrunk to the column (at least 4), everything kept inside the picture,
    returning rectangles and whether each is dimmed;
  - `card_shapes(plugin, parts, x, y, sizes, folded, more_open, budget)`: the surface, title bar `Button` (`drawn`),
    each part as the spec's table says, marks, "N more", cut texts; `budget` is what is left of the 30 plugin buttons
    for the whole overlay, and the call returns how many it used;
  - `notice_shapes(notices, x, y, sizes)`: wrapping by measure at word breaks to 3 lines, stripe, mark, "N more in
    Settings";
  - `game_shapes(shapes, sizes, picture)`: outlines, lines and labels as the spec's "Shapes on the game" table.
- **Creates:** `tests/test_overlay_layout.py`, with a fake measure (letters × 0.6 × size, so results are exact) and a
  fake clock: placement against the status bar band and each area, the order and mutual avoidance, a new column when
  the first is full, the dimmed fallbacks with no room; steady timing, moved rectangles and the column hold
  (criterion 2); every part type and the line cap (criterion 9); the shared 30 (criterion 10); the game shapes (criterion 11); widths at least the measure plus padding and 20 u, the 3-second
  shrink (criterion 6's logic); text sizes 0.6 to 2.5 (criterion 13); the mark against `leafpeek.look.text("mark.svg")`,
  read with `xml.etree.ElementTree` (circles' centres, radii and colours by look name, the leaf path's large and small
  radii, the path's stroke width).
- **Done when:** these tests pass; nothing calls the module yet.

## Step 4. `Screen` draws through the layout

- **Changes:** `leafpeek/host/screen.py`, rewritten around the layout: the dock (grip, chips, countdown chip,
  Settings, Hide, the hidden state), cards in view order, notices from every source with their tones, folds and
  "more" open, dimming with `pointer`, `overlay.json`'s `folded` (read and written, nothing else in the file changed;
  a malformed `folded` ignored with a log line, places kept), the open settings window passed to placement for the
  notices,
  the dock under group `""`; `shapes(view, notices=())` takes the caller's notices as `(text, tone)` pairs. Removes
  `RED`, `LETTER`, `TEXT_ROW`, `BUTTON_ROW`, `HANDLE`, `HANDLE_WIDTH`, `_panels`, `_panel`, `_width`. Reads `areas`,
  `notices` and `short_title` leniently (missing is none).
- **Changes:** `leafpeek/host/settings_window.py`: only `open_at(name)` (open, and `choose(name)`), for a problem or
  off chip.
- **Changes:** `leafpeek/tools/run.py` (sets `screen.measure` and `screen.pointer` from the `Overlay`; passes
  `watcher.notice` as a pair) and `leafpeek/tools/overlay.py` (the same for `Connected`).
- **Changes:** the tests that build a `Screen`: `tests/test_host.py`, `tests/test_run.py`, `tests/test_gains.py`,
  `tests/test_debugger.py`, `tests/test_settings_window.py`, `tests/test_record_and_doctor.py`, `tests/fakes.py`,
  `tests/test_mac_overlay.py`, `tests/test_mac_windows.py`, `tests/test_win_windows.py`: they look for the dock's
  buttons and cards instead of the toolbar and rows, with a fake measure.
- **Creates:** in `tests/test_overlay_layout.py`, the screen-level tests: criterion 1 (the 1366 × 768 view with the
  three built-in plugins' drawings, made by running each plugin's draw with its existing test fakes and converting
  through `Drawing.of`, a 30-line fourth plugin, and the spec's table of `areas` for 1366 × 768, 1280 × 720 and
  1024 × 768; text sizes 1 and 1.5), criteria 3, 4, 5, 7, 8 and 14 (a `warning` notice passed in).
- **Done when:** criteria 1 to 11, 13 and 14 pass, and the whole suite passes.

## Step 5. Colours from the look

- **Changes:** `leafpeek/platform/win/drawing.py` (`BACKING`, `BUTTON`, `DIALOG`, `BORDER`, `WHITE` from
  `leafpeek.look`: `glass`, Understory, `glass`, Bark, Vellum) and `leafpeek/platform/mac/overlay.py` (the same at
  `:25`, `:85-91`, `:132-134`); `leafpeek/overlay.py:191` (the error line in the `bad` colour).
- **Changes:** `tests/test_look.py`: test 6 covers `leafpeek/host/`, `leafpeek/overlay.py`,
  `leafpeek/platform/mac/overlay.py` and `leafpeek/platform/win/`, with the allowed (file, value) pairs listed with
  their reasons (spec, "Colours"; no line numbers), failing for a listed pair that is gone; `tests/test_win_drawing.py` and
  `tests/test_mac_overlay.py` expect the look's colours where they asserted the old backing, button and dialog colours.
- **Done when:** criterion 12 passes. A person reviews the canvas files' change (platform code).

## Step 6. Measures and speed on the Mac

- **Does:** runs criterion 6 with the Mac canvas's real `measure` (a test skipped off the Mac) and with the Windows
  canvas's measure on fake GDI; times criterion 17's worst case (with the settings window open, at scale 1.5).
- **Changes:** `tests/test_overlay_layout.py` (the two measured runs; the timing test, skipped unless on the Mac).
- **Done when:** both pass; the time is written in the implement round. Real GDI waits for the owner's Windows check.

## Step 7. The share warning

- **Does:** if plugin-architecture part A is merged, moves its warning from today's notice line into
  `shapes(view, notices=…)` as a `warning`, and changes its test "in the warning case, today's toolbar is placed on
  `GameWindow.screen`" to the dock and cards. If not, nothing here: the comment below tells part A.
- **Changes (only if A is merged):** `leafpeek/tools/run.py`, `leafpeek/tools/overlay.py` or wherever A put the
  warning, and A's tests.
- **Done when:** criterion 14 passes with A's tests when A is merged.

## Documentation Sync

- `docs/plugins.md` [Public-Plugin-API]: the first paragraph (the dock, chips, cards, folding, notices, what a card
  shows); `short_title` in the `plugin.yaml` section; a sentence that the overlay draws every part's marks and which
  parts it leaves to the web app.
- `docs/displays.md` [Public-Display-API]: "The view and the messages" gains `areas`, `notices` and `short_title`;
  `notice` kept for older displays; "The overlay for a host somewhere else" mentions the pointer is read locally.
  `examples/web_page.py` is unaffected (it ignores unknown keys); run it once to confirm.
- `docs/design.md` [Design-Decision] 12.8 (`:1778`, `:1794`): the toolbar paragraph becomes the dock, cards, notices,
  keep-out areas and dimming; `Canvas.pointer`; the canvases' defaults now in the look. Section 2: the pointer sentence
  (step 2). The minimap's entry in the values list (`:771`): `minimap_edge`, not announced.
- `README.md` [Public-API]: the values table (`:342`) gains `minimap_edge` beside `map`.
- `README.md` [Public-API], otherwise: only if it describes the toolbar (it does not today); the README's overlay
  picture is the separate picture item, told when part 6 lands.
- `docs/release-notes/upcoming/2026-12-15-the-new-overlay-layout-dock-cards-notices-and-placement-that-keeps-clear-of-what-is-read.md`
  [User-Visible]: for players (the dock, cards, notices, nothing covering what is read) and for plugin authors
  (`short_title`; parts and marks now drawn on the overlay).
- Capabilities records (`docs/capabilities/apps/overlay`, `apps/displays`, `apps/connect`, `reading/more-panels`):
  their descriptions as in the spec's "Capability changes"; `apps/overlay`'s gaps add "only what LeafPeek reads is kept
  clear: the chat box, the minimap's map picture and game windows it does not read are not".
- Taxonomy: new `docs/taxonomy/overlay/keep-out-area/`; `docs/taxonomy/overlay/description.md` reworded (dock,
  cards, notices).
- Not fired: `docs/compatibility.md` (no system, picture route, window size, full-screen mode or reader limit
  changes), `CONTRIBUTING.md`, `AGENTS.md`, `docs/recordings.md`, `docs/game-data.md`, `docs/items.md`, `examples/`
  [Public-Engine-API] (`Overlay` gains `pointer`, which no example uses; the README's list of `Overlay`'s uses is
  checked and, if it lists methods, gains it).
- `tcw validate` with 0 errors.

## Verification

What the tests cannot check, in the owner's QA (the QA plan comment):

- How the dock, cards and notices look over the real game, on both computers, windowed and in borderless full screen.
- That the readers' areas line up with what the player sees as the shop, inventory and gain messages, so cards really
  keep clear (the tests use rectangles typed in from the readers' definitions).
- The pointer: a dimmed card turns solid under the real mouse on both systems.
- Windows' real GDI measures (criterion 6) and the Mac's button windows staying in order while cards fold and move.
- That the keyboard never leaves the game.

## Coordination

- Done at this plan: a comment on part 5 (the settings window): keep `open_at(name)`; list every notice in the window, since
  "N more in Settings" opens it; remove `host/settings_window.py`'s entry from the hex search's allowed list.
- Done at this plan: a comment on plugin-architecture part A: the stack takes its warning (spec, "The share warning").
- Done at the review round: a comment on part A naming the whole-screen-sharing loop (spec, Risks), a separate change.
- Comment on the web app item, at implement: `host/web_page.py` is allowed in the hex search until it replaces it.
- Tell part 6 at implement: the built-ins' `short_title`s are set; their cards will draw parts as the spec's table says.
- Separate items to raise at implement: a `summary` field for folded cards; the whole-screen-sharing loop, unless
  part A takes it; a reading of the minimap's height (spec, Risks).

## Final check additions, 2026-12-15

- Step 1: `MinimapReader.produces = ("map", "minimap_edge")` in that order; the edge's `Reading.none` reason is `not_open`.
- Step 3: `Steady` holds the last `minimap_right` with the `minimap` area; only settled rectangles are held when replaced or
  gone, compared within 2 pixels against the settled one. Criterion 2's tests add the one-missed-edge sequence and the drag.
- Step 4, "Done when": criteria 1 to 11 pass, except that a card left with no room at 1024 x 768 and text size 1.5 is
  recorded in the implement round as a finding for the orchestrator instead of failing the step.
- Windows hover fallback: `TrackMouseEvent` is declared in the platform layer with the other new calls.
