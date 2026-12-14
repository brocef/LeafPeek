# Implement round 2

Answers the code reviews of round 1 (the branch at d9fdd55):

- **Codex: ACCEPT.** It looked at all 34 crops.
- **The coordinator's adversarial code reviewer:** no code defect in the Debugger, but NOT DONE on four points (1 to 4 below).
  It reproduced the weak case with the Market Analyzer.
- **The Windows session's reviewer: approves.** Its Windows whole suite gave 2469 passed, apart from the known detached test. It
  raised two notes (5 and 6 below).

All six are accepted, none narrowed or rejected.

## What was changed

1. **The Market Analyzer takes an unknown key field as a change again** (spec decision 15, new). The reviewer's case: title
   and seller known, the scroll bar unread in either picture, a list scrolled by one row; the rows alone kept row 5 as S while
   it showed T. The Debugger draws that in violet with its age, but the Market Analyzer would show S's price label beside T,
   unmarked, and "bar unread" happens in 7 of the 14 Windows shop pictures. Changes:
   - `covered.unmoved` and `covered.remember` take `unknown_differs` (default False). When it is True, the key must be equal as
     a whole: None and None are the same, None and a value differ.
   - The Market Analyzer passes True. It keeps decision 2: a shift that compares nothing still does not count.
   - The Debugger keeps the relaxed rule.

   Tests:
   - `test_a_position_that_is_no_longer_known_is_a_change` is turned back to its original form. Its docstring says why it was
     turned round in round 1 and back in round 2.
   - New `test_a_list_scrolled_by_one_with_the_bar_unread_keeps_no_label` is the reviewer's case. The list S, S, S, S, S, T,
     with the bar read, is scrolled down one to S, S, S, S, T, T, with the bar unread and rows 1 to 5 covered. Only row 6's
     label is drawn. A search over two-letter lists of seven found this to be the only shape in which a scroll of one row is
     kept: the true shift compares read rows unless only the last row is read.
   - New `test_a_caller_can_take_an_unknown_key_field_as_a_change` and `test_the_weak_case_scrolled_by_one_is_kept_by_the_relaxed_rule`,
     in `tests/test_covered.py`.

   Seen red: with the Market Analyzer passing nothing, both Market Analyzer tests fail. Without the parameter, the first new
   rule test cannot run.
2. **The docs say the Market Analyzer draws kept rows unmarked, and why that is acceptable.** This is in `covered.py`'s
   docstring, design 8.4, `docs/plugins.md`, and the spec's "What changes for the Market Analyzer" and risks. It is
   acceptable only with the strict key: a row it keeps wrongly then needs the bar read and unchanged in both pictures, the
   case it already accepted before this item.
3. **The weak case, reworded** in spec decision 3, `covered.py` and design 8.4. Within one shop the title and seller never
   change when the list scrolls, so only the scroll bar can show a scroll. A scroll therefore goes uncaught whenever the bar's
   three fields are unread in either picture, which is common on Windows. The S/T example is written out. A comment on the
   thumb-rule item says it is the real fix, for both plugins.
4. **The every-path test now checks the outlines.** `_every_remembered_case` gives, for each case, the area and place of
   every remembered outline. `test_nothing_remembered_is_drawn_as_read_now` asserts that every shape at that outline's box and
   number position is `REMEMBERED`, at least two of them. Seen red with the reviewer's break (`_outline` drawing `REMEMBERED`
   as `GREEN`): this test and `test_a_covered_inventory_slot_is_remembered` fail. Before this round, only the latter failed.
5. **Criterion 16 matched to what the real pairs keep** (the Windows reviewer's note a). In real pairs, 184541 to 184550 and
   t10 to t11 keep nothing (those rows are covered in both pictures), and 184311 has no earlier picture. The new
   `test_each_covered_shop_picture_keeps_its_rows_against_a_clear_picture_of_it` takes each of the 14 shop crops' own reading,
   fills its unread rows with made-up rows at their places, and asserts `kept_against_a_made_up_clear_before` from
   `crops.json` as the rows remembered when the crop follows it. Seen red with the old shift rule: 9 of the 14 fail, including
   184541, 184550, t10 and t11. The spec's criterion 16 and the plan's step 6 are reworded to say which cases are real pairs
   and which are against a made-up clear picture.
6. **`remembered()` in the real-picture test counts every remembered row by its colour** (the Windows reviewer's note b). A
   row is counted by `REMEMBERED`, then sorted into whole (", from N s ago") or part (any other "... from N s ago"). It asserts
   that no remembered row is of neither kind, so a future remembered field cannot slip past.

## Checks

The whole suite on the Mac: 2708 passed, 45 skipped (6 min 47 s). `leafpeek check-rules leafpeek/`: no forbidden names.
`tcw validate`: 0 errors.
