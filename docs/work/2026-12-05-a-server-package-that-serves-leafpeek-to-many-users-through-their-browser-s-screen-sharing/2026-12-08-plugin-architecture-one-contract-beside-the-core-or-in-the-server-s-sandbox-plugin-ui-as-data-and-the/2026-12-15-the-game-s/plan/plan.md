# Plan: the view says what a browser shared, and the overlay places a window share on the game window's whole frame

Built on the branch `part-a`, from `db58dd19`. Every step leaves `.venv/bin/pytest` passing; each runs its own test files and
`.venv/bin/leafpeek check-rules leafpeek/` before its commit. The full suite (`.venv/bin/python tools/test.py`) runs once, after
step 9. "D" and "criterion" numbers are the spec's.

## Before starting

- **Platform code waits for a person.** Step 1 changes `leafpeek/platform/`. It is one commit of its own, holding nothing else, and the
  branch is not merged until the owner has reviewed that commit (design section 2; `docs/design.md` and CONTRIBUTING.md). The other
  steps build on it, so they are on the same branch and wait with it.
- **The home overlay item** (`2026-12-21-at-home-the`, branch `home-overlay`) changes `leafpeek/tools/overlay.py` too. Whichever of
  the two merges second joins both lists of notices in `Connected._draw` (step 6). Its step 8 waits for this item to merge.
- **The font-set item** (`2026-12-12-choose-the-font-set-at-run-time-…`, at spec): step 3 builds `B` with `surface` only. The
  orchestrator posts on that item that `B` is `{"surface", "browser"}` with the rules of the spec's D2, and that its criterion 5 must
  drop "no `browser` gives `E`" (assumption A4).
- **The whole-screen item** (`2026-12-15-whole-screen-sharing-…`) closes with this one: its rule is steps 5 and 6, its criteria are
  this item's 12, 16 and 17 (assumption A3).
- No item blocks this one; nothing new is recorded with `tcw work edit --blocked-by`.

## Steps

### 1. `GameWindow.frame` on the Mac and on Windows (platform code: its own commit, reviewed by a person)

Changes:

- `leafpeek/platform/base.py`: `GameWindow` gains `frame: Rect | None = None`, last, with its docstring: the window's whole place,
  title bar and drawn borders included, in the same screen units as `screen`; `None` when the system did not say.
- `leafpeek/platform/mac/windows.py`: `window_from_info` sets `frame=Rect(x, y, width, height)` from `kCGWindowBounds`, unrounded,
  as `screen` is. The module docstring gains one line saying so.
- `leafpeek/platform/win/windows.py`: `window_from` passes `frame=seen.frame`. `refreshed` needs no change (`replace` keeps it while
  minimised). The module docstring gains one line.
- `tests/test_mac_windows.py`: criterion 5 (a windowed bounds of (50, 100, 1366, 796) and a full-screen one of (0, 0, 1920, 1200)).
- `tests/test_win_windows.py`: criterion 6 (`Seen` with frame (100, 50, 1382, 807) and inside (101, 81, 1366, 768); with frame
  `None`; `refreshed` of a minimised `Seen` keeps the frame).
- `tests/test_platform_base.py`: a `GameWindow` made without `frame` has `None` (old makers, `leafpeek/frames/replay.py:27`, keep
  working).
- `tests/platform_contract/test_contract.py`: one live check, run only with `LEAFPEEK_LIVE=1`, that a found window's `frame`, when
  not `None`, holds its `screen` (frame x ≤ screen x, frame right ≥ screen right, and the same for y).

Done when: the three test files pass and each new test was seen failing first (the field missing); `check-rules` exits 0. The
commit's message starts "Platform:" and says it waits for the owner's review.

### 2. `surface` from the share pages to the view's `share`

Changes:

- `leafpeek/tools/browser_share.html`: `getDisplayMedia({video: {displaySurface: "window", width: {max: 8192}, height: {max: 8192}},
  audio: false})`; `const surface = String(track.getSettings().displaySurface || "")` right after the track is taken; `surface` added
  to the worker's start message (beside `browser`, `:170`), to the worker's `about` (`:100`) and to the page loop's `about` (`:261`).
  When `surface` is not `window`, the status line shows the spec's D1 sentence (A7), and keeps it while sharing.
