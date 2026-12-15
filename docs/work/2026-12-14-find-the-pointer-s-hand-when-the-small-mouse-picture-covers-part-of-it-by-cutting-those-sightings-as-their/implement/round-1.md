# Implement round 1

Done on the Mac, 2026-12-14, by an agent during an autonomous run (the owner away), after one adversarial spec review
(comment 20261215T014125Z lists its findings and what was done with each). The owner's data folder was only read. Scratch
scripts and their output are in `/private/tmp/claude-501/s/756149184907/scratchpad/hand5/` (they may be cleared).

## What was done, step by step

1. **The cutting tool** (`tools/cut_pointer_hand.py`): a covered group is kept as a form and cut with what is drawn over
   it (the pixels where 97% of up to 300 sightings agree, within 16 pixels of the region, joined to it side by side; every
   non-black one and every black one touching one), printed with what it lies within. `which` compares with the largest
   part of a picture's non-black solid pixels, which must hold the hand's cream colours; `--check` also needs a covered
   hand's whole picture to appear exactly in its first sighting's frame (`place_of`), else the group is new. A cut larger
   than 32 by 32 stops the tool with a message. Tests: `test_the_cutting_tool_knows_each_form_by_what_it_sees` (nine),
   `test_the_cutting_tool_keeps_the_hand_with_the_mouse_picture_as_a_form` (two), both failing with `main`'s tool (4 of
   them, the new pictures', seen red); `test_the_check_tells_a_different_mouse_picture_from_the_known_one`.
2. **The pictures**: the tool over every Mac recording (6,841 frames) into a scratch copy of the folder wrote the seven
   existing pictures byte for byte, and two new ones, looked at enlarged: `pointing-thumb-mouse.png` (the grey mouse over
   `pointing-thumb`; 488 solid pixels; group `49b85f36db84747d`, 123 sightings, 92 places, 9 recordings; exactly in
   `auto-level-up-20261207-101840` frame 23 at (552, 895)) and `leaning-mouse-red.png` (the mouse with its left button
   red, over `leaning`; 484; `84c872f41ee38498`, 26, 13, 6; `auto-session-20261204-105026` frame 241 at (279, 634)).
   `--check` over every recording, run after the last change to the tool: all nine forms named, each found as often as the
   groups (pointing-thumb-mouse 123, leaning-mouse-red 26), exit 0. Tests: nine pictures with their solid counts; the
   mouse's eleven colours allowed only in the forms named `...mouse...`; where each is recorded.
3. **Through the reader**: `short.py` over `tests/test_inventory.py`'s `SWEEP` inventory, each new form at every place,
   the colour checks alone: 2 places read short on the Mac (`leaning-mouse-red` at (109, 147), `pointing-thumb-mouse` at
   (108, 148), 79 read as 7), none in browser pictures. Added to `SHORT`; with the two pictures moved out of the folder the
   test fails on the Mac (2 failed), with them it passes.
4. **The search** (`leafpeek/builtin/pointer.py`): `HAND_COLOURS` (a form's own pixels are the hand's creams and shades),
   each form's other pixels, `BROWSER_FORMS_ONLY_UNCOVERED` (the covered forms are skipped in a browser's pictures), the
   own-colour test first in a browser's pictures, colour masks made only when needed, and no listing of candidates when
   there are none. Tests: `test_the_mouse_picture_alone_is_not_the_hand` (Mac and browser; with the mouse's colours made
   own again, all four cases find it: seen red); the search test counts own pixels by `HAND_COLOURS`, and asks of a covered
   form in a browser's pictures that the whole hand be found and no count read short. `tests/test_shop_covers.py`'s
   `HIDING` gains `pointing-thumb-mouse` (356 places, 14 at fewest) and `leaning-mouse-red` (347, 14), measured.
