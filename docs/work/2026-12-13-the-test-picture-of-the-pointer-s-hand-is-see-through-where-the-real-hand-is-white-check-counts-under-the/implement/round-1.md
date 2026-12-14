# Implement round 1

Done on the Mac, 2026-12-14, by an agent while the owner was away, after the second plan review (comment 20261214T191126Z:
Codex REJECT and the spec reviewer NOT DONE, every finding accepted and applied to the spec and plan before this round).
Steps 1 to 5 and 7 are done. **Step 6 (criterion 7, real frames of the case) waits on the owner's Mac collection task
`pointer-hand-mac`, and step 8 (criterion 11, and the suite on Windows) on the Windows task `pointer-hand-windows`**; both
task files are in `tasks/`. The owner's data folder was only read; scratch scripts and their output are in
`/private/tmp/claude-501/s/756149184907/scratchpad/hand3/` (they may be cleared).

## What was done, step by step

1. **The cutting tool and the pictures.** `tools/cut_pointer_hand.py` (reads only; `--out`, `--names`, `--check`,
   `--any-height`, `--jobs`). Over every Mac recording (6,841 frames, 38 seconds with 12 processes) it found 3,603 regions in
   30 groups. Left out as known non-hand pictures (`NOT_THE_HAND`, by fingerprint): Pet Food's picture (357 sightings, 3
   places; and 3 sightings cut by something beside it), a white top's (4; and 3 cut), a white curled item's (4). Left out as
   the hand with something drawn over it: `49b85f36db84747d` (123 sightings, 92 places, inside 271 pixels within
   `pointing`'s 322) and `84c872f41ee38498` (26, 13, inside 268 within `leaning`'s 317). Kept, each looked at enlarged:

   | Form | Sightings | Places | Recordings | Solid pixels | Appears exactly in |
   | --- | --- | --- | --- | --- | --- |
   | pointing | 2,422 | 989 | 58 | 396 | auto-level-up-20261207-101840 frame 1, top left (431, 864) |
   | open | 284 | 232 | 9 | 511 | auto-level-up-20261207-101840 frame 3, (302, 584) |
   | closed-thumb-out | 111 | 65 | 7 | 407 | auto-level-up-20261207-101840 frame 14, (342, 613) |
   | closed | 100 | 73 | 7 | 354 | auto-level-up-20261207-101840 frame 9, (344, 607) |
   | leaning-far | 56 | 53 | 9 | 377 | auto-level-up-20261207-101840 frame 40, (279, 657) |
   | leaning | 23 | 14 | 2 | 389 | auto-session-20261204-105026 frame 79, (345, 427) |
   | pointing-thumb | 17 | 14 | 5 | 393 | auto-session-20261204-105026 frame 147, (494, 428) |

   Six are pixel for pixel the spec's pictures; `leaning` has one pixel fewer (below). `--check` over the Mac's recordings
   names every form as its picture and exits 0. `tests/test_pointer_hand.py`: seven pictures, `open` 511 and `pointing` 396
   solid pixels; each whole (its colours only, see-through pixels all reached from the border, outline black); and (owner
   data) each appears exactly where the table says. Design 10 has the bullet; `pyproject.toml` ships the pictures.
