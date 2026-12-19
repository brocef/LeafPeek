# Spec: read an open shop in a browser's picture in less time

## Capability changes

None. The same shop is read, sooner.

## What was measured first (2026-12-18, the Windows PC, the game not running)

The pictures and method are those of `2026-12-03-tell-a-covered-status-bar-from-an-unsupported-display-setting-and-search-large-frames-faster`'s
spec: made browser pictures with the NPC shop the shop tests draw, at 2560 x 1440 and 3840 x 2160, and the real Chrome pictures in
`debug/2026-12-18-browser-gain-frames`. No real picture of an NPC shop exists on this PC, from a browser or from the game.

Under cProfile, a made browser picture at 2560 with a shop open took 152 ms. The shop's reader was 130 ms of that:
- `colours.snapped` over the whole 376 × 461 window with the shop's 12 colours: 62.5 ms. It works on int16 copies and sorts the
  12 distances of every pixel. Its cost depends only on the window's size and the number of colours, so a real shop costs the
  same.
- The pointer's hand search: 65 ms.
  - 96% of the window's pixels are within 24 of a hand colour (the background, PLAIN, is pale). About 3,400 candidates per form
    are left after the black and white test, spread over the whole window.
  - So each form's 10 or 11 colours are correlated over a 417 × 489 box: 80 `matchTemplate` calls, 43 ms.
- The rows themselves: about 2 ms.

The pointer item (`2026-12-14-share-the-pointer-s-hand-between-windows-in-a-browser-s-pictures-too`) is not part of this cost:
each of these frames searches the hand once.

## Ways considered

- **(A) A faster `snapped` that gives the same copy.** Taken (D1–D3). Measured: 62 → 12 ms for the shop's window; a browser
  frame with a shop open 149 → 98 ms at 2560 and 159 → 108 ms at 3840.
- **(B) Test the hand's black outline first**, over today's box, and skip a form's other colours when no candidate passes.
  - The results are the same only if the box and the order of the sums stay as today: `matchTemplate`'s counts are off whole
    numbers by up to 6e-5 depending on the box's size, and those shares order the placements.
  - It saves about 35 of the 65 ms, but only when the hand is not over the shop. In made shops without a hand, none of about
    3,400 candidates per form passed the outline; with a hand pasted in, 1 to 4 passed for nearly every form, and then nothing
    is saved.
  - While buying or selling, the hand is usually over the shop. Not taken.
- **(C) Round the hand search's counts to whole numbers** (their true values) and count the colours only at the placements that
  pass the outline.
  - It saves about 55 ms with or without the hand.
  - But it can change which of two equally fitting placements is kept, which today is decided by float noise, so a reading could
    change. Not taken.

## Decisions

- **D1. The same copy.** For an area of 256 pixels or more, `snapped` works on 8-bit values with OpenCV, colour by colour:
  - the largest channel difference, capped at `limit + 1`;
  - the nearest distance, the second nearest, and the first colour at the nearest.

  A pixel takes that colour when its nearest is within the limit and less than the second nearest, as today.

  The cap is exact: a colour farther than the limit can neither be chosen nor tie with one within it. The first colour at the
  nearest is the one today's stable sort picks.
- **D2. Small areas keep today's code.** The new way costs about 7 µs per colour however small the area. Measured
  (today/new, µs):
  - 2 colours: 64 pixels 19/18;
  - 6 colours: 64 pixels 28/42, 128 pixels 43/44, 256 pixels 72/48;
  - 12 colours: 64 pixels 37/80, 192 pixels 80/87, 256 pixels 101/89.

  From 256 pixels it is never slower. The inventory's 284 calls a frame (mostly 11 × 8) stay on today's code.
- **D3. Today's code also for what the new way cannot hold:** a limit of 255 or more, or an area that is not 8-bit with three
  channels.
- **D4.** No reading changes, and no row is accepted or refused differently.

## Criteria

1. Tests compare `snapped` with a copy of today's function kept in the test file, on:
   - two colours equally near;
   - the second nearest just inside and just outside the limit;
   - the same colour twice;
   - a distance exactly at the limit and one above it;
   - one colour only;
   - an area that is a view of a larger picture;
   - an empty area and a one-pixel area;
   - random areas on both sides of 256 pixels;
   - the fallbacks.
2. The readings of every browser picture available are the same before and after. The round names every reader that calls
   `snapped`.
3. The inventory's small calls are no slower; measured before and after.
4. Measured again in the same cases; both tables are in the round.
5. The full suite passes; `check-rules` exits 0; `tcw validate` reports no errors.

## QA plan

1. (By use.) Open an NPC shop through the browser share. The rows read as before.
