# Implement round 2

Branch `worktree-agent-ad9ce51dfba12a48b`, worktree .claude/worktrees/agent-ad9ce51dfba12a48b. Merging into main is left to
whoever moves the item on.

Answers `review/round-1.md` (rejected, judges round 1): its five accepted findings, numbered as there.

The work was paused once at the owner's request; `implement/handoff-20261216T231333Z.md` describes it at that point. The
code, tests and documents for all five findings are in commit eac4bddd; this round adds the release note's "Changed" line
and this file.

## What was done

Each new test was run and seen to fail before its fix, and to fail again when that fix alone was undone.

1. **A percentage misread twice taken as a level-up.** `exp_need.compare_needs` (which `relation` calls) gives "next level"
   only when the new EXP is below the old: a level-up takes the EXP back towards 0. Tests:
   `test_exp_need.py::test_a_percentage_that_falls_with_the_same_exp_is_no_level_up`, and
   `test_helpers.py::test_a_percentage_misread_twice_is_no_level_up` (with the level unread and at level 49).
2. **A tiny old percentage.** *(Corrected in implement round 3: this did not fix review round 1's finding 2. See the note below.)* `relation` answers "not told" when either percentage is below 0.5%. To keep today's
   behaviour just after a read level-up, `LevelAndExp.complete` compares the needs with `compare_needs` directly when A has
   a read level and a percentage below 0.5%; without that, the existing
   `test_a_level_that_is_covered_just_after_a_level_up` fails. Tests:
   `test_exp_need.py::test_an_old_percentage_below_half_a_percent_is_not_told`,
   `test_state.py::test_just_after_a_level_up_the_need_cannot_tell_the_same_character`.
3. **A held level-up that was read thrown away.** A group check's `resolve` may now answer `"ignore"`: the engine
   (`state.py`) neither judges that reading against the held change nor counts it as undecided. `_resolve_by_level`
   answers it when the later reading has no level. `extend.py`'s docstring says so. Test:
   `test_state.py::test_readings_without_a_level_do_not_throw_away_a_read_level_up` (levels 8 to 9).
4. **The count stopping for the rest of a stint.** In `resolve`, a first level read whose need fell is no longer sent back
   at once; it goes on to the rule for unexplained changes, so a level read twice replaces the wrong value (with no
   amount). Test: `test_helpers.py::test_a_level_read_twice_replaces_a_value_accepted_without_one`. The reviewer's probe
   (level 49 at 100,000 / 20.00%, two readings at 300,000 and 300,100 / 20.00% with the level unread, then true level-49
   readings): before, it stayed at (None, 300,100, 20.0) for every true reading; now the second level-49 reading replaces
   it and every later reading counts 100.
5. **Release note wording.** The snapshot line now says the level can be missing both while it has never been read and
   after an unexplained change was accepted. A plugin-author line covers `"ignore"`. In this round, a "Changed" line says
   that a level-up across a gap, with the level not read after it and more EXP than before, is no longer counted as an
   estimate.

## Decisions on the questions round 2 raised

The orchestrator decided these three; they are recorded here as decided.

- **The stint where the level is never read but the name is.** Two agreeing misreads accepted as unexplained there still
  stop the count until the level is read twice. Accepted as a known limit, as the spec's Risks and design 7.2 already say.
  Before this item nothing at all was counted in such a stint, and letting a fallen need be confirmed by the name alone
  would accept a change the level never backs up. If the owner's qa finds it matters, it becomes its own item.
- **The new `"ignore"` answer from `resolve`.** Accepted as an addition to what plugins may answer. The release note's
  plugin-author line covers it.
- **A level-up across a gap, level unread, with EXP above the old EXP**, is now accepted with no amount where main counted
  an estimate. Accepted: the estimate rests on a level-up nobody read, and if it is wrong it is off by a whole level's need;
  no amount is the safer answer. The release note states this change in its "Changed" section (added in this round).

## Test result

- Run just now, alone, from this worktree with the main tree's `.venv/bin/pytest`:
  `tests/test_minimap.py::test_speed` passed (1 passed in 29.59s). Its one failure in the full suite run before the pause
  came while the Mac was loaded; this change does not touch the minimap.
- Full suite on the code of eac4bddd (run before the pause, not again in this round): 4178 passed, 112 skipped, 1 failed,
  that same `test_speed`. Affected files (test_exp_need, test_helpers, test_state, test_progression_tracker, test_cutting,
  test_extension, test_covered, test_collecting): 367 passed, 1 skipped. This round changed no code, only the release note
  and this file.
- `leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors, 0 warnings, 0 unresolved. Both run just now.

## What the plan or spec got wrong

- **The relation rule was too loose.** The spec's relation table let "next level" hold on the needs alone and let a tiny
  old percentage make any change "same level". Both conditions (both percentages at least 0.5%; the next level needs a lower
  EXP) are now in the spec's relation section as decided in review round 1, with the exception for a read level just after
  a level-up.
- **Readings without a level could use up a held level-up's chances.** Neither the spec nor the plan foresaw that
  completing such readings to `level: None`, instead of ignoring them, changes how many "undecided" answers a held change
  gets. The `"ignore"` answer was added; the spec and design 7.2 say so.
- **A first level whose need fell was sent back at once.** Together with an accepted value without a level, that stopped the
  count. The spec now sends it through the unexplained rule; the plan has two correction notes.
- **Two new Risks** in the spec: the name-read, level-never-read stint, and the gap level-up with more EXP than before.

## Records changed

- `docs/design.md` 6.6 and 7.2, and a dated review-history line for review round 1 (eac4bddd).
- The spec (relation conditions, acceptance table, two decided paragraphs, two Risks) and the plan (two correction notes)
  (eac4bddd).
- The release note: snapshot wording and `"ignore"` (eac4bddd); the "Changed" line on the gap level-up (this round).
- No capability or taxonomy record changed in this round; the four capability records from round 1 still say what the
  code does.

## For the orchestrator

- The item has not been moved; that is left to the orchestrator.
- Round 1's notes still hold: the message item's qa scenario 1, the digit 9 item's release note, and reviewing the combined
  change of this item and the digit 9 item, which both change what happens at level 49.

## Correction (implement round 3, 2026-12-17)

Point 2 under "What was done" said review round 1's finding 2 was fixed. It was not. The exception in
`LevelAndExp.complete`, for a read level with a percentage below 0.5%, is the very case that finding described. A value
accepted without a level always has at least 0.5%, so `complete` never reaches `relation`'s new 0.5% rule. Review round 2,
finding 2, shows it: from level 50 at 50 EXP (0.01%), a reading of 1,000 at 10.00% is accepted and 950 EXP counted, as on
main. No code changed for this. The spec's and the plan's Risks say so, and it is filed as an item of its own
(`implement/round-3.md`).
