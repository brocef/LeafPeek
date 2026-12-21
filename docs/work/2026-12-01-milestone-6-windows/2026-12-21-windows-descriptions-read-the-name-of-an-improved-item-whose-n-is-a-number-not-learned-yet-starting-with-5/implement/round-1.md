# Implement, round 1 (2026-12-21)

Branch `windows-descriptions`, worktree `.claude/worktrees/windows-descriptions`. No rejection to answer: this is the first round.

## What was done, by plan step

1. **Failing test.** `tests/test_description_reports.py`, `test_cromi_plus_5_reads_with_its_n`, reads the Cromi crop as its 2560 × 1440
   frame. Before the letters it failed: `AssertionError: unreadable`.
2. **The committed line.** `tests/fixtures/windows/bold14/cromi-5.png` (13 × 72, the orange ink as white on black) and its entry in
   `names.json`. The dry run said `new: 5; lost: none`, and took every committed line.
3. **The letters.** `description-font --font-set windows` (main tree's Python, from the worktree's top folder) wrote
   `leafpeek/builtin/templates/windows/bold14.json`: the "5" added, "5" gone from `left_out`, nothing else changed.
   `tests/test_windows_bold.py`: "5" in `LEARNED`, "5 O'Clock Shadow" out of `UNREAD`, `cromi-5.png` in the hand test. The test of step 1
   then passed.
4. **The task.** `tasks/win-plus-n-names.yaml` asks for (+8), (+9) and (+10) only, `amount` 5, its title "with (+8) and more".
5. **Documentation Sync.**
   - Capability `reading/item-descriptions`: "1, 2, 3, 4, 6 or 7" became "1 to 7" in both places.
   - `docs/compatibility.md`: the Windows rows for names, stats and the Market Analyzer's verdict say 1 to 7 (or "8 or more" for what is
     not read); the browser row keeps its measured counts with a dated note. A link `[w-plus-5]` to this item.
   - Release note `docs/release-notes/upcoming/2026-12-21-windows-descriptions-read-the-name-of-an-improved-item-whose-n-is-a-number-not-learned-yet-starting-with-5.md`.
   - Not fired: the rest, as the plan says.

## Also checked, outside the suite

Every form of the pointer's hand at every place over "Cromi (+5)" and "5 O'Clock Shadow" (left -32 to past the end, top -31 to 13): 65,692
readings right, 72,413 none, 0 wrong.

## Test results (run just now)

- `pytest -q -p no:cacheprovider -n 4 tests/test_description_reports.py tests/test_windows_bold.py tests/test_windows_bold12.py
  tests/test_descriptions.py tests/test_descriptions_browser.py tests/test_equipment_numbers.py tests/test_description_font.py
  tests/test_browser_names.py tests/test_tasks.py`: **750 passed**. The same files' timing tests, `-m timing -n 0`: **4 passed**. The owner's
  data was present, so the `owner_data` tests ran.
- `leafpeek check-rules leafpeek/`: "No forbidden names found." (exit 0).
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.

## What the plan or spec got wrong

- **An owner-data test changed.** `test_chrome_s_own_pictures_of_descriptions[player-shops-20261219-123316/016.png]` failed after the
  letters: the picture now reads "Emerald Earrings" (+5), where its expected reading in `tests/data/descriptions-from-chrome.json` was
  unreadable. I looked at the name in the picture (a crop kept outside the repository): it shows "Emerald Earrings (+5". The expected
  entry now has that name; its stats are unchanged. Neither the spec nor the plan foresaw a browser picture of a "(+5)" in the sample.
- Nothing else.

## Records changed

- `docs/capabilities/reading/item-descriptions/tcw-capability.yaml` (gaps), as `capabilities.yaml` declares.
- `tasks/win-plus-n-names.yaml`.
