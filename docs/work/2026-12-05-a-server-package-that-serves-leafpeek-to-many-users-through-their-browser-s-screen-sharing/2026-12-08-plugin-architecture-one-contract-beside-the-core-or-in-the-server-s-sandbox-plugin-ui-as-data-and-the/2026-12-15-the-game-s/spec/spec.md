# Spec: the view says what a browser shared, and the overlay places a window share on the game window's whole frame

Part A of the plugin-architecture item. Written unattended on 2026-12-21 on the code of `db58dd19`. It builds the parent's design
("Where the game sits in the picture"; "Criteria the parts must meet", A), with the four needs of the home overlay item, the rule
of the whole-screen item, and the `B` message shared with the font-set item. Every choice made here without the owner is listed in
"Assumptions for the owner to confirm", near the end.

Revised on 2026-12-21 after review round 1 (see "Changes after review round 1", at the end). The share page and `SharedInput` are
specified on the code of `origin/faster-share` (`888b42b7`), the item that rewrites them and merges first; line numbers marked
"faster-share" are that branch's. Every other line number is this branch's.

## Capability changes

| Capability | Change |
|---|---|
| `apps/overlay` | changed: lines its drawings up with a browser's share of the game's window, windowed or in full screen; for a share it cannot place it shows a warning and no drawings on the game, and for a whole screen or an unknown share only the dock. Its gaps gain: with a whole screen shared, a game window that opens under the dock or its notices may not be found (D7); and on Windows, the frame is not yet measured against Chrome's picture (D10) |
| `apps/displays` | changed: the view's `share` says what a browser shared (`window`, `monitor`, `browser` or `unknown`), and `null` for LeafPeek's own capture |
| `tools/browser-share` | changed: the share page sends what the browser actually shared, with every picture, and says on the page, in a line of its own, when it is not a window |
| `tools/browser-check` | changed: it records what was shared, and on the game's computer the picture's size beside the game window's frame and where the drawing area sits in it |
| Taxonomy | new `frame/shared-surface`: what a browser's share shows (a window, a whole screen or a tab) |

`host/process` does not change: the `B` message is only given its shape here (D2), and is built with the LeafPeek server.

## Problem