2. **The search**, `leafpeek/builtin/pointer.py`: `finds(area)` (each fitting placement: form, top, left) and `hand_over(area)`
   (their union as a mask, widened by 1 in a browser's pictures). `HAND_SEEN` 8, `HAND_SHARE` 0.75, `NEAR_HAND_PICTURE` 24,
   `HAND_SHADES`; `_inside` cached with `lru_cache(maxsize=32)`. Tests: every form found wherever 8 of its own pixels are
   over the 48 by 48 picture (every 3rd place on the Mac, every 6th in browser pictures), the found shape holding the pasted
   form on the Mac, the count read with it 63 or None and 63 somewhere; nothing found without the hand or in any kept item
   picture. Seen red: with `HAND_SEEN` raised to 800 the search test fails.
3. **Counts use the found hand.** `slots.count(..., hand=None)` refuses when the hand reaches into the next digit's place,
   before the colour checks. The inventory reader, the NPC shop reader (on the window it is given, before its snapped copy;
   `_rows(..., over=None)` passes `shop.slot(over, x, row)`), `player_shop.read_window` (`_row(..., over=None)`), and the
   learner (`Learner._inventory` finds the hand once on the inventory's window and passes each slot its part) give each
   count its part. Tests: every form's shape given at every place over a slot, the counts of criteria 3 and 4, none short,
   each read somewhere; the open hand read 14 as 1 with no shape given (force); a learned item under the open hand counted
   None where `slots.count` alone reads 1 (seen red before the learner was changed: it read 1).
4. **The tests use the real hand.** `tests/fakes.py` gives `HAND_FORMS`, `POINTER_HAND` (open) and `hand(form)`;
   `tests/fixtures/pointer-hand.png` and `white_pointer_hand` are gone (`git grep` finds them only in older work items'
   documents). `SHORT` in `tests/test_inventory.py` is re-measured with the committed pictures: 45 places (43 on the Mac:
   closed-thumb-out 25, closed 8, open 6, the other four 1 each; and 2 of closed-thumb-out in browser pictures, 552 read as
   55); with the reader's search switched off, 43 of them read short on the Mac and the 2 in browser pictures, so the test
   has force. The open-hand sweep gives the hand's shape. `test_shop_covers.py`: the digit's-place count is now per form
   (open 439, at least 7 of the body colours; every other form at least 4, `HAND_BODY`), `SAME_AS_BEFORE` and `old_count`
   are gone, and the scroll sweep runs every form with its shape, no count short. `HAND_BODY`'s comment says 439.
   **The covered-dot item's tests changed** (`tests/test_descriptions.py`): `HAND_PLACES` still hide the made-up dot with the
   open hand; the recorded test pasted the old picture 2 up and 2 left of each dot, where only the old picture's leftover
   diagonal covered it, so 12 frames failed with the real hand; it now pastes the open hand 5 rows up and 8 columns left of
   the dot, where the finger's white and cream cover all of it. The description reader is unchanged.
5. **The recordings and the time** (scratch `replay.py`, `compare.py`, `timing.py`; this branch and `main` at `ece23ec`,
   each from its own checkout in its own processes, readers unchanged between the two):
   - **The Mac, every recorded frame (6,841):** 42,316 counts read on `main`; 20 left unread here (0.047%), all in the
     inventory, every one with the hand found over its slot, and no other difference. They are the spec's 20
     (`gains-bright` 115 to 127, `gains-bright-2` 34 and 38, a 1; `gameplay-2026-12-03` 642, 100, and 650, 653, 655, a 1;
     `auto-new-level-digit-20261211-113610` 7, 700), each checked for the spec against the same slot before and after: read
     right by `main`. NPC shop 3,549 and player shop 8,307 counts read, none lost.
   - **Browser pictures (every 5th recorded frame as a browser sends it, 1,369, and Chrome's 51):** 7,291 counts read on
     `main`, **the NPC shop's 700 included**; 10 left unread here (0.137%), all in the inventory, none in the NPC shop, each
     with the hand found over its slot, no other difference: Chrome's `20261205-210557` 025 and 030 (79), and copies of
     `auto-new-level-digit-20261211-113610` 14 (5), `auto-session-20261204-105026` 409 (35), 549 (110), 754 (1),
     `gains-bright` 116, 121, 126 (1), `gameplay-2026-12-03` 656 (1). For the 8 in copies of recorded frames, the Mac's exact
     search on the original frame found the hand over the same slot, every time. (The player shop's reader does not read
     browser pictures, so it has no counts there.)
   - **Browser finds against the Mac's (criterion 8's new part, and the test of `HAND_SHARE`):** 1,033 finds in the browser
     copies, 218 by the Mac on the originals; 984 browser finds lie within 3 pixels of a Mac find, **49 (in 16 pictures) do
     not**. Each was looked at: none is away from the hand. In 14 pictures the hand has the small mouse picture drawn at its
     lower right (the covered groups of step 1): the browser search finds it (0.70 to 0.84 of the form's pixels are exactly
     the game's there), the Mac's exact search cannot. In `sizes-lg-2026-12-03` frame 589 the hand covers the inventory's
     title, so the Mac finds no inventory window at all, while the browser's near title match does; the browser's find
     there is exactly the leaning-far form. In `auto-session-20261204-105026` frame 594, beside the Mac's find of the
     pointing hand, the browser also placed `leaning` and `pointing-thumb` 10 to 13 rows lower, over the same hand's body
     (only 0.12 to 0.14 of those placements' pixels are exactly the game's): the case the spec foresaw, another form on the
     real hand adding its outline near it. See "Autonomous decisions".
   - **Time** (criterion 9), best of 5 per window in one process; the machine was shared with other agents' runs (load
     average about 16), so these are on the high side. The Mac, every 20th frame (149 with a window): `hand_over` **median
     8.4 ms a frame, 95th percentile 11.6 ms, largest 11.9 ms** (limits 15 and 20); inventory 3.8, NPC shop 7.7, player
     shop 8.5 ms per window (medians). Chrome's pictures (25 with a window): **median 33.3, 95th 34.6, largest 50.1 ms a
     picture** (limits 45 and 60); largest single window 39.3 ms (an NPC shop; limit 50). The whole reader calls, for
     information (the built-in readers are not held to design 12.6's 50 ms): the Mac, a frame's readers together median
     24.1 ms, largest 26.0 ms (player shop 24.5 ms per window); Chrome's pictures median 110.7 ms, largest 139.5 ms (the
     NPC shop's reader 84.0 ms median, 99.4 ms largest; the inventory's 40.3 ms).
6. **Waits** on `pointer-hand-mac` (criterion 7).
7. **Capabilities and design.** The gaps of `reading/inventory`, `reading/shops` and `reading/player-shops` say what the
   spec's Capability changes says; design 6.5's inventory bullet says the hand is found once per window by its pictures.
8. **Waits** on `pointer-hand-windows` (criterion 11; the suite on Windows).

## Test results

Run just now from the worktree, `PYTHONPATH=$PWD .venv/bin/python -m pytest -q -p no:cacheprovider tests --durations=40`
(owner-data tests included): **1 failed, 3,065 passed, 46 skipped in 1,130 s**. The failure is the timing test
`tests/test_shop_recording.py::test_one_frame_takes_less_than_50_ms` (median 68.4 ms against 50) while other agents' runs
loaded the machine; run alone right after, the file passes (4 passed in 7.2 s). Measured alone on that frame (20 runs, the
median of a whole `analyse` with every built-in extension): 17.7 ms on this branch, 9.9 ms on `main`; the search adds about
8 ms there, well inside the test's 50 ms. `leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors.

Criterion 10's times, measured while the machine was less loaded (single files): the new tests of criteria 3 to 5 about 98 s
together (the geometry 88 s, the search 10.5 s; limit 120 s); `tests/test_inventory.py` 41.7 s (limit 50 s);
`tests/test_shop_covers.py` 63.5 s (limit 75 s). In the full run above, under load, the same tests took about 2.5 times as
long (the slowest geometry test 41.6 s).

## Criteria

1. Met: the seven pictures; `open` 511, `pointing` 396; the owner-data test names a frame for each; `--check` exits 0.
2. Met.
3. and 4. Met (`test_a_count_is_never_read_short_with_the_hand_s_shape_given`, and the force test).
5. Met (`test_the_hand_is_found_wherever_it_is_over_a_slot`).
6. Met: `SHORT` re-measured (45 places), through the reader on the Mac and in browser pictures; every form beside the two
   scrolls with no exception list; the learner.
7. **Waits** on the Mac task's recordings.
8. Met for the first part on both (20 of 42,316 on the Mac; 10 of 7,291 in browser pictures, the NPC shop included, each
   with the hand found, and each browser loss in a copy where the Mac found the hand). **The 3-pixel part is not met as
   written**: 49 of 1,033 browser finds lie more than 3 pixels from a Mac find, all on the real hand (see step 5).
9. Met (11.6 and 11.9 ms; 34.6 and 50.1 ms; largest window 39.3 ms), measured under load.
10. See "Test results". The comparison of the 23 reader test files with `main` under the same load was not made: other
    agents' runs kept the machine's load between about 8 and 16 throughout, so two runs would not be comparable.
11. **Waits** on the Windows task.
12. Met.

## What the plan or spec got wrong

- **The search's numbers grew a little**: the plan's rule for which frames are exact (doubled frames, and frames 768 tall)
  takes in frames of other widths in `sizes-lg-2026-12-03` and `m0-p2-sizes-2026-12-03` that the spec's sketch skipped by
  size, so 3,603 regions instead of 3,507, `pointing` seen 2,422 times instead of 2,354, `leaning-far` 56 instead of 49,
  and the covered groups 123 and 26 instead of 107 and 21. The pictures are the same.
- **`leaning` has 389 solid pixels, not 390**: the sketch kept black pixels next to the region's ring; the plan's rule (black
  and touching the region) leaves out one pixel at (12, 3) that sits beyond a see-through pixel, outside the outline: the
  background's black under the hand in the two recordings that show it. With it gone, one of the old 44 `SHORT` places
  (leaning at (107, 145)) no longer reads short.
- **The fifth shading colour is (136, 119, 102) as blue, green, red**, not (102, 119, 136): the spec and plan are corrected.
- **The "interface icon" is Pet Food's item picture** (looked at enlarged); the five non-hand groups are Pet Food's picture
  twice, a white top's twice, a white curled item's once. The spec says so.
- **The covered hand is not under an item's description**: the "box" is a small picture of a mouse that the game draws at
  the pointer's lower right. The spec's Risk says so now.
- **Criterion 8's 3-pixel rule assumed the Mac's exact search finds every hand.** It does not find the hand with the mouse
  picture drawn over it, nor any hand in a window the Mac cannot place; the browser's search finds both.
- **The NPC shop's browser counts**, never measured before (the second review's finding 2): 700 read, none lost.
- `pointer.finds` was added (not in the plan) so that step 5 could compare finds; `hand_over` draws its result.

## Autonomous decisions

- **Criterion 8's 3-pixel part is reported as not met, and the item is not sent back to spec for it.** The plan says to stop
  and return to spec for a browser find away from the hand; no find is away from the hand. 48 of the 49 are the real hand
  where the Mac's exact search has nothing to compare with (the hand with the mouse picture, and one window the Mac did not
  place); 3 (frame 594) are other forms placed on the same hand's body 10 to 13 rows lower, the case the spec's threshold
  measurement already foresaw ("another form found on the real hand only adds its outline, near the hand"). Raising
  `HAND_SHARE` to drop those would also drop the covered hand, which leaves counts beside it to the colour checks. No
  count was lost for any of them. The reviewer should decide whether the criterion's wording or the threshold changes.
- The learner finds the hand itself (as the second review's decision allowed); `read_window` finds it for the player shop.
- `tests/test_shop_covers.py`'s digit's-place test is parametrised by every form, not only the open one, since each form's
  smallest count of body colours (4) is what `HAND_BODY` rests on.
- The tool takes frames 768 tall at any width, and with `--any-height` every frame that is not doubled (for a game known to be
  set to UI Size Ideal); the plan left Windows' exact sizes open.
- The tool's `--check` compares a group with a picture by its inside and ring, not by its consensus picture, so it needs no
  second pass over the frames.

## Records changed

`docs/capabilities/reading/inventory`, `reading/shops`, `reading/player-shops` (gaps); `docs/design.md` 6.5 and 10. No
taxonomy change. The spec and plan (the second review's decisions, and the corrections above), `tasks/pointer-hand-mac.yaml`
and `tasks/pointer-hand-windows.yaml`.

## Rejections answered

None yet (first round). The second plan review's findings are answered in comment 20261214T191126Z.
