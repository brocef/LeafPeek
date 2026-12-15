# Implement round 1

Branch `worktree-agent-aaf8b92fb4e97b0c2`, worktree `.claude/worktrees/agent-aaf8b92fb4e97b0c2`. Merging into main is left to whoever moves the item on.

## Which way, and why

A cheaper hand search, the first of the request's three ways. The test and its 50 ms limit are unchanged. Measured, the hand
search was the frame's largest part (about 11 of 21 ms), and almost all of it was correlation over places no hand can be. With
the first test the hand search adds about 2 ms to the frame, so the frame is back near its time without any hand search and
far from the limit even with every core busy (below). A timing compared with a reference, or a changed limit, would have hidden
that 11 ms instead of removing it.

## What was done

Plan step 1: on the test's frame, `pointer.search` runs once, on the shop window (376 by 461), 10.7 ms; the nine forms'
correlations over the whole padded window took 6.2 ms of it, and the own-colour mask 1.2 ms. 397 of the window's pixels have an
own colour.

Plan step 2: tests/test_pointer_hand.py gained `searched_in_full` (the search as it was, correlation per form over the whole
area) and `test_the_first_test_finds_what_a_search_in_full_finds` (150 generated windows; 50 or more must have a hand).

Plan step 3: leafpeek/builtin/pointer.py gained `_fewest_inside`, `_regions` and `_exact_candidates`, and `search` uses them in
the game's pictures; the browser branch is unchanged. A first version used `HAND_SEEN` alone as the first test's threshold:
exact, but it left 7 regions and 10,017 placements on the shop window, and the 63 small correlations still took 4 ms. The
threshold became the fewest own pixels of any form inside the area at that placement (`_fewest_inside`), which is also exact,
leaving 3 regions and 474 placements, and a form is correlated in a region only if the count reaches its own pixels there.
The comparison on recordings then found one placement given twice: two groups' boxes overlapped. Each box is now cut to its
own group's placements.

Plan step 4: raising `_regions`' threshold by one made the new test fail (window 40, a "closed" hand missed); not cutting each box
to its group made it fail (window 25, a placement given twice). Both restored.

Plan step 5: a scratch script compared the new search with the old on windows cut at random from the owner's recordings
(6,841 frames), with a hand pasted into every other frame's first window: 2,100 windows (331 with a find) with seed 1 and 2,100
(320 with a find) with seed 7, all equal. Per window, 13.8 ms before and 3.1 ms after (seed 1).

## Timings

The test's frame, `analyse(pixels, BUILT_IN_EXTENSIONS)`, median of 20 to 40 runs. "Before" is the search with full
correlations, "after" this change, "none" with `pointer.search` returning nothing; the three interleaved in one process, so under
the same load:

| When | before | after | none |
|---|---|---|---|
| Alone (load average about 12 from other sessions) | 22.2 ms | 13.1 ms | 10.9 ms |
| During the full suite (load average about 7), three runs | 21.2 / 21.5 / 21.5 ms | 12.6 / 12.7 / 12.6 ms | 10.4 / 10.5 / 10.5 ms |
| Every one of the 18 cores kept busy by another process | 28.9 ms (max 35.2) | 16.5 ms (max 30.3) | 14.0 ms |

`pointer.search` itself on that frame: 12.2 ms before, 2.4 ms after.

In the loop beside the full suite, the frame's median (a separate measure each round) was 11.1 to 13.9 ms over 566 rounds, and
the 50 ms test passed every time. With every core busy the test passed alone (1 passed). The request's failing medians (52 to
68 ms) were with "before" under heavier load from other agents; the same load would have to be about three times worse than
then to bring "after" to 50 ms.

## Test results (run just now)

- tests/test_pointer_hand.py, tests/test_one_pointer_finder.py, tests/test_shop_recording.py: 101 passed (before the new test;
  the new test passes, 1 passed).
- Full suite: `/Users/brian/Projects/LeafPeek/.venv/bin/pytest -q -p no:cacheprovider`: 3458 passed, 46 skipped (704 s).
- Loop of the 50 ms test beside it: 566 out of 566 passed.
- `tcw validate`: 0 errors. check-rules: exits 0 with the worktree's own checker (the main tree's command flags the worktree's
  rules.py; see the other item's round 1).

## What the plan or spec got wrong

The plan's step 3 did not foresee that the first threshold (`HAND_SEEN` alone) would save too little, nor that group boxes can
overlap; the spec's Design already describes the final version. The spec's criterion 1 says "at least 50 windows have a hand";
the test asserts that.

## Records changed

None. capabilities.yaml declares no changes: what the search finds is unchanged.

## Rejections answered

None. This is the first round.
