# Plan: the view says what a browser shared, and the overlay places a window share on the game window's whole frame

Built on the branch `part-a`, from `db58dd19`. Every step leaves `.venv/bin/pytest` passing; each runs its own test files and
`.venv/bin/leafpeek check-rules leafpeek/` before its commit. The full suite (`.venv/bin/python tools/test.py`) runs once, after
step 9. "D" and "criterion" numbers are the spec's. Revised after review round 1 (see "Changes after review round 1", at the end).

## Before starting

- **Step 2 starts only once the faster-share item is on main.** That item (`2026-12-21-the-browser-share-sends-pictures-as-fast-as-…`,
  branch `faster-share`, at qa waiting for the owner) rewrites `browser_share.html`'s sending, `ABOUT`,
  `SharedInput` and `tests/test_browser_share.py`, and merges first. Step 2 is written on `origin/faster-share`'s code (`888b42b7`);
  its line numbers are that branch's. Before starting step 2, merge main into `part-a` and check that each line cited still shows
  what the step says; where one has moved, follow the code, not the number.
- **The other steps do not wait for it.** Steps 1 and 4 to 8 touch none of those files, and their tests use made-up views with
  `share` in them. They may be done in the order 1, 4, 5, 6, 7, 8, with step 2 when faster-share has landed; step 9 comes last. This
  is an order of work, not a blocker: nothing is recorded with `tcw work edit --blocked-by`.

- **Platform code waits for a person.** Step 1 changes `leafpeek/platform/`. It is one commit of its own, holding nothing else, and the
  branch is not merged until the owner has reviewed that commit (design section 2; `docs/design.md` and CONTRIBUTING.md). The other
  steps build on it, so they are on the same branch and wait with it.
- **The home overlay item** (`2026-12-21-at-home-the`, branch `home-overlay`) changes `leafpeek/tools/overlay.py` too. Whichever of
  the two merges second joins both lists of notices in `Connected._draw` (step 6). Its step 8 waits for this item to merge.
- **The font-set item** (`2026-12-12-choose-the-font-set-at-run-time-…`, at spec): `B` is not built here (spec D2). The orchestrator
  posts on that item that `B` is `{"surface", "browser"}` with the rules of the spec's D2, that the host process must be updated
  before a server sends it (an older one stops on an unknown kind, `leafpeek/host/process.py:187`), and that its criterion 5 must
  drop "no `browser` gives `E`" (assumption A4).
- **The whole-screen item** (`2026-12-15-whole-screen-sharing-…`) closes with this one: its rule is steps 5 and 6, its criteria are
  this item's 12, 16 and 17 (assumption A3), with the fault it leaves (a window under the dock may not be found) written in Risks and
  `apps/overlay`'s gaps.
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

### 2. `surface` from the share page to the view's `share` (starts once faster-share is on main)

Written on `origin/faster-share` (`888b42b7`). Every line number in this step is that branch's; check each after merging main (see
"Before starting"). `browser_check.html` and `browser_check.py` are not in this step: they go with step 7.

Changes:

- `leafpeek/tools/browser_share.html`:
  - `getDisplayMedia` (`:245`) asks `{video: {displaySurface: "window", width: {max: 8192}, height: {max: 8192}}, audio: false}`.
  - A function `surfaceOf(track)` gives `String(track.getSettings().displaySurface || "")`.
  - The warning line: a new `<p id="kind" role="status" hidden></p>` under the buttons' paragraph (`:17-18`), and a function
    `kindShown(surface)` that hides it for `"window"` and otherwise shows the spec's D1 sentence for `"monitor"`, `"browser"` or
    anything else (A7). `end` (`:152-160`) hides it. Nothing else writes it, and nothing here writes `#status`, so `shown()`
    (`:163-172`) and every status text stay as they are.
  - The worker: `startWorker` (`:175`) adds `surface: surfaceOf(track)` to its start message (`:187-188`) and calls `kindShown`. The
    worker keeps `surface` beside `browser` (`:48`), takes it from the start message (`:138`), and takes `{surface}` messages in its
    `onmessage` (`:135-149`), tested with `"surface" in m` before the `m.visible` branch, since `""` is a value. Its `about` (`:115`)
    gains `surface`. The page's `started.onmessage` (`:200-209`) reads `surfaceOf(track)` at each message, which follows each send,
    and, when it differs from the last one told, posts `{surface}` to the worker and calls `kindShown`.
  - The page's own loop: the `about` made for each send (`:291-292`) gains `surface: surfaceOf(track)`, read at that send, and
    `kindShown` is called when it changes.
