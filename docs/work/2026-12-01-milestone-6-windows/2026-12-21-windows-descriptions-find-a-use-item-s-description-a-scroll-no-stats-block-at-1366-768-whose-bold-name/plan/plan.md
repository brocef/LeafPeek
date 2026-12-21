# Plan: a long name that ends against the border of a box wider than usual

This item goes last of the three report items on the branch `windows-descriptions`: its crop test needs the "-" that item B learns
(recorded as a blocker on B).

## Steps

1. **Failing tests.**
   - In `tests/test_description_reports.py`: `test_a_long_scroll_name_ends_at_its_box_s_border` reads the scroll crop's 1366 × 768 frame
     and gets one Description ("One-Handed Axe Attack Scroll: Intermediate", 0, None, 2043101, equipment None, `at_edge` False) (spec
     criterion 1). Done when it fails with `descriptions` "unreadable", with B's letters in place (criterion 2).
   - In the same file, `test_the_hand_over_the_end_of_a_long_name_never_changes_it`: each form of the pointer's hand (`fakes.hand`) pasted
     at a grid of places over the crop's last name columns and the border; every reading is that name or none, and both occur (criterion 4).
   - In `tests/test_descriptions.py`: `test_a_name_ends_at_the_border_of_a_box_wider_than_usual`: a made 1280 × 720 picture, a box 330
     columns wide (the box's tint), a white border column at 326 from its left and white beyond, and the name in the Mac's letters ending 9
     columns before the border; it reads as the name (criterion 3). Done when it fails with the old rule.
2. **The rule.** In `leafpeek/builtin/descriptions.py`, `_first_line` looks for the border at every column from 228 on: the first column
   whose every row has the colour, with the next column free of it. `SEE_THROUGH` becomes one number, `BORDER_FROM = 228`, with its comment
   saying why (no letter fills a column; a box is never narrower). The docstring says the same. Done when step 1's tests pass, and
   `tests/test_descriptions_browser.py` passes (criterion 5).
3. **Documentation Sync** (one block):
   - `docs/release-notes/upcoming/2026-12-21-windows-descriptions-find-a-use-item-s-description-a-scroll-no-stats-block-at-1366-768-whose-bold-name.md`
     [User-Visible]: under `## Fixed`, a long name that fills its description to the edge, such as "One-Handed Axe Attack Scroll:
     Intermediate", is read.
   - `docs/compatibility.md`: not fired: which systems and sizes are read does not change, and no row names this case.
   - Not fired: the capability's wording (see the spec), and the rest as item A's plan says.
4. **Checks.** As item A's step 6. Write `implement/round-1.md` and commit.

## Verification

- The same case on the Mac: no picture of a box wider than 282 exists on the Mac side; step 1's made picture stands in.
