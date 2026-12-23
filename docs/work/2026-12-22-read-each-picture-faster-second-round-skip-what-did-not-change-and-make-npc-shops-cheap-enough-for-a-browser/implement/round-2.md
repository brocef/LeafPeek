# Implement round 2: the findings of the code review

Branch `read-faster-2`. The review found nothing that blocks and six things to fix; all six were accepted. Nothing under `leafpeek/platform/` and no dependency changed.

## What was done

| Finding | What |
|---|---|
| 1. A pixel tested alone could get another colour | Brightness is worked out channel by channel (`colours._bright`) in `light_off` and in `restored` |
| 2. No test of the memory with the engine or a reader | `test_kept.py`: an engine works a step out once for the same picture. New `test_kept_readers.py`: the three readers with one memory, single pixels changed in slots, rows and the frames round them |
| 3. More than eight ranges of colour were slower than before | A picture is looked up once. A range not known by then is tested directly |
| 4. Two values held outside the 10 MB | Named with their sizes in the spec and design 6.4. A test holds each to one picture |
| 5. The number of transforms | 9 for each block (2 forward, 7 back), in the spec and design 6.2 |
| 6. The player shop's goal, and the gain of each part of step 9 | Both in the spec, the first also in round 1 |

## Finding 1, in detail

Every colour exactly at a limit was tried, for every ink and both systems' weights: 2,633 pairs, the reviewer's 643 among them.

| Pixels tested together | Old code against its answer in a full area | New code against the same |
|---|---|---|
| One alone, on the Mac | 101 differ | 0 |
| Two or more, on the Mac | 0 | 0 |
| Any number, in the browser | 0 | 0 |

- **It was a fault of the Mac's own NumPy.** In the browser the old way was right too. Windows was not tried.
- **The old code itself tested single pixels in one place,** the minimap's buttons. All 91 colours at their limits get the answer they got before, since there either system's weights may fit.
- **The seller's line keeps the matrix product.** All its pixels are always tested, so its answer cannot depend on their number. Channel by channel, 15 of its 132 limit colours would have changed.
- **An existing test was changed.** It compared `restored` with a matrix product, for made-up colours. There the last bit differs at 47 of 274 limits. At the 18 limits LeafPeek uses, none does.

**The same pattern elsewhere in this branch:**

| Where | Settled how |
|---|---|
| `descriptions._sender`, `_near_dots`, `_as_white_as_the_line` | They use `light_off` or `in_inks`, so they are mended with it. All their limits were tried: 0 differences |
| `descriptions._light` (`cv2.transform` on chosen pixels) | Right as it is: the same for all 16.7 million colours in rows of 1 to 17 pixels as in a whole picture, on the Mac and in the browser. A new test holds it |
| `pointer.py` | Right as it is: its counts are whole numbers, its transforms always have one size, and anything near a limit is asked of the old tests |
| `player_shop._lines_like` | Not changed by this branch, and always tests whole lines |

## Added after the review: a stopped engine empties its memory

- **Before,** up to 10 MB stayed until the engine itself was dropped. Another review saw 1.5 MB in the host without threads.
- **Now** the engine's own thread empties the memory as it ends, also at the end of a recording. `stop()` waits only 0.8 seconds for that thread, so a picture may still be being read when it returns.
  An engine that was never started, as in the host without threads, is emptied by `stop()`.
- A test holds both cases. Design 6.4 says it. The finders' two values stay, as they belong to the program.

## The proof again (criteria 1 to 3), on b7f51b0a

Later commits change only comments, documents, scripts, and what happens to the memory when an engine ends. No reading changes, so the proof was not repeated for that.

| Set | Pictures | Values | Differences |
|---|---|---|---|
| The kept pictures, also by the browser's rules | 2,065 | 41,300 | 0 |
| Whole recordings in order | 3,397 | 67,940 | 0 |
| Each twice, reversed, shuffled | 2,345 | 46,900 | 0 |
| Single pixels changed | 5,759 | 115,180 | 0 |
| The 1,305 kept pictures in the browser | 1,305 | 26,100 | the 10 reasons that criterion 1 excepts |

- Areas and events are the same in every set. 314,782 answers from the memory were worked out again: 0 were wrong. It held 9.5 MB at most.

## Times

The 504 real pictures that browsers sent, old and new in turn, load 3 to 5. Milliseconds; p95 is what 95 of 100 pictures stay under.

| Screen | Pictures | Browser, median | Browser, p95 | Desktop, p95 |
|---|---|---|---|---|
| Player shop, all | 202 | 103 → 42 | 141 → 52 (-63%) | 53 → 24 |
| – with the inventory open too | 107 | 117 → 41 | 146 → 56 (-62%) | 55 → 23 |
| – alone | 95 | 84 → 45 | 91 → 52 (-43%), goal missed | 33 → 24 |
| Description | 284 | 102 → 50 | 162 → 76 (-53%) | 58 → 31 |

- **Nothing was lost** against round 1 (player shop -58%, the same real descriptions -53% and -48%).
- **Not timed again:** the made pictures of round 1, which are deleted. So there is no new time for the inventory, the status bar or a long NPC shop session.
- **The look-up**, milliseconds for one picture of 1280 × 720:

| Ranges asked for | Browser: `cv2.inRange` | Round 1 | Now | Desktop: `cv2.inRange` | Round 1 | Now |
|---|---|---|---|---|---|---|
| 1 | 1.6 | 2.2 | 2.2 | 0.3 | 0.4 | 0.5 |
| 8 | 11.5 | 5.5 | 5.5 | 2.6 | 0.7 | 0.7 |
| 9 | 13.0 | 19.5 | 7.0 | 2.9 | 4.0 | 1.0 |
| 13 | 19.9 | 27.8 | 12.6 | 4.1 | 5.7 | 2.3 |

- **Each part of step 9** was timed by taking it out of the final code. The table is in the spec. Every part gains more than 2 ms on some kind of screen, so all stay. One of these runs was thrown away and
  repeated: both sides took four times as long as in every other run.

## Tests

- 9,622 passed and 93 skipped in the 130 files that touch the changed modules. 123 timing tests passed, 2 skipped. `check-rules` and `tcw validate` pass.
- After the memory is emptied at the end of an engine: 3,698 passed and 34 skipped in the 47 files that make an engine or a host, the memory's tests among them.
- Each new test was seen failing without what it guards. Windows has not run any of this.

## Scripts added

In `resources/scripts/`: `limits.py` and `limits_others.py` (finding 1), `ranges.py` (finding 3), `variants.py` and `paired.py` (each part of step 9). `table.py` now parts the player shop by the inventory.
