# Spec: shifted frames, and what `layout_measure.py` predicts in full screen

Measured on 2026-12-19 from the recordings in the data folder. No code has been changed, the game was not started and nothing was
captured. The measuring scripts were one-off and are not kept; each result below says how it was obtained.

**Recommended:**

- Part 1: change no code. Correct `docs/findings-m0.md`. No new recording is needed.
- Part 2: correct `layout_measure.py` rather than remove it.

## Capability changes

None. Nothing a player can do changes, and `capabilities.yaml` is empty.

## Problem

### Part 1: does a shifted frame lose a row or column?

**Yes: exactly one line at the opposite edge.** The place was measured by looking for the "LV." badge pixel for pixel in every recorded
frame. The last row was then compared with the interface's own four last rows below the badge.

| Recording | Size | Frames | Moved | Interface's last row |
|---|---|---|---|---|
| `m0-p2-dell-2-2026-12-03` | 1366 × 768 | 645 (1 to 644, and 646) | 1 down | missing |
| `sizes-lg-2026-12-03` | 1920 × 1200 | 103 (373, and 375 to 476) | 1 down | missing |
| `sizes-lg-2026-12-03` | 1920 × 1080 | 78 (289 to 366) | 1 right, 1 down | missing |
| `m0-p2-dell-2026-12-03` | 1366 × 768 | 22 (1 to 22) | 1 right | present |
| `m0-smoke-2026-12-01` | 1366 × 768 | 20 (all) | 1 right | not compared: its colours predate the sRGB change |
| `m0-p2-settings-2026-12-03` | 1366 × 768 | 1 (118, during a drag) | 1 right | present |

- That is 869 frames. In the 3,314 other windowed frames where the badge was found exactly, the interface is in its usual place and its
  last row is there. No frame is moved left or up.
- No shift was seen at 800 × 600, 1024 × 768 or 1280 × 720, but only 23, 99 and 92 frames of those sizes could be measured.
- Recordings made before the capture was made sharp (2026-12-02, and some of 2026-12-03) are blurred, so a one-pixel move cannot be
  measured in them.

**What the edges hold**

| Line | Usual frame | Moved down | Moved right |
|---|---|---|---|
| Row 0 | a dark line, often black | in most frames one colour, such as (52, 50, 44): not the game's picture | as usual |
| Row 1 | the game's picture | the dark line | as usual |
| Last row | the interface's last row, (179, 163, 141) at the middle | the row before it, (62, 57, 49) | as usual |
| Column 0 | the game's picture | as usual | black |

The missing right column follows from the frame's width staying the same while the picture moves. It was not separately matched, because the
game's world moves between frames and the right edge has no fixed artwork.

### Part 1: what causes it?

**Not our removal of the title bar, and not our choice of pixels on a Retina screen.** The picture is already moved inside the window
picture that macOS gives us.

- **The cut is always the same.** It removes the window's height less the game's height from the top, and nothing from the left
  (`leafpeek/platform/mac/capture.py:153`). In `sizes-lg-2026-12-03` the place changes between frames 288 and 289, and between 374 and 375,
  while the size, and so the cut, stays the same. A cut from the top also cannot move a picture sideways.
- **We throw nothing away at the far edges.** The cut keeps every row to the bottom and every column to the right, so at one physical pixel
  per point the missing line was never in the captured picture.
- **It happens where `game_pixels` does nothing.** That function returns the picture unchanged unless the screen has two physical pixels per
  point (`capture.py:73`). The LG and Dell screens have one, and the shift occurs on both.
- **`game_pixels` does not choose wrongly.** 129 frames of `m0-p2-dell-2-2026-12-03` were doubled with the blocks starting one pixel late, as
  findings question 3 describes. It returned every game pixel exactly each time, with a smallest margin of 0.46 where 0 is a tie.
- **It follows the window being moved.** On the LG screen it begins after each drag and is gone after each change of resolution.

What remains is CrossOver, or macOS when it draws the window's picture. The recordings cannot tell those two apart. Nothing here depends on
which it is, so no collection task is proposed.

### Part 1: does it matter to a reader?

**Hardly: nothing is read wrongly, and one rare case is not read.**

2,694 frames spread over every recording of a size up to 1920 × 1200 were read by all seven built-in extensions. Each was then moved by one
pixel down, right, and both, with the same edge lines as above, and read again.

- **Moved down:** every value was the same in all 2,694 frames.
- **Moved right, `minimap_edge`:** it is 1 larger, which is correct, because the minimap is 1 further right.
- **Moved right, the inventory:** 18 frames (`sizes-lg-2026-12-03`, 122 to 139) become `off_screen`. There the inventory touches the right
  edge exactly, so its last column is lost and `leafpeek/engine/analysis.py:50` refuses the area.

That refusal is right. In frame 130, with a blank column in place of the lost one, the items in the last column of slots are no longer
recognised, though the other 24 slots read the same. The player can move the inventory one pixel to the left. By the same rule, any window that touches the bottom edge
would be refused in a frame moved down; no recording has one.

Real shifted frames agree. In all 869, the level, EXP, HP, MP, name and job are read and nothing is `off_screen`; the inventory (52 frames), an
NPC shop (30) and a player's shop (646) are read too. On both sides of the changes in `sizes-lg`, `dell-2` and `settings`, the frames looked at
give the same status bar, map and player shop. The panels are found by searching, and the status bar's search allows 3 pixels (`NEAR` in `leafpeek/builtin/status_bar.py`).

