# Pictures from a browser: what was measured on 2026-12-05

Measured by the agent on the project owner's Mac (Apple silicon, macOS 26; displays: the built-in Retina screen and two
2560 × 1440 monitors at normal size), with the game closed. The scripts are not in the repository; the method is
described here so that it can be repeated.

## Method

- Chromium from Playwright 1.5x, started with `--auto-select-desktop-capture-source=<title>` so that the sharing
  picker chooses a window or screen by itself. `getDisplayMedia`, then one frame read with
  `MediaStreamTrackProcessor`, drawn on a canvas and saved as PNG.
- The game was replaced by a picture of it: frame 50 of the recording `auto-session-20261204-105026`, halved to
  1280 × 720 (the size the core reads when the game draws its interface at double size), shown in Preview.
- The same Preview window was also captured with ScreenCaptureKit, as `leafpeek/platform/mac/capture.py` does,
  to separate what Preview changes from what Chrome changes.
- Each capture was lined up with the original, and read with `leafpeek.engine.analysis.analyse` and the built-in
  extensions.

## Results

| | Pixel format | Exact pixels | Within 8 levels | Read |
|---|---|---|---|---|
| The original file | — | 100% | 100% | level 43, EXP 36882, HP 1425, MP 760, 28 of 30 slots named, shop found |
| ScreenCaptureKit of the Preview window | BGRA | 84.5% | 100% (worst 6) | level, EXP, HP, MP; 5 slots named |
| Chrome, sharing that window | NV12 | 48.8% | 93.7% (worst 148) | nothing on the status bar; 0 slots named |
| Chrome, sharing a 2560 × 1440 monitor | NV12 | not compared | | |
| Chrome, sharing a tab | I420 | not compared | | |

NV12 and I420 are video formats: brightness is kept for every pixel, but colour only for each 2 × 2 block, and in a
reduced range (BT.709, "limited range"). That loses the exact colours that the readers and the display-mode check use.

**A simulation** of that format, applied to the whole 2560 × 1440 frame in Python:

- with the 2 × 2 colour blocks lined up with the game's doubled pixels: the status bar still reads (level, EXP, HP,
  MP, name), but no item is named and the shop is not found;
- with the blocks one pixel off: the double-size interface is not recognised (`leafpeek/engine/analysis.py:51-59`
  needs exactly doubled pixels) and nothing is read.

The real Chrome capture differs from the simulation too (60% of pixels exact between them), so Chrome changes more
than the format alone.

**Firefox**, sharing the main screen, against a native screenshot: 0.6% exact, 84% within 16 levels. Not conclusive,
since that screen uses a wide colour profile. Safari was not tried.

## What it means

On this Mac, Chrome's screen sharing does not give pictures that the core can read. The spec's part 1 was meant to
find this out before anything else was built.

## `leafpeek browser-check`, first run (2026-12-05)

Run by the agent in Playwright's Chromium (Chrome 159), sharing the Preview window with the halved frame: 6 pictures,
pixel format `NV12`, colour space BT.709 limited range, 2560 × 1710 (the window, with Preview's toolbar, on a Retina
screen). Nothing was read, as expected for that window. The run shows that the check works end to end; the result
that matters is the owner's, with the real game.

How far tolerant readers could get on such pictures is measured offline in `docs/findings-browser-pictures.md`.

## The owner's run with the real game (2026-12-05, 17:07)

Chrome 158 on Mac, the game full screen at 2560 × 1440 with its interface at double size, `NV12`. As first run, the
check read nothing, but not because of the pictures: the core's double-size test needed exact copies, one picture's
blocks started a row lower, and three of the status bar's limits were a little too strict. Chrome's pictures differed
from the Mac's own capture by less than 1 in 255 on average over the status bar. Once those were fixed (work item
`2026-12-05-read-double-size-interface-pictures-from-a-browser-s-screen-sharing`), all five kept pictures read every
status bar value right. This corrects the first measurement for the double-size interface: there, Chrome's pictures of
the status bar can be read. The interface at normal size, items and shops are still open questions.

## Two more runs with the real game (2026-12-05, 21:06 and 21:11)

- **Normal-size interface** (the game in a 1366 × 768 window): Chrome sent full-size pictures, and the status bar was
  found, but nothing on it was read in any of 30 pictures. The test simulation fails the same way with its noise
  off: the colour shared per 2 × 2 block is enough on its own to spoil one- and two-pixel-wide digits. Filed as
  `2026-12-05-read-a-normal-size-interface-from-a-browser-s-screen-sharing`.
- **Double-size interface** (2560 × 1440), with the fix: every status bar value read in 40 of 40 pictures. The
  inventory window was found and its mesos read, but empty slots counted as filled. An open shop was never found,
  because the shop reader needs exact colours. Filed as
  `2026-12-05-read-the-inventory-and-shops-from-a-browser-s-screen-sharing`.

After the change in `2026-12-05-read-a-normal-size-interface-from-a-browser-s-screen-sharing`, the seven normal-size
pictures of 21:06 read level, EXP, HP and MP right; name and job are reported covered, as that item intends.

## Checking that change with the real game (2026-12-05, 22:36, and 2026-12-06, 00:01)

- **A 1366 × 768 window on the Mac's Retina screen** (22:36): the screen draws every pixel as a 2 × 2 block, so Chrome
  sent 2732 × 1592 pictures of a doubled interface. All 7 pictures were recognised as double size and read every status
  bar value, name and job included. Only 7 pictures came in 30 seconds, against about one a second in other runs; why
  is not known.
- **The same window on a screen that does not double pixels** (00:01): 1366 × 796 pictures, 30 in 30 seconds, none
  taken for double size. Level, EXP and its percentage, HP and MP were read in every kept picture and agree with the
  picture by eye. Name and job were read right as well, although the change only promises "covered" for them.

After `2026-12-05-read-the-inventory-and-shops-from-a-browser-s-screen-sharing` (2026-12-06), the nine double-size pictures of
21:11 read the inventory (tab, mesos, empty slots, all 28 items and counts) and the shop (all 12 rows, tabs, buy-back, mesos) right,
when the picture is marked as coming from a browser.
