# Implement round 1: learn the bold description letters from Windows pictures, which label themselves

The first implement round; there is no earlier rejection to answer. Done on the Windows PC in the worktree `C:\Temp\lp-bold`
(branch `bold-letters`), from 32446b2.

## What was done, step by step

| Step | Commit | What |
|---|---|---|
| 1 | 7b5387c | `leafpeek/tools/description_font.py`: `candidates`, `learn`, `spacing` and the `Clash` that stops a write; `tests/test_description_font.py` on lines drawn with the shared bold14 ink and spacing unlike the Mac's (each letter's own `before`/`after`, a space of 5) |
| 2 | 29cc942 | `descriptions.name_line` (and the `_first_line` cut it shares with `_name`), the box-edge check and the row or slot under the mouse; tests on made frames of a player shop in `tests/test_descriptions.py` |
| 3 | 823dfaa | the `description-font` command (`COMMAND`, `_arguments`, `_run`), registered in `leafpeek/cli.py`; `descriptions.why_no_line` says why a picture gave no line; tests of the refusal, `--dry-run`, the written overlay, a run that takes nothing or clashes, and the committed crops always read |
| 4 | 9968113 | the run over the 17 kept pictures; `leafpeek/builtin/templates/windows/bold14.json` (written by the tool); `tests/fixtures/windows/bold14/` (6 crops and `names.json`); `_bold` keeps a font's own space; on the windows set `_name` takes only table names; `tests/test_windows_bold.py` |
| 5 | 120f118 | `leafpeek/engine/samples.py` and `Engine(keep_samples=...)`; the host passes `<data folder>/samples` only with a collector; `candidates` moves to `descriptions` (the engine must not import the tool); `tests/test_samples.py` |
| docs | (this commit) | design 6.5, 9 and the development-mode paragraph; docs/recordings.md; README; the capabilities; this round |

### Step 2's count, with the spec's stricter rule

`name_line` over the 17 kept pictures named 9 rows: 184020 and 184311 ("Earring Crit. Damage Scr...", 4 candidates
each), 184227 ("Wand Magic Attack Scroll:...", 4), 184236 ("Overall Armor LUK Scroll:...", 4), 184550 ("Iron
Truncheon", not in the table), and tasks 3 (Fairy Wand), 4 (Man's Shirts), 8 (Lollipop) and 10 (Vintage Hoodie
Jacket). No row text: 184209 and tasks 5, 7 and 9 (the hovered row's line is covered before its end, so no prefix is
taken), tasks 1 and 2 (an inventory slot with no name). No description: 184541 and task 6 (the pointer on the dot).
No box was at the frame's edge. So 8 pictures name items of the table, against the survey's 12 with its looser rule.

### Step 4: the pictures, taken or not

Each name below was checked by eye on an enlarged crop of the description's first line only.

- Taken: 184020 "Earring Crit. Damage Scroll: Chaos" (of 4 tiers), 184311 "Earring Crit. Damage Scroll: Greater" (of 4),
  task 3 "Fairy Wand", task 4 "Man's Shirts", task 8 "Lollipop", task 10 "Vintage Hoodie Jacket".
- Not taken: 184227 (Wand Magic Attack Scroll: Greater): touching letters (the `tt` of Attack); 184236 (Overall Armor LUK
  Scroll: Lesser): several fit (its "LUK" is 4 pieces of ink and none of L, U, K is known, so the grouping is not
  settled); 184550: not in the table (Iron Truncheon); the 8 pictures without a line, as above.
- Letters learned: 20, `. : C D E S a c d e g h i l m n o r s t`. A letter in only one name (F, L, M, V, W, G, J, H,
  the apostrophe, ...) waits for a second name.
- Readable table names: 51 of 5,139 have only learned letters; 23 of them have every pair of neighbours placed (seen,
  or in one linked group), among them "Earring Crit. Damage Scroll: Chaos". The space's width is not settled by these
  pictures (every word begins with a capital never seen inside a word), so the Mac's 4 is written; any width reads the
  seen word gaps alike.
- No letter showed two inks and no pair two gaps.

## Test results (run 2026-12-13, Windows)

- Whole suite, `pytest -q` on Windows (before the two tests added last): **2339 passed, 249 skipped, 1 failed**. The
  failure is `tests/test_processes.py::test_a_detached_program_outlives_the_group_of_the_program_that_started_it`, which
  this item does not touch: it fails the same way at the item's base (32446b2) and passes on main, where 77c863f fixed it.
- After the last two tests were added: `tests/test_description_font.py tests/test_windows_bold.py`, 28 passed.

