# Spec: tools/learn_pictures.py halves a tall frame only when the interface is drawn at double size

## Capability changes

None. This is a bug in a developer tool; no capability or taxonomy term covers how it halves frames (`capabilities.yaml` is empty).

## Problem

- `tools/learn_pictures.py:39`, in `frames()`, gives every frame 1440 or more pixels tall as `pixels[::2, ::2]`, and every
  shorter frame as it is. It never asks whether the interface is really drawn at double size.
- The engine asks `_scale` (`leafpeek/engine/analysis.py:62-70`): 2 only when the frame is at least 1440 tall, both sides are
  even, and the status bar's strip at the bottom is an exact double (95% of 2 x 2 blocks equal) and not all black. Then it reads
  `pixels[::2, ::2]` (`analysis.py:179-181`); otherwise the frame at full size.
- So a tall frame with the interface at normal size (UI Size Small, or a large display that is not doubled) is halved by the
  tool but read at full size by the engine. The tool then finds no shop or inventory, or reads them from a damaged picture.
  Checked: `_scale` gives 1 for made frames of 1280 x 1600, 2560 x 1440 and 1366 x 1440 with the status bar at normal size, and
  2 for a 1280 x 800 frame repeated to 2560 x 1600.

## Goals

- `frames()` halves a frame exactly when `_scale` gives 2, with `pixels[::2, ::2]`, as `_analyse` does for an exact double.

## Non-goals

- The engine's second way of halving (`_doubled`, `analysis.py:183-189`), for near copies sent by a browser. The tool reads the
  game's own recordings, whose doubled frames are exact copies, and it learns exact colours, which a browser's picture lacks.
- Changing `_scale` or anything else in the engine, or `leafpeek/platform/`.
- Running the tool for real; it rewrites `leafpeek/tables/pictures.json`.

## Design

- Import `_scale` from `leafpeek.engine.analysis` and halve when it gives 2, as `tools/cut_pointer_hand.py:91-92`
  (`frame_as_read`) already does.

**Sweep** (grep for `[::2, ::2]`, `>= 1440` and `_scale` in `tools/`, `leafpeek/` and `tests/`):

- Same defect, fixed here: `tools/learn_pictures.py:39` only.
- Already uses `_scale`: `tools/cut_pointer_hand.py:91`, `tests/test_pointer_hand.py:100`.
- Not the same job, left as is:
  - `leafpeek/tools/build_templates.py:61-68` halves only when no status bar is found at full size but one is found halved,
    and refuses unless the level badge is an exact double. That is a stricter check of its own, not a blind halving.
  - `tools/investigate/layout_measure.py:100` predicts the interface's scale from a size; it halves no picture.
  - `tests/test_descriptions.py:311,493`, `tests/test_inventory.py:124` and `tests/test_shop_in_stock_rows.py:51` halve
    named recordings or crops known to be doubled.
  - `tests/chrome_like.py:69` and `tests/test_status_bar.py:435` average or compare blocks on purpose.

## Acceptance criteria

1. A made frame 1600 tall with the status bar at normal size comes out of `frames()` unchanged (same size, same pixels).
2. A made frame that is an exact double (a 1280 x 800 frame repeated to 2560 x 1600) comes out as `pixels[::2, ::2]`, 1280 x 800.
3. A frame under 1440 tall comes out unchanged (already true; kept).
4. The test for criterion 1 fails on the code before the fix.
5. The tests use made pictures only, written to a temporary recording folder, and no fixed sleeps.

## Risks

- A recording made through a browser with a doubled interface was halved before and would now be read at full size. Such
  recordings are not what the tool is for (Non-goals); none of the owner's documented steps (`docs/items.md:79-81`) use one.
- `_scale` is a private name. `tools/cut_pointer_hand.py` already imports it, so this adds no new kind of dependency.