5. **Measured** (scratch `replay.py`, `compare.py`, `timewin2.py`, `work2.py`, `sweep.py`, `searchsweep.py`; `main` at
   `fed8933` from `git archive`):
   - **Sweeps** (each new form at every place over one slot, 64 counts): with the colour checks alone (as `main` on the
     Mac) `pointing-thumb-mouse` read 8 counts short (in 7 counts) on the Mac and 46 (39) in browser pictures,
     `leaning-mouse-red` 15 (14) and 53 (39); with the form's shape given, 0 everywhere. In browser pictures with the
     searches themselves (counts 14, 17, 63, 554, every 2nd place): 0 short with `main`'s search, which is what this change
     does there.
   - **The Mac, every recorded frame**: 0 of `main`'s 42,296 counts lost or changed. The new forms found 95 times (73 and
     22), every other form exactly as often and where `main` finds it. 71 of the 95 are the tool's sightings; the other 24
     are in frames the tool skips (1080 and 720 tall) or at a window's edge, each the real hand (looked at enlarged). Of the
     tool's 149 sightings, 71 were found; whether the rest lie inside a reader's window was not looked into (the replay keeps
     no window for a frame with no find).
   - **Browser pictures** (1,369 copies of every 5th frame, Chrome's 51): every find picture by picture `main`'s, so 0 of
     7,283 counts changed. 219 of the 220 finds lie within 3 pixels of a Mac find on the original frame (`main`: 205); the
     one left is `sizes-lg-2026-12-03` frame 589, `leaning-far` at (153, 907), the window the Mac's engine does not place.
   - **The first replay** (the tool's pictures added, the search still `main`'s) and the last give the same finds, Mac and
     browser-with-covered-forms, picture by picture: the candidate changes change nothing found.
   - **Time**: in the section below.
6. **Records**: the gaps of `reading/inventory`, `reading/shops`, `reading/player-shops`; design section 10's bullet;
   `pointer.py`'s docstrings; `tasks/pointer-hand-windows.yaml` gains a step to show the mouse.
7. **Checks**: below.

## Time (criterion 6)

Counted without the clock, per window: the Mac 9 correlations against `main`'s 7 (1.66 against 1.29 million pixels
correlated); a browser's pictures exactly `main`'s 61.9 correlations over 3.21 million pixels.

By the clock (`hand_over` best of 5 per window, summed per frame; this change, this change with only the seven pictures,
`main`, alternately three times; load average 8 to 13 from other agents' runs):

| | this change | seven pictures | `main` |
| --- | --- | --- | --- |
| Mac, median a frame | 9.2 to 9.9 ms | 7.0 to 7.8 | 10.6 to 11.7 |
| Mac, 95th percentile | 15.4 to 16.4 | 11.1 to 13.1 | 15.3 to 15.5 |
| Mac, largest frame | 19.4 to 20.2 | 13.8 to 16.4 | 15.9 to 16.8 |
| Mac, largest window | 13.5 to 14.4 | 9.9 to 11.8 | 12.1 to 12.3 |
| Chrome, median a picture | 41.4 to 46.3 | 39.0 to 41.8 | 40.4 to 44.0 |
| Chrome, 95th percentile | 45.3 to 50.2 | 44.5 to 50.1 | 44.0 to 48.8 |
| Chrome, largest | 66.6 to 72.4 | 60.5 to 70.9 | 61.3 to 68.7 |

These runs were at load average 8 to 13, where `main` also broke the earlier item's limits (its Mac 95th percentile over
15 ms), so they say little about the limits themselves.

The code reviewer measured again at a lower load (average 5 to 6), two rounds alternating this change with `main`:

| | this change | limit | `main` |
| --- | --- | --- | --- |
| Mac, 95th percentile | 11.4 to 11.8 ms | 15 | 11.5 to 12.4 |
| Mac, largest frame | 14.3 to 14.8 | 20 | 11.8 to 13.0 |
| Mac, largest window | 10.2 to 10.7 | | |
| Chrome, 95th percentile | 31.9 to 34.7 | 45 | slightly slower than this change |
| Chrome, largest picture | 48.3 to 49.7 | 60 | slightly slower |
| Chrome, largest window | 39.2 to 40.2 | 50 | |

Every limit passes there. The earlier 19.4 to 20.2 ms for the Mac's largest frame was the load, not the change.

## Test results

