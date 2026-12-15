## Capability changes

None. What the pointer's hand search finds does not change; only how long it takes.

## Problem

`tests/test_shop_recording.py::test_one_frame_takes_less_than_50_ms` (line 67) times 20 runs of
`analyse(pixels, BUILT_IN_EXTENSIONS)` on one frame of the shop recording and needs a median under 50 ms. It fails under load
(medians of 68, 52 and 54.5 ms in the request) since the search for the pointer's hand was added.

Measured on 2026-12-15, before any change, on the test's frame (768 by 1366): `pointer.search` is called once, on the shop's
window (376 by 461), and takes 10.7 ms of the frame's 29 ms (machine load average about 10). Inside it:

- the mask of pixels with one of the forms' ten own colours (leafpeek/builtin/pointer.py:185): 1.2 ms;
- one correlation (`cv2.matchTemplate`) per form, nine, each over the whole padded window (pointer.py:207-209 before this
  change): 6.2 ms.

Only 397 of the window's 173,336 pixels have one of the own colours, so nearly all of that correlation work is over places no
hand can be. `SHARE_THE_POINTER` (the completed item "one pointer finder per frame") already stops a second window being
searched; it does not help here, since the shop is the only window searched.

## Goals

1. The search in the game's pictures finds exactly what it found before, on every area.
2. The frame's time falls back near what it was before the hand search, so that the 50 ms test has room again under load,
   without the limit or the timing method changing.

## Non-goals

- The search in a browser's pictures (pointer.py, the `browser` branch). Its first correlation is not exact (`HAND_SHARE`),
  so the box sum below does not bound it the same way; it is not on this test's path.
- The other readers' time in the frame (about 10.5 ms with no hand search at all).
- The status bar's own 50 ms test (tests/test_status_bar_recordings.py:83), which has not been reported failing.

## Design

A cheap first test before the correlations, in the game's pictures only.

A form fits at a placement only if every one of its own pixels inside the area has one of the own colours, and at least
`HAND_SEEN` of them are inside (pointer.py:208-209 before). So the area's 32 by 32 square at that placement must hold at least
as many own-coloured pixels as the form has own pixels inside the area, and at least `HAND_SEEN`. One box sum
(`cv2.boxFilter`, unnormalised) gives that count for every placement at once. A placement where it is below the fewest own
pixels inside of any form (`_fewest_inside`, kept per area size like `_inside`) cannot hold a hand.

The placements left are grouped where they touch (`cv2.connectedComponentsWithStats`). Each form is correlated only over each
group's box, and only in a box where the count reaches that form's own pixels inside at one of the group's placements. Boxes
of two groups can overlap, so each box keeps only its own group's placements, and the results are put in row order, as
`np.nonzero` over the whole area gave them. So `search` returns the same list, in the same order.

The test and its limit stay as they are. The other two ways the request names (a reference timing in the same run, or a
changed limit) are kept in reserve: they are needed only if the measured times under load still come near 50 ms.

## Acceptance criteria

1. A new test in tests/test_pointer_hand.py compares `pointer.search` with a full-correlation search (the code as it was) on
   150 generated windows with hands of every form, cut by edges or overlapping, among scattered and block-shaped own colours;
   the lists are equal, and at least 50 windows have a hand. Made to fail by (a) raising the first test's threshold by one,
   and (b) not cutting each box to its own group.
2. The same comparison on 2,100 windows cut at random from the owner's recordings (6,841 frames available), with a hand
   pasted into some, is equal for every window (a script in the implement round, not a committed test: it reads the data
   folder).
3. On the test's frame, interleaved in one process: the median frame time before (full correlations), after, and with no
   hand search are reported; after is within 3 ms of no hand search.
4. `tests/test_shop_recording.py::test_one_frame_takes_less_than_50_ms` passes alone, and in a loop while the full suite runs;
   the medians in that loop are reported.
5. The full suite passes; `tcw validate` has 0 errors; `.venv/bin/leafpeek check-rules leafpeek/` exits 0.

## Risks

- The box sum is float32. Its values are whole counts up to 1,024, which float32 holds exactly, and the comparison allows 0.5.
- A window full of the hand's colours (a large cream area) leaves many placements, and the search is then no quicker than
  before, but no slower than about the cost of the box sum and the grouping (under 1 ms on the shop window).