### Part 2: what is wrong with `layout_measure.py`

- **Its prediction does not know full screen.** `predicted` (line 87) uses the frame's height as the resolution's. For 1366 × 768 in full screen
  it says 1.5208; the tool itself measures 1.3168, and the rule in design 6.2 gives 1.3177. The measuring is right; only the prediction is wrong.
- **It measures one frame per window size** (line 132). `m0-p2-sizes-2026-12-03` holds four full-screen resolutions in frames of 1800 × 1168,
  so three of them are never shown.

### Part 2: does anybody still need it?

| Who | Needs it? |
|---|---|
| LeafPeek itself | No. Nothing under `leafpeek/` imports it. |
| `tools/investigate/filter_measure.py` | Yes. It imports `measure`, `Layout`, `read_frame` and the area's size, and is the evidence for findings question 5. |
| `tests/test_investigate.py` | Yes, four of its tests. |
| `2026-12-18-tell-ui-size-default-at-exactly-double-size-from-ideal-…` | Probably. It will have new full-screen recordings whose scale must be measured. |

**The finder in `leafpeek/` does not answer the same question.** It finds the status bar at 1×, or at exactly 2× by halving the picture
(`_scale` and `_doubled` in `leafpeek/engine/analysis.py`), and otherwise says `unsupported_display_mode`. It never measures a scale such as 1.3177.

Removing the tool would therefore mean moving most of it into `filter_measure.py`, and losing the only way to check the question 4 table.

## Goals

1. `docs/findings-m0.md` says what a shifted frame loses, what does not cause it, and what it means for readers.
2. `layout_measure.py` gives the right prediction in full screen.
3. It shows every layout in a recording, so that the question 4 table can be made again from the recordings.

## Non-goals

- Any change under `leafpeek/platform/`. Capturing a larger area might bring the lost line back, but this has not been tried and gains very little.
- Reading an inventory whose last column is missing.
- Finding out whether CrossOver or macOS moves the picture.
- Reading the interface at other scales than 1× and 2×.
- How a title bar is told from full screen: that is `2026-12-15-the-mac-s-window-list-tells-a-full-screen-game-window-from-one-with-a-title-bar`.

## Design

### Findings (part 1)

In question 3, the last sentence about the interface sitting "one pixel further left, right or down" is replaced by a short paragraph with the
answer above and the table of recordings. It says "right or down", since no recording that was kept shows a move to the left.

### The tool (part 2)

- **Prediction.** In place of one prediction from the frame's size, the tool works out what each resolution the game offers would give, in a window
  and in full screen, under Default and Ideal, by the rules of design 6.2: scale, left and top.
- **Which one fits.** It prints every combination whose scale is within 0.005 and whose place is within 4 pixels of the measurement. Some cannot be
  told apart: 1366 × 768 and 1920 × 1080 in full screen on a 1920 × 1080 screen give 1.4056 and 1.4063. It then prints both, and does not guess.
- **Every layout.** It measures every fourth frame of each size and prints a line when the layout differs from the one before.
- **Unchanged:** `measure`, `Layout`, `read_frame` and `groups`, so `filter_measure.py` is not affected.

A trial of this, outside the repository, measured 338 frames of four recordings in about four and a half minutes while other work was running. It
found the scale of all twelve rows of the question 4 table, at most 0.0003 from the table's measured values.

### Question 4 of the findings

One sentence is added to its evidence: the command that makes the table again, and the recordings it needs.

## Acceptance criteria

1. Question 3 of `docs/findings-m0.md` gives the six recordings and frames above, says that one line is lost at the opposite edge, that the
   title bar's removal and `game_pixels` do not cause it, and that an inventory touching the right edge is then reported `off_screen`.
2. `layout_measure.py m0-p2-sizes-2026-12-03 --one-x m0-p2-1366-sharp-2026-12-03:000010` prints four different layouts for 1800 × 1168 frames,
   with 800 × 600, 1024 × 768, 1280 × 720 and 1366 × 768 in full screen under Default among the combinations that fit, in that order.
3. The same command on `m0-p2-settings-2026-12-03` prints a 1366 × 768 full-screen Default line with a predicted scale of 1.3177, and a line at
   1× for Ideal. No line for an 1800 × 1168 frame gives 1.5208 as fitting.
4. New tests on made-up pictures cover a full-screen prediction with black bars, and two layouts at one frame size that are both printed. Each is
   seen failing before the change.
5. `filter_measure.py` prints the same scores before and after, for the three frames named in question 5.
6. No file under `leafpeek/` changes, and the full test suite and `tcw validate` pass.

**QA plan, for the orchestrator to post:** there are no product changes. QA confirms only that the findings read clearly. Nothing needs the game.

## Risks

- **The case at the right edge was tested only on frames moved by a script.** In the 869 real ones no inventory or shop is nearer than 159
  pixels to the right edge or 253 to the bottom.
- **A shift at 2× has not been seen.** Every 2560 × 1440 recording is full screen, where there is no title bar and the last rows are complete in the
  frames looked at. A window of that size that is moved by one pixel is untested.
- **Windows and browsers are not covered.** Every recording in the data folder was made on the Mac.
- **The tool is slow**, at most of a second per frame, because it tries 70 scales. That is acceptable for a tool run by hand.
