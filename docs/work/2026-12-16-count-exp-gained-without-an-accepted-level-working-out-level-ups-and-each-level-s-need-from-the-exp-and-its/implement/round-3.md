---
answers: review/round-2.md
---

# Implement round 3

Branch `exp-without-a-level-round-3`, worktree .claude/worktrees/exp-round-3 on the Windows PC. Merging into main is left to
whoever moves the item on.

Answers `review/round-2.md` (rejected, judges round 2): its two findings, numbered as there.

The Mac agent started this round and stopped before testing it (commit db8ee661). The Windows agent finished it: it checked
that commit's fix and tests, changed one test's assertion, wrote finding 2's correction and the plan's Risks, ran the checks
and wrote this file.

## What was done

1. **A one-frame EXP misread confirmed and counted as a huge gain.** In `LevelAndExp.resolve`'s last rule
   (`leafpeek/builtin/status_bar.py`), a first level read whose need fell was confirmed by `relation(held, later) == SAME`.
   With both levels read, that compares only the levels. The rule now also needs `_needs_agree(held, later)`: the two
   needs, compared with `relation` with the levels left out. Tests, one for each of the review's sequences, in
   `tests/test_helpers.py`:
   - `test_a_first_level_read_with_its_exp_misread_once_is_not_counted`: level 49 at 100,000 / 20%, a gap, two readings
     with no level, then level 50 misread as 22,000, then level 50 at 220,300. Amounts with the fix: `[None, 100]`.
     Without it: `[None, 100, None, 198300]`, the review's +198,300.
   - `test_a_first_level_read_with_its_exp_misread_once_is_not_counted_from_the_start`: no level at 100,000 / 20%, then
     level 49 misread as 10,000, then level 49 at 100,100 and 100,200. Amounts with the fix: `[100, 100]`. Without it:
     `[None, 90100, 100]`, the review's +90,100.

   Both were run with the fix (pass) and with only the `_needs_agree` condition taken out (both fail). The second test
   ended with `sum(amounts(p)) == 200`, which without the fix failed on a `TypeError` (a `None` in the sum), not on its
   assertion. It now asserts `amounts(p) == [100, 100]`, which fails on the assertion and shows the +90,100.

   The design 7.2 row and paragraph, the spec's relation table and its "replaced" paragraph, the plan's step 5 note and a
   dated line in design.md's review history were already changed in db8ee661. They say the same rule as the code.
2. **Round 2's "fixed" claim for review round 1's finding 2.** No code changed. Run just now, review round 2's example
   still gives it: level 50 at 50 / 0.01%, then level and name unread at 1,000 / 10.00% and 1,010 / 10.10%, gives amounts
   `[950, 10]`, as on main. Written down:
   - `implement/round-2.md`: point 2 marked as corrected, and a dated "Correction" section at the end saying why it was not
     fixed.
   - `plan/plan.md`: a new "Risks" section, which the plan did not have, with this risk and the item it is filed as
     (`2026-12-17-narrow-the-exp-need-check-s-allowance-just-after-a-level-up-so-a-tiny-old-percentage-cannot-pass-any-need`).
   - The spec's Risks and design.md's review history already said so (db8ee661).

## Tests

Run just now, on Windows, on this branch's code:

- `tests/test_helpers.py`: 61 passed.
- Full suite: 3972 passed, 304 skipped, 0 failed, in 788 s. `tests/test_minimap.py::test_speed` passed in this run.
- `leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors, 0 warnings, 0 unresolved.

## What the plan or spec got wrong

- **Round 2's rule leaned on `relation` for the needs.** The plan's step 5 note from round 2 sent a first level read whose
  need fell "through the unexplained rule", but checked it with `relation(held, later)`. That compares only the levels when
  both are read, so the unexplained rule's agreement of the needs was lost. db8ee661 corrected the plan's note, the spec and
  design 7.2.
- **Round 2 claimed a fix it did not make** (finding 2). Corrected in round 2's file and in the plan's new Risks.
- **The plan had no Risks section.** Added, with the one risk above.

## Records changed

None in `docs/capabilities` or `docs/taxonomy`: the item's `capabilities.yaml` is unchanged, and this round changes no
capability's wording. Documents: `docs/design.md` (7.2 and its review history, in db8ee661), the spec, the plan, and
`implement/round-2.md`. The release note is unchanged: the "Changed" line still holds, and a misread counted as a gain was
never in a release.

## Not done here

- `tcw work advance` and `tcw work comment`, which the orchestrator runs.

## Brought up to main

On 2026-12-18, on the Mac, on branch `exp-round-3-mac`: main at 641ea9cf merged in. No rule of the item changed.

### What conflicted

- `docs/design.md`, the review history: both sides had added entries at the end. All are kept, this item's first.
- `docs/capabilities/plugins/progression-tracker/tcw-capability.yaml`, the Gaps: this item's sentences replace the one saying that
  unread levels count no EXP. Main's sentences about the browser's pictures are kept.

### Newer code checked

- **The view's `values`** (`Host._status_bar_values`): it goes by the snapshot, so an unknown level is left out and the EXP is
  shown as current.
- **The web page's status bar** (`web/library/src/pages/StatusBar.tsx`): a value left out shows "Not read", and the EXP line does
  not need the level. Nothing to change.
- **`engine.state.picture_time`**: compared with each value's `read_at`, which moves with or without a level.
- **The Debugger and the Development plugin**: main changed nothing there that reads the level or EXP values.
- **The release**: 0.1.0 is cut, and this item's note is in `docs/release-notes/upcoming/`, where it belongs.

### The same picture sent again

The browser share sends its last picture again while the game stands still, and the engine judges it as a new reading.

- EXP is not counted twice, and a level-up waiting below 0.5% is counted once. Checked with a script.
- **A picture sent again can confirm a misread.** A held change is confirmed by "a later reading", and the same picture again is
  one. Main does this too: an EXP, or a level, misread once and sent again is accepted there as well.
- With the level never read and the name read, it can stop the count. An EXP misread as 300,000 at 20.00% and sent again is
  accepted without an amount, and the true 100,100 and up are then thrown away. This is the spec's accepted risk of two agreeing
  misreads, but one misread is enough. On main nothing was counted there at all.
- Not changed here: the rule covers every held value, not only this item's. It needs an item of its own.

### What changed

- `tests/test_host.py`, two tests: the EXP is shown without a level until the level is read twice; a level that no longer goes with
  the EXP is not shown. Both fail on main's code, and with the snapshot's rule for unknown values taken out.
- `docs/displays.md` and the docstring of `_status_bar_values`: `level` can be missing while the EXP is there.
- `README.md` and `docs/recordings.md`: they still said that EXP is not counted while the level is not read.
- The release note: it promised EXP at levels 100 and up. The game is expected to show only a percentage from about level 57, which
  is not read, so the note now says that. It also tells plugin authors about the view's `values`.

No file under `web/` and no npm file changed, so `npm test` and `npm run build:app` were not needed.

### Checks

On the Mac, on the merged code with these changes: the full suite 4946 passed, 115 skipped, 0 failed, in 958 s. `leafpeek
check-rules leafpeek/` exit 0. `tcw validate`: 0 errors, 0 warnings, 0 unresolved.

## Correction (implement round 4, 2026-12-18)

"The same picture sent again" calls the count stopping an accepted risk, because nothing was counted on main with the level never
read. That reason holds only for a stint whose level was never accepted. In a stint whose level was read, main went on counting
and this branch stopped. Review round 3, finding 1, shows it, and implement round 4 fixes it.
