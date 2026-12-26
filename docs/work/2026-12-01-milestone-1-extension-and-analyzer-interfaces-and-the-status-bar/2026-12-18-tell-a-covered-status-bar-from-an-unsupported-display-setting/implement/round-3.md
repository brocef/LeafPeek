# Implement round 3: a browser's picture of a window

2026-12-26, code in 4c05ba06, on the branch `covered-bar-2` in the worktree `.claude/worktrees/covered-bar-2`. Merging into main is left to whoever moves the item on.
It answers the findings of a review of round 2, which the orchestrating session passed on; they are in no review round file.

## The cause

A browser's picture of a window holds the title bar. `default_scales` tried two things, and neither fits it:

- the picture's own height ÷ 768, which with a title bar is too large (1.448 for 1.406 at 1920 × 1080 with 32 rows);
- each game size in the middle of the picture, which is 16 rows too high there, where 4 are searched. With one scale from two ways, only the first place was kept.

Reproduced on made-up windows with 32 rows more: 0.33 at 1920 × 1080, 0.34 at 1920 × 1200 and 2560 × 1440, 0.37 at 2560 × 1600, 0.60 at 3840 × 2160.

## The mending

- **How the readers do it:** they count from the picture's bottom, where the game ends, and need no title bar's height. The scale does need the game's height.
- **`titled_windows`** knows such a window by its width: a game size's, or twice that on a Retina screen, with 1 to 48 rows (or 96) above the game.
- **Then only that size's scale is tried,** at the bottom, and none of the others. So nothing is tried in a window of 768 rows or less, where Default reads.
- **No whole screen is taken for one:** a test has 15 screens and every game size. The bound of 48 stays below the 64 rows by which a MacBook Air's 2560 × 1664 is taller
  than a game size.

## What the spec got wrong

Its Goal 2 lists the game's window and full screen, and not a browser's picture of a window. Its 720 browser pictures were all of UI Size Ideal, so they could show no miss.

## False answers, before and after

A script that only read the Mac's data folder, not kept, over 8,344 pictures:

| Pictures | Before | After |
|---|---|---|
| As stored: told as another scale | 208, all real Default | the same 208 |
| 8,081 of a game size, with a title bar of 28 rows added | 0 | 60, all real Default at 1920 × 1080 (0.989) |
| The same, with the bar painted over | 0 | 0 |
| 648 of 1366 × 768 made larger as Default does, with 32 rows and Chrome's colours, at each of 1920 × 1080, 2560 × 1440 and 3840 × 2160 | 0 | 610 at each; the other 38 show no readable bar as stored |

The highest score of a picture that is not Default was 0.609, and the lowest of one that is was 0.908. The bound is 0.79.

**Made-up pictures at Ideal:** every game size, with 0 to 46 rows of title bar, exact and in the colours of Chrome on a Mac and on Windows, those up to 1200 tall also doubled as on a
Retina screen, each with the bar whole, hidden, and covered in four ways: 1,764 pictures, none told before or after.

## Cost

Median of 200 runs, only without a readable bar, on a busy Mac:

| Picture | Before | After |
|---|---|---|
| 1920 × 1080, or 2560 × 1440, without a title bar | 0.32 or 0.53 ms | the same |
| 3840 × 2160 without one | 2.16 ms | 2.17 ms |
| 1366 × 768 with one | 0.17 ms | 0.00 ms |
| 1920 × 1080 or 2560 × 1440 with one | 0.39 or 0.68 ms | 0.08 or 0.09 ms |
| 3840 × 2160 with one | 2.75 ms | 0.55 ms |

From 1440 rows on this counts all five searches of one picture: the whole one and the four halved ones.

## Tests

- **New:** seven heights of title bar at five sizes; Chrome's colours from both systems, and a Retina screen; the sentence through the engine and the host from such a picture; Ideal at
  every size with and without a title bar; no scale tried where Default reads.
- **The four parts without a test have one:** the filtered badge, the scale 2 left out, `reader:` in `now.py`, and the cleaned text of `problem_ended`.
- **Seen failing** with each of the four taken away, and with the title bars, the Retina windows and the scale 1 left out taken away.
- **The filtered badge is worth little:** drawn plain, it scores 0.004 to 0.006 less in most made-up pictures, and passes the bound too.
- **Near tests, 23 files:** 2,752 passed, 4 skipped. `test_reader_in_browser.py` ran, but for one test that needs the built web library and one for Windows.
- **Not run:** the full suite, the timing tests, and anything on Windows.
- `leafpeek check-rules leafpeek/` exits 0.

## Where it still says nothing

- Default at exactly double size: a window of 2732 × 1536, or 1280 × 720 in full screen on 2560 × 1440.
- A browser's share of a whole screen with the game in a window; a title bar above 48 rows; a window made larger or smaller by the browser or the system.
- Halved pictures after a change from Ideal at the same window size (design 6.2, "Limit").

No real browser picture of UI Size Default exists yet. The QA plan asks for one.

## Records

docs/compatibility.md (a list of where the sentence shows, and where not), design 6.2, the release note, and the QA plan as a comment. The capability records hold as they are.
