# Milestone 0 findings

Answers to the ten questions of `docs/design.md` section 17. Recordings are named as in `~/LeafPeekData/recordings`,
which is never committed, because whole frames show other players.

**State on 2026-12-03:** every question has an answer. Three details were put off by the project owner or left open: the
percentage-only EXP bar (question 6) and the macOS permission prompts (question 9), each with its own work item, and the map
name's font (question 7).

The recordings were made with `leafpeek record` while the project owner changed the game's settings, instead of with the three
guided collections that were planned.

## 1. Does ScreenCaptureKit capture the window repeatedly, with the right reasons?

**Answer:** yes: for ten minutes at 4 per second, and with the window minimised, closed, resized or covered. A missing permission
was only simulated.

**Evidence:** `m0-ten-minutes-2026-12-02` has 2,400 frames in 599.8 s and no failures. `m0-interruptions-3-2026-12-02`
has `minimized` failures while minimised, then frames again, and `window_lost` followed by `window_gone` on closing.
`tests/platform_contract` checks on the running game that `close()` during a capture returns within a second. A missing
permission was only simulated, by replacing the system's answer.

**Effect on the design:** section 5.1 now says that some frames must not be read, and why their size does not tell.

Changing the game's resolution, including into and out of full screen, caused no failures (`m0-p2-sizes-2026-12-03`: 240
frames, 0 failures). While the Mac's screens were asleep, captures failed with `off_screen`, because macOS then reports
no active screens; frames should return when they wake, which has not been tried.

A window covered by another is captured as if it were not covered: the project owner dragged a window over the game during
`m0-p2-settings-2026-12-03` (from 59 s), and there were no failures, no repeated frames, and no trace of the other window in
the status bar.

While the window is minimised, restored or opened, frames have sizes that are not game sizes (80 × 113, 829 × 549, 1365 × 796), some
with the title bar still on (part 1's recordings of 2026-12-02). While the game changes resolution, a frame can have the right size and
still hold a half-changed picture (`m0-p2-settings-2026-12-03`, frame 000039: 1366 × 768, with the picture 1184 wide). Checking the size is therefore not enough to skip such frames.

## 2. Does `CGWindowListCreateImage` still work on macOS 26?

**Answer:** yes, on macOS 26.6.2, but LeafPeek should not use it.

**Evidence:** `~/LeafPeekData/notes/probe-2026-12-03.txt` and the pictures beside it. It gave a 1366 × 768 picture
after the title bar. A separate run on 2026-12-03, whose output was not saved, took 25 ms on average over 20 captures, against about
65 ms for ScreenCaptureKit. On the Retina screen its pixels differ from the game's own (by 15 of 255 on average on the "LV." badge).

**Effect on the design:** section 5.3 no longer keeps it as a fallback: ScreenCaptureKit works, and Apple has deprecated this call.

## 3. Is the frame size the game's drawing size on a Retina screen?

**Answer:** yes at 1366 × 768, but size alone was not enough: the frames were blurred, and their colours duller, until
the capture was changed.

On a Retina screen macOS shows each game pixel as a block of 2 × 2 physical pixels. The blocks do not line up with whole
points: the drawing starts one physical pixel to the right and one down. A picture asked for at point size therefore
mixes neighbouring game pixels. Capturing at physical size and keeping one pixel of each block gives the game's own
pixels back. The built-in screen also has its own colour space, so pictures are now asked for in sRGB.

**Evidence:** on the built-in screen (backing scale 2), the status bar's artwork was compared with the same artwork in a
frame from a Dell screen (`m0-smoke-2026-12-01`, frame 000006). 1 is a perfect match.

| Recording | Capture | Worst match |
|---|---|---|
| `m0-p2-1366-2026-12-03` | at point size | 0.932 |
| `m0-p2-1366-sharp-2026-12-03` | at physical size, one pixel of each block | 0.999 |

In the second, the level, names, labels and HP numbers are identical in all 120 frames compared over two minutes. In the
physical-size capture, 99.7% of the 2 × 2 blocks are one colour.

**Effect on the design:** sections 5.1 and 5.3 are changed. Recordings made on the Retina screen before this change must
not be used for templates.

With sRGB, the two screens give identical pixels: the "LV." badge, the HP, MP and EXP labels and part of the HP bar do not
differ at all between a frame from a Dell screen (`m0-p2-dell-2-2026-12-03`, frame 000660) and one from the built-in
screen (`m0-p2-1366-sharp-2026-12-03`, frame 000010).

The window can also be dragged between the two screens while recording. That first failed: the capture kept the old
screen's scale and lost most of the detail (`m0-p2-dell-2026-12-03`, from 27 s). It now uses the scale of the screen the
window is on, and `m0-p2-dell-2-2026-12-03` is sharp before and after the drag.

**The game's picture can sit one pixel further right or down in a frame, which then lacks one line at the opposite edge** (measured on
2026-12-19). So positions must not be fixed to the window's edge. These are all the frames where it was found:

| Recording | Window | Frames | Moved |
|---|---|---|---|
| `m0-p2-dell-2-2026-12-03` | 1366 × 768 | 1 to 644, and 646 | down |
| `sizes-lg-2026-12-03` | 1920 × 1200 | 373, and 375 to 476 | down |
| `sizes-lg-2026-12-03` | 1920 × 1080 | 289 to 366 | right and down |
| `m0-p2-dell-2026-12-03` | 1366 × 768 | 1 to 22 | right |
| `m0-smoke-2026-12-01` | 1366 × 768 | all 20 | right |
| `m0-p2-settings-2026-12-03` | 1366 × 768 | 118 | right |

In the 3,314 other windowed frames where the status bar's artwork was found exactly, the picture is in its usual place. Blurred recordings from before the
capture was changed could not be measured. The lost row was seen; the lost column follows from the frame's width, which stays the same.

**LeafPeek does not cause it.** Removing the title bar always cuts the same rows from the top, while the shift comes and goes at one
window size, and goes sideways too. Keeping one pixel of each block (`game_pixels`) is not the cause either: the shift also occurs on the Dell and LG
screens, where that step does nothing. It comes from CrossOver or macOS; the recordings do not tell which.

**Nothing is read wrongly because of it.** Every status bar value is read in all 869 shifted frames. One case is not read: an inventory that touches the
right edge exactly loses its last column in a frame moved right, and is reported `off_screen`. That was seen on frames moved by a script.

## 4. Where is the interface laid out, and how is it enlarged?

**Answer:** it follows design section 6.2 in every combination measured: a 1024 × 768 area centred along the bottom,
at 1× up to 768 pixels tall, at height ÷ 768 above that under UI Size Default, and at 1× under Ideal. **Full screen is different from what the design assumed.**

The game's Resolution menu offers each size twice, in a window and "(Full Screen)". In full screen the game's picture is
stretched to fill the screen, keeping its shape, with black bars where it does not fit. Under UI Size Default the interface
is stretched with it. Under Ideal it is not: it stays at 1×, centred along the bottom edge of the stretched picture.

**Evidence:** `m0-p2-sizes-2026-12-03` and, for 800 × 600 and 1280 × 720 in a window, the first 27 seconds of
`m0-p2-dell-2026-12-03`, on the built-in screen; and `m0-p2-dell-2-2026-12-03` on a Dell screen. UI Size "Default Ratio"
unless the table says otherwise, measured against a 1× frame. The
predicted scale is the smaller of screen width ÷ resolution width and screen height ÷ resolution height, times the interface's own scale
(height ÷ 768 for 1920 × 1080 under Default).

| Resolution | Frame | Picture inside the frame | Predicted scale | Measured scale |
|---|---|---|---|---|
| 1366 × 768, window | 1366 × 768 | all of it | 1 | 1.0000 |
| 1024 × 768, window | 1024 × 768 | all of it | 1 | 1.0000 |
| 800 × 600, window | 800 × 600 | all of it | 1 | 1.0000 |
| 1280 × 720, window | 1280 × 720 | all of it | 1 | 1.0000 |
| 800 × 600, full screen | 1800 × 1168 | 1560 wide, bars left and right | 1.9467 | 1.9487 |
| 1024 × 768, full screen | 1800 × 1168 | 1558 wide, bars left and right | 1.5208 | 1.5195 |
| 1280 × 720, full screen | 1800 × 1168 | 1014 tall, bars above and below | 1.4063 | 1.4055 |
| 1366 × 768, full screen | 1800 × 1168 | 1014 tall, bars above and below | 1.3177 | 1.3175 |
| 1366 × 768, window, UI Size Ideal | 1366 × 768 | all of it | 1 | 1.0000 |
| 1366 × 768, full screen, UI Size Ideal (`m0-p2-settings-2026-12-03`) | 1800 × 1168 | 1012 tall, bars above and below | 1 | 1.0000 |
| 1920 × 1080, full screen, Dell | 1920 × 1080 | all of it | 1.4063 | 1.4055 |
| 1920 × 1080, full screen, Dell, UI Size Ideal | 1920 × 1080 | all of it | 1 | 1.0000 |