Run from the worktree after the last code commit, `PYTHONPATH=$PWD .venv/bin/python -m pytest -q -p no:cacheprovider tests`
(owner-data tests included): **3,112 passed, 46 skipped in 641 s**. `leafpeek check-rules leafpeek/`: exit 0.
`tcw validate`: 0 errors. Earlier, the item's own files (`test_pointer_hand`, `test_inventory`, `test_shop_covers`,
`test_learning`, `test_descriptions`) were run together before `HIDING` was extended: 2 failed (the `HIDING` table, then
fixed), 266 passed.

## Criteria

1. Met: nine pictures, the seven byte for byte, the new ones 488 and 484 solid pixels; picture checks and the owner-data
   places pass.
2. Met: the tool writes the nine byte for byte; `--check` names nine and exits 0.
3. Met, and seen to fail with `main`'s tool.
4. Met (Mac and browser); the new `SHORT` places fail without the pictures.
5. Met: no count changed on the Mac or in browser pictures; every new Mac find on the hand; browser finds `main`'s, and
   1 away from a Mac find against `main`'s 15.
6. Met: at the reviewer's lower load every limit passes (Mac 95th percentile 11.4 to 11.8 ms against 15, largest frame
   14.3 to 14.8 against 20; Chrome 95th percentile 31.9 to 34.7 against 45, largest 48.3 to 49.7 against 60, largest
   window 39.2 to 40.2 against 50). The earlier, heavily loaded runs are in the Time section.
7. Met.
8. Met.

## Evidence only from the Mac

The browser half of `test_the_mouse_picture_alone_is_not_the_hand` and the two new `SHORT` entries rest on the Mac's
recordings and their browser copies made on the Mac: no Windows recording shows the mouse picture yet
(`tasks/pointer-hand-windows.yaml` asks for one). The browser half shows only that the covered forms are not searched
there; the `SHORT` places are where the Mac's pictures read short without the new forms.

## After the code review

The reviewer's notes, fixed before qa: `--check` now decides whether a named picture has something drawn over the hand
from the picture itself (`drawn_over`: colours other than the hand's own, black and white), not from whether the recordings
checked also show the uncovered hand at 3 or more places, so a different mouse picture is new even then
(`test_the_check_tells_a_different_mouse_picture_without_the_uncovered_hand`, seen to fail before the fix);
`BROWSER_FORMS_ONLY_UNCOVERED` is now a constant the search uses; `_forms` no longer returns the unused other colours.

## What the plan or spec got wrong

- The first spec kept the covered forms in browser pictures; the review showed that cost 20% to 46% more time for no
  count saved, and the plan was changed before implementing (comment 20261215T014125Z).
- The first spec's `--check` would have named a covered hand by its hand's part alone, passing any mouse; fixed before
  implementing.
- `tests/test_shop_covers.py`'s `HIDING` table, not in the plan, needed the two forms (its test is parametrised by every
  picture in the folder).
- The search test's rule "found wherever 8 own pixels are inside" needed the hand's own colours, not every non-black,
  non-white colour, once the mouse's greys stopped being own.

## Autonomous decisions

- Names: `pointing-thumb-mouse` and `leaning-mouse-red` (the uncovered form, then what is drawn over it).
- The covered forms are not searched in a browser's pictures (the reviewer's smaller version), so browser results are
  exactly `main`'s.
- The time criterion counts correlations, since the shared machine's load moves the clock by more than the change; the
  clock times are stated beside `main`'s and beside the seven pictures'.
- The allowance for lost counts is 0.1% (none were lost).
- `tasks/pointer-hand-windows.yaml` (the earlier item's task) gains a step resting the pointer on a shop's buttons and a
  character, where the Mac's sightings show the mouse; what makes the game draw it is not known.
- Kept the any-candidate check, the own-colour-first test and the lazy colour masks although they are not needed for the
  new forms: each was shown to change no find, and they give back the Mac's two extra correlations.

## Records changed

`docs/capabilities/reading/inventory`, `reading/shops`, `reading/player-shops` (gaps); `docs/design.md` section 10; the
spec, plan, QA plan (comment 20261215T014126Z replaces 20261215T005433Z); `tasks/pointer-hand-windows.yaml`. No taxonomy
change.

## Rejections answered

None (first round). The spec review's findings are answered in comment 20261215T014125Z.
