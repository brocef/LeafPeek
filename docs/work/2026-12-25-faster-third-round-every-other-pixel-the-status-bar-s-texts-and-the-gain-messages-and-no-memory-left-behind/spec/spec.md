# Spec: faster, third round

## Capability changes

None. Every value stays the same; only time and memory change.

## Problem

Measured on 2026-12-25 on the owner's Mac (Apple M5 Max) with other work going on, over stored recordings, code 1196259b.

**At the usual 4 pictures a second LeafPeek is light already.** Share of one processor core:

| Part | Grinding | A player's shop with hovers | 2560 × 1440, shop and inventory |
|---|---|---|---|
| Reading (the engine) | 3.0 % | 6.0 % | 6.6 % |
| Plugins' programs, all together | 0.9 % | 1.7 % | 1.0 % |
| Checking and passing on their drawings | 0.5 % | 0.7 % | 0.6 % |
| The host's step, 10 times a second | 0.3 % | 0.3 % | 0.5 % |
| The overlay's view and its shapes, 10 times a second | 0.6 % | 0.7 % | 0.7 % |

Loading the program's modules takes 0.12 seconds.

**In a picture, three things are done that need not be:**

- **Every other pixel.** Where the interface is drawn at double size, NumPy takes every other pixel of the whole picture: 2.4 ms at 2560 × 1440 (`leafpeek/engine/analysis.py`, `decided_start`). With the
  inventory or an NPC shop open, learning does it a second time (`interface`). That is up to 4.9 of 13.8 ms.
- **The job and the name** are read anew in every picture, though they look the same: 0.8 of 4.2 ms with nothing open (`leafpeek/builtin/status_bar.py`). The round before left them out as cheap.
- **The exact search** tests a second pixel over the whole picture also where the first one leaves nothing: 0.1 ms for each of five windows (`leafpeek/engine/find.py`, `places`).

The gain messages take 1.5 to 2.4 ms. They have their own item, 2026-12-24-the-gain-messages-read-a-little-faster-two-shortcuts-with-the-same-answers.

**In a browser's pictures** the search for a description's white line takes 2.2 to 3.2 ms with a shop open, most of it in steps over two or three channels at a time, which NumPy does slowly
(`leafpeek/builtin/descriptions.py`, `_near_line_boxes`).

**The pointer's hand keeps 600 MB** (found while building, on every system; `leafpeek/builtin/pointer.py`, `_inside`). For each size of area it was searched in, the 32 used last, it held 27 tables with a
number for each place: 21 MB for a shop's window. With the mouse on equipment, the area is cut from the picture at the description, so it has a new size nearly every time. Over the long session of 955 pictures the
program grew to 878 MB. Working the tables out for a new size also takes several milliseconds.

**On the Mac, memory grows as long as LeafPeek runs.** macOS puts what it hands out in an "autorelease pool", and frees it when that pool closes. LeafPeek closes none.

| Where | For each call | An hour |
|---|---|---|
| The overlay, 10 times a second, with six buttons | 8.4 KB | 294 MB |
| The engine, 4 times a second | 2.1 KB | 29 MB |
| While there is no game window, every 2 seconds in both | 68 KB | 240 MB |

## Goals

1. Reading a picture while grinding, and at 2560 × 1440 with windows open, takes at least a quarter less processor time.
2. On the Mac, asking for the window list and drawing the overlay leave next to nothing behind.
3. The hand's tables take no more room for more sizes.
4. Every value, reason, area, unread part and event stays as it is, byte for byte.

## Non-goals

- `leafpeek/plugins/market_analyzer/`, `leafpeek/builtin/player_shop.py`, `leafpeek/helpers/shop_slots.py`: others change them now. Their slow places are reported.
- Drawing the overlay on the Mac only when something changed. It is larger than this round may change under `leafpeek/platform/`.
- Fewer pictures, a reader that is not run, a new package.

## Design

- **Every other pixel by OpenCV.** Its nearest pixel, for a picture halved exactly, is each block's first one. A side with an odd number of pixels goes the way of before.
- **The job and the name keep their answers** by the one way there is for it, `@kept` (`leafpeek/engine/kept.py`): the key is every byte of the area, the font set, and whether the picture is a browser's.
- **The second pixel** is tested over the whole picture only where the first leaves more than 1,000 places. Every pixel is tested at every place left all the same, in the same order.
- **The white line:** the same sums and limits, channel by channel with OpenCV.
- **The hand's tables** are held for an area of 32 by 32 alone. How many pixels of a form fall inside an area depends only on how much of its square is cut off, so every larger area has the same numbers.
- **A pool for each call,** around the body of `_window_list` and around one drawing of the Mac's canvas. What leaves `_window_list` is turned into Python's own values inside it.

## Acceptance criteria

1. Over every stored picture that can be replayed, in its order, old and new give the same checksums of values, reasons, areas, unread parts, events and accepted values. Every third picture of the recordings also as
   a browser would send it. The number compared is told.
2. Old and new timed in turn at least 5 times over the same pictures, with the spread. Goal 1 is met, and no kind of picture takes longer.
3. Memory for each call, over thousands of calls, before and after. A test fails without the pools, needs no pause, and causes no question by macOS.
4. A test for each change that fails when it is broken. The full suite, `check-rules` and `tcw validate` pass.

## Risks

- **OpenCV on another system could choose another pixel.** The test compares both ways over many sizes and will run on Windows too. Windows was not measured here.
- **The hand's counts are now rounded** to whole numbers. On the Mac they were whole before (off by at most 2e-12). On Windows a correlation is up to 0.00018 off, so at an exact tie the answer is now the one the Mac gives. That needs the picture's own counts rounded too, which review round 1 added.
- **A key that lacks something** would give an old name for a new one. The step gets the area alone, and `@kept` refuses it the rest of the picture.
- **An object of the system used after its pool closed** would end the program. Nothing but plain values leaves `_window_list`, and Python holds the canvas's windows itself.
