# Plan: read "Cromi (+5)" on Windows

This item goes first of the three report items on the branch `windows-descriptions`: B builds on its letters, and C on B's. All commands run
from the worktree's top folder; `$PY` is the main tree's Python, `/Users/brian/Projects/LeafPeek/.venv/bin/python` (CLAUDE.md, commands
that rewrite LeafPeek's own files).

## Steps

1. **A failing test on the crop.** Create `tests/test_description_reports.py`, with:
   - a helper that pastes a crop at its place into a black frame of its frame's size, with the bottom 48 rows plain grey for a 2560 × 1440
     frame, so the frame is read at double size;
   - `test_cromi_plus_5_reads_with_its_n`: `analyse(frame, [descriptions.EXTENSION], font_set="windows")` gives one Description
     ("Cromi", 5, None, 1372007, equipment None, `at_edge` False) and one `equipment_numbers` entry with name "Cromi", improved 5,
     `at_edge` False (spec criterion 1).

   Done when it fails with `descriptions` "unreadable" (criterion 2).
2. **The committed line.** Create `tests/fixtures/windows/bold14/cromi-5.png` (the crop's orange name ink as `_first_line` gives it, 13 rows,
   white on black) and add `"cromi-5.png": "Cromi (+5)"` to `tests/fixtures/windows/bold14/names.json`. Done when
   `$PY -m leafpeek description-font --font-set windows --dry-run` says `new: 5; lost: none` and takes the line.
3. **The letters.** Run `$PY -m leafpeek description-font --font-set windows`. It rewrites `leafpeek/builtin/templates/windows/bold14.json`.
   In `tests/test_windows_bold.py`: add "5" to `LEARNED`, take "5 O'Clock Shadow" out of `UNREAD`, and add `cromi-5.png` to the names the
   hand test covers. Done when step 1's test passes and `tests/test_windows_bold.py` passes (criteria 1, 3, 4).
4. **The task.** In `tasks/win-plus-n-names.yaml`, drop the "(+5)" line and its mention in the header comment, and set `amount` to 5. Done
   when `tests/test_tasks.py` passes (criterion 6).
5. **Documentation Sync** (one block):
   - `docs/capabilities/reading/item-descriptions/tcw-capability.yaml`: the two "1, 2, 3, 4, 6 or 7" in its gaps become "1 to 7".
   - `docs/compatibility.md` [Compatibility]: the Windows rows that list the N (item names, equipment stats, the Market Analyzer's verdict)
     say 1 to 7. The browser row keeps its measured counts and gains a dated note that 5 is learned since.
   - `docs/release-notes/upcoming/2026-12-21-windows-descriptions-read-the-name-of-an-improved-item-whose-n-is-a-number-not-learned-yet-starting-with-5.md`
     [User-Visible]: under `## Fixed`, upgraded items with "(+5)" are read on Windows.
   - Not fired: README.md (no command, setting or API changes), docs/design.md (no decision changes), CONTRIBUTING.md, AGENTS.md,
     docs/recordings.md, docs/game-data.md, docs/items.md, docs/plugins.md, docs/displays.md, examples/.
6. **Checks.** Run the spec's criterion 5 test files with `/Users/brian/Projects/LeafPeek/.venv/bin/pytest -q -p no:cacheprovider <files>`,
   `$PY -m leafpeek check-rules leafpeek/` and `tcw validate`. Write `implement/round-1.md` and commit.

## Verification

- That the Zard (+5) report now reads: its crop is on the Windows PC only. The QA plan asks the owner to hover a "(+5)" item on Windows.
