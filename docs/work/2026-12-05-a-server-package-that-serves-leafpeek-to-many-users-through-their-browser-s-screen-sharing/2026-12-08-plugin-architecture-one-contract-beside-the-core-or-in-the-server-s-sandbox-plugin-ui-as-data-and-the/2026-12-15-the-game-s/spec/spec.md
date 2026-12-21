# Spec: the view says what a browser shared, and the overlay places a window share on the game window's whole frame

Part A of the plugin-architecture item. Written unattended on 2026-12-21 on the code of `db58dd19`. It builds the parent's design
("Where the game sits in the picture"; "Criteria the parts must meet", A), with the four needs of the home overlay item, the rule
of the whole-screen item, and the `B` message shared with the font-set item. Every choice made here without the owner is listed in
"Assumptions for the owner to confirm", near the end.

## Capability changes

| Capability | Change |
|---|---|
| `apps/overlay` | changed: lines its drawings up with a browser's share of the game's window, windowed or in full screen; for a share it cannot place it shows a warning and no drawings on the game, and for a whole screen or an unknown share only the dock |
| `apps/displays` | changed: the view's `share` says what a browser shared (`window`, `monitor`, `browser` or `unknown`), and `null` for LeafPeek's own capture |
| `host/process` | changed: `leafpeek host-process --browser` takes a message `B` that says what the browser shared |
| `tools/browser-share` | changed: the share page sends what the browser actually shared, and says on the page when it is not a window |
| `tools/browser-check` | changed: it records what was shared, and on the game's computer the picture's size beside the game window's frame and where the drawing area sits in it |
| Taxonomy | new `frame/shared-surface`: what a browser's share shows (a window, a whole screen or a tab) |

## Problem