- `leafpeek/tools/browser_share.py`:
  - `"surface"` added to `ABOUT` (`:47-48`).
  - `log = logging.getLogger("leafpeek")` (the module logs nothing today).
  - `SharedInput` gains a `surface` property, `None` before the first picture, and `self._surface` beside `self._from` (`:402`).
    In `_follow`, beside `self._from = system` (`:489-490`) and before `submit`, it sets `self._surface = surface_of(about.get(
    "surface"))`. When the told value is none of `window`, `monitor` and `browser` and differs from the last one logged, it logs at
    info `the browser's share is %r; taken as unknown`, with the value cut to 40 letters (`None` when missing).
  - The class docstring (`:387-392`) gains one sentence on `surface`.
- `leafpeek/engine/inputs.py`: `SURFACES = ("window", "monitor", "browser")` and `surface_of(told) -> str`, beside `FrameInput`:
  `told` when it is one of `SURFACES`, else `"unknown"`. It logs nothing. `PushInput` does not change (`B` is not built).
- `leafpeek/host/host.py`: `Host.__init__` keeps `browser` and `frames`. `view()` (`:218-235`, the same on faster-share) gains
  `"share"`: `None` without `browser`; else `{"surface": surface_of(getattr(frames, "surface", None))}`. It logs nothing.
- `tools/check_share_page.py` (faster-share): in its made `getDisplayMedia` (`:66-75`), after `stream = canvas.captureStream(25)`,
  the video track's `getSettings` is wrapped to add `displaySurface: "window"`, as Chrome gives for a window. Its status checks
  (`:661`, `:673`, `:693`, `:761`, `:776`) are not changed.
