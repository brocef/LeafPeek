# Spec: read a long name that ends against the border of a box wider than usual

Written on 2026-12-21 at `2f285b10` (main with the crops branch merged). Everything below was measured that day with scratch scripts outside
the repository, on the crop `tests/fixtures/windows/bold14/descriptions/reports-2026-12-21/one-handed-axe-attack-scroll-1366-report-081802.png`,
pasted at its place (x 334, y 406) into a black 1366 × 768 frame, read at scale 1 as the report's was.

**Which of the request's three it was:** the long name ending at the box's right border, together with a letter not learned ("-"). Not the
missing stats block, and not the small window.

## Capability changes

None in wording. `leafpeek.capabilities/reading/item-descriptions` already says names are read; this fixes a case where one was not. Its
gaps say nothing of box widths.

## Problem

### Where reading stops, with evidence

- **The box is found.** `_dot().places` finds the dot at (348, 425). The box is not equipment, so `_white_line_boxes` finds nothing, and
  `DescriptionPanel.locate` (`descriptions.py:688-699`) gives the place from the dot.
- **The name line runs past the box.** `_first_line(area, WHITE, 13)` (`descriptions.py:154-170`) gives 13 × 322 columns of white ink. The
  name ends at column 316 from the box's left. Column 326 is white in all 13 rows: the box's right border, which is see-through and shows
  the white of the shop window behind it. Columns 329 and 330, outside the box, are white too.
- **Why the border is not seen.** `_first_line` looks for the border only at columns 228 and 280 (`SEE_THROUGH`, `descriptions.py:42`,
  `:161-165`): the borders of a box of equipment and of another item's box. This box is wider: the game widened it to fit the name. The
  gap between the name's end and the border is 9 empty columns, less than `GAP` (12, `descriptions.py:38`, `:169`), so the ink runs on
  over the border and beyond.
- **And the "-".** "One-Handed" needs the letter "-", which the windows letters do not have (item B learns it).
- **Each alone is not enough.** In trials: with "-" learned but the border rule as it is, the name is unreadable; with the border found but
  no "-", it is unreadable; with both, it reads "One-Handed Axe Attack Scroll: Intermediate", ID 2043101, place (0, 0, 316, 14), `at_edge`
  False.

### What it was not

- **The missing stats block.** A description that is not of equipment gives no equipment and is read by its name alone
  (`_equipment_lines` gives None, and `_description` takes `_whole(lines) or (None, 14)`, `descriptions.py:756`). The made pictures of
  `test_a_name_is_read_over_any_scenery` (`tests/test_descriptions.py:37-41`: "Iron Ore", "Return Scroll - Nearest Town") are read so.
- **The small window.** At 1366 × 768 the picture is read at scale 1, and the dot and box are found.
- **"No box, at_edge True".** The report's place (0, 0, 0, 14) and `at_edge` True are what `_numbers` gives when nothing was read: the width
  is 0 and `at_edge = not width or ...` (`descriptions.py:718-720`). It is the same output as Cromi's (item A), for the same reason; neither
  belongs to the moved-box item.

### A sweep for the same defect

- `SEE_THROUGH` is used only in `_first_line`. `_first_line` serves `_name` (`descriptions.py:187`) and `why_no_line` (`:967-968`).
- `_box_touches_edge` (`descriptions.py:809-856`) takes a box to be 230 or 282 wide (`NARROWEST`, `WIDEST`, `:780`), but where the box's
  colour along the name's top row reaches farther, that end counts (`right = max(first, ...)`, `:853`). On this crop it gives `at_edge`
  False, which is right.
- A browser's pictures are read through the same `_name` after `_in_exact_colours` (`descriptions.py:739`), so they get the same fix.

## Goals

1. The crop's name reads as "One-Handed Axe Attack Scroll: Intermediate", ID 2043101, `at_edge` False.
2. A name in any box at least as wide as a box of equipment ends at the box's border where that border shows the name's colour behind it.

## Non-goals

- The scroll's four lines of plain text (not read for any item that is not equipment).
- A name the game writes on two lines (a gap the capability already states).
- The letter "-" itself: item B learns it.

## Design

1. **The border.** `_first_line` looks for it at every column from 228 on (the narrowest box's border), not only at 228 and 280: the first
   column there that has the colour in every row, with the next column free of it, is the border, and the ink ends before it.
2. **Why that is safe.** No letter fills a column: over every letter of both sets (shared and windows), the tallest ink is 12 of the 13
   rows. Inside a box no other pixel has a text's exact colour. So such a column is never inside the name. One beyond the box only cuts
   away what is not the name.
3. **The tests.** A test reads the crop's frame (with item B's letters). A made-picture test draws a long name in the Mac's letters in a box
   wider than 282 whose border shows white behind it. A test puts the pointer's hand over the end of the crop's name at many places and
   finds the right name or nothing.

## Acceptance criteria

1. Reading the crop's frame with the windows letters gives `descriptions` = one Description with name "One-Handed Axe Attack Scroll:
   Intermediate", improved 0, gender None, ID 2043101, equipment None, `at_edge` False.
2. That test fails with item B's letters and the border rule as it was.
3. A made 1280 × 720 picture: a box 330 columns wide with a white border column at 326 and white beyond it, the name "One-Handed Axe Attack
   Scroll: Intermediate" in the Mac's letters ending 9 columns before the border. It reads as that name, and fails with the old rule.
4. The pointer's hand, in each of its forms, at places over the end of the crop's name and over the border: every reading is the right
   name or no name.
5. `tests/test_descriptions_browser.py` (its long-name and two-boxes tests included) and the test files of item A's criterion 5 pass.

## Risks

- **The hand's white.** A column of the hand's white could pass as a border and cut the ink. The ink then still holds the hand's other
  white, which matches no letter, so the name stays unread. Criterion 4 checks it.
- **Scenery beyond a narrow box.** A white column beyond the border of a box of equipment would now cut the ink there. That is outside the
  box, after the name, so the name is unchanged.
