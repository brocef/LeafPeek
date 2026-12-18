# Implement round 1

Branch `worktree-agent-ad9ce51dfba12a48b`, worktree .claude/worktrees/agent-ad9ce51dfba12a48b. Merging into main is left to
whoever moves the item on. The branch was first brought up to main (c1f46a07), which holds the item's plan.

Answers no rejection: this is the first round.

## What was done

1. **The shared rule.** New `leafpeek/builtin/exp_need.py`: `EXACT`, `need()`, `relation()` and the seven relation names.
   `status_bar.LevelAndExp.complete` asks it instead of comparing needs itself. New `tests/test_exp_need.py`, one test per
   row of the spec's relation table; broken on purpose once (the next-level and need-fell rows) to watch it go red.
2. **The engine.** `state.py`: a group's `complete` is also asked with `old = None`; the snapshot leaves out a value
   accepted as `None`; identity rules are asked when a group has accepted values and at least one value read, with `None`
   for the rest. `GroupCheck` docstrings in `extend.py` say so. The status bar answered as before in this step. Two new
   tests in `tests/test_state.py` with a made-up two-value group; both failed before the change.
3. **The helpers.** `ExpProgress` and `LevelUps` count by relation; new reason `level_unknown`; `level_up` with unknown
   levels. `moments.level_up_text` writes `?`. Tests in `tests/test_helpers.py` (hand-made events) and
   `tests/test_cutting.py`; all but the plain same-need case failed first.
4. **The tracker and the example.** `NOT_COUNTED` removed; the line is `EXP waits: level not read` whenever the stretch
   rule holds. `examples/exp_tracker.py` shows `Level ?`. `tests/test_progression_tracker.py`: `NOT_COUNTED` replaced by
   `WAITS`, one test renamed, as the plan says. New `test_the_exp_tracker_shows_an_unknown_level` (criterion 12).
5. **The status bar's rules.** `LevelAndExp` as the plan's step 5. Tests for criteria 1 to 8, 10 and 11 written first;
   ten failed before the code, all pass after. `test_through_the_real_game_state`'s `never` case now expects no line and
   12,000 gained. Criterion 13 checked by reading: besides `exp_need.py`, only the tracker's time to level divides by a
   percentage; `ExpProgress` uses `need()`.
6. **Documents and records.** design.md 6.6, 7.2 (both tables, the paragraph rewritten; "It needs an accepted level" is
   gone), 7.4, 8.1, 8.2; docs/plugins.md's tracker row; README's Python example (`?`, one comment line); a release note;
   the four capability records in capabilities.yaml. No taxonomy change.

Commits: 46158774, 9b9f5460, a82bf0f7, bbb40379, 1a1cd58a, 35f55888 (the step 1 test file lacked
`from __future__ import annotations`, which `tests/test_python_version.py` requires), 44211a8f, and this round's.

## Test result

Run just now in this worktree with the main tree's `.venv/bin/pytest`, on the final code: 4149 passed, 112 skipped, exit 0.
`leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors, 0 warnings, 0 unresolved.

The full suite took 16 to 25 minutes a run on the shared Mac, so after steps 2 to 5 only the affected test files were run
(test_state, test_helpers, test_progression_tracker, test_exp_need, test_cutting, test_extension, test_covered,
test_collecting), each passing. The full suite ran on the final code. The step 1 commit alone would have failed one test
(the missing future import above); it was found by running the documentation and style tests and fixed in 35f55888.

## What the plan or spec got wrong

- **The first value needs an EXP above 0.** The plan's `complete` accepted a first reading on its percentage alone. A first
  value with an EXP of 0 has no need, so every later reading without a level would wait. It now also needs a need that can
  be told; the plan says so.
- **`resolve` keeps today's code whenever A and the held change both have a level**, not only when `later` has one too. A
  `later` without a level then answers `undecided`, as today's code does. The plan says so.
- **The identity test needed the name unread.** With the stint's name read and the same, no identity rule is asked
  (`state.py`, `_same_character`), so the step 2 test reads the frame with the name unread. A test detail, not a design
  change.
- **docs/plugins.md lists no events**, so the plan's note on `level_up` and `level_unknown` there had nowhere to go; they
  are in design.md 8.1 and 8.2, README's example and the release note.

No existing test was changed beyond what the plan names (the tracker's wording, the rename and the `never` case).

## Records changed

`docs/capabilities/plugins/progression-tracker/` (description, Gaps), `docs/capabilities/helpers/exp-progress/`,
`docs/capabilities/state/values/`, `docs/capabilities/state/sessions/` (descriptions). Statuses unchanged.

## For the orchestrator

- The message item at qa: its scenario 1 can no longer be seen once this merges (plan, "For the orchestrator").
- The digit 9 item's release note should not say the 9 is what makes EXP counted.
- Review the combined change of the two items after both merge: both change what happens at level 49.
