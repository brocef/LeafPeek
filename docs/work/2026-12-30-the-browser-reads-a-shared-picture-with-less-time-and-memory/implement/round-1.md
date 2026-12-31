# Implement, round 1

**Written afterwards,** on 30 December 2026, from the commits and the raw results of that day's measurements. The writer did not build the change. Where a number was not produced for this round, its source is named.

Built on the branch `next-browser-faster`. In `main` since d94293e47, by way of `next-round-five` (73ce5453f).

## What was done

| Plan's step | Commit | What |
|---|---|---|
| 1, 2 | 95aff69f4 | The near search tests 32 places at once (`rust/picture/src/find.rs`). A copied picture has a room of its own in the program's memory (`rust/web/src/page.rs`) |
| 3, 4, 5 | 6365a334e | The ways to the pixels and the choice between them (`web/library/src/reader/pixels.ts`). A look waits for its copy (`reading.ts`) |
| 6 | 6365a334e, db6856a74 | The test in a real browser, `tests/browser/pixels.test.mjs` |
| 9 | f403d7eaa, 96a4cfd62 | LeafPeek makes the colours itself, by either of the browser's two rules (`rust/picture/src/video.rs`) |
| 10, 11 | db6856a74, 96a4cfd62 | The way `own`, and which rule fits |
| 7, 8, 12 | no code | Readings, time, memory and planted faults, below |

**After the first review** (57627e5ec, 70d39b1ef, 392448ee1, 1f1f3a7b0, 602cb4e89):

- After a copy that never answered nothing is copied any more, in any share. Before, a second way could still have written into the same room.
- While LeafPeek makes the colours, they are compared with the canvas every two minutes.
- A copy that failed is tried again once, two minutes later.
- The test of LeafPeek's colours in `page.rs` takes its right answers from the standard's formula, and not from LeafPeek itself.

## The pointer was left out

The request's third point, looking for the pointer only where pixels changed, is not built. The trial at the real pace in an NPC shop at 2560 x 1440 showed no gain beyond the spread between rounds. Share of one processor core, all of the browser's processes together:

| Program | Rounds, % | Mean, % |
|---|---|---|
| before this item | 17.4, 16.5, 16.0, 10.5 | 15.1 |
| near search and copy | 12.3, 11.4, 9.7, 11.8, 9.8 | 11.0 |
| the same, and the pointer only where pixels changed | 10.9, 10.4, 9.2, 10.6, 9.5 | 10.1 |

The plan asked for six rounds in turns. There were four and five.

## What was measured on 30 December 2026

On an Apple M5 Max, in Chromium 159. The programs and raw results lie outside the repository. They were read again for this round, and not repeated.

**Readings, old and new program.** The frames came out of the graphics chip. The old program read the canvas, the new one its own colours:

| When | Pictures | Values | Different |
|---|---|---|---|
| 14:11, all stored recordings | 13,876 | 151,976 | 0 |
| 15:57, a part, with all of the later changes joined | 1,831 | 20,071 | 0 |
| 16:08, the same part, with 414 comparisons again on the way | 1,831 | 20,071 | 0 |
| a planted fault: the wrong rule for the colours | 671 | 7,386 | in 329 pictures |

In the first line LeafPeek's colours were off by 1 at most, in 0.031 % of the pixels.

**Time, one picture after another,** 2560 x 1440 in play, the middle of 40 pictures in each of three rounds: 13.1, 13.8 and 13.2 ms before, 4.5, 4.9 and 4.7 ms after. That is 65 % less. The other nine scenes took 34 to 63 % less. These frames lay in ordinary memory, and the way was `copy`.

**Time at the real pace,** four pictures a second, frames from the graphics chip, the way `own`. Means of three rounds, in % of one core: play 12.0 before and 8.1 after, another's shop 17.8 and 13.8, NPC shop 17.1 and 14.2.

**Memory after five minutes** at the real pace, frames in ordinary memory:

| Scene, 2560 x 1440 | The page's process before, MB | after, MB | less, MB |
|---|---|---|---|
| play | 861 | 373 | 488 |
| another's shop | 893 | 415 | 478 |

With frames from the graphics chip, after four minutes in play: the page's process 354 and 325 MB, the graphics process 426 and 209 MB.

**When.** The memory with ordinary frames was measured at 12:21, before the way `own` was there, and the times at 14:54, before the comparison every two minutes. Neither was repeated. Frames in ordinary memory still go by `copy`, for which nothing is compared again.

## Test result

Run for this round, on 4d4361793 on a Mac:

- `cargo dev test picture reader market screen overlay web dev`: 723 tests passed, 0 failed, 11 left out.
- The reader's web tests (`web/library/test/reader`): 487 passed.
- `tests/browser/pixels.test.mjs`, in a real browser with the program built anew: passed.

The whole runs on 230ad1469 stand in the handoff of 30 December 2026, 22:26 UTC, in the folder of `2026-12-30-players-run-leafpeek-in-the-browser-plugins-stand-apart-from-the-core-and-the-overlay-only-draws`. No failure, on a Mac and on Windows.

## What the plan and the spec got wrong

- **The browser's conversion was the dear part, and not the copy.** The measurement of a real share showed it after the first version was built. So the plan got its steps 9 to 12, and the request its addition.
- **One choice for a whole share was not enough.** The browser's rule for the colours can change during it. The spec has the comparison every two minutes since f64db59b3.
- **Drawing for that comparison costs memory** where frames lie in ordinary memory. So only NV12 and I420 are compared again (70d39b1ef).

## Not checked

- **A real shared game, on a Mac or on Windows.** What the owner measured was another window, with a page for measuring.
- **The colours on Windows.** `pixels.test.mjs` cannot run there: clang is missing, which builds a part of the program.
- Edge, a slower computer, and the game running beside it.

## Records

`capabilities.yaml` is empty: the player sees the same values. Documents changed: `docs/design.md`, `docs/browser-reader.md` ("How a picture reaches the program") and the release note.
