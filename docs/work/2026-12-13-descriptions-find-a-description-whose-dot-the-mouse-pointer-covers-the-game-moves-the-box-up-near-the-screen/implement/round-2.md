# Implement, round 2 (Mac session, 2026-12-13)

Plan steps 1 to 4 are done; step 5 still waits for the results of `tasks/description-moved-up.yaml`, so the item stays in
implement. This round answers the code reviews of steps 1 to 4 and records the Windows session's step 4.

## Step 4, done on Windows (commits `02f0688` and `750eb71`)

From the Windows session's comment (2026-12-14T06:00:00Z):
- Report `report-item-20261213-184541` (Iron Truncheon, the pointer on its dot) now reads `covered`; main read it
  `not_open`. A blurred crop of it is `tests/fixtures/windows/description-covered-dot-line.png`, with a test in
  `tests/test_windows_fonts.py`.
- No wrong `covered` in any of the 1,416 Windows pictures in the data folder; only 184541 reads differently from main.
- Timing on Windows: worst 5.49 ms, slightly over the 5 ms limit. That was a new picture's first call, which paid for
  converting the picture (`_packed` in `leafpeek/engine/find.py`), work that the dot search shares. Repeated calls on
  the same pictures took 0.47 to 0.65 ms.

## The reviews

- **Codex: REJECT**, for finding 1 below; every other question answered "no defect".
- **The adversarial reviewer: merge, with notes** (findings 2 and 3 below). It ran the search on all 6,841 Mac frames
  and found every reading unchanged.

## Findings, and what was done

### 1. Codex, P2: the search was very slow on some pictures (accepted, fixed differently from the suggestion)

Checked against the code first. `Finder.__init__` dropped all five evenly spread checking points, since with this
picture's mask they fall on pixels that do not count, and kept only (15, 4) and (0, 0). Measured here: a 1280 x 720
picture of alternating WHITE and CAN rows took 1,008 ms and gave no box; white rows with a CAN row 15 below, every 16 to
20 rows, took 106 ms.

Codex's first suggestion, more checking points from the pixels that count, **would not have fixed it**. In those
pictures the places are true matches of the `Finder`'s picture: an all-white row with a CAN row 15 below matches the
line and the mark exactly, about 373,000 times in the alternating picture. With the line's middle and last pixel and the
mark's other two added as checking points, the time was still 647 ms and 72 ms. The `Finder`'s final comparison, one
Python step per place, is the cost, and no choice of checking points removes true matches. So `Finder` is unchanged
here; the general improvement is filed separately (below).

What was done instead (`leafpeek/builtin/descriptions.py`): `_white_line_finder` is gone, and `_white_line_boxes`
searches by itself, on the same packed picture (`_packed`, imported from `find.py`, so the picture is converted once for
both searches):
1. the mark's first pixel and the line's first pixel, over the whole picture, as the `Finder` did;
2. the line's two ends, which must not be white, for each place left (this rules out every place in a picture of long
   white rows);
3. a running count of white pixels along each row still in question, which says whether all 224 pixels of the line are
   white without comparing place by place; then the mark's three pixels;
4. if more than `MOST_BOXES` (8) places are left, none is taken: no picture the game draws has more than two boxes. On
   the Mac recordings at most 2 places in a frame got this far;
5. the jobs row, place by place, as before.

Each step is at most one pass over the picture, so the cost is bounded on any picture. The places found are the same as
before by construction (same parts, same rule for the ends and the edges), apart from the cap in step 4.

**Test** (`tests/test_descriptions.py`): `test_the_search_for_a_box_without_its_dot_stays_quick_on_any_picture`, on four
read-only 1280 x 720 pictures, with `_dot().places` called first as `locate` does. It asserts no box and under 50 ms.
The four are the two from the review, plus two more that the first version of this fix did not handle well:
- `cut`: the alternating rows with the white rows cut into pieces of exactly 224, so every part of a box fits (the jobs
  row too), 1,725 times. This is what the cap is for.
- `sparse`: the alternating rows with only every third pixel of the white rows white. A line's first pixel and both
  its ends fit at about 122,000 places. My first version compared each of those lines pixel by pixel and was slow here,
  which is why the running count replaced it.

**Red before green**, with `descriptions.py` from `750eb71` put back for the run: all 4 cases failed. `alternating` took
923 ms, `striped` 103 ms, `sparse` 197 ms, and `cut` returned 1,725 boxes (in 697 ms). With the change, all 4 pass.
`git diff` showed the file restored afterwards.

**Timing now.** On the four made pictures: worst 6.8 ms, 0.6 to 5.8 ms on repeat calls (round 1's code, in the same order: 931
to 1,008, 105, 697 and 194 ms).

On the owner's Mac recordings, measured the way `locate` runs: every frame of every recording (6,841 frames; halved when
1,440 rows or taller), made read-only, `_dot().places` called first, then `_white_line_boxes` timed. Round 1's version
was timed in the same run, on the same frames:

|              | median  | 99th percentile | worst   |
|--------------|---------|-----------------|---------|
| this round   | 0.20 ms | 0.45 ms         | 2.28 ms |
| round 1      | 0.22 ms | 0.49 ms         | 0.79 ms |

The worst, 2.28 ms, is the first frame the script read (`auto-level-up-20261205-121803` frame 1), so it includes
one-time setup; on repeat that frame takes 0.17 ms (round 1: 0.18 ms). Both versions found the same 365 boxes, and no
frame's result differs.

One thing found while measuring: `np.nonzero` on a whole picture took about 2.9 ms on a 1168 x 1800 frame, where
`np.flatnonzero` and `np.divmod`, as `Finder` uses, took 0.04 ms. The search uses the latter.

### 2. Adversarial: bare numbers for the jobs row and the mark (accepted)

`JOB_ROWS = (-16, -9)` and `MARK = (4, 4, 7)` (the mark's row below a stat's top, and its first and last columns) are
named next to `STATS`, and `_equipment` and `_white_line_boxes` use them; the numbers are no longer written anywhere else
in `descriptions.py`. The tests' picture helper `equipment()` still writes its own numbers, on purpose, so that it
describes the game's picture independently of the code under test.

### 3. Adversarial, optional: `_line_left`'s docstring (accepted)

It now says that `_white_line_boxes` finds most covered equipment boxes by their jobs row and mark, and that
`_line_left`, which needs the white line alone, is kept for the dotless boxes it cannot find: those whose jobs row or
first stat's mark is hidden too, by the pointer or below the picture's edge, while the worn item's box beside them
still shows its dot.

## Separate item filed

`2026-12-13-finder-choose-its-first-checking-points-among-the-pixels-that-count-so-a-sparse-mask-keeps-more-than-two`
(priority low): the general `Finder.__init__` change, which changes no result but helps any sparse mask, together with
giving `_packed` a public name if more modules come to use it.

## What the spec or plan got wrong

- The spec ("How it is searched, and what it costs") and plan step 1 chose one `Finder` for the line and the mark. That
  is right for real pictures but unbounded on pictures full of white and CAN rows, which neither document considered. The
  search is now the one described above; the spec's reasoning (the mark first, as the rarest colour) still holds.

## Test results

- `PYTHONPATH=$PWD .venv/bin/python -m pytest -q -p no:cacheprovider tests`: **2571 passed, 45 skipped** in 426.79 s, with
  the recordings present, so the `owner_data` tests ran.
- `leafpeek check-rules leafpeek/`: "No forbidden names found." (exit 0).
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.

## Records changed

None beyond this round and the new item: `docs/design.md` still describes the search correctly ("searched mark first"),
and the capability does not change.
