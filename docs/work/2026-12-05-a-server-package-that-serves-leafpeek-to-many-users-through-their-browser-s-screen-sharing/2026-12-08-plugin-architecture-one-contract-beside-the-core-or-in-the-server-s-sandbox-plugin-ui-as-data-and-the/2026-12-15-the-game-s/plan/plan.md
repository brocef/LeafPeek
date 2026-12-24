# Plan: the game's place in a browser's picture

For the spec of 2026-12-23. The tests pass after each step, and each step can be merged by itself. "WS" is the Windows session.

## Steps

| | Step | Files | Proved by |
|---|---|---|---|
| 0 | **Measure** *(WS; nothing is merged)* | a script in the scratch folder | the table below, written into `implement/round-1.md` |
| 1 | **The frame** *(under `leafpeek/platform/`, in a commit of its own)* | `leafpeek/platform/base.py`, `mac/windows.py`, `win/windows.py`; their tests | 4 |
| 2 | **What is shared, in the view** | `leafpeek/engine/inputs.py`, `leafpeek/host/host.py`, `in_browser.py`, `process.py`, `leafpeek/tools/browser_share.py`, `browser_share.html`; `web/library/src/reader/messages.ts`, `reader.ts`, `reading.ts`, `worker.ts`; their tests | 1, 2, 3 |
| 3 | **Where the overlay draws** | new `leafpeek/host/placing.py`, new `tests/test_placing.py`; `leafpeek/overlay.py`, `leafpeek/tools/overlay.py`; `tests/test_overlay.py` | 5 to 10 |
| 4 | **On real Windows** *(WS)* | `tests/platform_contract/standin_window.py`, `test_win_overlay.py` | 11 |
| 5 | **Documents and records** | below | `tcw validate` |

## What each step needs to know

**Step 0, on the Windows PC, without the game**

- A stand-in window with a title bar (`tests/platform_contract/standin_window.py`), with one pixel of another colour in the corner of its inside.
- A Chrome of its own, with its own profile folder, started with `--auto-select-desktop-capture-source=<the window's title>`, so nobody chooses. Its page writes down the first picture's size and where the corner is.
- Beside it: the visible frame and the drawing area, from `win/windows.py`'s `look`.
- At 100% and, where the monitor allows it, at 150%; in a window, and as a borderless window over the whole screen. Chrome and Edge.
- **It fits** when the sizes differ by at most 2 pixels and the corner is where frame and drawing area say. **If not,** the numbers say which rectangle Chrome takes. Then step 1 reads that one on Windows, and the spec's section 2
  is corrected first.

**Step 1**

- `frame: Rect | None = None`, as the last field, so that the 16 places that make a `GameWindow` stay as they are.
- `win/windows.py`: `window_from` hands on `seen.frame`. `refreshed` keeps the last frame while minimised, since it keeps the window.

**Step 2**

- `FrameInput.surface: str | None = None`, and `PushInput` lets it be set, beside `pictures_from`. `Host.view()` gives `share`: `null` for `browser=False`, else the surface when it is one of the three, else `unknown`.
- The host logs an unknown value once for each value, cut to 40 characters: it comes from a page.
- `ToReader`'s `share` gets `surface?: Surface`. `ReadShare` gets `source` as an optional function, so that a share of one's own needs none.
- `ABOUT` in `browser_share.py` gets `"surface"`. `SharedInput` sets it with each picture, as it does the system.
- `web/library/reader/worker.js` is built anew (`npm run build:reader`), then `npm run build:app`.

**Step 3**

- `placing.py`: `place(window, scale, view) -> Placed(window, notice)`, without a system and without a clock. `Placed.window` has the frame as `screen` and the picture's size as `drawing`, or the window as it is.
  `notice` is None when it fits.
- `Overlay` gets `place: Callable[[GameWindow, float | None], GameWindow]` in the place of `picture`, whose only caller is `leafpeek/tools/overlay.py:36`. `step` calls it before the shapes are made. The two tests that
  give `picture` (`tests/test_overlay.py:242` and `:313`) give a `place`.
- `bare(view, window)`, also in `placing.py`: the same view with `panel` and `shapes` of each plugin empty, no `areas`, `minimap_right` null, and the window's own size as `picture`. The dock alone then follows
  without a change in `screen.py`. The next item uses it too, while no page is there.
- The wait of 2 seconds is counted with the clock that `Connected` is given.

**Step 4** gives the stand-in a title bar on request, as today's stand-in has a fixed form that other tests rely on.

## Documentation Sync

| Document | What |
|---|---|
| `docs/displays.md` [Public-Display-API] | `share` in "The view and the messages"; `surface` in `B`; what the overlay for a host elsewhere does with it. `share` joins "Keys that a display must know": who ignores it draws too low |
| `docs/design.md` [Design-Decision] | 12.8, "a browser's share": built, with the dock alone; 5.1, the frame. A line in the review history for the changed rule on cards |
| `README.md` [Public-Engine-API] | only if it names `Overlay`'s `picture` |
| `docs/compatibility.md` [Compatibility] | nothing yet: "Overlay on the game" from a browser changes with the next item |
| `docs/release-notes/upcoming/2026-12-15-the-game-s.md` [User-Visible] | the notices, and `share` for makers of displays |
| Records | the two capabilities and the term of `capabilities.yaml` |

No other entry fires. The item on whole-screen sharing (`2026-12-15-whole-screen-sharing-makes-a-card-move-…`) can be closed with this one.

## Verification

- Near tests in each step; the whole suite once before the merge, on the Mac and on Windows.
- `leafpeek check-rules leafpeek/` ends with 0.
- With the game: `spec/qa-plan.md`, by the owner, with the next item.
