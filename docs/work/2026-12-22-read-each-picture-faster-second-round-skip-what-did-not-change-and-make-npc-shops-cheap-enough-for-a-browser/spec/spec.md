# Spec: read each picture faster, second round

## Capability changes

None. Everything LeafPeek reads stays the same; only the time changes.

## Problem

In the player's browser (Python compiled to WebAssembly) reading takes 2.5 to 3.5 times as long as on the desktop, and an ordinary laptop is slower again. Milliseconds for one picture
at 2560 × 1440, five pictures of each kind, load 9 to 11:

| Screen | Desktop | Browser | Costliest steps in the browser |
|---|---|---|---|
| Status bar only | 20 | 71 | find descriptions 16, the interface's size 14, the minimap's title 13 |
| Player shop | 43 | 110 | the shop 26, find descriptions 25, the inventory 17, the size 14 |
| Description | 48 | 111 | the shop 28, find descriptions 26, the description 14, the size 14 |
| Inventory | 67 | 164 | the inventory 99, find descriptions 18, the size 14, the minimap's title 13 |
| NPC shop | 112 | 271 | the shop 141, the inventory 75, find descriptions 20, the size 14 |

- **Whole panels do not repeat, their parts do.** A shop window changes in every picture, since figures move in it. Of its rows 73 to 97% are the same as in the picture before, and of the
  inventory's slots 69 to 100%. A player shop in a busy market repeats least (9 to 21% of its rows).
- **The search for the pointer's hand** is two thirds of the NPC shop: two correlations over the window for each of 7 forms, also when no hand is there.
- **The description's search** works out the brightness of every pixel twice, but needs it at 11 columns and a few places. **The size** halves the whole picture four times to look at one corner of it.

## Goals

1. An NPC shop that stays open is read in at most 110 ms in the browser on this Mac, so that a computer 3.5 times slower reads two a second.
2. Over real sequences in the browser on this Mac, at the 95th percentile (the time that 95 of 100 pictures stay under):
   - a picture with a player shop takes at most half the old time;
   - a picture with a description takes at least 40% less;
   - the inventory and the status bar alone take at least a quarter less, as was planned for all kinds.
3. Every value, reason, area and event stays as it is.

**Why goal 2 was raised for two kinds** (2026-12-22, by the team lead). With the browser's processor slowed 4 times on Windows, two pictures a second need each picture under 500 ms. The old code took:

| Screen | Median | 95th percentile |
|---|---|---|
| Player shop | 631 ms | 1,086 ms |
| Description | 751 ms | 829 ms |

A quarter less would leave both too slow. If the raised goal cannot be reached with exact answers, the work stops where a further step gains under 2 ms, and the round says by how much it is missed.

**What was reached for them** (round 2, the 504 real browser pictures on this Mac, at the 95th percentile): a picture with a description takes 53% less. A player shop takes 63% less over all its pictures,
but that needs the inventory to be open beside it (62%). **Alone, a player shop takes 43% less, and misses the half:** 91 ms became 52, where 46 were wanted.

## Non-goals

- A compiled helper, a new package, our own OpenCV build, anything under `leafpeek/platform/`.
- Fewer pictures, a smaller picture, or a reader that is not run. `learning.py` and `samples.py` do not change.

## Design

### Skipping: slow steps keep their answers

**Every reader still runs on every picture.** Only marked steps inside the built-in readers skip work. A step is a function whose answer depends on nothing but what it is given. Its answers are
kept with *all the bytes* it was given, and it is asked again only for other bytes.

- **Exact.** The key is the pixels themselves, their shape, the other arguments, whether the picture is a browser's, and the font set. Python compares the whole key; a hash only finds the place. Nothing can collide.
- **Order does not matter.** The key is what is seen, not "the last picture". A jump, a picture sent twice or another order can change the time, never an answer. Design rule 4 (no memory of earlier frames) holds as it does for the texts kept by their ink today.
- **One place for the check:** `leafpeek/engine/kept.py`, with the mark `@kept(most=...)`. A new reader or step without the mark is never skipped, so it is right without thinking of it.
- **A marked step cannot cheat.** While it runs, `_frame()` raises an error, so it cannot take anything of the picture that is not in its key. Arrays it gives back are read-only.
- **The engine owns the memory** and hands it to `analyse(..., kept=...)`. Without one, nothing is kept: tests, tools and `analyse` alone work as today. A restart begins empty, and two engines share nothing.
- **Bounded in bytes.** All steps together, the hand's search among them, hold at most 10 MB (10,000,000 bytes) for one engine, keys and answers counted together. Before an answer
  is added that would pass the limit, those asked for longest ago leave. A step also keeps no more than its latest `most` answers, so that one step cannot fill the memory. A page in
  Edge was seen to grow from 273 to 327 MB in 7 minutes, so whatever keeps answers needs a firm limit with a test.
