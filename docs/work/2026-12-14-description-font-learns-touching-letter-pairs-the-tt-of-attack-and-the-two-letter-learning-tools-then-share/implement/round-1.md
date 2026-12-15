# Implement round 1

Done on the Mac on 2026-12-14, branch `b-letters` from origin/main at b3c177e. The first implement round; no rejection to
answer. It answers the adversarial spec review of 2026-12-14 (NOT READY), whose findings are recorded in the spec's
"Revised after the spec review" section.

## What was done, step by step

| Step | Commit | What |
|---|---|---|
| 0 | (scratchpad only) | Every recording and task result of `~/LeafPeekData` read without writing, with `description_font.from_pictures(..., "crossover", ...)`; the 41 name lines found pickled to the scratchpad; `learn` of b3c177e run over them and the committed lines as a baseline |
| 1 | 99e45df | description-font: pair rules taken from minimap-font (`_units`, the pair checks, G2), `_settled` (single letters first, then one pair), `_words(..., pairs)`, `_fits(..., pairs)`, a second pass in `_settle`; `_run` prints learned pairs on their own line. Tests seen red first |
| 2 | 1695a41 | W2 refused in minimap-font with its own message; `EmptyWord` for an empty word in both tools (minimap `learn` turns it into its usual stop). Tests seen red first |
| 3 | 9f2bb85 | `tests/test_letter_groups.py` and `tests/fixtures/letter_groups_expected.json`, written by the test itself with `LEAFPEEK_WRITE_EXPECTED=1` |
| 1b | d2a456c | After the spec review: `learn` runs today's rounds first (single letters only), then the pair rounds on copies, kept only when they raise no `Clash` and change nothing learned before; otherwise the lines taken with a pair are set aside, saying why. Two tests from the reviewer's examples (the set-aside one seen red on 99e45df). The expected file written again, now with a 12-character digest of each ink: stripped of the digests it equals the step 3 file, case for case |
| 4 | ab32963 | `leafpeek/tools/letter_groups.py` (`refuse_empty_word`, `words`, `same`, `units`, `groupings`, `settled`); both tools use it; the comparison tables replaced by a short comment on what stays in each tool (W1); a test that `known` is read as the generators go |
| 5 | ff4b093 | Module docstrings of both tools, design section 9, `docs/recordings.md`, the `tools/description-font` capability; spec and plan revised |

## Codex's three conditions, and the merge

All three are met, so the merge was done:

1. **`known` read as the code goes.** `letter_groups.groupings` and `settled` are generators that look in the mapping they
   are given; minimap's `_groupings` and `_inks` pass it through and convert each grouping as it comes.
   `test_the_shared_groupings_read_the_known_letters_as_they_go` adds a letter after the first grouping and sees the next one
   ruled out, for `groupings`, `settled` and minimap's `_groupings`.
2. **Exceptions by type and message.** The characterisation test records every result through `outcome`, which keeps
   `SystemExit`, `Clash`, `EmptyWord` and any other exception as `[type, message]`.
3. **Expected file inside the guarded harness, small.** Written by the test under pytest (`tests/conftest.py` guards the
   write), 36.7 KB, function-level cases on made-up letters, groupings as placements, inks as height, width, pixel count and
   a short digest.

The test passes unchanged against the file written at d2a456c (the commit before the merge).

## Comparison over the owner's pictures (read only)

The Mac's data folder has no `samples/bold14` folder and no report pictures: the kept samples and the Attack picture are on
the Windows PC. What the Mac has: 41 name lines from the data folder (38 in `auto-session-20261204-105026`, 3 in
`sweatbottom-shop`; none from the other 75 recordings and 4 task results), and the 12 committed Windows name lines.
`learn` of b3c177e and of the branch (ff4b093) over six sets:

