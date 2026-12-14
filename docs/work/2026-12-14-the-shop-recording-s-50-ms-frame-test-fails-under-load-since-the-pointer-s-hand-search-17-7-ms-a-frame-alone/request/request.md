# The shop recording's 50 ms frame test fails under load since the pointer's hand search

## What happens

`tests/test_shop_recording.py::test_one_frame_takes_less_than_50_ms` times 20 runs of `analyse(pixels, BUILT_IN_EXTENSIONS)`
on one frame of the shop recording and requires a median under 50 ms. Since the item
`2026-12-13-the-test-picture-of-the-pointer-s-hand-is-see-through-where-the-real-hand-is-white-check-counts-under-the` added the
search for the pointer's hand by its pictures (`leafpeek/builtin/pointer.py`), the whole analysis of that frame takes 17.7 ms
alone, against 9.9 ms before (the median of 20 runs; that item's implement round 1).

Alone the test passes (4 passed in 7.2 s). In full suite runs while other agents loaded the machine it failed with medians of
68 ms, 52 ms and 54.5 ms (that item's implement round 1 and review round 2). The review filed it here rather than loosen the
limit in that item.

## What is asked

Make the test reliable again without hiding a real slowdown. Ways to consider, to be measured:

- make the hand search cheaper (the item `2026-12-14-one-pointer-finder-per-frame-shared-by-slots-shop-rows-descriptions-covered-dot-and-the-level-reader`
  is the larger design; a cheaper first test inside `pointer.py` may be enough here);
- compare the frame's time with a reference timing taken in the same run, or run the test only on its own, so that the
  machine's load does not decide it;
- or change the limit, with the reason written beside it.

Say which, with timings alone and in a full run.

## Origin

Review round 2 of the pointer's hand item (its "Autonomous decisions"), 2026-12-14. Filed by commit 6ece199 with a title only;
this request was written on 2026-12-14 during the backlog consolidation.