1. **Drawings sit below what they mark.** `Overlay.step` stretches the picture over the game's drawing area
   (`leafpeek/overlay.py:327`, `replace(self._window, drawing=Size(*size))`). Chrome's picture of a window includes the title bar
   (2732 x 1592 for a 2732 x 1536 game, the parent's test of 2026-12-08), so every drawing lands about 28 points too low and is
   squeezed. `leafpeek overlay` is the only caller that passes a picture size (`leafpeek/tools/overlay.py:35`).
2. **Nothing says what was shared.** The share page asks for a window (`leafpeek/tools/browser_share.html:226`; faster-share `:245`)
   and never sends what it got. A whole screen, a tab and a window all reach the host the same way, and the view has no field for it
   (`leafpeek/host/host.py:226-233`).
3. **The overlay does not know the window's whole frame.** `GameWindow` has only the drawing area (`screen`) and the drawing size
   (`leafpeek/platform/base.py:37-48`). The system gives the whole frame, but it is dropped: on the Mac `kCGWindowBounds` before the
   title bar is taken off (`leafpeek/platform/mac/windows.py:46-55`), on Windows `Seen.frame`, the visible frame from
   `DWMWA_EXTENDED_FRAME_BOUNDS` (`leafpeek/platform/win/windows.py:112-113`), which `window_from` leaves out (`:68-71`).
4. **A whole-screen share makes cards move without end.** The picture then holds LeafPeek's own drawing, so a card hides a window,
   the window is lost, the card moves back, and so on; and a window that opens under a card is never found. Measured in the
   whole-screen item's spec ("Problem"). That item's advice is that this part draws only the dock for such a share.
5. **The dock would sit on the title bar.** Even placed on the frame, `Screen` lays out its dock at 6 interface pixels from the
   picture's top (`leafpeek/host/overlay_layout.py:34,1231`). In a window share the picture's top rows are the title bar. The parent's
   spec does not cover this case; it only keeps today's toolbar off the frame in the warning case.

## Goals

1. A browser's share of the game's window is drawn on, lined up, on the Mac and on Windows, windowed and in full screen.
2. Nothing guesses the game's place from the picture's size; the size is only checked against the frame.
3. Any other share says what to share instead, and draws nothing on the game.
4. A whole-screen or unknown share draws nothing that depends on which game windows are read, so nothing moves back and forth. (A
   window that opens under the dock or its notices may still not be found: D7.)
5. `browser-app`'s view says what was shared, and `host-process`'s view has the same field, so the home overlay and the server use
   one shape. The `B` message that will tell `host-process` is given its shape, not built (D2).
6. Windows' frame is measured against Chrome's picture before it is trusted, with the measurement written down.

## Non-goals

- Connecting the overlay to `browser-app` (the home overlay item) or to a server (part C).
- The Mac window list's title-bar guess for LeafPeek's own capture: the separate item
  `2026-12-15-the-mac-s-window-list-tells-a-full-screen-game-window-from-one-with-a-title-bar`.
- Accepting a whole-screen share of a full-screen game, or a share Chrome shrinks (parent: for later).
- Building `B` (D2), either half: nothing sends it until the LeafPeek server exists, and the font-set item builds its use of
  `browser` (`PushInput.pictures_from`) with the server. This part only fixes the message's shape.
- Showing `share` on the web app's pages. The view carries it; a page that wants it is its own item.
- Any reader change, or reading anything new of the game (design section 2).
- Keeping the overlay out of screen pictures by asking the system (the whole-screen item's way 8).

## Design

### D1. The share page sends what it got

The faster-share item rewrites how the page sends its pictures (a worker, a pace set by the reader) and merges first, so this is
specified on its page. Lines are faster-share's `leafpeek/tools/browser_share.html` and `browser_share.py`.

- `browser_share.html` asks `getDisplayMedia` (`:245`) for `{displaySurface: "window", width: {max: 8192}, height: {max: 8192}}`,
  so Chrome's default largest size cannot shrink a Retina full-screen share (parent). Whether this changes faster-share's pace on
  a 5K screen is not known (Risks).
- **Read with every picture.** The page reads `track.getSettings().displaySurface` (as text, `""` when missing) for each picture it
  sends, and adds it to that picture's `X-About` as `surface`, as it adds `browser`:
  - in the page's own loop, in the `about` made for each send (`:291-292`), new pictures and pictures sent again alike;
  - in the worker, which has no track: the page gives it the surface when it starts it (beside `browser`, `:187-188`), reads it again
    each time the worker reports a send (`started.onmessage`, `:200-209`), and tells the worker when it differs, as it tells
    `visible` (`:212`; taken by the worker at `:141-142`). The worker adds it to each picture's `about` (`:115-116`). The worker's
    value is so at most one picture behind a change.
  - It costs one call a picture, and it covers a share whose kind changes during the share, which is not ruled out.
- `ABOUT` in `browser_share.py` (`:47-48`) gains `"surface"`, so the share passes it on like `browser` (cut to 200 letters, `:163`).
- **The warning on the page has an element of its own**, a line under the buttons (`:17-18`), not the status line: `shown()`
  (`:163-172`) rewrites the status line with every picture. When the surface is not `window`, the line says: "You shared a whole
  screen. LeafPeek draws nothing on the game until you share the game's window." (a tab: "a tab"; anything else: "something LeafPeek
  cannot tell"). It is hidden when the surface is `window` and when sharing ends (`end`, `:152-160`). **(Assumption A7.)**
- The status line's texts do not change, so `tools/check_share_page.py`'s checks of them (faster-share `:661`, `:673`, `:693`,
  `:761`, `:776`) keep working. Its made share (`:66-75`) answers `getSettings()` with `displaySurface: "window"`, as Chrome does for
  a window, so the page it checks sends `window` and shows no warning line.
- `browser_check.html` (not changed by faster-share; `:86`, `:116-122`) asks the same, and sends `surface` read with each picture;
  `browser_check.py`'s `ABOUT` (`:34`) gains `"surface"`, so `browser-check` records it. This goes with D8, not with the share page.

### D2. The `B` message of `host-process`: its shape only, shared with the font-set item

**Not built in this part.** Nothing sends `B` until the LeafPeek server exists, and the font-set item builds its half with the
server. This part fixes the message's shape, here and in `docs/design.md` 12.5 (D9), so that the two items build one message.

The server's share page will tell the host process about the share. One message carries everything the page says about it:

| Kind | Way | Content |
|---|---|---|
| `B` | in | `{"surface": …, "browser": …}`: what the browser says about the share the next pictures come from |

- **`surface`** (this part): the page's `displaySurface`, sent as the browser gave it. The host decides what it means (D3).
- **`browser`** (the font-set item, D2 of its spec): the text the page makes, such as "Google Chrome 159 on Win32".
- **When it is sent:** before the first picture of each share, and again whenever anything in it changes.
- **Each `B` replaces the last whole.** A field left out means "not told": `surface` then counts as `unknown`, and `browser` as no
  system. So a newer share from an older page never keeps an older share's values.
- **`E` only when the content is not a JSON object.** No field is required, since either item may land first and send only its
  own. A field's value that is not what it expects is handled by that field: for `surface`, `unknown` with a log line (D3).
- **Keys neither item knows, inside `B`, are ignored**, so either item can add a field first.
- **Only one order of updating is safe: the host process first, the server second.** A host process that does not know `B` stops
  on it: `handle` raises `Broken` for a message of an unknown kind (`leafpeek/host/process.py:187`). So a server may send `B` only to
  a host process that takes it.
- **Where it is logged:** the handler, when built, sets the frames input's surface and logs a value it takes as `unknown` there, as
  `SharedInput` does (D3).
- **This changes one line of the font-set item's spec:** its criterion 5 answers "no `browser`" with `E`. With `B` shared, a `B`
  without `browser` is accepted and means no system; a `browser` of another type stays that item's to decide. **(Assumption A4;
  the font-set item's spec is to be amended when it is planned.)**
- Until `B` is built, `host-process --browser` gives `share` `{"surface": "unknown"}` (D3), and without `--browser`, `null`.
- On the `browser-share` route, `surface` travels in each picture's `X-About` (D1), where `browser` already travels; no `B` is
  needed there.

### D3. The view's `share`

- `Host.view()` gains `"share"`:
  - `null` when the host was not made with `browser=True` (LeafPeek's own capture, a recording, pushed pictures);
  - otherwise `{"surface": S}`, where S is `window`, `monitor` or `browser` when the share said exactly that, and `unknown` for
    anything else: missing, `null`, not text, or a value such as `application`.
- **The mapping** is one function, `surface_of(told)`, in `leafpeek/engine/inputs.py` beside `FrameInput`, which both the host and
  `SharedInput` already import: `window`, `monitor` or `browser` for exactly those texts, `unknown` for anything else. It logs
  nothing.
- **Where the host learns it:** the frames input's `surface` attribute, when it has one (`getattr(frames, "surface", None)`).
  `SharedInput` sets it from each picture's `X-About` before handing the picture on, beside `self._from` (faster-share
  `browser_share.py:489-490`). `PushInput` gains nothing in this part, since `B` is not built (D2): `host-process --browser`'s
  view says `unknown`.
- **Log line, where the value is set:** `SharedInput`, when the told value is none of the three and differs from the last one it
  logged, logs once to the core's log, for example `the browser's share is 'application'; taken as unknown` (the value cut to 40
  letters; a missing value is logged as `None`). Not in `Host.view()`, which is called from several threads (the web page's
  server and the host process's views among them). The `B` handler, when built, logs the same way (D2). The value comes from the browser, not the
  game, so it holds no player's data.
- `share` is about the newest picture handed to the engine. A view may for one moment show the new share's kind with the last
  share's picture; both change only when what is shared changes.
- This is the home overlay's first need: `browser-app`'s host is `Host(SharedInput(...), browser=True)`
  (`leafpeek/tools/browser_app.py:46`), so its view says `share` with no change to `browser_app.py`.

### D4. `GameWindow.frame` (platform code, reviewed by a person)

- `GameWindow` gains `frame: Rect | None = None`: the window's whole place, title bar and borders that are drawn included, in the
  same screen units as `screen`. `None` when the system did not say; then a window share does not match (D5).
- **Mac:** `window_from_info` sets it to `kCGWindowBounds` as given (`leafpeek/platform/mac/windows.py:47-48`), in points. In full
  screen it is the screen, as the drawing area's source already is.
- **Windows:** `window_from` sets it to `Seen.frame` (`DWMWA_EXTENDED_FRAME_BOUNDS`, physical pixels, without the invisible resize
  border). `refreshed` keeps the last frame while minimised, as it keeps the rest (`:74-82`).
- `WindowFinder.backing_scale` is unchanged: 2 on a Retina screen (`mac/windows.py:144-158`), 1 on Windows (`win/windows.py:168-169`).
- Every other maker of `GameWindow` (`leafpeek/frames/replay.py:27`, `leafpeek/engine/inputs.py`, tests) keeps working: the field
  has a default. Recordings do not store it.
- Evidence on Windows: LeafPeek's own capture already refuses a picture that is not the frame's size
  (`leafpeek/platform/win/capture.py:52-57`, `size_problem`) and cuts the drawing area out at `inside − frame`
  (`:35-38`, `drawing_offset`). So Windows' own window capture pictures exactly this frame. Chrome is believed to use the same
  capture for a window; that is what D10 measures. **(Assumption A5.)**

### D5. The placement, in the overlay

The overlay decides where the picture lies, in `leafpeek/overlay.py`, from four facts: the game window (its `screen` and `frame`),
the picture's size (`view["picture"]`), the view's `share`, and `backing_scale`. One function gives a **placement**: the window the
canvas covers and the picture size it maps onto it, what is drawn, where the game's drawing area lies in the picture, and the
notice. `Overlay` takes `share` as it takes `picture` today (a function), works the placement out in `step` before it makes the
shapes, and keeps it as `Overlay.placement`, which the drawing function reads. This is the home overlay's third need.

| The view's `share` | Canvas covers | Drawn | Notice |
|---|---|---|---|
| no picture yet (any `share`) | as today | as today | none of its own |
| `null`, or the key missing (an older host) | the drawing area, with the picture's size (today's mapping) | everything | none |
| `window`, the picture matches the frame | **the frame**, with the picture's size | everything; the dock, notices and cards inside the game's part of the picture (D6) | none |
| `window`, both sides short by the same factor | the drawing area, with the picture's size | cards, no plugin shapes | "The browser is shrinking the share; make the game's window smaller" |
| `window`, the frame or the scale unknown | the same | cards, no plugin shapes | "LeafPeek cannot measure the game's window, so it draws nothing on the game" **(A6)** |
| `window`, any other picture | the same | cards, no plugin shapes | "This share is not the game's window" |
| `browser` (a tab) | the same | cards, no plugin shapes | "Share the game's window, not a tab" |
| `monitor` (a whole screen) | the same | **the dock only** (D7) | "Share the game's window, not the whole screen" |
| `unknown`, or a value this overlay does not know | the same | **the dock only** (D7) | "LeafPeek cannot tell what the browser is sharing; share the game's window in Chrome" |

- **The picture matches the frame** when |picture width − frame width × scale| ≤ 2 and |picture height − frame height × scale| ≤ 2,
  each side on its own, with `scale` from `backing_scale(window)`. The parent's reasons hold: a border all round, or a title bar
  left out, is many pixels out on some side.
- **Both sides short by the same factor:** with k = picture width ÷ (frame width × scale), k < 1 and |picture height − frame height ×
  scale × k| ≤ 2. It is refused, as the parent says, with its own notice.
- **On the frame**, a picture point (x, y) is at frame x + x × frame width ÷ picture width, and the same for y. The canvas scale is
  frame width ÷ picture width (`canvas_scale`, `leafpeek/platform/base.py:143-146`), so nothing in either canvas changes: both
  cover `window.screen` (`leafpeek/platform/mac/overlay.py:406-409`, `leafpeek/platform/win/overlay.py:464-466`), and the overlay
  hands them a window whose `screen` is the frame.
- **The game's part of the picture** (for D6): the drawing area's place in the frame, times the scale: x = (screen x − frame x) ×
  scale, y likewise, width = screen width × scale, height = screen height × scale, each rounded to a whole pixel and kept inside the
  picture. It is worked out from the window and the scale, not from the picture's size, so it is the same for every share of the
  same window: a picture a pixel or two larger or smaller (within the match's tolerance) does not change it, and the places the
  player dragged things to, saved per its size (D6), are not split between two sizes. It differs from the picture's own proportions
  by at most the tolerance, 2 pixels, which moves only LeafPeek's own dock and cards.
- **In the warning rows** the canvas covers the drawing area as today, as the parent says, so nothing can sit on the title bar.
  There the picture's own coordinates are only a canvas for the dock and cards: nothing is drawn on the game.
- `Overlay.pointer()` maps through the window the canvas covers, as now, so it gives picture points in every row.
- `leafpeek run --overlay` passes no picture and no `share` (`leafpeek/tools/run.py:119`): the `null` row, unchanged.
- **Sweep, repository-wide:** `Overlay(` is made in two places only, `leafpeek/tools/overlay.py:35` and `leafpeek/tools/run.py:119`;
  the picture is stretched over the drawing area in one place only, `leafpeek/overlay.py:327`; nothing else in `leafpeek/` guesses a
  title bar from a size except `leafpeek/platform/mac/windows.py:37-41` (the separate item). The web app draws areas over the picture
  itself, not over the game, so it is not affected.

### D6. The game's part of the picture: where `Screen` lays out its own things

- `Screen.shapes` gains `inside`: the game's part of the picture as a rectangle in picture pixels, or `None` for the whole picture
  (today).
- With `inside`, `Screen` lays out its dock, notices, cards and settings window in a picture of `inside`'s size. It moves the
  view's `areas`, `status_bar` and `minimap_right` into that rectangle's own coordinates for the layout, and moves every shape it
  lays out back by `inside`'s corner. The pointer is moved into it the same way.
- Plugins' shapes on the game are not moved: they are in picture pixels, as the host read them. They are still kept inside the
  **whole picture**, as today (`game_shapes` is given `self._picture`, `leafpeek/host/screen.py:384`), never inside `inside`: a
  label near the picture's bottom or right edge stays where the plugin put it.
- Where the player dragged things is kept per size of `inside` (today: per size of the picture, `leafpeek/host/screen.py:366`).
  That size does not change between shares of the same window (D5).
- With the Mac's test numbers (frame 1366 x 796 at (50, 100), drawing area at (50, 128), picture 2732 x 1592), `inside` is (0, 56,
  2732, 1536) and the dock's top is 6 points below the game's top, not on the title bar.
- On the Mac, a full-screen game that the title-bar guess misreads (D4's separate item) gives an `inside` 20 rows lower than the
  game's top. The dock then sits 20 rows lower; plugin shapes are still in the right place, since they use the frame alone.

### D7. What each rule draws, in `Screen`

`Screen.shapes(view, notices=…, drawing=…, inside=…)`. `drawing` is one of three values:

- **Everything** (today).
- **No plugin shapes:** the dock with its chips, the notices and the cards, and no plugin shapes on the game.
- **The dock only:** LeafPeek's mark (the grip), Settings and Hide; no chips, no cards, no plugin shapes. It stands where the player
  dragged it, or at its place for no minimap (182, 6 interface pixels), and takes no account of `areas` or `minimap_right`. The
  notices stand under it. Hide and the settings window work as today.

The dock-only rule is the whole-screen item's advice ("Advice: way 3"), taken in here as that item asks:

- A chip comes and goes with its plugin's card (`leafpeek/host/screen.py:407-429`), so with chips the dock's width would still follow
  what is read. Without them, the dock's place and size do not depend on which windows are found, so nothing moves back and forth.
- **What it does not end:** the dock and the notices under it can still cover a window's title, so a game window that opens under
  them may not be found. The whole-screen item measured this with a dock that still followed the areas: 4 of up to 300 made-up
  places left a window never found (its spec, "Advice", `:157`). The dock that stands still was not measured. This is accepted,
  and is in Risks and in `apps/overlay`'s gaps.
- **A notice that comes and goes** (a plugin's problem, which the dock-only rule still shows) changes the notice block under the
  dock, not the dock's place or size. That is accepted: a notice does not follow which game windows are found.
- `unknown` is treated like `monitor`, because it may be one. A tab and a non-matching window keep their cards: the overlay is not
  in those pictures. For a window share this holds by construction: the overlay is a window of its own, and a window share pictures
  only the game's window. For a tab, the picture is a page of Chrome.
- It changes the parent's decision, which kept the cards for every warning row. **(Assumption A1, for the owner to confirm.)**

The warning goes in the dock's notice stack as a `warning` notice, through `Screen.shapes(view, notices=…)`, as the comment of
2026-12-15 asks now that the layout child has landed. This is the home overlay's third need. `Connected` (`leafpeek/tools/overlay.py`)
passes `share` to `Overlay` and the placement's `drawing`, `inside` and notice to `Screen.shapes`. The home overlay's own notices
(its D5) are added to the same list when both have landed.

**One copy of the view per step.** `Connected.read` replaces `self._view` on its own thread (`leafpeek/tools/overlay.py:48-49`),
and today `Overlay.step` reads it through `picture` (`:35`) and again through `_draw` (`:42-43`). With `share` it would be read a
third time, so a step could place one view's picture with another view's share. `Connected` takes one copy of the view at the
start of each step (when `Overlay.step` asks for the picture, its first read) and gives `picture`, `share` and `_draw` that copy.

### D8. `leafpeek browser-check` records the frame

For the owner's check on Windows (parent, "If the Windows check fails"), and the Mac's QA:

- It prints and keeps, with each kept picture's reading: the `surface`; and when the game's window is on this computer
  (`platform.current().windows.find_game_window()`), its frame, its drawing area's place within the frame, the backing scale,
  the expected picture size (frame × scale), and whether the picture matches, by the overlay's own function (D5).
- **Where the drawing area really lies in the shared picture:** it takes one picture of the drawing area with LeafPeek's own capture
  (the platform's `FrameSource`, the same read-only capture `leafpeek run` uses), scales it by the backing scale when that is a whole
  number (nearest neighbour), and finds where it lies in the browser's picture by matching (OpenCV's `matchTemplate`, squared
  difference). It records that place, the expected place (drawing area − frame, times the scale) and the match's mean difference.
- It looks for no difference box: the overlay is a window of its own, outside a window share's picture by construction (D7).
- When the game's window is not on this computer, or its own capture fails, it says why in one line and records the rest.
- The summary's lines give these numbers; the pictures stay in `browser-check/` in the data folder as now (they show players).

### D9. Documents

- `docs/design.md` 12.8: "planned, not built" becomes built; the placement table's rows; the dock-only rule and what it does not end
  (D7); the game's part of the picture; section 19's dated line for review round 1. 12.5: `B`'s shape (D2), marked as decided and
  not built, with the order of updating (host process first).
- `docs/displays.md`: the view's `share` in "The view and the messages"; beside `--browser`, that its `share` is `unknown` (no `B`
  yet, so `B` is not in the table of messages); the `browser-check` printout; `leafpeek overlay` placing a window share; and what
  `Overlay(share=…)` expects (a function giving the view's `share`, or `None`), beside `picture`.
- `README.md`, "Using LeafPeek from Python": the line on `leafpeek.Overlay` (`:399`) says that given `picture` and `share` it places a
  browser's window share on the game window's frame, and links `docs/displays.md`.
- `docs/compatibility.md`, "A browser's screen sharing": the row "Overlay on the game" becomes "Supported" for a window share on the
  Mac at 2× and "Untested" on Windows until D10, with the notice behaviour in its note; the Windows result once measured.
- The capability records of "Capability changes", the new taxonomy term, and a release note in `docs/release-notes/upcoming/`.

### D10. What must be measured before the frame is trusted (on Windows, and one measurement on the Mac too)

Until these are measured, the code runs on Windows as designed (parent's decision 4): a picture that does not match draws nothing
and says so. The measurements decide whether players are offered the overlay with a window share on Windows.

1. **Size:** Chrome's picture of the game's window is the visible frame's size (`DWMWA_EXTENDED_FRAME_BOUNDS`), within 2 pixels a
   side, with the game windowed at the owner's usual size and at one other size, at the PC's own display scale.
2. **Full screen:** the same with the game in its own full-screen setting (a borderless window covering the screen).
3. **Contents not shifted:** LeafPeek's own picture of the drawing area lies in Chrome's picture at (drawing area − frame), within
   1 pixel, in 1 and 2. This is the case no size check can see (parent).
4. **The kinds:** a whole-screen share records `monitor`, a tab `browser`, a window `window`.
5. **A size change during a share, on Windows and on the Mac:** when the game's window changes size (another window size, or full
   screen) while the same share goes on, Chrome's pictures take the new size: `browser-check`, run again without sharing again,
   says the picture matches the new frame. Not known today; if Chrome keeps the old size, the overlay draws nothing and says the
   share is not the game's window until the player shares again, and the notice needs a follow-up.

(An earlier fourth measurement, that the overlay is not in a window share's picture, is dropped: the overlay is a separate window,
outside a window capture by construction.)

The commands for the Windows session (PowerShell, in the PC's LeafPeek checkout, once part A is on the branch it runs; the game open
with the owner's leave):

```powershell
git -C . fetch; git -C . switch part-a        # or main, once part A is merged
# Only the frame, without a browser: the game's window as the platform layer finds it.
.venv\Scripts\python -c "from leafpeek import platform; p = platform.current(); w = p.windows.find_game_window(); print(w and (w.screen, w.frame, p.windows.backing_scale(w)))"
# Terminal 1: keeps Chrome's share. On the page it opens, press Share the game's window and choose the game.
.venv\Scripts\leafpeek browser-share
# Terminal 2: 10 seconds of the share, with the frame numbers of D8.
.venv\Scripts\leafpeek browser-check --shared --seconds 10
```

Measurements 1 to 5 on Windows need the owner at the PC (Chrome's picker, the game's size and full-screen setting), so they come as a
collection task, `tasks/win-browser-window-frame.yaml` (plan, step 8). Measurement 5 on the Mac is a QA scenario. The Windows session copies the summary lines into this item's QA notes
and `docs/compatibility.md`; the pictures stay on the PC. If 1 or 3 fails, "If the Windows check fails" in the parent's spec says
what follows: the frame read on Windows changes in a follow-up item, and until then a window share on Windows draws nothing and
says so.

## Acceptance criteria

Tests run with `.venv/bin/pytest`; every wait on an event, with a time limit that fails. Mac numbers use a backing scale of 2,
Windows numbers 1.

**The share page and the view**

1. `browser_share.html` and `browser_check.html` read `track.getSettings().displaySurface` for each picture they send, send it as
   `surface` in `X-About` (in `browser_share.html`, from the page's own loop and from the worker, which is told it as `visible` is),
   and ask for `max: 8192` on both sides; `browser_share.html`'s warning is set in an element of its own, never in `#status` (a
   test of the pages' text, as no browser runs in the tests). `tools/check_share_page.py`, run by hand once, passes all its checks
   with its made share answering `displaySurface: "window"`.
2. Through a real `Share` and `SharedInput` into `Host(browser=True)`: a picture told `surface` `window`, `monitor` or `browser`
   gives the view `share` `{"surface": …}` with that value; one told `application`, `null` or nothing gives `{"surface": "unknown"}`
   and one log line from `SharedInput` naming the value (the same value again logs nothing more); a picture told `window` after
   them gives `window` again. `Host.view()` logs nothing about the share.
3. `Host` without `browser` gives `share` `null`, whatever the input says.
4. `host-process --browser` gives `share` `{"surface": "unknown"}`, and without `--browser` `null`. (`B` is not built: D2. Its
   tests come with the item that builds it.)

**The frame (platform)**

5. Mac: `window_from_info` with `kCGWindowBounds` (50, 100, 1366, 796) gives `frame` (50, 100, 1366, 796) and `screen`
   (50, 128, 1366, 768); in full screen (0, 0, 1920, 1200) both are that rectangle.
6. Windows: `window_from` of a `Seen` whose `frame` is (100, 50, 1382, 807) and `inside` (101, 81, 1366, 768) gives that `frame`;
   with `frame` `None`, `None`; `refreshed` while minimised keeps the last frame.

**The placement (fake canvas, fake window finder)**

7. Window share, frame (50, 100, 1366, 796), drawing area (50, 128, 1366, 768), scale 2, picture 2732 x 1592: a plugin box at picture
   (100, 156) is drawn at screen (100, 178); the canvas is shown on the frame; the dock's top is at screen y 134 (6 points below the
   drawing area's top, with the view's `scale` 2), not inside the frame's top 28 points. A plugin `Label` placed at picture
   (2600, 1560), near the picture's bottom-right corner, is drawn where it would be with `inside` `None` (kept inside the whole
   picture, not moved up into a picture of `inside`'s size). A 2734 x 1590 picture of the same window gives the same `inside`,
   (0, 56, 2732, 1536).
8. Full screen, frame (0, 0, 1920, 1100), drawing area as the title-bar rule misreads it (0, 20, 1920, 1080), scale 1, picture
   1920 x 1100: a box at picture (10, 10) is drawn at screen (10, 10).
9. Not matching, each with no plugin shapes, a card still drawn, and its notice: a 2732 x 1536 picture on that Mac frame (the title
   bar left out); frame 1366 x 796 at scale 1 with 1380 x 803 (a border all round); 2735 x 1592 at scale 2 (3 pixels out). And
   2734 x 1590 at scale 2 (2 pixels out on each side) draws.
10. Frame 1920 x 1080 at scale 2 and a 1920 x 1080 picture: no plugin shapes, the shrinking notice. Scale `None`, or `frame` `None`:
    no plugin shapes, the "cannot measure" notice.
11. `browser`, with a picture that would otherwise match: no plugin shapes, the cards drawn, the tab notice.
12. `monitor` and `unknown` (and a `surface` this overlay does not know), each with a picture that would otherwise match: the dock
    with the mark, Settings and Hide only (no chip), its notice under it, no card, no plugin shape.
13. In every warning row the canvas is shown on the drawing area (`GameWindow.screen`), never on the frame.
14. `share` `null`, or missing: the existing tests of `tests/test_overlay.py`, `tests/test_host.py` and
    `tests/test_settings_window_tools.py` pass unchanged.
15. Before the first picture, a `share` of any kind draws as today (no share notice).

**Nothing drawn depends on which windows are read, for `monitor` and `unknown`** (the whole-screen item's criteria 1 to 4, narrowed:
see A3)

16. The shapes `Screen` gives for `monitor` are the same, place and size, for: no `areas`; an area over the dock's place; a
    `minimap_right`; a plugin whose card comes and goes; a plugin with shapes on the game. And for a notice that comes and goes (a
    plugin's problem set in one view and cleared in the next), the dock's shapes are the same in both; only the notice block under
    it differs (accepted, D7).
17. With `drawing` `ALL` and `inside` `None`, `Screen.shapes` gives the same shapes, place and size, as a call without the new
    arguments, for the same views; and `tests/test_overlay_layout.py` passes unedited.

**`browser-check` and the rest**

18. `browser-check`'s summary, with a fake game window (frame, drawing area, scale) and a picture made from a known drawing area
    placed in a larger picture, gives the surface, the frame, the expected size, "matches" or not, the expected place and the found
    place (equal for the made picture), with no difference box.
19. `docs/design.md` 12.8 no longer says "planned, not built" for part A, and 12.5 gives `B`'s shape as decided and not built, with
    the order of updating; `docs/displays.md` lists `share`, says `--browser` gives `unknown`, and says what `Overlay(share=…)`
    expects; `README.md`'s line on `leafpeek.Overlay` names `share`; `docs/compatibility.md`'s "Overlay on the game" row says what was
    measured; the four capability records are updated (with `apps/overlay`'s two new gaps) and the taxonomy term exists as declared;
    `tcw validate` reports 0 errors; `leafpeek check-rules leafpeek/` exits 0; the full suite passes.

**Added after review round 1**

20. `Connected` reads `self._view` once a step: with the view replaced between `Overlay.step`'s read of the picture and its
    drawing, the picture, the share and the shapes of that step all come from the first view (D7, "One copy of the view per step").

## Risks

- **Chrome on Windows may picture something other than the visible frame** (A5). Then a window share on Windows draws nothing and
  says so until a follow-up changes the frame read there; D10 finds it.
- **Two captures of one window at once** (D8: `browser-check`'s own picture while Chrome shares the same window). Believed to
  work on both systems; if it fails, `browser-check` says so, and the task's Capture result (D10) is matched by hand instead.
- **A merge with the home overlay item:** both change `Connected`. Whichever lands second adds the other's notices to one list.
- **A merge with the faster-share item:** both change `browser_share.html`, `browser_share.py` and `tests/test_browser_share.py`.
  It merges first; plan step 2 is written on its code and starts only once it is on main.
- **A whole-screen share now shows no cards** (A1). A player who preferred moving cards loses them; the notice says how to get them back.
- **A whole-screen share can still lose a window** (A1, A3, D7). The dock and its notices can still cover a game window's title, so
  a window that opens under them may not be found. Measured only for a dock that followed the areas (4 of up to 300 made-up places);
  not measured for the dock that stands still. It is written in `apps/overlay`'s gaps.
- **Asking for `max: 8192` may change faster-share's pace on a 5K screen** (D1): Chrome then sends larger pictures there, which take
  longer to encode and send. Not measured, and not guessed: to be measured on a 5K screen (pictures a second with and without the
  largest size asked) before part C brings the share to players.
- **Chrome may keep the old size when the game's window changes size during a share** (D10, 5). Then the overlay draws nothing and
  says the share is not the game's window until the player shares again.
- **The dock in a warning row may look small** when a whole screen's picture is much larger than the game: the picture is still
  mapped onto the drawing area. Nothing is drawn on the game there, so nothing is misplaced.
- **The platform change waits for a person's review**, which may delay the home overlay (its D6 needs this part merged).

## Assumptions for the owner to confirm

1. **A1. A whole-screen or unknown share draws only the dock** (mark, Settings, Hide), its notices, and no cards or shapes. This
   changes the parent's decision to keep the cards. Reason: the whole-screen item measured cards moving without end and windows never
   found. The dock alone ends the moving; it does not end every lost window: the dock and its notices can still cover a game
   window's title, so a window that opens under them may not be found (measured for a dock that followed the areas: 4 of up to 300
   made-up places; not measured for the dock that stands still).
2. **A2. The dock and cards are laid out inside the game's part of the picture** for a matched window share (D6). Reason: placed on
   the whole frame they would sit on the title bar, which the parent's spec did not cover.
3. **A3. The whole-screen item's end-to-end criteria 1 to 3** (the real engine with LeafPeek's drawing painted into the pictures)
   **are replaced by criterion 16**, that nothing drawn for `monitor` or `unknown` depends on which windows are read. Reason: with
   no input from the reading, no loop can form; the end-to-end test needs a model of the canvas painting into pictures that the
   repository does not have. What criterion 16 does not show: that every window is found. A window that opens under the dock or its
   notices may stay unfound (A1), and nothing here tests it. That item closes with this one, with that fault left in Risks and in
   `apps/overlay`'s gaps.
4. **A4. `B` is `{"surface", "browser"}`**, each field optional, each `B` replacing the last whole, `E` only for content that is not
   a JSON object, unknown keys inside it ignored. It is not built here; the host process must be updated before a server sends it.
   The font-set item uses `browser` and must drop "no `browser` gives `E`" from its criterion 5.
5. **A5. Chrome on Windows pictures a window as Windows' own window capture does**, the visible frame. Believed, not measured: D10.
6. **A6. A sixth notice** for an unknown frame or scale: "LeafPeek cannot measure the game's window, so it draws nothing on the
   game". Reason: "This share is not the game's window" would be untrue there.
7. **A7. The share pages say on the page** when the share is not a window, in a line of its own. Reason: the player sees it before
   looking at the game, at the cost of one line of text.
8. (A8, "the surface is read once per share", is dropped: it is read with every picture, D1.)
9. **A9. `browser-check` takes one picture with LeafPeek's own capture** to find the drawing area in the browser's picture (D8).
   Reason: it is the only way to see shifted contents (D10, 3); it reads only the game's window, as `leafpeek run` does.
10. **A10. Showing `share` on the web app's pages is left out**, though the view carries it.

## QA plan (for the orchestrator to post on the item)

> QA plan
>
> What changes: when the game is shared from Chrome, LeafPeek's drawings now line up with the game. If you share the whole
> screen or a tab instead, LeafPeek says what to share and draws nothing on the game; for a whole screen it shows only its small bar.
>
> Needed: the game, Chrome, `leafpeek browser-share`, `leafpeek browser-app`, and an overlay that draws `browser-app`'s view. Before
> the home overlay item lands, run `while true; do curl -s http://127.0.0.1:8770/view; echo; sleep 0.2; done | .venv/bin/leafpeek
> overlay` in a third terminal (its clicks are ignored); after it lands, `.venv/bin/leafpeek overlay --app 127.0.0.1:8770`.
>
> 1. Mac, the game in a window: share the game's window, turn the Debugger on. Expected: its boxes sit on the status bar and minimap,
>    within a couple of pixels; the bar is just below the game's top edge, not on the title bar.
> 2. Mac, the game in full screen: the same. Expected: the same.
> 3. Share the whole screen instead. Expected: only the small bar (mark, Settings, Hide) and "Share the game's window, not the whole
>    screen"; no cards, no boxes; the bar does not move for a minute while you open and close a shop. Known and accepted: a shop
>    window that opens with its title under the bar or the warning may not be found.
> 4. Share a Chrome tab instead. Expected: "Share the game's window, not a tab"; cards shown, no boxes.
> 5. The share page itself: after sharing a screen or a tab, a line of its own under the buttons says LeafPeek draws nothing until
>    you share the window; after sharing the window, that line is gone and the status line counts pictures as before.
> 6. `leafpeek run --overlay` with no browser. Expected: everything where it always was.
> 7. `leafpeek browser-check`, sharing the window: its summary names the share as a window and says the picture matches the frame.
> 8. Mac, sharing the game's window: change the game's window size in its settings without sharing again, then run
>    `leafpeek browser-check` again. Expected (to learn, not yet known): the summary says the picture matches the new frame. If it
>    does not, write down what it says.
> 9. Windows, done by the Windows session with the task `win-browser-window-frame`: the measured numbers are in the item's notes.
>
> Not tested: browsers other than Chrome; two screens; a game window partly off the screen; a share Chrome shrinks; display scales
> other than the PC's own; the pace of sharing on a 5K screen.

## Changes after review round 1

The review of `ab57bf70` ended NOT DONE; the orchestrator's decisions on it (2026-12-21) are carried out here, one line each.

- The share page and `SharedInput` are specified on faster-share's code, which merges first (header, D1, D3, Risks).
- The page's "not a window" warning has an element of its own, since `shown()` rewrites the status line (D1, criterion 1).
- `tools/check_share_page.py`'s made share answers `displaySurface: "window"`; its status checks are untouched (D1, criterion 1).
- D7, A1 and A3 say what the dock-only rule does not end: a window opening under the dock or its notices may not be found (D7, A1,
  A3, Risks, `apps/overlay`'s gaps in "Capability changes", QA scenario 3).
- Criterion 16 covers a notice that comes and goes: the dock stays put, and the notice block changing is accepted (D7, criterion 16).
- `game_shapes` keeps the whole picture for plugin labels, with a test near the bottom-right corner (D6, criterion 7).
- `B` is given its shape only, not built; only "host process first, server second" is safe (D2, A4, Non-goals, criterion 4,
  "Capability changes": `host/process` no longer changes).
- D8's difference box and D10's fourth measurement are dropped; the overlay is outside a window capture by construction (D7, D8, D10,
  criterion 18).
- Criterion 17 now says: with `drawing` `ALL` and `inside` `None`, the shapes equal those of a call without the new arguments.
- `Connected` takes one copy of the view per step (D7, criterion 20).
- The "taken as unknown" log line is written where the value is set, in `SharedInput` (and the `B` handler when built), not in
  `Host.view()` (D2, D3, criterion 2).
- The surface is read with every picture; A8 is dropped (D1, Assumptions).
- `inside` is worked out from the window and the scale, so its size, which keys the saved places, does not change by a pixel
  between shares (D5, D6, criterion 7).
- `README.md` and `docs/displays.md` say what `Overlay(share=…)` expects (D9, criterion 19).
- The effect of `max: 8192` on faster-share's pace on a 5K screen is a risk to measure (Risks, QA "Not tested").
- Whether Chrome follows a size change of the game's window during a share is measured on Windows and on the Mac (D10, 5; Risks;
  QA scenario 8).
- Two screens and a game window partly off the screen are named under "Not tested" (QA plan).
- D10's reference to the collection task now names plan step 8, where the task is (it said step 9).