- Tests:
  - `tests/test_browser_share.py` (faster-share's), beside `test_the_page_links_the_look` (`:321`), reading `browser_share.PAGE` as it
    does: criterion 1 for this page (`getSettings().displaySurface`; `surface` in the worker's `about` and the loop's; the worker's
    `"surface" in m`; `max: 8192` twice; the warning written only to `#kind`, never to `statusText`).
  - `tests/test_browser_share.py`, after `test_the_reader_says_which_system_each_picture_comes_from` (`:1247`) and in its manner
    (`share.put`, `within(frames)`): `frames.surface` is set before the picture reaches `next()`, for `window`, `monitor`, `browser`,
    `application`, no `surface`, `application` again, then `window`; caplog holds the "taken as unknown" line once for
    `application` and once for `None`, and nothing for the repeat.
  - `tests/test_browser_share.py`, after `test_the_app_reads_the_share_s_pictures_as_a_browser_s` (`:354`), through
    `browser_app.host_for`: criterion 2's views (`share` follows `surface`, waited for with `until`).
  - `tests/test_host.py`: criterion 3 (a `Host` without `browser` on an input whose `surface` is `"window"` gives `share` `null`);
    a `Host(browser=True)` on an input with no `surface` attribute gives `unknown`; `surface_of`'s table; and `Host.view()` logs
    nothing for an `application` surface (caplog).
  - `tests/test_host_process.py`: criterion 4, with the existing `Running` helper (`:42`): `--browser` gives `share`
    `{"surface": "unknown"}` in the first `V`; without it, `null`.
- By hand, once: `.venv/bin/python tools/check_share_page.py` passes all its checks (it runs a separate headless Chrome on a made
  video; no game, no screen).

Done when: those files pass, each new test seen failing first; `check-rules` exits 0; `tools/check_share_page.py` passes.

### 3. (Removed after review round 1)

The `B` message is not built in this part (spec D2): its shape is written in the spec and in `docs/design.md` 12.5 (step 9). The
number is kept so that references to steps 4 to 9 do not change.

### 4. The placement, in `leafpeek/overlay.py`

Changes:

- `leafpeek/overlay.py`:
  - Constants `ALL`, `NO_SHAPES`, `DOCK` (what is drawn), the six notice texts of the spec's D5 table, and `TOLERANCE = 2`.
  - `@dataclass(frozen=True) class Placement`: `shown: GameWindow` (the window the canvas covers, with the picture's size as
    `drawing`), `drawing: str`, `inside: tuple[float, float, float, float] | None`, `notice: str | None`.
  - `def matches(picture, frame, scale) -> bool` and `def shrunk(picture, frame, scale) -> bool`, by the spec's D5 rules.
  - `def place(window, picture, share, scale) -> Placement`: the spec's D5 table, row by row. A `share` that is not a mapping, or a
    `surface` that is not one of the four, counts as `unknown`. `inside` is set only in the matched `window` row, from the window
    and the scale as the spec's D5 says ((screen − frame) × scale and screen size × scale, rounded, kept inside the picture), never
    from the picture's proportions.
  - `Overlay.__init__` gains `share: Callable[[], Any] = lambda: None`. `step` calls `place(self._window, self._picture(),
    self._share(), self._windows.backing_scale(...))` only when a picture size is given (the scale is asked only for a `window`
    share), keeps the result as `self.placement`, and shows `placement.shown`. Without a picture, `self.placement` is
    `Placement(self._window, ALL, None, None)`, as today.
- `tests/test_overlay.py`: `place` alone, for every row and the numbers of criteria 7 to 10 and 13 (the shown window's `screen` and
  `drawing`, `inside` (0, 56, 2732, 1536) for criterion 7 with a 2732 x 1592 picture and the same `inside` with 2734 x 1590, the
  notice); criterion 15 (no picture); and through `Overlay.step` with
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
    are keyed by `inside`'s size instead of the picture's (`:366`); that size is already whole and the same for every share of one
    window (step 4).
  - Plugin `game_shapes` are not moved, and are still given the whole picture, `self._picture` (`:384`), so their labels are kept
    inside the whole picture, not inside a picture of `inside`'s size. Only the layout's own picture size changes with `inside`.
- New `tests/test_share_drawing.py` (with the fake canvas, a fake measure and made-up views, as `tests/test_overlay.py` and
  `tests/test_ui_parts_host.py` make them):
  - criterion 12 at `Screen` level: for `DOCK`, the dock's buttons are the grip, Settings and Hide; no chip; the notice under the
    dock; no card; no plugin shape.
  - criterion 16: the shapes for `DOCK` are equal (place and size) across five views: no `areas`; an area over the dock's place; a
    `minimap_right` of 400; a plugin whose panel is empty in one view and full in the next; a plugin with shapes on the game. And a
    sixth pair: a plugin's `problem` set in one view and `None` in the next gives the same dock shapes (the grip, Settings and Hide,
    place and size), and differs only in the notice block's shapes.
  - criterion 11 at `Screen` level: `NO_SHAPES` draws the cards and chips and no plugin shape.
  - criterion 7's dock: with `inside` (0, 56, 2732, 1536) and the view's `scale` 2, the dock's top is at picture y 68; a plugin box
    at (100, 156) stays at (100, 156).
  - criterion 7's label: in a 2732 x 1592 picture with `inside` (0, 56, 2732, 1536), a plugin `Label` at (2600, 1560) gives the same
    shape as with `inside` `None`; seen failing first by giving `game_shapes` `inside`'s size, which moves it up.
  - criterion 17: with `drawing` `ALL` and `inside` `None`, the shapes equal those of a call without the new arguments for the same
    views; `tests/test_overlay_layout.py` passes unedited.

Done when: the new file, `tests/test_overlay.py`, `tests/test_overlay_layout.py`, `tests/test_ui_parts_host.py` and `tests/test_run.py`
pass, each new test seen failing first.

### 6. `leafpeek overlay` uses the placement

Changes:

- `leafpeek/tools/overlay.py`:
  - **One copy of the view per step** (spec D7). `Connected` gains `self._stepped: dict | None = None`. Its `picture` function
    (`:35`) becomes a method `_picture()` that sets `self._stepped = self._view` (one read of the attribute that `read` replaces,
    `:48-49`) and returns `self._stepped["picture"] if self._stepped else None`. `Overlay.step` calls `picture` first in every step
    that draws (`leafpeek/overlay.py:327`), so this is the step's one read. `share` and `_draw` read only `self._stepped`.
  - `Connected` passes `share=lambda: self._stepped.get("share") if self._stepped else None` to `Overlay`.
  - `_draw` (`:42-43`) reads `placement = self.overlay.placement` and returns `self._screen.shapes(self._stepped,
    notices=[(placement.notice, "warning")] if placement.notice else [], drawing=placement.drawing, inside=placement.inside)` when
    `self._stepped`, else `[]`.
- Tests in `tests/test_overlay.py` (or a new section of `tests/test_share_drawing.py`), through `Connected` with
  `replace(fake_platform(FakeGame()), overlay=…)` as `tests/test_host.py:255` does, and a fake window finder with frame and scale:
  criteria 7 (the plugin box at screen (100, 178); the dock's top at screen y 134), 8, 9 (each mismatch: no plugin shape, a card, the
  notice), 10, 11, 12 (each of `monitor`, `unknown`, `"later"`), and 14 (a view with no `share` key draws as before:
  `tests/test_settings_window_tools.py` and `tests/test_host.py` unchanged).
