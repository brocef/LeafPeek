# Spec: find the pointer's hand faster in browser pictures

The owner is away and asked for autonomous work. Every choice below that needed a decision is listed under "Choices made", with
its reasons.

## Capability changes

None. LeafPeek reads the same values from the same pictures, only sooner. `capabilities.yaml` declares nothing, and no taxonomy
term changes.

## Problem

In a browser's pictures (`from_browser()`), the search for the pointer's hand (`leafpeek/builtin/pointer.py:167`, `search`)
runs once per window for each reader that asks (`finds`, `pointer.py:133`, never shares it there):

- the player shop, over its counts column only, 250 × 48 (`player_shop.py:138`, `player_shop.py:310-319`);
- the inventory, over its window, 276 × 174 (`inventory.py:150`);
- the NPC shop, over its window, 376 × 461 (`shop.py:295`).

### Where the time goes

Measured on the Mac (quiet, no other worker), on the pictures of the parent's Measurement 1 and the other browser shop sets in
`~/LeafPeekData/browser-check`. Every area handed to `search` while `analyse` read them was kept (697 areas from 546 pictures),
then `search` was timed and profiled on those areas alone.

- **Per picture** (80 pictures, every 5th of `player-shops-20261219-123426`): 11.3 ms of `search`. The counts column costs
  6.1 ms in every picture; the inventory, open in 32 of the 80, 10.6 ms each time.
- **By correlations.** Under cProfile, 79% of `search`'s time is `cv2.matchTemplate`: 88 calls per search.
- **Why so many.** Each of the 7 forms searched in a browser (`pointer.py:199`) goes through three tests (`pointer.py:201-224`):
  1. HAND_SHARE of its own pixels near one of the own colours, correlated over the whole area;
  2. HAND_SHARE of all its pixels by the rough masks (dark, near white, near an own colour), two more correlations over the
     whole area;
  3. each of its 10 or 11 colours, correlated over the box round the candidates left, then the shares and the outline.
- **The first two tests leave too much.** The windows' cream is near the hand's colours. On the counts column, test 1 leaves a
  median of 5,278 of 22,199 placements; tests 1 and 2 leave about 25, but spread over a box of 951 placements on average
  (inventory: 7, over 1,678). Of 1,449 form searches, 1,343 (93%) reach test 3.
- **The outline decides.** Of those 1,343, only 145 have any candidate whose black outline passes OUTLINE_SHARE. Test 1 with the
  outline alone leaves a median of 23 placements (counts) and 3 (inventory).

## Goals

1. `search` takes less time on browser pictures of player shops, measured as below.
2. Every placement `search` returns is the same as today's, in the same order, on every picture: the tests' and the owner's.
3. That holds on any computer, not only this Mac (see Design, "Whole numbers").

## Non-goals

- The game's own pictures (`pointer.py:193-197`, `_regions`): already fast, unchanged.
- Sharing the hand between windows in a browser's pictures (`finds`, `pointer.py:133`): its own earlier work item.
- Any change to what a reader asks for, or to the area it hands over.
- `Font.texts`, panel finding, unpacking, threads: the parent's other ideas and items.
- `leafpeek/platform/` and dependencies.

## Options weighed

Each was measured on the 697 areas, alternating old and new in one process.

- **A. Look near the last place first, then the whole area on a miss.** Not taken.
  - `search` returns every placement that fits, not one, so a hit near the last place does not prove there is none elsewhere.
  - The hand was found in only 80 of 697 areas (4 of 495 counts columns). On a miss the whole search runs anyway, so at most
    about a tenth of the time could be saved.
  - It would also keep state between pictures, which `search` has never had.
- **B. Search only where a description or a covered value could matter.** Not taken. A hand outside that part would no longer be
  found, so where the hand is found would change. The player shop already does this for its counts (design, line 896).
- **C. A cheaper first test.** Taken; see Design.
- **D. Faster NumPy or OpenCV calls.** Not taken.
  - `matchTemplate` on 8-bit masks: 0.168 ms against 0.189, but its counts differ by up to 6e-6.
  - Three channels in one call: 0.577 ms, no saving.
  - `cv2.filter2D`: 0.217 ms.
  - OpenCV's thread count is global, and not this module's to change.