The stretching is bilinear (each screen pixel is a blend of the nearest game pixels). Drawing the 1× status bar that way
matches the real frames at 0.991 to 1.000 in every area and mode; copying pixels without blending matches at 0.856 to 0.970.
These scores come from a one-off script that was not kept. `filter_measure.py` gives the same kind of score for bilinear drawing.

`tools/investigate/layout_measure.py RECORDING --one-x m0-p2-1366-sharp-2026-12-03:000010` gives the table's scales again, for
`m0-p2-sizes-2026-12-03`, `m0-p2-settings-2026-12-03`, `m0-p2-dell-2026-12-03` and `m0-p2-dell-2-2026-12-03`.

**Effect on the design:** sections 5.1 and 6.2 now describe full screen.

**Not collected:** windows 1440 pixels tall or more, which no screen here can show (2560 × 1440 and 2560 × 1600, and whole-step
enlargement with them). The built-in screen offers resolutions up to 1366 × 768 only.

## 5. Can the filter be imitated by drawing?

**Answer:** yes, at both scales measured: 1.406× and 1.318×. Larger ones have not been recorded; the lower
full-screen resolutions on the built-in screen would give 1.52× and 1.95×.

**Evidence:** `tools/investigate/filter_measure.py` on `m0-p2-dell-2-2026-12-03`: frame 000660 (1×), 000690 (filter off) and
000716 (filter on), all with the same level and EXP. 1 is a perfect match. The spec's rule is that the third column must be
within 0.02 of the second.

| Area | Plain drawing, filter off | Sharpened drawing, filter on | Plain drawing, filter on |
|---|---|---|---|
| "LV." badge | 0.9995 | 0.9993 | 0.9903 |
| EXP numbers | 0.9998 | 0.9996 | 0.9734 |

At 1.318× (1366 × 768 full screen on the built-in screen; `m0-p2-settings-2026-12-03` frames 000010 and 000062, and
`m0-p2-sizes-2026-12-03` frame 000190 with the filter off):

| Area | Plain drawing, filter off | Sharpened drawing, filter on | Plain drawing, filter on |
|---|---|---|---|
| "LV." badge | 0.9992 | 0.9989 | 0.9903 |
| EXP numbers | 0.9977 | 0.9964 | 0.9726 |

The sharpening is the reference project's: the enlarged picture plus 1.1 times its difference from a copy blurred by
0.55 × scale pixels. At 1.406×, three other pairs of frames gave the same scores, and the average difference from the real filtered frame
was 1.8 of 255 for the badge and 1.1 for the EXP numbers (the differences come from a one-off script that was not kept).

**Effect on the design:** templates for `smooth_filtered` are drawn from 1× templates, as sections 6.2 and 10 now say.

## 6. Which EXP display formats exist?

**Answer so far:** one seen: the number followed by the percentage in brackets, such as `57,608[17.77%]`.

**Evidence:** `example-20261202-142230`, frame 000041.

The reference project knows a second one, the percentage alone, such as `[58.47%]`, which it says appears from about
level 57 (`docs/findings-m0-situations.md`, "EXP display formats").

The Graphics and Game tabs of the game's options have no setting for it (`m0-p2-settings-2026-12-03`, frames 000067 and
000073). The Sound, Social and Controller tabs were not recorded.

**Effect on the design:** none. Section 6.6 already allows for both formats.

**Still to do:** the percentage-only format is **not collected**: it needs a character of about level 57 or more, and the project owner has none yet (2026-12-03). It is
tracked as its own work item.

## 7. Which font does each kind of text use?

**Answer:** there are two kinds of text, as design section 9 says. The level, the HP, MP and EXP numbers and the button
labels are artwork. Names, chat and most other text are drawn in **Arial**, without smoothing. Section 9 expected Bitstream
Vera Sans on this Mac, because CrossOver's settings replace Arial with it; that is not what the game shows.

