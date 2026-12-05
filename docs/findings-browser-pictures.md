# Reading pictures like a browser's: what it would take (measured 2026-12-05)

Browsers share a window as video frames. Chrome on a Mac sends NV12: brightness for every pixel, but colour only once
for each block of 2 × 2 pixels, in a reduced range (BT.709 "limited range"). The core's readers test exact colours,
so they read nothing from Chrome's pictures (the server epic's `spec/browser-capture-findings.md`). This report
measures, offline, how much of the status bar could be read if the readers were made to tolerate such pictures. It
changes no reader. It is for choosing how the LeafPeek server gets its pictures (design section 18, question 13).

## Method

`tools/measure_tolerant_reading.py` takes recorded pictures at 2560 × 1440, where the game draws its interface at
double size, and turns each into what NV12 keeps: once with the colour blocks lined up with the game's doubled
pixels, and once one pixel off (Chrome gives no guarantee which). It reads the status bar from each picture three ways:

1. **Today's readers**, unchanged.
2. **Repaired**: the game's doubled pixels are found by brightness alone, which NV12 keeps for every pixel (the
   owner's idea of calibrating on an element of the screen). Each game pixel is then rebuilt from its 2 × 2 block,
   giving the picture at the size the core reads.
3. **Repaired, with brightness deciding which pixels are lettering**, instead of the colour tests of
   `leafpeek/builtin/status_bar.py:76-88`. This is done inside the script only, at three brightness thresholds.

A value counts as right when it equals what today's readers read from the original picture, and as wrong when
something else is read. Pictures where the original reads nothing are left out.

```bash
.venv/bin/python tools/measure_tolerant_reading.py auto-session-20261204-105026 gains-2560 \
    auto-level-up-20261205-121803 auto-new-level-digit-20261204-102427 sizes-lg-2026-12-03 --every 5 --threshold 170 180 190
```

## Results

308 pictures from 5 recordings (every fifth frame). No value was ever read wrongly: each was either right or not
read. Shares of pictures read right:

| Picture | Level | EXP | EXP % | HP | MP | Name | Job |
|---|---|---|---|---|---|---|---|
| Lined up: today's readers | 100% | 100% | 100% | 100% | 100% | 100% | 0% |
| Lined up: repaired | 100% | 100% | 100% | 100% | 100% | 100% | 0% |
| One pixel off: today's readers | 0% | 0% | 0% | 0% | 0% | 0% | 0% |
| One pixel off: repaired | 0% | 0% | 0% | 0% | 0% | 100% | 0% |
| One pixel off: repaired, brightness above 170 | 100% | 0% | 0% | 100% | 100% | 100% | 0% |
| One pixel off: repaired, brightness above 180 | 100% | 100% | 100% | 100% | 100% | 100% | 0% |
| One pixel off: repaired, brightness above 190 | 100% | 0% | 0% | 0% | 0% | 100% | 0% |

The lined-up rows with brightness lettering are the same as the one-pixel-off rows and are left out.

## What it means

- **The simulation is kinder than Chrome.** Lined up, today's readers read everything but the job from the
  simulated pictures, yet they read nothing from Chrome's real ones. The likeliest reason (not measured) is that
  Chrome blends colour between neighbouring 2 × 2 blocks when it draws a frame, where the simulation repeats each
  block's colour. Everything below holds for the simulation; whether it holds for Chrome is untested.
- **Finding the game's pixels by brightness looks promising.** After the repair, the name reads in every picture
  whichever way the blocks fall, which suggests that the repair found the doubled pixels each time. The phase it chose
  was not recorded, and all the pictures were 1440 rows tall.
- **The numbers can be read again, but only just.** With brightness deciding the lettering, all the numbers read
  only at a threshold of 180. At 170 the EXP and EXP % fail; at 190 everything but the level fails. Why was not
  measured: perhaps the bright EXP bar behind the numbers counts as lettering below 180, and thin strokes are lost
  above it. A window that narrow is fragile, and real Chrome pictures differ from the simulation (60% of pixels
  exact between them), so the same threshold may not hold for them.
- **The job is never read**, even when lined up. Name and job are found by testing the bar's own colours to within
  2 or 3 levels (`status_bar.py:157-171`). The name survives the repair, but the job does not.
- **The sample is narrow.** Every fifth frame of 5 recordings on one computer at one size gives many near-identical
  pictures, so 100% here means "every scene tried", not a rate.

## The other readers

From reading their code, each would need its own change:

| Reader | What it tests exactly |
|---|---|
| Inventory | an empty slot by its exact colours (`builtin/slots.py:33`); items by a hash of the slot's pixels (`slots.py:37`), which any change of colour breaks; counts by exact digit colours (`slots.py:42-50`); mesos by pure black and white (`inventory.py:76-77`) |
| Shop | lettering of one exact colour (`shop.py:95`, `:109`, `:167`) |
| Item descriptions | lettering by colour (`descriptions.py:118`, `:135`) |
| Gain messages | colours within a range, measured per line (`gain_messages.py:130-171`): looser than the others, but not measured here |
| Double-size check | exactly repeated pixels (`engine/analysis.py:51-59`); the repair above replaces it |

Items are named by an exact hash of their pixels, so they would need a different way to recognise pictures, not a
looser test: the largest change of all.

## Conclusion for the owner

In the simulation, making the readers tolerate browser pictures works for the status bar's numbers and name. It needs the repair
step and brightness lettering, and it should be tested on real Chrome pictures from `leafpeek browser-check` with
the game before anything is built. The job, items and shops need more work, items the most. A capture program
installed by the player keeps today's exact readers working unchanged.