- **E. Count every test only at the few placements the outline leaves, and keep no correlation.** Not taken, though fastest on the
  inventory (7.7 ms against 11.3). It gives today's answers only where `matchTemplate`'s counts are exact whole numbers. They are on
  this Mac (largest error 1e-12 over 448,573,680 values), but on Windows they were off by up to 6e-5 depending on the box (work item
  `2026-12-18-read-an-open-shop-in-a-browser-s-picture-in-less-time`, its option C). There, a placement exactly at a limit, or a
  tie between two placements, could come out differently.
- **F. The outline first over today's box, then the other colours only if one passes.** Same calls on the same inputs, so
  identical everywhere, but saves less: 11.4 to 9.7 ms per picture. C does more and still decides with today's calls.

## Design

### C: a quick test that only rules forms out

For each form, before today's three tests, a quick test (`_may_pass_by_outline`) asks whether any placement could pass them.

- **The outline first,** over the whole area: OUTLINE_SHARE of the black outline near black.
- **Then the first test,** counted pixel by pixel only at the placements the outline leaves when they are few (FEW_TO_COUNT, 256),
  and correlated over the whole area when there are more.
- **Then the rough masks and each colour's share,** counted only at the few placements left (`_may_pass`).
- **A form is ruled out** only when every placement falls short of a test by more than SURE (0.125).
- **A form not ruled out** goes through today's code unchanged (`_browser_placements`): the same correlations, over the same
  whole area and the same box, in the same order. Only one correlation is not made twice: test 1's, when the quick test made it
  over the whole area, is handed on, because it is the same call on the same input.
- **Once a form passes the quick test,** the other forms of that search skip it and go through today's code alone. Where one
  form fits, the hand is likely there and most forms fit it too (45 of 56 in the pictures with the hand over the inventory), so
  the quick test would only add work. Nothing is kept from one search to the next.

**Changed in the implement round.** The first version ran the quick test for every form. Where the hand was over the inventory,
that made those pictures 28% slower (10.6 to 13.6 ms), as each form that fits paid for both. A count at the candidates of
today's first two tests was also tried for the forms after the first that fits; it saved nothing there and was removed.

### Whole numbers

The quick test must never rule out a form that today's code would keep, on any computer.

- Every count is a whole number of pixels. A correlation's result is off it by at most 6e-5 (measured on Windows), and 0 on the Mac.
- The limits (a share of a count, less 0.5) fall on quarters, since the shares are 0.75 and 0.25.
- The quick test refuses a placement only when its count is below the limit by more than 0.125.
- So a placement it refuses is below the limit by more than 0.125 − 2 × 6e-5 in today's own numbers, and today's code refuses it
  too. And as counts are whole numbers and limits quarters, a count below a limit is below it by at least 0.25, so the quick test
  refuses every placement today's code refuses. On the areas measured, the forms it let through were exactly those for which
  today's code kept a placement.
- Every other decision is made by today's code with today's numbers. So the placements, their shares and their order are today's,
  even where a correlation is off a whole number.

### Why counting is cheap here

Counting one placement costs about 1,024 multiplications. Measured: 3 placements 0.005 ms, 171 0.047 ms, 512 0.131 ms, 1,446
0.362 ms. One correlation over the counts column costs 0.19 ms. FEW_TO_COUNT (256) keeps counting below half a correlation.

### What it saves

The implement round's measurements (`implement/round-1.md`): on the parent's 80 pictures, the search takes 11.05 ms a picture
today and 6.72 with the quick test; on the other player shop sets 2.4 to 2.5 times less. Where the hand is over the inventory
(three small sets, 8 pictures), it takes 4% to 7% longer: the quick test of the first form that fits is work today's code did
not do.

### Documentation

`docs/design.md`'s paragraph on reading an open shop in a browser's picture (line 740) says the measured ways to make the hand's
search cheaper were not taken; it gains a sentence on the quick test. `docs/compatibility.md`: no change, since what LeafPeek works
with does not change.

## Acceptance criteria

