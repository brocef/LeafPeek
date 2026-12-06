# Implement round 2

Answers `review/round-1.md`.

## What was done

- Finding 1: `analyse` tries double size only when the panel `status_bar` is in the extensions and is not found at
  normal size, and uses the halved picture only when the status bar is found in it (`_doubled`). Other panels are then
  located in that picture. Test: `test_another_extension_s_panel_does_not_stop_a_doubled_browser_picture_being_read`.
- Finding 2: `_block_start` is replaced. `_doubled` halves the picture from each of the four starts, keeps those in
  which the status bar is found, and picks among them by `_spread`, measured on 60 x 1120 pixels around where the
  status bar was found, not on the picture's bottom rows. Test: `test_a_doubled_browser_picture_with_black_bars_is_read`
  (rows 0 and 1).
- Finding 3: `ReadArea` gains `down` and `across`; `interface(pixels, area)` gives the picture as the readers saw it
  (averaged from the block start; averaging an exact copy gives the same pixels as taking every other one). The
  learner uses it and subtracts the block start from its corners. Test: `test_the_interface_is_given_as_the_readers_saw_it`.
- Plugins are promised `Area` with six fields; the two new ones made every plugin message fail (`Area(**a)`), which the
  host test and a debugger test showed. `areas_for_plugins` in `leafpeek/host/plugins.py` sends only the promised
  fields; the host and `tests/test_debugger.py` use it.
- Finding 5: tests for a covered tall picture (`test_a_covered_status_bar_in_a_tall_picture_stays_covered`) and a
  column offset with its `ReadArea.x` (`test_a_doubled_browser_picture_one_column_to_the_right_is_read_where_it_shows`).
- Finding 6: `_doubled` returns nothing for pictures under 4 pixels in either direction. Test:
  `test_a_very_narrow_tall_picture_does_not_stop_reading`.
- Finding 7: `docs/design.md` line on 2x now says exact in the Mac's capture and near copies in a browser's; the
  "Near copies" paragraph describes the new choice of start.
- Finding 4 filed as its own item (see the review round).

## Test result

Run just now: `.venv/bin/pytest -q`: 597 passed, 4 skipped. `leafpeek check-rules leafpeek/`: exit 0. `tcw validate`:
0 errors. The owner's five Chrome pictures read every value right, as in round 1; the Mac capture reads exactly as
before the change (compared with the saved result).

The new tests for findings 1, 2 and 6 were not run against round 1's code by the author; the reviewer reproduced each
of those failures against it, which is the evidence that they fail there.

## What the plan or spec got wrong

- The spec's design ("no panel is found at normal size", the measure on the status bar strip) had findings 1 and 2 in
  it; the code followed it. The design paragraph in `docs/design.md` now states the corrected rule; the spec is left as
  written, with this round as the correction.
- Neither the spec nor the plan knew that plugins receive the areas through a fixed `Area` type.

## Records changed

`docs/design.md` (two places). No capability change beyond round 1.

## Rejections answered

`review/round-1.md`: findings 1, 2, 3, 5, 6, 7 fixed here; 4 filed as a separate item.
