# Plan: Find the pointer's hand when the small mouse picture covers part of it

Written on 2026-12-14 by an agent during an autonomous run, from the spec beside it. The scratch scripts named here are in
`/private/tmp/claude-501/s/756149184907/scratchpad/hand5/` (outside the repository; copies of the earlier item's `hand3/`
scripts: `replay.py`, `compare.py` and `timing.py` unchanged, `short.py` limited to the forms named `...mouse...`, and
`sweep.py`, `groups.py`, `anchor.py`, `consensus.py` new). The owner's data folder is only read.

## Steps

Steps 1 to 4 were prototyped while the spec was written (the spec's numbers are the prototype's); implementing them is
committing them with their tests, in this order.

1. **The cutting tool keeps covered groups as forms** (spec Design 1). Change `tools/cut_pointer_hand.py`: `AROUND`, a
   `_crop` helper (a part of a frame, black beyond its edge), `picture_of(..., covered=False)` with the rule for covered
   groups, `sorted_out` returning `(forms, left_out, covered)`, `which` comparing with the largest part of the picture's
   non-black solid pixels joined side by side, `placed` stopping with a message when a crop is larger than 32 by 32, and
   the docstring's steps 3 and 4. Tests first, in `tests/test_pointer_hand.py`:
   `test_the_cutting_tool_knows_each_form_by_what_it_sees` (each picture drawn on a plain grey frame: `regions` finds one
   region and `which` names the picture) and `test_the_cutting_tool_keeps_the_hand_with_the_mouse_picture_as_a_form`
   (`sorted_out` over the region of `pointing-thumb` seen at 5 places and of the covered picture at 3: both kept, the second
   said to be covered). They need the pictures of step 2, so steps 1 and 2 land in one commit. Done when the tests pass and,
   with `main`'s tool put back for one run, the four tests for the new pictures fail.
2. **The two pictures** (spec Design 2). Run the tool over every Mac recording with `--out` a scratch copy of
   `leafpeek/builtin/templates/pointer-hand/`; check the seven existing pictures come out byte for byte; copy the two new
   ones (`form-2.png`, `form-6.png` as the tool names them) to `pointing-thumb-mouse.png` and `leaning-mouse-red.png` in the
   folder; look at each enlarged. `--check` also compares a covered hand's whole picture with its first sighting's frame, and
   `which` needs the largest part to hold the hand's cream colours (test `test_the_check_tells_a_different_mouse_picture_from_the_known_one`).
   `tasks/pointer-hand-windows.yaml` gains a step showing the mouse (a file of the earlier item). `tests/test_pointer_hand.py`: `test_the_nine_forms_are_there` (and the two solid counts),
   `MOUSE` colours allowed only for forms named `...mouse...`, and `RECORDED` with the places the tool printed. Run the tool
   again with `--check` over every recording: nine forms named, exit 0 (criterion 2). Done when `tests/test_pointer_hand.py`
   passes (the search and geometry sweeps now include the two forms).
3. **Through the reader** (spec Design 4). `short.py` over `tests/test_inventory.py`'s `SWEEP` inventory, every place 1
   pixel apart, Mac and browser, the new forms only: the places where the colour checks alone read a count short. Add them to
   `SHORT` (and its comment). Done when `test_a_count_whose_next_digit_the_hand_hides_is_never_read_short` passes on both,
   and fails on the Mac with the two pictures moved out of the folder (criterion 4).
4. **The search** (spec Design 3, "What adding them costs the search"): in `leafpeek/builtin/pointer.py`, `HAND_COLOURS`
   and `BROWSER_FORMS_ONLY_UNCOVERED`; `_forms` gives each form's other pixels; `finds` finds candidates by the hand's own
   colours, skips the forms with other pixels in a browser's pictures, there asks the own-colour test before black and white,
   makes each colour's mask only when needed, and asks whether any candidate is left before listing them; the docstrings say
   so. Tests first: `test_the_mouse_picture_alone_is_not_the_hand` (the form at the picture's corner with only the mouse
   inside: no find, Mac and browser), seen to fail with the mouse's colours counted as own; the search test's own-pixel count
   follows `HAND_COLOURS`, and in a browser's pictures it asks of the covered forms only that the hand be found when whole
   and that no count be read short. `tests/test_shop_covers.py`'s `HIDING` gains the two forms (measured). Done when
   `tests/test_pointer_hand.py` passes and the replays of step 5 give, picture by picture, the same Mac finds as the first
   replay (its search was `main`'s, kept in the scratch folder's `first/`) and the same browser finds as `main`.
5. **Measure** (criteria 5 and 6), with a copy of `main` (`git archive origin/main`) beside this change: `replay.py` mac and
   browser for both, then `compare.py mac` and `compare.py browser`; the finds of the new forms on the Mac each matched to a
   tool sighting or looked at enlarged; `timing.py` mac and chrome for both, one after the other in one session; the
   `sweep.py` figures for the spec's table. Record every number in the implement round. If a count is lost beyond the
   allowance, or a browser find lies away from the hand, stop and return to spec.
6. **Records** (criterion 7): the gaps of `docs/capabilities/reading/inventory`, `reading/shops` and `reading/player-shops`;
   design section 10's bullet on the pointer's hand; `tests/fakes.py` needs no change (it reads the folder).
7. **Checks** (criterion 8): the changed test files, then the whole suite, `leafpeek check-rules leafpeek/`, `tcw validate`.

## Documentation Sync

`CLAUDE.md` has no Documentation Sync entries; the project's rule is to keep `docs/design.md` current when a decision
changes, which step 6 does (section 10). No README, guide or changelog mentions the hand's pictures.

## Verification

- That the new pictures are the game's art and nothing of other players: looked at enlarged (step 2); they are 32 by 32
  crops of the pointer only.
- Windows: not checked here; the earlier item's collection task `pointer-hand-windows` runs `--check`, which now knows nine
  pictures.
- Real frames with the mouse picture over a count's next digit: none is known in the recordings; the Mac task
  `pointer-hand-mac` may provide some (the earlier item's criterion 7).
