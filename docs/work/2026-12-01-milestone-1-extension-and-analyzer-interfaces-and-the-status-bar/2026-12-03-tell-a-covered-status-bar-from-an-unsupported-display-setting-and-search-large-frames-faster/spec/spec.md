# Spec: search large frames faster

## Scope

This item's second half only: searching large frames faster. The first half, telling a covered status bar from an unsupported
display setting (design 6.2), is left out and stays open; the orchestrator files it as an item of its own when this one
completes.

## Capability changes

None. The same windows are found, sooner.

## What was measured first (2026-12-18, the Windows PC, the game not running)

The method:
- 7 runs of 10 frames each, through `analyse` with every built-in extension, `font_set="windows"`; the median, with the range
  of the run medians.
- Real pictures:
  - the browser's: Chrome 159 on Windows, 2560 x 1440, doubled interface, inventory open;
  - the game's own: `capture-20261213-174125`, 2560 x 1440 at 2x, inventory open.
- Made from those:
  - closed: the inventory painted over with map;
  - partly covered: a white box over the title's left 60 × 12;
  - shop open: the NPC shop the shop tests draw;
  - 3840 x 2160: the real interface in a 1920 x 1080 world, doubled as the game does or as a browser does (`browser_like`,
    noise 2, smooth);
  - no status bar: the bar covered, so the frame is searched at full size.

The inventory and shop searches, per frame (inventory / shop):

| Pictures | Searched at | Inventory | Shop |
|---|---|---|---|
| game's own, 2560, any state | 1280 x 720 | 0.3–0.5 ms | 0.7 ms |
| game's own, 3840, any state | 1920 x 1080 | 1.1–1.4 ms | 2.0 ms |
| browser 2560, real, inventory open | 1280 x 720 | 0.45 ms (found exactly) | 3.5 ms |
| browser 2560, made, any state | 1280 x 720 | 2.9–3.6 ms | 3.3–3.7 ms |
| browser 3840, any state | 1920 x 1080 | 7.6–8.9 ms | 8.0–9.0 ms |
| browser 2560, no status bar | 2560 x 1440 | 16.0 ms | 13.4 ms |
| browser 3840, no status bar | 3840 x 2160 | 34.2 ms | 32.1 ms |

Inside `Finder.near` (the search for a browser's near colours), at 2560 with no status bar (inventory / shop):
- the first colour pass over the frame (`cv2.inRange`): 4.4 / 1.7 ms;
- listing the candidate places (`np.nonzero` of that mask): 6.3 / 6.5 ms, with 8,411 / 30,968 candidates;
- the other points at the candidates: 0.75 / 1.5 ms;
- scoring: 1.7 / 0 ms.

At 3840 the listing alone is 14.5 / 15.1 ms. The game's own pictures use only `Finder.places`, the exact search.

## Ways considered

- **(A) List the candidates with `cv2.findNonZero`** in `Finder.near`. Taken (D1).
- **(B) Look first where each window was last.**
  - It saves the whole search only while a window is open and still, and nothing while it is closed, which is most frames.
  - Today a title found twice means `not_open`. So to keep readings unchanged it would still search the whole frame, and
    save nothing.
  - Not taken.
- **(C) Search a 2× reduced picture first** with a looser colour bound, then check the four offsets of each candidate.
  - It could save most of the remaining first colour pass: about 1, 3 and 7 ms per pass at 1280, 2560 and 3840 wide.
  - It could miss a window: the first pixel tested lies on the title's or the coin's edge, where a 2 × 2 average is far from
    the pixel, and a browser's near colours add to that.
  - A miss changes a reading. Not taken.
- **Also tried, and rejected:**
  - more whole-frame colour passes before listing: each costs about what it saves;
  - (A) in `Finder.places`: no gain (0.4 against 0.4 ms, 1.1 against 1.1 ms), as its masks are nearly empty.

## Decisions

- **D1.** In `Finder.near`, the candidates of the first colour pass are listed with `cv2.findNonZero`. That is all that
  changes.
- **D2. The same candidates in the same order** as `np.nonzero` gives: row by row, left to right. The order can decide
  between two places with the same score, since `min` takes the first of equal tuples' remaining parts. `findNonZero` lists
  row by row too; a test holds it to that.
- **D3. Its differences are handled.**
  - It gives None for an empty mask (then no candidates).
  - Its points are (x, y), shaped N × 1 × 2 or N × 2 by version, and of another integer type. They are turned into rows and
    columns of `np.intp`.
  - The mask is made contiguous first, in case it is a view.
- **D4.** No reading changes and nothing is noticed later: every frame is still searched in full.

## Criteria

1. `Finder.near` gives the same places as today on every browser picture available (the count is in the round), and on the
   made cases above.
2. Tests:
   - two places with equal scores give the same one as the `np.nonzero` listing;
   - more than MOST candidates give no place;
   - an empty mask gives none;
   - a mask that is a view of a larger picture lists the same candidates in the same order as `np.nonzero`.
3. Readings of every browser picture available are the same before and after (`analyse`, every built-in extension).
4. Measured again in the same cases; both tables are in the round.
5. The full suite passes; `check-rules` exits 0; `tcw validate` reports no errors.

## QA plan

1. (By use.) Through the browser share, open and close the inventory and an NPC shop, and move them. LeafPeek shows them as
   soon as before.
2. (By use.) Nothing that was read before is missed.