| Text | Best match | Next best font |
|---|---|---|
| Character name (status bar) | Arial, 12 pixels: 1.000 | Tahoma 0.719 |
| Job name (status bar) | Arial, 12 pixels: 0.925 | Tahoma 0.711 |
| Name tag under a character | Arial, 12 pixels: 1.000 | Verdana 0.810 |
| Shop price | Arial, 12 pixels: 1.000 | Verdana 0.541 |
| Shop log | Arial, 12 pixels: 0.974 | Tahoma 0.625 |
| Chat line | Arial, 14 pixels: 1.000 | Tahoma 0.681 |
| Quest helper title | Arial, 11 pixels: 0.994 | Tahoma 0.876 |
| "You received EXP" line | Arial, 12 pixels: 0.991 | Tahoma 0.641 |

The map name on the minimap is smoothed and was not identified. Arial at 12 pixels comes closest (about 0.7), ahead of Noto
Sans KR, the font the game ships.

**Evidence:** `tools/investigate/font_measure.py` on `m0-p2-settings-2026-12-03`, frame 000150, and for the EXP line
`m0-smoke-2026-12-01`, frame 000003. 1 is a perfect match. The fonts
compared were Arial, Tahoma, Verdana and Bitstream Vera Sans, at 9 to 15 pixels. They are the Mac's own copies of the first
three. A real Windows Arial was not compared.

**Effect on the design:** section 9 now says Arial on this Mac.

**Left open:** the map name's font. The map name reader is planned for milestone 3.

## 8. How long does one capture take?

**Answer:** usually 60 to 110 ms, depending on the size and on what else the Mac is doing. Single captures took up to 335 ms.

**Evidence:** `tools/investigate/timing.py`, 480 captures each while the game was running. "95%" means that 95 of 100
captures took that long or less.

| Recording | Capture | Median | 95% | Slowest |
|---|---|---|---|---|
| `m0-p2-1366-2026-12-03` | at point size | 63.5 ms | 128.1 ms | 192.9 ms |
| `m0-p2-1366-sharp-2026-12-03` | at physical size | 66.7 ms | 91.0 ms | 176.9 ms |

With the resolution changed during play (`m0-p2-sizes-2026-12-03`):

| Frame | Captures | Median | 95% | Slowest |
|---|---|---|---|---|
| 1024 × 768 | 19 | 72.0 ms | 75.5 ms | 76.1 ms |
| 1366 × 768 | 131 | 74.2 ms | 81.3 ms | 183.5 ms |
| 800 × 600 (`m0-p2-dell-2026-12-03`) | 23 | 68.9 ms | 73.7 ms | 73.8 ms |
| 1280 × 720 (`m0-p2-dell-2026-12-03`) | 31 | 77.9 ms | 115.8 ms | 125.5 ms |
| 1920 × 1080 (full screen on a Dell, `m0-p2-dell-2-2026-12-03`) | 73 | 62.5 ms | 83.2 ms | 123.9 ms |
| 1800 × 1168 (full screen) | 90 | 94.6 ms | 105.0 ms | 115.9 ms |
| 1366 × 768 (`m0-p2-settings-2026-12-03`) | 141 | 89.6 ms | 130.1 ms | 334.9 ms |
| 1800 × 1168 (`m0-p2-settings-2026-12-03`) | 75 | 109.5 ms | 119.7 ms | 125.9 ms |

**Effect on the design:** none. The median at every size leaves more than half of the 250 ms between captures free. A slower capture
only makes the next pass late (section 6.1).

## 9. What are the macOS permission prompts and reminders?

**Answer so far:** the permission belongs to the terminal application, and `leafpeek doctor` names it and the setting to
open.

**Evidence:** `leafpeek/platform/mac/permissions.py`, and `tests/test_record_and_doctor.py`, which simulates a missing permission. The
message has not been seen with the permission really turned off.

**Effect on the design:** section 5.3 says that the reminders are not recorded yet.

**Put off by the project owner (2026-12-03):** what macOS shows when the permission is turned off and on again, and whether it
repeats a reminder. It is its own work item.

## 10. The list of game situations from the reference project

**Answer:** 84 situations, in `docs/findings-m0-situations.md`, each with how the reference project handles it, the code
location, whether the framework, a helper or the example program should handle it, and the design section that covers it.

**Evidence:** the reference project's source at commit 97049b7. Every code location was checked to exist, and a random 14
of them were opened and match. The list says which files were read only in part; the two ranges of the main program most
likely to hold more situations (its map log and its update loop) were read afterwards and added none.

**Effect on the design:** 24 situations that the framework or a helper should handle are not covered. They are listed in
that file under "Not yet in the design", and in design section 18, to be settled in the milestone that builds each part.
