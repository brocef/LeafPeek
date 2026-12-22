# Implement round 1: item icons, steps 1 to 3 of 8

**This round covers steps 1 to 3 only.** No display shows an icon yet. Left: step 4 (the web library), 5 (the test plugin), 6 to 8 (the
overlay). Step 4 waits for `part-tone`, which changes the same table code.

The first round, so it answers no rejection. Branch `item-pictures`, worktree `.claude/worktrees/item-pictures`.

## What was done

1. **The packed file and its command**
   - `leafpeek/tables/item-icons.zip`, alone in commit fdc5ef1d.
   - `leafpeek/tools/item_icons.py`: `leafpeek tables icons`, with `--from`.
   - `leafpeek/tables/icons.py`: `find`, `webp`, `pixels`.
   - `pyproject.toml`: `tables/*.zip` in the package's data. No dependency changed.
2. **The host's check, the view and the kit:** `item` in `leafpeek/host/ui_parts.py` and in the kit's `Cell`. The host looks an icon up only
   after the check, so a plugin's own program loads neither the icons nor OpenCV.
3. **The page's address:** `/item-icons/<ID>.webp` in `leafpeek/host/web_page.py`, through `item_icon(path)`.

## The packed file

| | |
|---|---|
| Size | 2,881,732 bytes (the limit is 3,000,000); its pictures alone are 2,282,134 |
| Items | all 5,386 of `items.json`; none without an icon |
| Different pictures | 4,912 |
| Largest icon | 46 pixels wide and 48 high (3015013, Moon Star Chair) |
| Source | `ohmi69/osms_datamine_dashboard`, commit c1c5beef2522b5aa703d03597ef850d50c3e91ed of 2026-12-17 |

- The folder was copied once with Git, and the command run on that copy with `--from`. A second run wrote the same bytes.
- A sheet of 100 icons over the 24 kinds of item was looked at: each picture fits its name.
- Of the 115 names several items share, 56 give an icon and 59 do not, as the spec says.
- A wheel built from a copy of the tree, with nothing installed, holds the file.

## Criteria

- **1, 2, 3, 4, 7:** met, with tests.
- **5:** the Python half. **10:** the page's half. **11:** the credit is in three of its four places; Settings comes with step 4.
- **6, 8, 9, 12:** later steps.

## Tests, run just now

- 23 test files (`test_item_icons`, `test_own_tree`, `test_tables`, `test_game_tables`, the three `test_ui_parts_*`, `test_web_page`,
  `test_web_answers`, `test_web_library`, `test_built_app`, `test_overlay_layout`, `test_plugins`, `test_look`, `test_windows_fonts`,
  `test_development`, `test_os_boundary`, `test_cli`, `test_cli_openblas`, `test_rules`, `test_curly_apostrophe`, `test_no_fixed_sleeps`,
  `test_items`), `-n 2`: **1792 passed, 1 skipped** (it needs Windows).
- The web library's reader on the shared cases (`read.test.ts`): 31 passed.
- `check-rules leafpeek/`: no forbidden names. `tcw validate`: 0 errors, 0 warnings.
- The full suite was not run.
- New tests were seen failing before the code. The refusals and the 404s passed before it (an unknown field and an unknown path were
  already refused), so each rule was then broken on purpose, and its tests failed.

## What the plan or spec got wrong

- **`display.json` cannot hold a given `item` yet.** The web library's reader must pass every case there, and learns `item` in step 4. The case is
  in `tests/test_ui_parts_display.py` until then. The plan says so now.
- **`items.named` gives nothing for a name in two categories,** so `find` uses `items.all_named`.
- **The size** was estimated at 2.2 MB, which left out the packed file's own lists. The spec has the measured numbers.
- **The reader** gives `item` only beside a text or a button, as the host's check does. The spec did not say.
- **WebP through OpenCV** gave 35 icons a colour in pixels that cannot be seen, and 3 without opacity. The command's own comparison
  stopped on it; `icons.decoded` puts both right, and every pixel that shows is exact.
- **`AGENTS.md` is not changed,** though the plan lists it: its list of commands that rewrite LeafPeek's files should gain `tables icons`. An agent
  may not change its own instructions on another agent's word, so this is left for the owner. `CONTRIBUTING.md` has it.

## Not checked

- `leafpeek tables icons` without `--from` was run on a repository made by a test, not on the public one. The Git commands are those the
  copy above was made with, but for settings that keep Git from asking for or using a password and from making links.

## Found, and not changed here

- A row from before UI parts (no `type`) inside a section or a row's detail passes the host's check but is not converted, so displays show
  "Needs a newer LeafPeek" in its place.

## Records

- New term `item-icon`. Changed capabilities: `game-data/items`, `apps/displays`. `apps/overlay` changes with the overlay's steps.
- Documents: `README.md`, `CONTRIBUTING.md`, `docs/game-data.md`, `docs/design.md`, `docs/plugins.md`, `docs/displays.md`, a release note.
