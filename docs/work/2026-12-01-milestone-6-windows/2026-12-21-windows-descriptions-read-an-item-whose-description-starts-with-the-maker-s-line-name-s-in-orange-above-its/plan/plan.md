# Plan: read "Black Red-Lined Shoes" below a maker's line

This item goes second of the three report items on the branch `windows-descriptions`, after item A (whose test file and letters it
extends) and before item C (which needs its "-"). All commands run from the worktree's top folder; `$PY` is the main tree's Python,
`/Users/brian/Projects/LeafPeek/.venv/bin/python`.

## Steps

1. **Failing tests.** In `tests/test_description_reports.py` (made by item A), add
   `test_a_name_below_the_maker_s_line_reads`: the shoes crop's frame gives one Description ("Black Red-Lined Shoes", 0, None, 1072108,
   `at_edge` False) and one `equipment_numbers` entry with that name, improved 0, `at_edge` False (spec criterion 1). Done when it fails
   with `descriptions` "unreadable" (criterion 2).
2. **The Mac guard.** In `tests/test_descriptions.py`, add `test_a_maker_s_line_above_the_name_changes_nothing`: the `picture()` helper's
   description with an orange "Maker's", in the Mac's bold letters, drawn 24 rows above the name; the reading equals the one without it
   (criterion 5). It passes before and after: nothing changes on the Mac, and the test keeps it so.
3. **The committed line.** Create `tests/fixtures/windows/bold14/black-red-lined-shoes.png` (the crop's white name ink as `_first_line`
   gives it, 13 rows, white on black; the maker's line is above those rows) and add `"black-red-lined-shoes.png": "Black Red-Lined Shoes"`
   to `names.json`. Done when the dry run says `new: -; lost: none`.
4. **The letters.** Run `$PY -m leafpeek description-font --font-set windows`. In `tests/test_windows_bold.py`: add "-" to `LEARNED` and
   take "One-Handed Axe Attack Scroll: Intermediate" out of `UNREAD`. Done when step 1's test and `tests/test_windows_bold.py` pass
   (criteria 1, 3, 4).
5. **Documentation Sync** (one block):
   - `docs/capabilities/reading/item-descriptions/description.md`: one sentence, that a description beginning with the line naming the
     player who made the item is read as any other, and that line is never read.
   - `docs/compatibility.md` [Compatibility]: the browser row's dated note (item A's) says "-" is learned too.
   - `docs/release-notes/upcoming/2026-12-21-windows-descriptions-read-an-item-whose-description-starts-with-the-maker-s-line-name-s-in-orange-above-its.md`
     [User-Visible]: under `## Fixed`, names with a "-" are read on Windows, such as "Black Red-Lined Shoes", also below the maker's line.
   - Not fired: as item A's plan says.
6. **Checks.** As item A's step 6. Write `implement/round-1.md` and commit.

## Verification

- The stats of a made item with a maker's line, on Windows: the crop's lower left is blurred. The QA plan asks the owner to hover one.
- A maker's line on the Mac: no picture of one exists; step 2's made picture stands in.
