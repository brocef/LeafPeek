# Implement round 2

Done on the Mac, 2026-12-14, by an agent, answering review round 1 (Codex REJECT, the adversarial code reviewer ACCEPT with
notes; the orchestrator's six decisions are listed there). The owner's data folder was only read; scratch scripts and their
output are in `/private/tmp/claude-501/s/756149184907/scratchpad/hand4/` (they may be cleared). Criteria 7 and 11 still
wait on the collection tasks `pointer-hand-mac` and `pointer-hand-windows`.

## What changed

1. **Only the best-fitting of overlapping placements (decision 1).** In a browser's pictures, `pointer.finds` now works out
   each accepted placement's share (the part of the form's pixels inside the area that are within 24 of its colour), sorts
   them from the largest share down, and keeps a placement only when its 32 by 32 box overlaps no placement already kept.
   `hand_over` draws only the kept forms. In the game's own pictures nothing changes: every exact fit is kept, as before.
   Test `test_in_a_browser_s_pictures_only_the_best_fitting_of_overlapping_placements_is_kept` (Codex's case): the search
   gives only `("closed", 23, 1)`, and `slots.count` with the mask reads 14. On the round-1 code it failed (five forms were
   found at (23, 1), and the count was None).
2. **The outline must be there (decision 2).** `OUTLINE_SHARE = 0.25`: in a browser's pictures a placement also needs a
   quarter of its black outline pixels inside the area to be within 24 of black. `_inside` now also counts, per form and
   placement, the black pixels inside the area. Tests `test_a_flat_pale_area_is_not_the_hand` (a flat 240 area, as given and
   through `through_browser`, in the game's pictures and a browser's: None) and
   `test_an_empty_inventory_from_a_browser_has_no_hand` (`through_browser(window({}))`, its window: None). On the round-1
   code both browser tests failed. A sweep of flat greys from 225 to 249 finds nothing, as given or through a browser.
3. **`pointer.py`'s module docstring (decision 3)** says the game sometimes draws a small picture of a mouse at the hand's
   lower right; in the game's own pictures that hand is not found and the colour checks remain for it; in a browser's
   pictures it is usually found. `finds` and `hand_over` say what is kept.
4. **The learner (decisions 4 and 5).** `Learner._inventory` finds the hand the first time a slot needs a count (not on
   every pass), on the window sliced from `corner` (to `spec.y + spec.height` and `spec.x + spec.width`), and gives each slot
   `over[place y:+32, place x:+32]` from `slot.place` alone, the same corner the slot's own picture is cut from.
5. **Criterion 8 reworded (decision 6)** in the spec, with the matching line of the plan; the spec's step 2 states the two
   new rules for a browser's pictures, and its threshold note says another form no longer adds its outline. `HAND_SHARE`
   stays 0.75.
6. **Filed separately:** `2026-12-14-find-the-pointer-s-hand-when-the-small-mouse-picture-covers-part-of-it-by-cutting-those-sightings-as-their`
   (medium).

## The new numbers (browser pictures; the Mac's are unchanged)

The Mac's exact search is untouched by this round, so its figures stand (20 of 42,316 counts left unread). The browser
replay was run again with this branch against `main`'s replay of round 1 (`main` at `ece23ec`; no file under `leafpeek/`
differs between it and today's `main`), the same 1,369 copies of every 5th recorded frame and Chrome's 51 pictures:

- **Counts:** 7,291 read on `main` (the NPC shop's 700 included); **8 left unread here (0.110%)**, was 10; all in the
  inventory, none in the NPC shop, each with the hand found over its slot, and no other difference. The 8: Chrome's
  `20261205-210557` 025 and 030 (79), and copies of `auto-new-level-digit-20261211-113610` 14 (5),
  `auto-session-20261204-105026` 549 (110) and 754 (1), `gains-bright` 116, 121, 126 (1). In every copy of a recorded frame
  the Mac's exact search on the original found the hand over the same slot. The two no longer lost
  (`auto-session-20261204-105026` 409, 35; `gameplay-2026-12-03` 656, 1) are read as the Mac reads them on the original
  frame with its own find of the hand (35, and 1): it was other forms' outlines that reached their next digit's place.
- **Finds:** 220 browser finds in the copies (was 1,033), 218 Mac finds on the originals; **205 within 3 pixels of a Mac
  find, 15 not** (was 49 in 16 pictures), one in each of 15 pictures. Frame 594's two extra forms 10 to 13 rows below the
  pointing hand are gone. The 15, each checked on the original frame:
  - 14 are the hand with the small mouse picture: `pointing-thumb` at the place listed, whose pixels are exactly the game's
    for 0.84 of the form, every pixel that differs lying at row 17 or lower and column 22 or further right of the form's
    box, where the mouse picture is drawn; the Mac's exact search finds nothing there (the cutting tool's covered group).
    `auto-session-20261204-105026` 249 (shop, 360, 633), 254 (shop, 397, 626), 394 (shop, 164, 398), 574 (inventory, 235,
    970); `sizes-lg-2026-12-03` 4 and 9 (inventory, 426, 1131), 124 (423, 848), 129 and 134 (425, 847), 159 (shop, 220,
    471), 489 (inventory, 413, 1053), 584 (412, 952), 664 (407, 933), 744 (410, 935). **All 14 pictures where round 1 found
    the covered hand still find it**; the other forms round 1 placed on it (shares 0.70 and up) are dropped as overlapping
    the best one.
  - 1 is `sizes-lg-2026-12-03` frame 589, `leaning-far` at (153, 907): exactly the game's pixels (share 1.00), in an
    inventory window the Mac's engine does not place (the hand covers its title).
  No browser find lies where the hand is not. Chrome's own pictures: 9 finds in 51 pictures (each one form now).
- **Time** (criterion 9, Chrome's pictures, `hand_over` best of 5 per window, load average about 5): median 31.4 ms a
  picture, 95th percentile 31.9 ms, largest 48.2 ms (limits 45 and 60; round 1: 33.3, 34.6, 50.1); largest single window
  37.8 ms (an NPC shop; limit 50).

## Test results

Run from the worktree. `tests/test_pointer_hand.py`, `test_learning.py`, `test_inventory.py` and `test_shop_covers.py`
together: 149 passed and 1 failed, the learner's cooldown test (a name clash in the first version of change 4: the lazy
mask's list was called `found`, a name the method already used for a set); after the rename `test_learning.py` passed (19
in 28.8 s). Then the full suite, `PYTHONPATH=$PWD .venv/bin/python -m pytest -q -p no:cacheprovider tests` (owner-data
tests included, LeafPeek running beside the game and other agents' runs on the machine): **1 failed, 3,069 passed, 46
skipped in 1,247 s**. The failure is the timing test `tests/test_shop_recording.py::test_one_frame_takes_less_than_50_ms`
(median 52.2 ms against 50) under load; run alone right after, the file passes (4 passed in 6.3 s).
`leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors.

## Criteria

1. to 6. Met, as in round 1; the new tests above add to 5.
7. **Waits** on the Mac task's recordings.
8. Met as reworded: 20 of 42,316 on the Mac; 8 of 7,291 in browser pictures, the NPC shop included, each with the hand found
   and each browser loss in a copy where the Mac found the hand; every browser find lies on the hand (205 within 3 pixels of
   a Mac find, 14 on the covered hand and 1 in a window the Mac does not place, listed above).
9. Met (Mac as round 1; Chrome's pictures 31.9 and 48.2 ms, largest window 37.8 ms).
10. See "Test results".
11. **Waits** on the Windows task.
12. Met.

## Autonomous decisions

- **"Overlap" is the 32 by 32 boxes overlapping**, not the forms' own pixels: there is one pointer, so any two placements
  whose boxes touch are taken as the same hand. Ties in share are broken by form name, then place, so the result does not
  depend on the order of the files.
- **Only in a browser's pictures.** In the game's own pictures every pixel must match, so placements that overlap all fit
  exactly (a hand cut by the window's edge, whose visible part several forms fit); keeping all of them there leaves the
  Mac's results as they were (20 of 42,316) and refuses a little more, never less.
- **The outline rule counts black pixels inside the area only**, so a placement whose black pixels all lie outside the area
  passes it; it still needs `HAND_SEEN` own pixels inside and `HAND_SHARE` of its pixels near their colour.
- The learner's window is sliced from `corner` up to `spec.y + spec.height` and `spec.x + spec.width`, so that it holds every
  slot whatever the area's offset (both 0 today, when it is the reader's window exactly).

## Rejections answered

Review round 1: decisions 1 to 6, items 1 to 5 above; the separate item is filed.
