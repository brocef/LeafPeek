# Spec: the game's place in a browser's picture

Written on 2026-12-23, and corrected on the same day after its review. "The parent" is `../../spec/spec.md`, whose section "Where the game sits in the picture" holds the reasons for the rule below. "The overlay beside the site" is
`2026-12-22-the-overlay-beside-the-web-app-on-the`, which needs this item first.

**The owner has decided on 2026-12-23** that the overlay beside the site is built, as a program, so this item is built now. Nothing else here waits for them but the measuring on Windows (plan, step 0), which covers that
computer's whole screen. One change is under `leafpeek/platform/` (`GameWindow.frame`): it is named when the merge is told.

## Does the request still fit?

Yes, in its main lines. It was compared with `main` at `e16fcae3`. What has changed since it was written:

| The request says | Today |
|---|---|
| The share page sends the kind of share | There are two pages now. The official site's page reads the game itself (`leafpeek/host/in_browser.py`), and its share kit already knows the kind: `source().surface` in `web/library/src/share/share.ts:96`. Nothing hands it to the reader. `browser_share.html` still sends nothing |
| The warning goes on the notice line | There is a dock with notices under it: `Screen.shapes(view, notices=…)`, `leafpeek/host/screen.py:350` |
| A share that does not fit keeps the cards | The item on whole-screen sharing found that cards then move back and forth without end, and asks for the dock alone (comment of 2026-12-19). This spec takes that in |
| `leafpeek browser-check` records the frame beside the picture | Left out. The overlay's log names both sizes, and the first step of the plan measures them |

## Capability changes

| | | What it says |
|---|---|---|
| changed | `apps/overlay` | Drawings lie on the right place when a browser shares the game's window. For any other share the overlay says what to share, and draws nothing on the game. |
| changed | `apps/displays` | The view says what kind of share its pictures come from (`share`). |
| new term | `frame/shared-surface` | What a browser shares: a window, a whole screen, a tab, or something that it does not name. |

## Problem

- **A browser's picture of a window holds its title bar.** On a Mac, 1366 × 768 arrives as 2732 × 1592 (`docs/compatibility.md`, "Readers"). The overlay lays that picture over the drawing area alone
  (`leafpeek/overlay.py:381`), so all is drawn too low.
- **The picture's size cannot tell** whether there is a title bar (the parent, "Where the game sits in the picture").
- **A share of a whole screen or a tab** gives places that have nothing to do with the game's window, and nobody is told.

**In full screen the fault does not show.** There the window has no title bar, and the picture is the whole screen: of 400 kept browser pictures whose size was read for this spec, 398 are
2560 × 1440, and the other two are the Mac's 2732 × 1592.

## Goals

1. A drawing lies on what it marks, in a window and in full screen.
2. Where that is not certain, nothing is drawn on the game, and the player reads what to do.

## Non-goals

- Cutting the title bar off the picture. The readers find each panel wherever it lies.
- A share of the whole screen that would fit, because the game fills that screen. The overlay cannot know which screen is shared.
- The overlay's connection to a page; that is the next item.
- The Mac's guess of the title bar for LeafPeek's own capture (`leafpeek/platform/mac/windows.py:39`).

## Design

### 1. The view says what is shared

`share` in the view is one of these:

| `share` | When |
|---|---|
| `null` | The pictures come from no browser |
| `{"surface": "window"}`, `"monitor"` or `"browser"` | What the browser said: a window, a whole screen, a tab |
| `{"surface": "unknown"}` | They come from a browser that said nothing, or something else. The log names what it said, once, when the first picture has come |

**How it gets there.** Each way already carries the browser's name, and gets the kind beside it:

| Way | What carries it |
|---|---|
| The reader in a page (the official site) | the message `share` to the worker, then `BrowserReader.shared_from(browser, surface)` |
| `leafpeek browser-share` to `browser-app` | `surface` in `X-About`, from `track.getSettings().displaySurface` |
| `leafpeek host-process --browser` | nothing, so its view says `unknown`. No program of ours would send the kind. **A server of somebody's own** that gives such views to `leafpeek overlay` writes `share` into them itself, else the overlay draws the dock alone (`docs/displays.md`) |

A program that hands over pictures itself sets it beside `pictures_from`, as `PushInput.surface`.

**`browser_share.html` also asks for a largest size of 8192 × 8192,** as the share kit does, so that Chrome does not make a large window smaller.

### 2. The window's whole frame

`GameWindow` gets `frame`: the window with its title bar, in screen position. Each system gives it already, and nothing new is asked of the game's window.

| System | From |
|---|---|
| Mac | `kCGWindowBounds`, from which the title bar is taken off today (`mac/windows.py:46`) |
| Windows | `DWMWA_EXTENDED_FRAME_BOUNDS`, the visible window without its invisible border, which `Seen.frame` holds (`win/windows.py:112`) |

It is `None` when the system does not say.

### 3. Where the overlay draws

