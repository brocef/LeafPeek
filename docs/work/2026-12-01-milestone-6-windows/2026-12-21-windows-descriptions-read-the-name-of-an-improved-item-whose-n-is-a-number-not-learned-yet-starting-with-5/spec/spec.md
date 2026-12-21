# Spec: read "Cromi (+5)" on Windows, by learning the windows letter 5

Written on 2026-12-21 at `2f285b10` (main with the crops branch merged). Everything below was measured that day with scratch scripts outside
the repository, on the crop `tests/fixtures/windows/bold14/descriptions/reports-2026-12-21/cromi-plus-5-report-155446.png`, pasted at its
place into a black 2560 × 1440 frame whose bottom 48 rows are plain grey, so that `_scale` (`leafpeek/engine/analysis.py:62-70`) takes the
frame as drawn at double size, as the report's was.

The sibling items B (the maker's line) and C (the scroll at 1366 × 768) were looked into at the same time. B and C share one cause (the
letter "-"); this item's cause is its own (the letter "5").

## Capability changes

- **Changed** `leafpeek.capabilities/reading/item-descriptions`: its gaps say an improved item's name is read on Windows only when its N is
  1, 2, 3, 4, 6 or 7 (twice: for LeafPeek's own pictures and for a browser's). Both become "1 to 7". The description does not change.

## Problem

### Where reading stops, with evidence

- **The box is found.** `_dot().places` finds the dot at (583, 344) of the halved picture, and `_white_line_boxes` finds the white line at
  (580, 457), which has its dot (`_has_its_dot`, `descriptions.py:649-651`). So `DescriptionPanel.locate` (`descriptions.py:688-699`) gives
  a place, not `covered` or `not_open`.
- **The name line is found.** `_first_line(area, ORANGE, 13)` (`descriptions.py:154-170`) gives 13 × 72 columns of orange ink: "Cromi (+5)".
- **The name does not read.** `_all(14, ink)` gives no text: the windows letters have no "5". `templates/windows/bold14.json` lists "5" in
  `left_out`. So `_name` (`descriptions.py:184-201`) gives None, and `read` gives `descriptions` "unreadable" (`descriptions.py:747-748`).
- **The stats do not read in full**, for reasons of the small bold letters (bold12), not of this item: Type "Wand" and Attack Speed
  "Average" are words not learned yet, and the white "+106" of Magic Attack does not read. So `equipment_numbers` has no stats.

### What "no box, at_edge True" was

The report's `equipment_numbers` was place (0, 0, 0, 14) and `at_edge` True. That is what `_numbers` gives when neither the name nor the
whole stats read: the width is then 0, and `at_edge = not width or ...` (`descriptions.py:718-720`). It does not mean the box was not
found, nor that it touches the edge. The crop's box ends about 340 pixels above the frame's bottom, and its dot shows.

**So this report does not belong to the moved-box item**
(`2026-12-13-descriptions-find-a-description-whose-dot-the-mouse-pointer-covers-the-game-moves-the-box-up-near-the-screen`). Nothing of
that item is changed here.

### The 5

- "+" and "5" do not touch in this line: one empty column stands between them. So "5" is a letter of its own, not a pair like "+4", "+6"
  and "+7".
- Two different names show a 5: "Cromi (+5)" (this crop) and "5 O'Clock Shadow" (the committed line
  `tests/fixtures/windows/bold14/5-o-clock-shadow.png`, kept unread for want of the 5: `tests/test_windows_bold.py:31-33`). Compared pixel
  by pixel, their 5s have the same ink.
- `description-font` learns a letter when lines of two different names agree on it (`leafpeek/tools/description_font.py:11-13`). A dry run
  with the Cromi line added learns "5" and loses no letter.

### Which N are still missing

The equipment table gives every piece 5, 7 or 10 slots (`leafpeek.tables.equipment.every()`: 302, 836 and 95 pieces, 7 not known), so N
runs from 1 to 10. With this item, 1 to 7 read. Still missing:
- **8 and 9:** never seen on Windows. Whether "+" touches them is not known.
- **10:** its "0" is shown by one name only ("Dark Avenger (+10)").

## Goals

1. The crop's name reads as "Cromi", N 5, ID 1372007, in `descriptions` and in `equipment_numbers`.
2. The windows letters gain "5" and lose none. The committed "5 O'Clock Shadow" line reads too.
3. The collection task `tasks/win-plus-n-names.yaml` no longer asks for "(+5)".

## Non-goals

- Cromi's stats: "Wand", "Average" and "+106" are bold12 matters, for the bold12 items.
- 8, 9 and 0: they wait for the collection task's pictures.
- "Zard (+5)" (report 154800): its crop is on the Windows PC only. It should read once the 5 is learned, but nothing here tests it.
- The Mac's letters, which already have a 5.
- Any change to `leafpeek/builtin/descriptions.py`.

## Design

1. **The line.** The crop's orange name ink, as `_first_line` gives it, is kept as `tests/fixtures/windows/bold14/cromi-5.png`: 13 rows,
   white on black, as every committed name line is. `names.json` gets `"cromi-5.png": "Cromi (+5)"`. No player's name is in it.
2. **The letters.** `description-font --font-set windows`, run from the worktree with the main tree's Python, learns from the committed lines
   again and writes `templates/windows/bold14.json`. Nothing else is written by hand.
3. **The task.** `tasks/win-plus-n-names.yaml` drops the "(+5)" line, and its amount goes from 7 to 5.
4. **The tests.** A new test reads the crop as a whole frame. `tests/test_windows_bold.py` adds "5" to `LEARNED` and takes
   "5 O'Clock Shadow" out of `UNREAD`; the hand test adds the Cromi line to its three names.

## Acceptance criteria

1. Reading the crop's frame with the windows letters gives `descriptions` = one Description with name "Cromi", improved 5, gender None,
   ID 1372007 and `at_edge` False; and `equipment_numbers` = one entry with name "Cromi", improved 5, `at_edge` False.
2. That test fails before the letters are learned (`descriptions` is "unreadable").
3. `templates/windows/bold14.json` has every letter it had before, plus "5"; "5" is not in its `left_out`.
4. In `tests/test_windows_bold.py`, "5 O'Clock Shadow" and "Cromi (+5)" read as themselves, the other unread lines still read as nothing,
   and the hand over "Cromi (+5)" gives the right name and N or nothing, never another.
5. These test files pass, on this Mac: `tests/test_windows_bold.py`, `tests/test_windows_bold12.py`, `tests/test_descriptions.py`,
   `tests/test_descriptions_browser.py`, `tests/test_equipment_numbers.py`, `tests/test_description_font.py`, `tests/test_browser_names.py`,
   and the new test file.
6. `tasks/win-plus-n-names.yaml` no longer names "(+5)", and `tests/test_tasks.py` passes.

## Risks

- **A wrong 5.** The 5 is learned from two names only. Mitigation: `description-font`'s two-name rule, and criterion 4 (every committed line
  reads as itself or not at all; the hand never changes an N).
- **"+" may touch 5 in another item's picture.** The letters are drawn the same way each time, so a pair seen apart once stays apart. If
  that is wrong, such a name reads as nothing, not as another.