- Criterion 20: the fake window finder's `backing_scale`, which `step` asks after reading the picture and before drawing, replaces
  `Connected._view` with a second view (another picture size and `share` `monitor`) the first time it is asked. That step's
  placement and shapes are the first view's (a matched `window`: plugin shapes drawn); the next step's are the second's (the dock
  only). No thread and no wait: the replacement is made by the test's own fake.

Done when: those files pass, each new test seen failing first.

### 7. `leafpeek browser-check` records the frame and where the drawing area lies

Changes:

- `leafpeek/tools/browser_check.html` (not changed by faster-share): `getDisplayMedia` (`:86`) asks `{displaySurface: "window", width:
  {max: 8192}, height: {max: 8192}}`, and each picture's `about` (`:116-122`) gains `surface: String(track.getSettings().
  displaySurface || "")`, read at that picture.
- `leafpeek/tools/browser_check.py`:
  - `"surface"` added to its `ABOUT` (`:34`), so it is kept with each reading. With `--shared`, the surface arrives once step 2 has
    added it to the share's `ABOUT`; until then the reading has none and the summary says "Share: not told".
  - At start, when `platform.current()` has a window finder, it finds the game's window once and again for each kept picture
    (`refresh`), and asks `backing_scale`.
  - For each kept picture it adds to the reading: `surface`; `frame`, `drawing_area` (the window's `screen`), `scale`,
    `expected` (frame size × scale), `matches` (`leafpeek.overlay.matches`), `expected_place` ((screen − frame) × scale).
  - It takes one picture of the drawing area with the platform's `FrameSource` (`grab(window, timeout=2)`), scales it by the backing
    scale with nearest neighbour when the scale is a whole number, and finds it in the browser's picture with
    `cv2.matchTemplate(…, cv2.TM_SQDIFF_NORMED)`; it records `found_place` and the mean difference there. It looks for no
    difference box (spec D8).
  - Anything it cannot do is one recorded reason (`"the game's window is not on this computer"`, `"LeafPeek's own picture could not
    be taken: …"`, `"the scale is not a whole number"`), never an error that stops the check.
  - `summary` gains two lines: "Share: window; picture 1382 × 807; frame 1382 × 807 at (100, 50), scale 1: matches" and "Drawing area
    expected at (1, 31), found at (1, 31) (difference 0.004)".
- `tests/test_browser_check.py`: criterion 18, with a fake platform (`tests/fakes.py`) whose window has a frame and whose frame source
  gives a made drawing area; the browser picture is that drawing area placed at (1, 31) in a larger made picture. And criterion 1
  for `browser_check.html`'s text (`getSettings().displaySurface`, `surface` in `about`, `max: 8192` twice).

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
    3. Change the game's window to another size in the game's own settings, keep sharing (do not share again), and do step 2 again.
    4. Put the game in its own full screen, still without sharing again, and do step 2 again.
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
  the cards" for those), and what it does not end (a window under the dock or its notices may not be found); the game's part of
  the picture (the dock never on the title bar). 12.5: `B`'s shape as the spec's D2 gives it, marked "decided, not built", with
  "update the host process before a server sends `B`". Section 19: a dated line for review round 1 (the dock-only rule's remaining
  fault; `B` not built).
- `docs/displays.md` — **[Public-Display-API]** fires. "The view and the messages": `share`, its four values and `null`. "A host in a
  process of its own": beside `--browser`, that `share` is `unknown` (no message tells it yet; `B` is not in the table, as it is not
  built). "Checking a browser's pictures": the new summary lines. "The overlay for a host somewhere else": a window share is placed
  on the frame; other shares and their notices; and what `Overlay(share=…)` expects: a function, called once a step after
  `picture`, that gives the view's `share` (`None`, or a mapping with `surface`), and that without it the overlay draws as before.
