# Implement, round 1 (2026-12-21)

Branch `windows-descriptions`, worktree `.claude/worktrees/windows-descriptions`, after item A's commit. No rejection to answer: this is
the first round.

## What was done, by plan step

1. **Failing test.** `tests/test_description_reports.py`, `test_a_name_below_the_maker_s_line_reads`, reads the shoes crop as its
   2560 × 1440 frame. Before the "-" it failed: `AssertionError: unreadable`.
2. **The Mac guard.** `tests/test_descriptions.py`, `test_a_maker_s_line_above_the_name_changes_nothing`: an orange "Maker's" drawn
   `OWNER` rows above a white name and above an orange one, in the Mac's letters. It passed on its first run, as the spec expected (the Mac
   is unchanged). To see it go red, a scratch pytest plugin outside the repository set `DOT_AT` to (3, 26), so the box is taken to begin
   at the maker's line: the test failed (`unreadable`).
3. **The committed line.** `tests/fixtures/windows/bold14/black-red-lined-shoes.png` (13 × 163, the white name ink only; the maker's line
   is above those rows) and its entry in `names.json`. The dry run said `new: -; lost: none`.
4. **The letters.** `description-font --font-set windows` wrote `templates/windows/bold14.json`: "-" added and gone from `left_out`.
   `tests/test_windows_bold.py`: "-" in `LEARNED`, "One-Handed Axe Attack Scroll: Intermediate" out of `UNREAD`. Step 1's test then passed.
5. **Documentation Sync.**
   - `docs/capabilities/reading/item-descriptions/description.md`: one sentence on the maker's line.
   - `docs/compatibility.md`: the browser row's dated note names the "-" too, with a link `[w-hyphen]` to this item.
   - Release note `docs/release-notes/upcoming/2026-12-21-windows-descriptions-read-an-item-whose-description-starts-with-the-maker-s-line-name-s-in-orange-above-its.md`.
   - Not fired: the rest, as item A's plan says.

## Also checked, outside the suite

Every form of the pointer's hand at every place over "Black Red-Lined Shoes" and "One-Handed Axe Attack Scroll: Intermediate": 87,063
readings right, 161,607 none, 0 wrong.

## Test results (run just now)

- The nine files of item A's round, with `-n 4`: **752 passed**. Timing tests of `tests/test_descriptions.py`,
  `tests/test_descriptions_browser.py` and `tests/test_windows_bold12.py`, `-m timing -n 0`: **4 passed**. The owner's data was present.
- `leafpeek check-rules leafpeek/`: "No forbidden names found." (exit 0).
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.

## What the plan or spec got wrong

- **A bold12 test relied on this name not reading.** `test_an_unread_description_keeps_its_labelled_value_lines_once`
  (`tests/test_windows_bold12.py`) used the committed bold12 crop of "Black Red-Lined Shoes" as a description whose name does not read.
  With the "-" it reads, so its Type and unchanged stats labelled themselves and samples were kept. The test now covers the name's last 8
  ink columns, as `nameless` in `tests/test_equipment_numbers.py` does, so it tests what it says again. The plan did not foresee it.
- Nothing else.

## Records changed

- `docs/capabilities/reading/item-descriptions/description.md`, as `capabilities.yaml` declares.
