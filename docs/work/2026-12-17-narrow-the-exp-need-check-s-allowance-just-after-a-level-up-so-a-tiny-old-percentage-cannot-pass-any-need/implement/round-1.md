# Implement round 1

Built as the spec says, on branch `exp-need` in the worktree `.claude/worktrees/exp-need`. Merging is left to the orchestrator.

## What was done

- `leafpeek/builtin/exp_need.py`: `may_be_same` compares the two ranges of needs, each widened by the flat 0.5%. `compare_needs` is
  gone; what was left of it is in `relation`.
- `leafpeek/builtin/status_bar.py`, `LevelAndExp.complete`: while the accepted percentage is below 0.5%, 0.00% included, a reading
  without a level keeps the level when `may_be_same`, and waits otherwise. An accepted EXP of 0 still passes any reading, and a
  comment there says that this is known.
- `docs/design.md`: sections 7.2 and 19. One release note.
- No capability or taxonomy record changes.

## Tests

Written first. On the code before, four failed: criterion 1, criterion 2, criterion 5, and the size of the rounding at 0.50%. No
existing test was changed.

The others guard what must stay. Each was seen failing with the rule broken on purpose, in a copy outside the repository:

| Broken on purpose | New tests that fail |
|---|---|
| every reading below 0.5% waits | criterion 3, at 0.01% and at 0.00% |
| readings after an EXP of 0 wait | criterion 4 |
| no flat 0.5% | criterion 6, and the EXP misread 0.3% too low |
| every reading below 0.5% passes | criteria 1, 2 and 5 |
| 0.00% passes every reading again | criterion 2 |
| no allowance for the rounding | criterion 3, and the size of the rounding at 0.50% |

## Recordings (criterion 8)

The readings kept from the spec's scan were replayed with the code of 4d9b4bc5 and with the built code: 86 recordings in the five
ways, 430 replays, 9,842 events with each code. None differs.

The spec's other measurements, repeated with the built code, give the spec's numbers: 3,410 of 283,930 made-up changes pass, 224 of
4,000 are credited through the whole state, and all 73,431 recorded pairs of one level keep it. The 2,000 made-up runs of play were
not repeated with the built code.

## Checks

- The tests of the need, the helpers (deaths included), the state, the status bar, its recordings and the Progression Tracker: 445
  passed. The full suite was not run, as asked.
- `check-rules leafpeek/` exits 0. `tcw validate`: 0 errors, 0 warnings.

## What the plan or spec got wrong

Nothing found while building.

## Autonomous decisions

- **The flat 0.5% is kept.** With it 3,410 made-up changes pass, without it 3,321. But without it, an EXP misread 0.3% too low counts
  as a need that fell, and that can cost true EXP.
- **A table of needs is left for later**, as design section 11 says. Until then a level close by can still pass at 0.00% and 0.01%.

## Left for the orchestrator

The QA plan in the spec is not posted as a comment. That Windows rounds the same way is still an assumption.