| The view's `share` | What the overlay does |
|---|---|
| `null`, or missing (an older host) | as today: the picture lies on the drawing area |
| any, before the first picture | as today: there is nothing yet that could lie in a wrong place, and nothing to complain of |
| `window`, and the picture fits the frame | the picture lies on the frame |
| anything else | **the dock and a notice, and nothing on the game** |

**The picture fits the frame** when each side differs by at most 2 pixels from the frame's side times the screen's scale (`WindowFinder.backing_scale`: 2 on a Retina screen, 1 on Windows). With no frame or
no scale it does not fit. The parent says why it is each side by itself, and not the shape or a percentage.

**The dock alone means:** no shapes and no cards, and no account of what was read, so nothing moves. The settings window lists the plugins as ever. The dock stands on the drawing area, at the size
it has in a share that fits: in a picture with 2 pixels for each unit of the screen, `scale` counts those too. This is one rule for
every share that does not fit. The earlier advice kept the cards for a tab, and for a window that does not fit. That would be a second rule, for a state that the player ends by sharing again.

**The notices,** all as `warning`:

| Case | Text |
|---|---|
| `monitor` | Share the game's window, not the whole screen. |
| `browser` | Share the game's window, not a tab. |
| `unknown` | LeafPeek cannot tell what the browser shares. Share the game's window. |
| `window`, and any other size | The shared window is not the game's, or its size has just changed. |

- **A window that is being resized** does not fit for a moment. So the last notice comes only after 2 seconds; the drawings go at once.
- **A picture that the browser made smaller** has no sentence of its own: the pages ask for up to 8192 × 8192, so it should not happen. The log tells it from the sizes.
- **The log** (`overlay.log`) names both sizes and the scale when that notice comes, once until a picture fits again. So one line from a player tells what is wrong.

**Known and accepted:** in a window the dock can lie on the game's title bar, since the picture begins there. The player can drag it down, and its place is kept.

### 4. Who uses it

`leafpeek overlay` alone, since it is the only overlay whose pictures can come from a browser. `leafpeek run --overlay` stays as it is.

## Acceptance criteria

| | Criterion | Checked in |
|---|---|---|
| 1 | `share` is `window`, `monitor` or `browser` when the page says so; `unknown`, with one line in the log, for nothing and for `"application"`; `null` for a host without a browser. This holds for the reader in a page and `browser-app`; `host-process --browser` always says `unknown` | `tests/test_in_browser.py`, `test_browser_share.py`, `test_host_process.py`, `test_host.py` |
| 2 | The page of the reader hands on what `source().surface` says when the reading begins | `web/library/test/reader/reader.test.ts` |
| 3 | `browser_share.html` sends `displaySurface` as the browser gives it, and asks for at most 8192 × 8192 | `tests/test_browser_share.py`, on the page's text |
| 4 | `GameWindow.frame` is `kCGWindowBounds` on the Mac, and the visible frame on Windows; while minimised it stays the last one | `tests/test_mac_windows.py`, `tests/test_win_windows.py` |
| 5 | Frame (50, 100) of 1366 × 796, scale 2, a window share of 2732 × 1592: a box at picture (100, 156) is drawn at screen (100, 178) | `tests/test_placing.py` |
| 6 | Full screen: frame (0, 0) of 1920 × 1100, scale 1, drawing area (0, 20) of 1920 × 1080, picture 1920 × 1100: a box at picture (10, 10) is drawn at screen (10, 10) | the same |
| 7 | With that frame of criterion 5, 2734 × 1590 is drawn and 2735 × 1592 is not | the same |
| 8 | Not drawn: the title bar left out (2732 × 1536); a border all round (1380 × 803 at scale 1); half the size; no scale; no frame | the same |
| 9 | `monitor`, `browser` and `unknown`, each with a picture that would fit: the dock, that notice, no shape and no card. The dock's place and width stay the same while `areas` change | the same, and `tests/test_overlay_command.py` |
| 9a | The notice about the size comes after 2 seconds, the drawings go at once, and the log has one line with both sizes. A fitting picture in between starts the 2 seconds anew | `tests/test_overlay_command.py`, with a clock that the test moves |
| 10 | Without `share`, and with `null`, every shape is where it was before | the tests that exist, unchanged |
| 11 | On Windows, a stand-in window with a title bar: a box drawn at the corner of its inside covers that corner, to the pixel | `tests/platform_contract/test_win_overlay.py` (the Windows session) |

**What only the owner can try,** on Windows with the game: that the marks lie on the items, in full screen and in a window (`qa-plan.md`).

## Risks

| Risk | What is done |
|---|---|
| **Chrome's picture of a window on Windows is not the visible frame.** Assumed, never measured: no kept picture that was looked at shows a window there | The plan's step 0 measures it, without the game, when the owner says when. If it differs, the overlay draws nothing in a window and says so. It never draws in the wrong place |
| The size fits and the content is shifted by a border | No check of sizes sees that. The measuring compares a corner's place in the picture too |
| A window that lies partly outside the screen, or on two screens | Not known either. Step 0 measures the first |
| A game window at another scale than its screen's | The picture does not fit, and the notice comes |