- `leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
- `tcw validate`: 0 errors, 0 warnings.
- `git diff --check`: clean; every touched file has LF line ends (`git ls-files --eol`).

**Tests seen red.** Most tests were written before their code (each module was missing when its tests first ran). Then
these behaviours were broken one at a time, and each break turned its test red: the windows set's table filter in `_name`
(`test_a_name_not_in_the_table_is_unreadable_on_windows_and_learning_records_nothing`); the two-names rule
(`test_a_letter_is_learned_only_when_two_names_agree_on_it`); the samples' once-only key (`test_an_unread_name_over_a_known_row_is_kept_once`);
the box-edge check (`test_no_dot_an_orange_name_or_a_box_at_the_frame_s_edge_give_nothing`). Two breaks first stayed
green, so two tests were added and seen red: the learned space (the owner's pictures happen to give the Mac's 4, so
`test_a_space_the_set_learned_replaces_the_mac_s` uses a space of 7) and the groups' offset
(`test_each_group_s_smallest_before_is_0_so_that_every_seen_pair_reads`).

## Autonomous decisions

Deviations from the plan, each because the code or the pictures said otherwise:

1. **The spacing's free offset** is set so that each linked group's smallest `before` is 0, not "before = 0 for the
   group's first letter": `Font.texts` refuses a letter whose next letter starts more than one column left of its pen,
   so a `before` below -1 would leave seen names unread.
2. **The space's width when nothing settles it** is the Mac's 4 (`DEFAULT_SPACE`), reported in the run. In the owner's
   pictures every word starts with a capital never seen inside a word, so the space trades freely with those capitals'
   `before`; any width reads every seen word gap the same.
3. **`name_line` takes a `font_set`** and reads the rows with it: `analyse` sets the font set only while it reads, so
   without it the rows were read with the Mac's letters and none of the Windows rows read. `why_no_line` gives the
   reason, for the tool's report.
4. **The box's edge** is found from the box's see-through colours (each channel within the range 0.3 of any background
   plus the box's own blue can give), along the row above the name and down the left margin. Scenery of those colours
   makes the box look larger, so the error is towards refusing a picture.
5. **Several groupings of one candidate** are reported as `several fit`, like several candidates.
6. **Criterion 3's test** reads each crop through `_name` with the windows set and gets its name only for crops whose
   letters are all learned (1 of 6, "Earring Crit. Damage Scroll: Chaos"); the other 5 hold a letter seen in one name
   only and give None, which the test checks (unread, never misread). The two-names rule of goal 1 makes this so.
7. **The crossover set is never written by the tool** (`--dry-run` only): on a Mac without `--font-set` it would
   otherwise replace the shared bold14 with the few letters learned from scratch, which criterion 5 forbids.
8. **`candidates` lives in `leafpeek/builtin/descriptions.py`** (the tool imports it), since the engine's samples need
   it and must not import the tool. The samples are kept by `leafpeek/engine/samples.py` rather than inline in
   `loop.py`.
9. **`_name` on the windows set** strips " (F)", " (M)" and " (+N)" before asking the table, so that gender and
   improvement suffixes, when learned, still pass; the shared set's filter is unchanged.
10. **`_bold`** rebuilds the space as a bool glyph of the letters' height whatever the file gives, as the plan said; the
    height comes from the first letter other than the space.

## What the plan or spec got wrong

- The spec's 43 letters and 12 named pictures came from the survey's looser rules; with the stricter ones (no covered
  prefix, two names agreeing) the kept pictures give 8 named pictures, 6 taken lines and 20 letters.
- The plan expected the hovered row to read as `_row_line` reads any row; it does, but only with the windows names
  letters, which the plan did not say (decision 3).
- "Fixed by before = 0 for the group's first letter" would break reading (decision 1).

## Records changed

- New capability `tools/description-font` (Partial: white names and bold14 only, touching letters set aside, letters
  waiting for a second name).
- `reading/item-descriptions`: its gaps say how Windows reads names now and what is still missing.
- `tools/development-reports`: the samples kept in development mode.
- Documentation Sync (CLAUDE.md has no section; the plan's entries): design 6.5, 9 and the development-mode paragraph;
  docs/recordings.md ("Letters measured on Windows"); README.

## Left for later

- Criterion 7 (hovering a scroll whose letters are learned shows its name in the Debugger) is the owner's use on
  Windows (qa by use); LeafPeek was not started here, at the owner's request.
- More letters come from `samples/bold14/` after the owner plays in development mode; an agent then runs the tool over it
  and commits the new name lines.
