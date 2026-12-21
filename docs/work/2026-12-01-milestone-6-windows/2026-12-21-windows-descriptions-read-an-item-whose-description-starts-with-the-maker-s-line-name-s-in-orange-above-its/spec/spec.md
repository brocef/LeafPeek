# Spec: read "Black Red-Lined Shoes" below a maker's line, by learning the windows letter "-"

Written on 2026-12-21 at `2f285b10` (main with the crops branch merged). Everything below was measured that day with scratch scripts outside
the repository, on the crop
`tests/fixtures/windows/bold14/descriptions/reports-2026-12-21/black-red-lined-shoes-maker-line-report-153829.png`, pasted at its place into a
black 2560 × 1440 frame whose bottom 48 rows are plain grey, so that `_scale` (`leafpeek/engine/analysis.py:62-70`) takes the frame as drawn
at double size, as the report's was.

**The maker's line is not the cause.** The name does not read because the windows letters have no "-" ("Red-Lined"). Item C (the scroll,
"One-Handed Axe Attack Scroll: Intermediate") has the same cause, among others. The "-" is learned once, here; item C builds on it.

## Capability changes

- **Changed** `leafpeek.capabilities/reading/item-descriptions`: its description gains one sentence: a description that begins with the
  line naming the player who made the item is read as any other, and that line is never read. Its gaps do not change for this item.

## Problem

### Where reading stops, with evidence

- **The box is found.** `_dot().places` finds the dot at (577, 368) of the halved picture, beside the item's name, not beside the maker's
  line, and `_white_line_boxes` finds the white line at (574, 481), which has its dot. So `DescriptionPanel.locate`
  (`descriptions.py:688-699`) gives a place.
- **The reader never sees the maker's line.** The place `locate` gives is the dot less `DOT_AT` (`descriptions.py:698`): the box's left
  edge and the name's top row. The reader's area begins there (`AreaSpec(0, 0, 480, 380)`, `descriptions.py:686`), so the maker's line,
  above the name, is outside it. `_first_line`, `_equipment_lines` and `_box_touches_edge` (with `after`, `descriptions.py:842`) look only
  at the name's rows and below.
- **The name does not read.** `_first_line(area, WHITE, 13)` (`descriptions.py:154-170`) gives 13 × 163 columns of white ink, "Black
  Red-Lined Shoes", with nothing else in it. `_all(14, ink)` gives no text: the windows letters have no "-"
  (`templates/windows/bold14.json` lists it in `left_out`). So `_name` gives None and `descriptions` is "unreadable"
  (`descriptions.py:747-748`).
- **With a "-" learned** (a trial run of `description-font`, reverted), the same frame reads "Black Red-Lined Shoes", ID 1072108,
  `at_edge` False.
- **The stats** cannot be checked on this crop: its lower left is blurred (name tags showed through), which hides "Evasion", "Jump" and
  "Remaining Enhancements". At the report's time `equipment_numbers` read them all, which agrees with the rest of the box being read
  as usual.

### Where the maker's line is already allowed for

- `hovered_points` and `ROW_DEPENDS_ON_OWNER` (`descriptions.py:781-794`, `:981-984`): pairing a name with the row under the mouse, for
  learning letters, checks both places the mouse can be, with and without that line.
- `_line_left` and `_worn_box_at_edge` (`descriptions.py:668`, `:681`) already look for the other box's white line up to `OWNER` (24) rows
  higher, for a box beside it that has the maker's line.
- Nothing else reads above a description's name. A search of `descriptions.py` for rows above the dot found only `_box_touches_edge`
  without `after` (`descriptions.py:840`, one row above the name), used by `why_no_line` for learning. That row lies inside the box with or
  without a maker's line, so the line changes nothing there.

### The "-"

- Two different names show it: "Black Red-Lined Shoes" (this crop) and "One-Handed Axe Attack Scroll: Intermediate" (the committed line
  `tests/fixtures/windows/bold14/one-handed-axe-attack-scroll-intermediate.png`, kept unread for want of "-":
  `tests/test_windows_bold.py:31-33`).
- A dry run of `description-font --font-set windows` with the shoes line added learns "-" and loses no letter.

## Goals

1. The crop's name reads as "Black Red-Lined Shoes", ID 1072108, in `descriptions` and `equipment_numbers`, with the maker's line above it.
2. The windows letters gain "-" and lose none; the committed "One-Handed Axe Attack Scroll: Intermediate" line reads too.
3. On the Mac, a made picture with a maker's line above the name reads the name as without it.

## Non-goals

- Reading, keeping or showing the maker's line, on any system: it is another player's name (design 14.5).
- The shoes' stats on this crop (blurred), and the bold12 word "Shoes", which has one witness so far.
- The scroll's box (item C), beyond the "-" it needs.
- The Mac's letters, which already have a "-".
- Any change to `leafpeek/builtin/descriptions.py`.

## Design

1. **The line.** The crop's white name ink, as `_first_line` gives it, is kept as `tests/fixtures/windows/bold14/black-red-lined-shoes.png`:
   13 rows, white on black. `names.json` gets `"black-red-lined-shoes.png": "Black Red-Lined Shoes"`. The maker's line is not in it.
2. **The letters.** `description-font --font-set windows`, run from the worktree with the main tree's Python, writes
   `templates/windows/bold14.json` again.
3. **The tests.** A test reads the crop's frame. A made-picture test draws an orange "Maker's" line above a white name in the Mac's letters.
   `tests/test_windows_bold.py` adds "-" to `LEARNED` and takes "One-Handed Axe Attack Scroll: Intermediate" out of `UNREAD`.

## Acceptance criteria

1. Reading the crop's frame with the windows letters gives `descriptions` = one Description with name "Black Red-Lined Shoes", improved 0,
   gender None, ID 1072108, `at_edge` False; and `equipment_numbers` = one entry with that name, improved 0, `at_edge` False.
2. That test fails before the "-" is learned (`descriptions` is "unreadable").
3. `templates/windows/bold14.json` has every letter it had before, plus "-"; "-" is not in its `left_out`.
4. In `tests/test_windows_bold.py`, "Black Red-Lined Shoes" and "One-Handed Axe Attack Scroll: Intermediate" read as themselves, and every
   unread line still reads as nothing.
5. A made 1280 × 720 picture with the Mac's letters, a white name and an orange "Maker's" line 24 rows above it, gives the same
   `descriptions` as without the line.
6. The test files of item A's criterion 5 pass.

## Risks

- **A wrong "-".** Learned from two names only. Mitigation: the two-name rule and criterion 4.
- **A maker's line in white, or one with a dot.** Not seen: the line is orange and has no dot. If the game drew a dot beside it, the box
  would be placed at that line and its name read as nothing (the maker's name is not in the item table); it would not be read.