- `leafpeek/tools/browser_check.html`: the same `getDisplayMedia` constraints, and `surface` in each picture's `X-About`.
- `leafpeek/tools/browser_share.py`: `"surface"` added to `ABOUT` (`:41`). `SharedInput` gains a `surface` property (the raw text or
  `None`), set from `about.get("surface")` beside `self._from` (`:320-321`), before the picture is handed on.
- `leafpeek/tools/browser_check.py`: `"surface"` added to its `ABOUT` (`:34`), so it is kept with each reading.
- `leafpeek/engine/inputs.py`: `PushInput` gains a plain attribute `surface = None` with a one-line docstring ("what the sender says
  the browser shared; `host-process` sets it from `B`").
- `leafpeek/host/host.py`: `Host.__init__` keeps `browser` and `frames`. `view()` gains `"share"`: `None` without `browser`; else
  `{"surface": surface_of(getattr(frames, "surface", None))}`. A module function `surface_of(told)` gives `window`, `monitor` or
  `browser` for exactly those texts and `unknown` for anything else. When the told value is none of the three and differs from the
  last one logged, it logs `the browser's share is %r; taken as unknown` with the value cut to 40 letters (info level).
- Tests:
  - `tests/test_browser_share.py`: criterion 1 (the two pages' text: `getSettings().displaySurface`, `surface` in both `about`s,
    `max: 8192` twice); criterion 2 through a real `Share` on port 0, `SharedInput` and `Host(browser=True)` in a temporary folder,
    waiting on the view through `tests/waiting.py`, with `window`, `monitor`, `browser`, `application`, and no `surface`; the log line
    once (caplog) for `application` sent twice.
  - `tests/test_host.py`: criterion 3 (a `Host` on a `PushInput` without `browser` whose `surface` is `"window"` gives `share` `null`);
    `surface_of`'s table.

Done when: those files pass, each new test seen failing first; `check-rules` exits 0.

### 3. The `B` message of `host-process`

Changes:

- `leafpeek/host/process.py`: `handle` takes `kind == b"B"`: the content is parsed as `M`'s is (`parse`); anything but a JSON object
  is answered with `E` (`{"problem": "B must be a JSON object"}`) and changes nothing; otherwise `self.frames.surface =
  content.get("surface")` (a missing key sets `None`, so each `B` replaces the last whole). Other keys, `browser` included, are
  ignored until the font-set item uses `browser`. The module docstring's list of kinds gains `B`.
- `tests/test_host_process.py`: criterion 4, with the existing `Running` helper: before `B`, `share` is `unknown` with `--browser`;
  `B` `{"surface": "window"}` → `window`; `B` `{}` → `unknown`; `B` with `monitor`, `browser` text and an unknown key → `monitor`, no
  `E`; `B` with `[1]`, `3` and `{"surface":` (broken) → `E` each, `share` unchanged; without `--browser`, `share` `null` after `B`.
  Each wait is on the next `V` or `E` message, with the helper's time limit.

Done when: the file passes, each new test seen failing first.

### 4. The placement, in `leafpeek/overlay.py`

Changes:

- `leafpeek/overlay.py`:
  - Constants `ALL`, `NO_SHAPES`, `DOCK` (what is drawn), the six notice texts of the spec's D5 table, and `TOLERANCE = 2`.
  - `@dataclass(frozen=True) class Placement`: `shown: GameWindow` (the window the canvas covers, with the picture's size as
    `drawing`), `drawing: str`, `inside: tuple[float, float, float, float] | None`, `notice: str | None`.
  - `def matches(picture, frame, scale) -> bool` and `def shrunk(picture, frame, scale) -> bool`, by the spec's D5 rules.
  - `def place(window, picture, share, scale) -> Placement`: the spec's D5 table, row by row. A `share` that is not a mapping, or a
    `surface` that is not one of the four, counts as `unknown`. `inside` is set only in the matched `window` row.
  - `Overlay.__init__` gains `share: Callable[[], Any] = lambda: None`. `step` calls `place(self._window, self._picture(),
    self._share(), self._windows.backing_scale(...))` only when a picture size is given (the scale is asked only for a `window`
    share), keeps the result as `self.placement`, and shows `placement.shown`. Without a picture, `self.placement` is
    `Placement(self._window, ALL, None, None)`, as today.
- `tests/test_overlay.py`: `place` alone, for every row and the numbers of criteria 7 to 10 and 13 (the shown window's `screen` and
  `drawing`, `inside` (0, 56, 2732, 1536) for criterion 7, the notice); criterion 15 (no picture); and through `Overlay.step` with
  the `Remembering` canvas and a fake window finder giving a frame and a scale: the canvas is shown on the frame (criterion 7) and on
  the drawing area in a warning row (criterion 13). The existing tests stay unchanged (criterion 14).

Done when: `tests/test_overlay.py` passes, each new test seen failing first.

### 5. What `Screen` draws for each rule, and the game's part of the picture

The riskiest step (the layout); it comes after the placement and its tests exist.

Changes:

- `leafpeek/overlay.py`: `def moved(shape, dx, dy)`: a copy of any `Shape` moved by (dx, dy), with a `Button`'s `drawn` shapes and a
  `Dialog`'s `contents` moved too (`dataclasses.replace` on `x`/`y`, `x1`/`y1`/`x2`/`y2` for `Line`). Its test covers every kind
  in `Shape`.
- `leafpeek/host/screen.py`:
  - `shapes(view, notices=(), drawing=ALL, inside=None)`.
  - `drawing == NO_SHAPES`: the plugins' `game_shapes` loop (`:382-384`) is skipped; the rest as now.
  - `drawing == DOCK`: the dock's items are the grip, Settings and Hide only (no chips, divider or countdown); it is placed with no
    keep-out areas and `minimap_right` `None`, so it stands where the player dragged it or at (182, 6) interface pixels; the notice
    block under it; no cards and no plugin shapes. `hidden` still gives the Show button, and an open settings window is still drawn.
    The layout's own `place` is used with an empty card list, as `_dock_only` (`:436-446`) does today for Hide.
  - `inside` not `None`: the layout's picture is `inside`'s size; a copy of the view's `areas`, `status_bar` and `minimap_right`
    moved by (−x, −y) feeds `_areas` and the band; every shape that `_layout_shapes`, `_dock_only` and the dialog make is passed
    through `moved(…, x, y)`; `self.pointer()` is read moved by (−x, −y) wherever the layout uses it (dimming, dragging); saved places
    are keyed by `inside`'s rounded size instead of the picture's (`:366`). Plugin `game_shapes` are not moved.
- New `tests/test_share_drawing.py` (with the fake canvas, a fake measure and made-up views, as `tests/test_overlay.py` and
  `tests/test_ui_parts_host.py` make them):
  - criterion 12 at `Screen` level: for `DOCK`, the dock's buttons are the grip, Settings and Hide; no chip; the notice under the
    dock; no card; no plugin shape.
  - criterion 16: the shapes for `DOCK` are equal (place and size) across five views: no `areas`; an area over the dock's place; a
    `minimap_right` of 400; a plugin whose panel is empty in one view and full in the next; a plugin with shapes on the game.
  - criterion 11 at `Screen` level: `NO_SHAPES` draws the cards and chips and no plugin shape.
  - criterion 7's dock: with `inside` (0, 56, 2732, 1536) and the view's `scale` 2, the dock's top is at picture y 68; a plugin box
    at (100, 156) stays at (100, 156).
  - criterion 17: with `drawing` `ALL` and `inside` `None`, the shapes equal those of a call without the new arguments for the same
    views; `tests/test_overlay_layout.py` passes unedited.

Done when: the new file, `tests/test_overlay.py`, `tests/test_overlay_layout.py`, `tests/test_ui_parts_host.py` and `tests/test_run.py`
pass, each new test seen failing first.

### 6. `leafpeek overlay` uses the placement

Changes:

- `leafpeek/tools/overlay.py`: `Connected` passes `share=lambda: self._view.get("share") if self._view else None` to `Overlay`;
  `_draw` reads `placement = self.overlay.placement` and returns `self._screen.shapes(self._view, notices=[(placement.notice,
  "warning")] if placement.notice else [], drawing=placement.drawing, inside=placement.inside)`.
- Tests in `tests/test_overlay.py` (or a new section of `tests/test_share_drawing.py`), through `Connected` with
  `replace(fake_platform(FakeGame()), overlay=…)` as `tests/test_host.py:255` does, and a fake window finder with frame and scale:
  criteria 7 (the plugin box at screen (100, 178); the dock's top at screen y 134), 8, 9 (each mismatch: no plugin shape, a card, the
  notice), 10, 11, 12 (each of `monitor`, `unknown`, `"later"`), and 14 (a view with no `share` key draws as before:
  `tests/test_settings_window_tools.py` and `tests/test_host.py` unchanged).

Done when: those files pass, each new test seen failing first.

### 7. `leafpeek browser-check` records the frame and where the drawing area lies

Changes:

- `leafpeek/tools/browser_check.py`:
  - At start, when `platform.current()` has a window finder, it finds the game's window once and again for each kept picture
    (`refresh`), and asks `backing_scale`.
  - For each kept picture it adds to the reading: `surface`; `frame`, `drawing_area` (the window's `screen`), `scale`,
    `expected` (frame size × scale), `matches` (`leafpeek.overlay.matches`), `expected_place` ((screen − frame) × scale).
  - It takes one picture of the drawing area with the platform's `FrameSource` (`grab(window, timeout=2)`), scales it by the backing
    scale with nearest neighbour when the scale is a whole number, and finds it in the browser's picture with
    `cv2.matchTemplate(…, cv2.TM_SQDIFF_NORMED)`; it records `found_place`, the mean difference there, and the 64 x 64 box (on a
    32-pixel grid) inside the matched area where the two differ most, with that box's mean difference.
  - Anything it cannot do is one recorded reason (`"the game's window is not on this computer"`, `"LeafPeek's own picture could not
    be taken: …"`, `"the scale is not a whole number"`), never an error that stops the check.
  - `summary` gains two lines: "Share: window; picture 1382 × 807; frame 1382 × 807 at (100, 50), scale 1: matches" and "Drawing area
    expected at (1, 31), found at (1, 31) (difference 0.004); largest difference: (640, 32), 0.020".
- `tests/test_browser_check.py`: criterion 18, with a fake platform (`tests/fakes.py`) whose window has a frame and whose frame source
  gives a made drawing area; the browser picture is that drawing area placed at (1, 31) in a larger made picture, with a mark painted
  into the browser picture only at (640, 32).

Done when: the file passes, each new test seen failing first; `check-rules` exits 0 (it reads only the game's window, as `leafpeek
run` does).

### 8. The collection task for the Windows measurements

Changes:

- New `tasks/win-browser-window-frame.yaml` (docs/recordings.md, "Collection tasks"):

  ```yaml
  # A collection task for the Development plugin (docs/recordings.md, "Collection tasks").
  # The captures are the game's own pictures, to compare with. The numbers the work needs are in the summary that
  # `leafpeek browser-check --shared` prints and keeps in browser-check/ in the data folder (spec D8, D10).
  title: Chrome's picture of the game window
  work: leafpeek.work/2026-12-05-a-server-package-that-serves-leafpeek-to-many-users-through-their-browser-s-screen-sharing/2026-12-08-plugin-architecture-one-contract-beside-the-core-or-in-the-server-s-sandbox-plugin-ui-as-data-and-the/2026-12-15-the-game-s
  kind: capture
  platform: windows
  amount: 4
  instructions: |
    1. In a terminal, run: .venv\Scripts\leafpeek browser-share. On the page it opens, press the button and choose the game's window. Keep that page open.
    2. Game in a window at your usual size. In a second terminal, run: .venv\Scripts\leafpeek browser-check --shared --seconds 10, then press Capture here.
    3. Change the game's window to another size in the game's own settings, and do step 2 again.
    4. Put the game in its own full screen and do step 2 again.
    5. Stop sharing on the page, share the whole screen instead, and do step 2 again.
  ```

- `tests/test_tasks.py` loads it (no change to the test; it checks every task file).
- This item notes, in the orchestrator's comment when the step lands, that it waits on the task for D10.

Done when: `tests/test_tasks.py` passes. The task is listed only on Windows (`platform: windows`), and only once the PC's checkout
has this branch or main after the merge.

### 9. Documentation Sync

Each entry whose trigger fires, in one commit after step 8:

- `docs/design.md` — **[Design-Decision]** fires. 12.8's paragraph "The overlay for a server, and a browser's share": part A built
  (not "planned, not built"); the placement table's rows as built; the dock-only rule for `monitor` and `unknown` (replacing "keeps
  the cards" for those); the game's part of the picture (the dock never on the title bar); `B` beside the host process in 12.5.
- `docs/displays.md` — **[Public-Display-API]** fires. "The view and the messages": `share`, its four values and `null`. "A host in a
  process of its own": `B` in the table, and beside `--browser` what happens without it (`unknown`). "Checking a browser's pictures":
  the new summary lines. "The overlay for a host somewhere else": a window share is placed on the frame; other shares and their notices.
- `examples/web_page.py` — **[Public-Display-API]**: checked; it uses nothing that changed (no edit expected; it must still run).
- `README.md` — **[Public-CLI-API]**: `browser-check`'s line (`:291`) gains "and whether a window share lines up with the game".
  **[Public-Engine-API]**: `leafpeek.Overlay` gains an optional `share`; the README's line (`:399`) names no arguments, so no edit.
  **[Public-API]**: nothing a player sees that a named entry does not cover; no edit.
- `examples/` — **[Public-Engine-API]**: no example makes an `Overlay` with a picture; no edit.
- `docs/compatibility.md` — **[Compatibility]** fires. "A browser's screen sharing", "Overlay on the game": 2× "Supported" for a
  window share from Chrome on the Mac once the owner's QA passes (until then "Untested"), with the note "a whole screen or a tab:
  only a warning"; Windows "Untested" until D10's numbers, then the result with the task's evidence. Each mark links its evidence.
- `docs/recordings.md` — **[Recordings]**: a task file is added, but nothing about how tasks work changes; no edit.
- `docs/plugins.md`, `CONTRIBUTING.md`, `AGENTS.md`, `docs/game-data.md`, `docs/items.md`: triggers do not fire.
- `docs/release-notes/upcoming/2026-12-15-the-game-s.md` — **[User-Visible]** fires: drawings line up with a browser's window share;
  a whole screen or a tab shows a warning; the share page says so; `browser-check` checks the window.
- Records (following `tcw taxonomy procedure create` and `tcw capabilities procedure create`): the taxonomy term
  `frame/shared-surface` (Vocabulary, parent `leafpeek.taxonomy/frame`); the five capabilities of `capabilities.yaml`, each
  description changed as the spec's "Capability changes" says, and `apps/overlay`'s gap gaining "On Windows, a browser's window share
  is placed on the window's frame without that being measured against Chrome's picture yet" until D10.

Done when: `tcw -C <worktree> validate` reports 0 errors and the full suite (`.venv/bin/python tools/test.py`) passes (criterion 19).

## Verification

What the tests cannot check:

- **The Mac, with Chrome** (owner's QA, batched at the end): the QA plan's scenarios 1 to 7. Scenario 1 confirms the frame is what
  Chrome pictures on the Mac (2026-12-08 says so for one window size) and that the dock sits below the title bar.
- **Windows (D10)**, by the Windows session with the task of step 8, once the branch is on the PC:
  1. size: `matches` for both window sizes; 2. full screen: `matches`; 3. `found_place` equals `expected_place` within 1 pixel;
  4. the largest-difference box is not at the dock's place and its difference is near the rest; 5. `surface` is `window` for steps
  2 to 4 and `monitor` for step 5.
  The commands are in the spec's D10. The summary lines go in this item's QA notes and `docs/compatibility.md`; the pictures stay on
  the PC and are deleted after the numbers are copied (they show players). If 1 or 3 fails, a follow-up item changes the frame read
  on Windows (parent, "If the Windows check fails"); this item still completes, since a mismatch draws nothing and says so.
- **The live platform check** of step 1 (`LEAFPEEK_LIVE=1 .venv/bin/pytest tests/platform_contract`) runs only when the owner says
  the game is open, on each computer.
- **The platform commit's review** by the owner, before the merge.