| Set | Lines | Before | After |
|---|---|---|---|
| committed Windows lines | 12 | 12 taken, 26 entries | identical |
| auto-session alone | 38 | 38 taken, 34 entries | identical |
| sweatbottom-shop alone | 3 | 2 taken, 1 several fit, 5 entries | identical |
| auto-session + committed | 50 | `Clash` ('C' has 2 inks: Mac and Windows letters) | identical `Clash` |
| sweatbottom-shop + committed | 15 | `Clash` ('a' has 2 inks) | identical `Clash` |
| everything | 53 | `Clash` ('C') | identical `Clash` |

Letters files (each entry's ink, `before`, `after`, the space) and every line's outcome are byte-for-byte the same in all
six. Lines changed from "touching letters", "none fits" or "several fit" to taken: 0. **The new path was not exercised by
real pictures**: none of these lines has touching letters. It is shown on drawn lines only, until the Windows run.

## Test results (run just now)

- `tests/test_letter_groups.py tests/test_description_font.py tests/test_minimap_font.py`: 60 passed.
- Whole suite: 3098 passed, 46 skipped, 0 failed (18 minutes, alongside other builders).
- `leafpeek check-rules leafpeek/`: "No forbidden names found", exit 0.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved. `git diff --check`: clean.

## What the plan or spec got wrong

- **The two-pass `_settle` alone did not keep goal 2** (the spec reviewer's finding, shown with made-up lines): a pair line
  taken in an early round could stop a run with `Clash` or change later rounds. Fixed by step 1b; spec and plan revised.
- **Order.** Step 1b came after steps 2 and 3, not before step 2 as the revised plan lists it, because the review arrived
  then; the expected file was written again at step 1b, before the merge, as condition 3 needs.
- **The test I first wrote for W2 in minimap** used the minimap letter "a", which is two pieces; changed to "Wa Vi".
- **Whether a letter's spacing "changes".** A strict comparison of the whole letters file refused good pair lines whenever
  phase 1 had placed no gap at all (letters known from the start, spacing 0 for want of a gap). The check now compares ink
  for every letter, spacing only for letters a gap placed, and the space only when a word gap settled it.
- **W1 stays a difference** between the tools, as the spec said; the shared module does not count pieces.

## Records changed

- `docs/capabilities/tools/description-font/tcw-capability.yaml` (changed, as `capabilities.yaml` declares).
- No taxonomy change.

## Documentation Sync

`CLAUDE.md` has no Documentation Sync section and the project declares no documentation entries. Updated anyway, as the
plan named: design section 9 (the bold-letters paragraph), `docs/recordings.md` (the bold letters of descriptions' names),
both tools' module docstrings.

## Autonomous decisions

- **Pairs in a second phase, all or nothing** (after the spec review): what pair lines teach is kept only when it changes
  nothing learned without them; otherwise every line taken that way is set aside with the reason in the report.
- **A "several fit" line may become taken** in the second phase when a pair line's agreed letter settles it; accepted as
  more learning, as nothing learned without pairs changes.
- **A line a pair could fit in several ways is now "several fit"**, not "touching letters".
- **W1 stays in each tool**, so no refusal message or report reason changes; the shared cut checks the empty word first.
- **The empty word** is `EmptyWord` (a `ValueError`) from the shared module; minimap `learn` turns it into its usual stop
  ending "nothing was written"; description-font cannot reach it through the command (only table names are tried), so
  `_fits` lets it through.
- **The characterisation test stays** on made-up letters, as a guard for the shared module, with a note on how to write
  the file again after a deliberate change.
- **Learned pairs are printed on their own line** by `description-font`; the letters line lists single letters only.
- **Comparison data**: with no samples on the Mac, the comparison used every name line the Mac's data folder gives and
  the committed Windows lines.

## Left for the owner

- On the Windows PC: QA scenario 1, the run over the samples folder and the Attack report picture. With only one Attack
  picture, the line can be taken and its other letters learned, but the `tt` entry itself waits for a second name that
  shows it.