- `examples/web_page.py` — **[Public-Display-API]**: checked; it uses nothing that changed (no edit expected; it must still run).
- `README.md` — **[Public-CLI-API]**: `browser-check`'s line (`:291`) gains "and whether a window share lines up with the game".
  **[Public-Engine-API]**: the line on `leafpeek.Overlay` (`:399`) gains one sentence: given `picture` and `share` (the view's
  `share`), it places a browser's window share on the game window's frame, linking `docs/displays.md`'s overlay section.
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
  `frame/shared-surface` (Vocabulary, parent `leafpeek.taxonomy/frame`); the four capabilities of `capabilities.yaml`, each
  description changed as the spec's "Capability changes" says. `apps/overlay`'s gaps gain two sentences: "With a whole screen
  shared, only the dock is shown, and a game window that opens under the dock or its notices may not be found." and "On Windows, a
  browser's window share is placed on the window's frame without that being measured against Chrome's picture yet" (the second
  until D10).

Done when: `tcw -C <worktree> validate` reports 0 errors and the full suite (`.venv/bin/python tools/test.py`) passes (criterion 19).

## Verification

What the tests cannot check:

- **The Mac, with Chrome** (owner's QA, batched at the end): the QA plan's scenarios 1 to 8. Scenario 1 confirms the frame is what
  Chrome pictures on the Mac (2026-12-08 says so for one window size) and that the dock sits below the title bar. Scenario 8 is
  D10's measurement 5 on the Mac: after a size change without sharing again, `browser-check` says `matches` (to learn; if not, it
  is written down and a follow-up decides the notice).
- **Windows (D10)**, by the Windows session with the task of step 8, once the branch is on the PC:
  1. size: `matches` for both window sizes; 2. full screen: `matches`; 3. `found_place` equals `expected_place` within 1 pixel;
  4. `surface` is `window` for the task's steps 2 to 4 and `monitor` for its step 5; 5. a size change during the share: the task's
  steps 3 and 4 are made without sharing again, so `matches` there also says Chrome followed the new size.
- **Not measured, a risk (spec, Risks):** whether asking for `max: 8192` slows faster-share's pace on a 5K screen. It is measured on
  a 5K screen, pictures a second with and without the largest size asked, before part C brings the share to players; it is not
  guessed here.
  The commands are in the spec's D10. The summary lines go in this item's QA notes and `docs/compatibility.md`; the pictures stay on
  the PC and are deleted after the numbers are copied (they show players). If 1 or 3 fails, a follow-up item changes the frame read
  on Windows (parent, "If the Windows check fails"); this item still completes, since a mismatch draws nothing and says so.
- **The live platform check** of step 1 (`LEAFPEEK_LIVE=1 .venv/bin/pytest tests/platform_contract`) runs only when the owner says
  the game is open, on each computer.
- **The platform commit's review** by the owner, before the merge.

## Changes after review round 1

The review of `ab57bf70` ended NOT DONE; the orchestrator's decisions on it (2026-12-21) are carried out here, one line each.

- Step 2 is written on `origin/faster-share`'s code with its line numbers, and starts only once faster-share is on main; the other
  steps do not wait (Before starting, step 2).
- The page's "not a window" warning is its own element, `#kind`, never the status line (step 2).
- `tools/check_share_page.py`'s made share answers `displaySurface: "window"`; its status checks are unchanged and it is run once
  (step 2).
- The remaining fault of the dock-only rule is written in `docs/design.md` and `apps/overlay`'s gaps (Before starting, step 9).
- Criterion 16's test gains a notice that comes and goes (step 5).
- `game_shapes` keeps the whole picture, with a test of a label near the bottom-right corner (step 5).
- `B` is not built: step 3 is removed, `PushInput` does not change, criterion 4 is tested in step 2, and `B`'s shape and the order
  of updating go in `docs/design.md` 12.5 only (Before starting, steps 2, 3 and 9).
- `browser-check`'s difference box and Windows measurement 4 are dropped (step 7, Verification).
- Criterion 17's wording matches step 5's test (no change to the step).
- `Connected` takes one copy of the view per step, with a test (step 6).
- The "taken as unknown" log line is in `SharedInput`, not in `Host.view()` (step 2).
- The surface is read with every picture, in the page's loop and through the worker (step 2).
- `inside` is worked out from the window and the scale, so the saved places' key does not change by a pixel between shares
  (steps 4 and 5).
- `README.md` and `docs/displays.md` say what `Overlay(share=…)` expects (step 9).
- The effect of `max: 8192` on the pace on a 5K screen is a risk to measure (Verification).
- A size change of the game's window during a share is measured on Windows (the task's steps 3 and 4 say not to share again) and
  on the Mac (QA scenario 8) (step 8, Verification).
- `browser_check.html` and `browser_check.py`'s `ABOUT` move from step 2 to step 7, so that step 7 does not wait for faster-share
  (steps 2 and 7).