- **Two values of the finders are held outside the 10 MB** (`leafpeek/engine/find.py`). They belong to the program, not to an engine, and stay after one ends. Each holds one picture at most,
  with a test. A larger picture takes more:

  | Value | Holds | At 1280 × 720 | At 2560 × 1440 |
  |---|---|---|---|
  | `_last` | the picture searched exactly last, and one number for each pixel: 7 bytes a pixel | 6.5 MB | 25.8 MB |
  | `_fits` | the picture searched nearly last, and which of the last eight ranges of colour each pixel fits: 4 bytes a pixel | 3.7 MB | 14.7 MB |

  In a browser they often hold two different pictures, since the exact search is left out where nothing is near. Then they take 10.1 MB together at 1280 × 720. With the same picture they take 7.4,
  as it counts once. A doubled interface is searched in the halved picture.

| What needed care | How it is settled |
|---|---|
| Fading messages | The gain messages' reader has no marked step. It costs 2 to 3 ms. |
| Rules that count pictures or time | They are in the game state, which gets every reading of every picture as before. The player shop counts the sellers' names it refuses for its log, so that step is not marked. |
| The pointer's hand | It is searched first; the part of it over a row or slot is in that row's or slot's key. |
| "Covered", "not open" | Searches for panels are not skipped. A row's or slot's "covered" is part of its answer, and all the pixels it is told from are in the key, the frame round it included. |
| What a reader takes from other areas | The hand found in another window (own capture) and where the blocks begin are given to the step, so they are in the key. |
| Learning, samples | They run after the readers, on the whole picture, without the memory. |

**Marked steps:** a slot of the inventory; a row of the NPC shop; a row of the player shop; the search for the hand, in one window and in each of its blocks; the minimap title's letters. **Not marked:** the status bar and
gain messages (cheap), descriptions (their see-through ground changes; their texts are kept already), titles, tabs and mesos (cheap), the seller.

### Less work when something did change

1. **The hand, in a browser's pictures.** The area is worked in blocks of 144 × 144 pixels. In each block the two masks are transformed once (Fourier), which serves every form, and one transform back
   for each of the 7 forms gives both its counts at once: 9 transforms for a block. Before, it took 14 correlations over the area, each of which transforms the area and back. The forms' own masks
   are transformed once for as long as the program runs. The counts are whole numbers and are rounded to them; the few placements left are counted directly.
2. **The NPC shop** puts near colours onto the game's only in the parts it reads, not in the whole window.
3. **Descriptions, in a browser's pictures.** The dot is looked for by colour first, and brightness worked out only at the places left and at the columns the white line is looked for in.
4. **The interface's size.** Each of the four starts is halved only where the status bar is looked for, and the whole picture once, for the start that is chosen.
5. **The finders** (added in the implement stage). One look-up of the picture tells for all of them where their first pixels fit, and the exact search is left out where the near one finds nothing.
   It holds eight ranges of colour. A range that is not among them is tested directly, so more than eight never take longer than before.
6. **Near colours and counts** (added too). Brightness is worked out only where the channels fit, and a count's place once for all ten digits. Brightness is worked out channel by channel and not as a
   matrix product, whose last bit can depend on how many pixels are tested together: a pixel exactly at a limit must get the same colour alone as among others.

**What each part added in the implement stage gains** (criterion 6), in the browser: milliseconds for one picture that the code without it takes longer, at the median. The code against itself differs by 0.3 or less.

| Part | Description | Player shop alone | Player shop and inventory | NPC shop |
|---|---|---|---|---|
| One look-up for all finders | 6.4 | 6.4 | 7.7 | 4.3 |
| Near colours: the channels first | 12.0 | 3.3 | 1.0 | 0.1 |
| The dot's four corners | 6.2 | 5.4 | 8.5 | -1.2 |
| A count's place once for all digits | 1.4 | 2.8 | -0.5 | 0.6 |

## Acceptance criteria

1. The 1,305 kept pictures of the findings, read in their order by the old code (73bf81fc) and the new: 0 differences in values, reasons, areas and events, but for the 10 reasons (24 by the browser's rules) that the repair of `Finder.near` corrects.
2. The same for whole recordings in their order: every kept picture of `sweatbottom-shop`, `auto-session-20261204-105026`, `gameplay-2026-12-03` and the 400 player shop pictures.
3. The same with one memory across jumps, each picture twice, reversed and shuffled order, and changes of a single pixel in rows, slots and their frames.
4. A test shows that a marked step which asks for the picture fails, that no memory is used without an engine, that two engines share none, and that the bound holds.
5. Times old and new, in pairs side by side with the load, by kind of screen, desktop and browser, over real sequences. The memory's size is measured too. Goals 1 and 2 are met, or the round says by how much not.
6. The tests of every module touched, their timing tests, `check-rules` and `tcw validate` pass. Each change that gains under 2 ms in the browser on every kind of screen is left out.

## Risks

- **A key that lacks something.** Then an old answer would be given for a new picture. The error in `_frame()`, criterion 3, and a checking memory that works every answer out again and compares (used for criteria 1 to 3) are against it.
- **Exact ties in the hand's search on Windows.** There a correlation can be off by 0.00006, and a count that exactly meets a limit could be refused before. Rounded counts give the answer the Mac always gave.
- **A busy player shop gains least,** and the first picture of a window gains nothing from the memory.
- **A slower computer was not measured.** The factor 3.5 is the findings' estimate.

**For the QA plan:** no product change. With a player shop, an NPC shop, the inventory and a description open, the values shown are as before.