1. **The same placements on made pictures.** A copy of today's browser search is kept in the tests. On each of these, `search`
   gives the same list as the copy:
   - each searched form pasted at many places over the inventory window and a player shop's counts column, sent through the
     browser at each of the four starts (`chrome_like.STARTS`), including hands cut by each edge;
   - the same windows with no hand, a flat pale area, and the kept item pictures;
   - FEW_TO_COUNT at 0, at 256 and at 1,000,000, so that each way of the quick test is used;
   - with every `matchTemplate` result pushed off its whole number by up to 1e-4, as on Windows, the same push in both.
2. **A hand that moves far.** A sequence of pictures where the hand jumps between far corners of the window, leaves it, and
   comes back. Each picture's result equals the copy's. Searching the sequence in reverse gives the same result for each picture.
3. **The owner's pictures.** On the Mac, every area that `analyse` hands to `search` from every picture in
   `~/LeafPeekData/browser-check` (697 areas, 546 pictures) gives the same list as today. This is checked by a script in the
   implement round. A test marked `owner_data` checks a sample of those pictures (the ones with a hand, and every 20th of the rest),
   and skips where the folder is absent.
4. **Fewer correlations, without a timer.** On a made player shop's counts column with no hand, sent through a browser at each
   start, `search` calls `matchTemplate` at most 2 times per form searched, once that area's size has been searched before
   (`_inside` correlates 27 times the first time it sees a size, and keeps the result). Today's makes 94 calls. This test is
   seen failing on today's code.
5. **A timing test** (`-m timing`), on the same made counts column: the best of 5 runs of `search` takes under 20 ms. Today's code
   takes about 6.5 ms on this Mac and the new one about 3, so the test only fails on a large slowdown.
6. **Timings in the implement round.** Measured as above (captured areas, old and new alternating in one process, at least 5
   rounds), giving each set's median and range. Also `analyse` per picture on the 80 pictures, alternating old and new search, at
   least 5 rounds. The counts column must be at least 1.5 times faster per area. No set may be slower by more than 10%, and a set
   may be slower at all only where the hand is over the window, where the first form that fits pays for the quick test.
   **Changed in the implement round:** this said "no set may be slower by more than its range". No quick test can meet that
   where the hand is over the window: the first form that fits is tested twice.
7. **Every existing test of the pointer, shops, inventory and descriptions passes:** `test_pointer_hand.py`,
   `test_one_pointer_finder.py`, the `test_shop*.py` files, `test_player_shop*.py`, `test_inventory.py`, `test_descriptions*.py`
   and `test_description_font.py`.
8. `leafpeek check-rules leafpeek/` exits 0, and `tcw validate` passes.

## Risks

- **A correlation that is far off a whole number** on some computer (more than about 0.06) could make the quick test rule out a
  form that today's code keeps. Measured errors are 0 on the Mac and 6e-5 on Windows. Criterion 1's push of 1e-4 checks the margin.
- **Pictures that defeat the quick test**, with many placements passing the outline and the first test, fall through to
  today's code after the quick test's own work. That costs at most two whole-area correlations more per form. No measured set does
  this for most forms.
- **Pictures with the hand over the inventory are 4% to 7% slower** (0.4 to 0.7 ms a picture). A larger gain there needs counting
  in place of correlation (option E), which is not exact on every computer. Not attempted.
- **The copy of today's search in the tests** must stay today's code. It is copied from `pointer.py` at this branch's start
  (60b6d706), and the tests say so.

## Choices made

1. **C over E,** although E is faster on the inventory: E's answers depend on the computer's OpenCV build, and the owner's rule is
   that what LeafPeek reads must not change.
2. **SURE = 0.125:** 2,000 times the 6e-5 measured, and half the smallest gap between a whole count and a limit below it.
3. **FEW_TO_COUNT = 256:** counting 256 placements costs well under one correlation (measured above).
4. **The owner's pictures are checked by a script and a sampled `owner_data` test,** not all 546 pictures in the suite: unpacking
   alone costs 40 ms a picture.
5. **No near-last-place memory** (option A): it saves little and could not keep the results identical.