1. **Drawings sit below what they mark.** `Overlay.step` stretches the picture over the game's drawing area
   (`leafpeek/overlay.py:327`, `replace(self._window, drawing=Size(*size))`). Chrome's picture of a window includes the title bar
   (2732 x 1592 for a 2732 x 1536 game, the parent's test of 2026-12-08), so every drawing lands about 28 points too low and is
   squeezed. `leafpeek overlay` is the only caller that passes a picture size (`leafpeek/tools/overlay.py:35`).
2. **Nothing says what was shared.** The share page asks for a window (`leafpeek/tools/browser_share.html:226`) and never sends
   what it got. A whole screen, a tab and a window all reach the host the same way, and the view has no field for it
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
4. A whole-screen or unknown share draws nothing that depends on what is read, so nothing moves back and forth.
5. `browser-app`'s view and `host-process`'s view say what was shared, in one shape, so the home overlay and the server use it.
6. Windows' frame is measured against Chrome's picture before it is trusted, with the measurement written down.

## Non-goals

- Connecting the overlay to `browser-app` (the home overlay item) or to a server (part C).
- The Mac window list's title-bar guess for LeafPeek's own capture: the separate item
  `2026-12-15-the-mac-s-window-list-tells-a-full-screen-game-window-from-one-with-a-title-bar`.
- Accepting a whole-screen share of a full-screen game, or a share Chrome shrinks (parent: for later).
- The font-set item's use of `B`'s `browser` field (`PushInput.pictures_from`). This part only fixes the message's shape.
- Showing `share` on the web app's pages. The view carries it; a page that wants it is its own item.
- Any reader change, or reading anything new of the game (design section 2).
- Keeping the overlay out of screen pictures by asking the system (the whole-screen item's way 8).

## Design

### D1. The share page sends what it got

- `browser_share.html` asks `getDisplayMedia` for `{displaySurface: "window", width: {max: 8192}, height: {max: 8192}}`, so
  Chrome's default largest size cannot shrink a Retina full-screen share (parent).
- When sharing starts it reads `track.getSettings().displaySurface` and adds it to every picture's `X-About` as `surface`, from the
  worker (`:100`) and from the page's own loop (`:261`), as it adds `browser` today.
- `ABOUT` in `leafpeek/tools/browser_share.py:41` gains `"surface"`, so the share passes it on like `browser`.
- When the surface is not `window`, the page's status line says so: "You shared a whole screen. LeafPeek draws nothing on the game
  until you share the game's window." (a tab: "a tab"; anything else: "something LeafPeek cannot tell"). **(Assumption A7.)**
- `browser_check.html:86` does the same two things, so `browser-check` records the surface.
- It is read once per share. Chrome lets a tab share switch to another tab, still `browser`; it offers no switch between a window
  and a screen within one share. **(Assumption A8.)**

### D2. The `B` message of `host-process`, shared with the font-set item

The server's share page tells the host process about the share. One message carries everything the page says about it:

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
- **Keys neither item knows are ignored**, so the server and the host process can be updated in either order.
- **This changes one line of the font-set item's spec:** its criterion 5 answers "no `browser`" with `E`. With `B` shared, a `B`
  without `browser` is accepted and means no system; a `browser` of another type stays that item's to decide. **(Assumption A4;
  the font-set item's spec is to be amended when it is planned.)**
- Without `B`, `host-process --browser` gives `share` `{"surface": "unknown"}`; without `--browser`, `null` and `B` is still
  accepted and changes nothing but the log.
- On the `browser-share` route, `surface` travels in each picture's `X-About` (D1), where `browser` already travels; no `B` is
  needed there.

### D3. The view's `share`

- `Host.view()` gains `"share"`:
  - `null` when the host was not made with `browser=True` (LeafPeek's own capture, a recording, pushed pictures);
  - otherwise `{"surface": S}`, where S is `window`, `monitor` or `browser` when the share said exactly that, and `unknown` for
    anything else: missing, `null`, not text, or a value such as `application`.
- **Where the host learns it:** the frames input's `surface`, read where `pictures_from` is read today. `SharedInput` sets it from
  each picture's `X-About` before handing the picture on (`leafpeek/tools/browser_share.py:320`, beside `self._from`).
  `PushInput` gains a `surface` attribute, `None` until told, that `host-process` sets on `B`.
- **Log line:** when the told value is not one of the three, the core's log says once per change, for example
  `the browser's share is 'application'; taken as unknown` (the value cut to 40 letters). It comes from the browser, not the
  game, so it holds no player's data.
- `share` is about the newest picture handed to the engine. A view may for one moment show the new share's kind with the last
  share's picture; both change only when the player shares again.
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
- **The game's part of the picture** (for D6): the drawing area's place in the frame, scaled to the picture: x = (screen x − frame
  x) × picture width ÷ frame width, y likewise with the heights, width = screen width × picture width ÷ frame width, height likewise;
  kept inside the picture.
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
- Plugins' shapes on the game are not moved: they are in picture pixels, as the host read them.
- Where the player dragged things is kept per size of `inside` (today: per size of the picture, `leafpeek/host/screen.py:366`).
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
  what is read. Without them, nothing drawn depends on which windows are found, so nothing can move back and forth, and nothing
  LeafPeek draws can hide a window as it opens.
- `unknown` is treated like `monitor`, because it may be one. A tab and a non-matching window keep their cards: the overlay is not
  in those pictures (expected for a window; the whole-screen item's table, and D10's fourth measurement).
- It changes the parent's decision, which kept the cards for every warning row. **(Assumption A1, for the owner to confirm.)**

The warning goes in the dock's notice stack as a `warning` notice, through `Screen.shapes(view, notices=…)`, as the comment of
2026-12-15 asks now that the layout child has landed. This is the home overlay's third need. `Connected` (`leafpeek/tools/overlay.py`)
passes `share` to `Overlay` and the placement's `drawing`, `inside` and notice to `Screen.shapes`. The home overlay's own notices
(its D5) are added to the same list when both have landed.

### D8. `leafpeek browser-check` records the frame

For the owner's check on Windows (parent, "If the Windows check fails"), and the Mac's QA:

- It prints and keeps, with each kept picture's reading: the `surface`; and when the game's window is on this computer
  (`platform.current().windows.find_game_window()`), its frame, its drawing area's place within the frame, the backing scale,
  the expected picture size (frame × scale), and whether the picture matches, by the overlay's own function (D5).
- **Where the drawing area really lies in the shared picture:** it takes one picture of the drawing area with LeafPeek's own capture
  (the platform's `FrameSource`, the same read-only capture `leafpeek run` uses), scales it by the backing scale when that is a whole
  number (nearest neighbour), and finds where it lies in the browser's picture by matching (OpenCV's `matchTemplate`, squared
  difference). It records that place, the expected place (drawing area − frame, times the scale) and the match's mean difference.
- It records the box of 64 x 64 picture pixels where the two pictures differ most within the match, and that difference, so that
  LeafPeek's own drawing in the browser's picture would show (D10, measurement 4).
- When the game's window is not on this computer, or its own capture fails, it says why in one line and records the rest.
- The summary's lines give these numbers; the pictures stay in `browser-check/` in the data folder as now (they show players).

### D9. Documents

- `docs/design.md` 12.8: "planned, not built" becomes built; the placement table's rows; the dock-only rule; the game's part of the
  picture; section 19's dated line if a review changes it.
- `docs/displays.md`: the view's `share` in "The view and the messages"; `B` in the `host-process` table and beside `--browser`; the
  `browser-check` printout; `leafpeek overlay` placing a window share.
- `docs/compatibility.md`, "A browser's screen sharing": the row "Overlay on the game" becomes "Supported" for a window share on the
  Mac at 2× and "Untested" on Windows until D10, with the notice behaviour in its note; the Windows result once measured.
- The capability records of "Capability changes", the new taxonomy term, and a release note in `docs/release-notes/upcoming/`.

### D10. What must be measured on Windows before the frame is trusted there

Until these are measured, the code runs on Windows as designed (parent's decision 4): a picture that does not match draws nothing
and says so. The measurements decide whether players are offered the overlay with a window share on Windows.

1. **Size:** Chrome's picture of the game's window is the visible frame's size (`DWMWA_EXTENDED_FRAME_BOUNDS`), within 2 pixels a
   side, with the game windowed at the owner's usual size and at one other size, at the PC's own display scale.
2. **Full screen:** the same with the game in its own full-screen setting (a borderless window covering the screen).
3. **Contents not shifted:** LeafPeek's own picture of the drawing area lies in Chrome's picture at (drawing area − frame), within
   1 pixel, in 1 and 2. This is the case no size check can see (parent).
4. **The overlay is not in a window share's picture:** with `leafpeek run --overlay` showing its dock on the game, the largest
   difference box (D8) is not at the dock's place, and its difference is of the same order as Chrome's colour noise elsewhere.
5. **The kinds:** a whole-screen share records `monitor`, a tab `browser`, a window `window`.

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

Measurements 1 to 4 need the owner at the PC (Chrome's picker, the game's size and full-screen setting), so they come as a collection
task, `tasks/win-browser-window-frame.yaml` (plan, step 9). The Windows session copies the summary lines into this item's QA notes
and `docs/compatibility.md`; the pictures stay on the PC. If 1 or 3 fails, "If the Windows check fails" in the parent's spec says
what follows: the frame read on Windows changes in a follow-up item, and until then a window share on Windows draws nothing and
says so.

## Acceptance criteria

Tests run with `.venv/bin/pytest`; every wait on an event, with a time limit that fails. Mac numbers use a backing scale of 2,
Windows numbers 1.

**The share page and the view**

1. `browser_share.html` and `browser_check.html` read `track.getSettings().displaySurface`, send it as `surface` in `X-About`, and ask
   for `max: 8192` on both sides (a test of the pages' text, as no browser runs in the tests).
2. Through a real `Share` and `SharedInput` into `Host(browser=True)`: a picture told `surface` `window`, `monitor` or `browser`
   gives the view `share` `{"surface": …}` with that value; one told `application`, `null` or nothing gives `{"surface": "unknown"}`
   and one log line naming the value (the same value again logs nothing more).
3. `Host` without `browser` gives `share` `null`, whatever the input says.
4. `host-process --browser`: before any `B`, `share` is `unknown`; after `B` `{"surface": "window"}` it is `window`; after a `B`
   without `surface` it is `unknown` again; `B` with `{"surface": "monitor", "browser": "Google Chrome 159 on Win32", "later": 1}`
   gives `monitor` and no `E`; `B` with a list, a number or broken JSON gives `E` and changes nothing. Without `--browser`, `share`
   stays `null` after `B`.

**The frame (platform)**

5. Mac: `window_from_info` with `kCGWindowBounds` (50, 100, 1366, 796) gives `frame` (50, 100, 1366, 796) and `screen`
   (50, 128, 1366, 768); in full screen (0, 0, 1920, 1200) both are that rectangle.
6. Windows: `window_from` of a `Seen` whose `frame` is (100, 50, 1382, 807) and `inside` (101, 81, 1366, 768) gives that `frame`;
   with `frame` `None`, `None`; `refreshed` while minimised keeps the last frame.

**The placement (fake canvas, fake window finder)**

7. Window share, frame (50, 100, 1366, 796), drawing area (50, 128, 1366, 768), scale 2, picture 2732 x 1592: a plugin box at picture
   (100, 156) is drawn at screen (100, 178); the canvas is shown on the frame; the dock's top is at screen y 134 (6 points below the
   drawing area's top, with the view's `scale` 2), not inside the frame's top 28 points.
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

**Nothing drawn depends on what is read, for `monitor` and `unknown`** (the whole-screen item's criteria 1 to 4, narrowed: see A3)

16. The shapes `Screen` gives for `monitor` are the same, place and size, for: no `areas`; an area over the dock's place; a
    `minimap_right`; a plugin whose card comes and goes; a plugin with shapes on the game.
17. For `null`, `window` and `browser`, the cards' places equal today's for the same view, and `tests/test_overlay_layout.py` passes
    unedited.

**`browser-check` and the rest**

18. `browser-check`'s summary, with a fake game window (frame, drawing area, scale) and a picture made from a known drawing area
    placed in a larger picture, gives the surface, the frame, the expected size, "matches" or not, the expected place and the found
    place (equal for the made picture), and the largest-difference box where the test painted a mark into the browser's picture only.
19. `docs/design.md` 12.8 no longer says "planned, not built" for part A; `docs/displays.md` lists `share` and `B`;
    `docs/compatibility.md`'s "Overlay on the game" row says what was measured; the five capability records are updated and the taxonomy term
    exists as declared; `tcw validate` reports 0 errors; `leafpeek check-rules leafpeek/` exits 0; the full suite passes.

## Risks

- **Chrome on Windows may picture something other than the visible frame** (A5). Then a window share on Windows draws nothing and
  says so until a follow-up changes the frame read there; D10 finds it.
- **Two captures of one window at once** (D8: `browser-check`'s own picture while `leafpeek run --overlay` captures too). Believed to
  work on both systems; if it fails, `browser-check` says so, and the task's Capture result (D10) is matched by hand instead.
- **A merge with the home overlay item:** both change `Connected`. Whichever lands second adds the other's notices to one list.
- **A whole-screen share now shows no cards** (A1). A player who preferred moving cards loses them; the notice says how to get them back.
- **The dock in a warning row may look small** when a whole screen's picture is much larger than the game: the picture is still
  mapped onto the drawing area. Nothing is drawn on the game there, so nothing is misplaced.
- **The platform change waits for a person's review**, which may delay the home overlay (its D6 needs this part merged).

## Assumptions for the owner to confirm

1. **A1. A whole-screen or unknown share draws only the dock** (mark, Settings, Hide), its notices, and no cards or shapes. This
   changes the parent's decision to keep the cards. Reason: the whole-screen item measured cards moving without end and windows never
   found; nothing else ends both.
2. **A2. The dock and cards are laid out inside the game's part of the picture** for a matched window share (D6). Reason: placed on
   the whole frame they would sit on the title bar, which the parent's spec did not cover.
3. **A3. The whole-screen item's end-to-end criteria 1 to 3** (the real engine with LeafPeek's drawing painted into the pictures)
   **are replaced by criterion 16**, that nothing drawn for `monitor` or `unknown` depends on what is read. Reason: with no input from
   the reading, no loop can form; the end-to-end test needs a model of the canvas painting into pictures that the repository does not
   have. That item closes with this one.
4. **A4. `B` is `{"surface", "browser"}`**, each field optional, each `B` replacing the last whole, `E` only for content that is not
   a JSON object, unknown keys ignored. The font-set item uses `browser` and must drop "no `browser` gives `E`" from its criterion 5.
5. **A5. Chrome on Windows pictures a window as Windows' own window capture does**, the visible frame. Believed, not measured: D10.
6. **A6. A sixth notice** for an unknown frame or scale: "LeafPeek cannot measure the game's window, so it draws nothing on the
   game". Reason: "This share is not the game's window" would be untrue there.
7. **A7. The share pages say on the page** when the share is not a window. Reason: the player sees it before looking at the game,
   at the cost of one line of text.
8. **A8. The surface is read once per share.** Chrome offers no switch between a window and a screen within one share.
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
>    screen"; no cards, no boxes; nothing moves for a minute while you open and close a shop.
> 4. Share a Chrome tab instead. Expected: "Share the game's window, not a tab"; cards shown, no boxes.
> 5. The share page itself: after sharing a screen or a tab, its status line says LeafPeek draws nothing until you share the window.
> 6. `leafpeek run --overlay` with no browser. Expected: everything where it always was.
> 7. `leafpeek browser-check`, sharing the window: its summary names the share as a window and says the picture matches the frame.
> 8. Windows, done by the Windows session with the task `win-browser-window-frame`: the measured numbers are in the item's notes.
>
> Not tested: browsers other than Chrome, a second screen, a share Chrome shrinks, display scales other than the PC's own.
