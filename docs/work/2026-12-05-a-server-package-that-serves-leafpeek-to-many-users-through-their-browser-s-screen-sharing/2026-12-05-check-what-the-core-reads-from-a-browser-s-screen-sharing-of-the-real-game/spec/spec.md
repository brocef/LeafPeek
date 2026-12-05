# Spec: `leafpeek browser-check`

## Capability changes

- New `tools/browser-check`: as a player or developer, I can see whether my browser's screen sharing of the game
  gives pictures that LeafPeek can read.

## Problem

Chrome's sharing of a stand-in window delivered `NV12` frames that the readers could not read (epic,
`spec/browser-capture-findings.md`). Nobody has tried the real game, a normal Chrome, or Windows. Commands are
registered as `COMMAND` entries (`leafpeek/cli.py:18-25`); `examples/web_page.py:69-106` shows a page served only
to the same computer, with `Host` and `Origin` checks.

## Goals

1. One command and one button: the player shares the game's window and, within 30 seconds, sees the result.
2. The result says: browser, pixel format and colour space of the frames (where the browser can tell), picture size,
   whether the double-size interface was recognised, and what was read (level, EXP, HP, MP, name, job, mesos, named
   inventory items, shop rows), each as a value or the reason it was not read.
3. A short text the player can copy and send back, and the pictures kept in the data folder for the developer.

## Non-goals

- Changing readers, or reading pictures in any new way.
- Comparing against the Mac's own capture at the same time (only one program can take pictures of the game at a
  time on a Mac).

## Design

- `leafpeek/tools/browser_check.py` with `COMMAND = ("browser-check", ...)`, options `--port` (default 8771) and
  `--seconds` (default 20). It serves on `127.0.0.1` only, refuses requests whose `Host` is not its own address and
  POSTs whose `Origin` is not its own page, and opens the page with Python's `webbrowser` module.
- The page (`leafpeek/tools/browser_check.html`): a **Share the game's window** button calls `getDisplayMedia`
  (asking for a window). Once a second it takes one frame: through `MediaStreamTrackProcessor` where the browser has
  it (Chrome, Edge), which tells the pixel format and colour space, and otherwise from a `<video>` element. It draws
  the frame on a canvas at its own size, encodes PNG and POSTs it with the format, colour space, browser and time
  to encode.
- The command reads each picture with `analyse()` and the built-in extensions (`leafpeek/engine/analysis.py:74`),
  answers with the readings, and keeps the first picture and every fifth one, with their readings, in
  `<data folder>/browser-check/<date-time>/`. It refuses bodies over 40 MB and anything that is not a PNG.
- When the time is up, or the player presses Stop, the page shows the summary and the command prints it and ends.

## Acceptance criteria

1. `tests/test_browser_check.py` runs the command's server on a free port and POSTs a PNG of `frame_with("level-41")`
   (tests/test_status_bar.py): the answer has level 41 and the EXP that test expects, and one picture and its
   readings are written in the data folder.
2. The same test: a POST with another `Origin`, a request with another `Host`, a body over 40 MB (declared length),
   and a body that is not a PNG are each refused with 4xx, and write nothing.
3. The agent runs `leafpeek browser-check` in Playwright's Chromium, sharing a window that shows a recorded frame
   (the game is closed), and the page shows a summary with the pixel format `NV12`.
4. `leafpeek check-rules leafpeek/` and the whole test suite pass.

## Risks

- A browser without `MediaStreamTrackProcessor` (Firefox, Safari) gives no pixel format; the summary says "not told
  by this browser".
