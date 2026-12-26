# Implement, round 1: a first version to look at

Branch `labels-stay`, on `covered-rows` (7baeeaab), in the worktree `.claude/worktrees/agent-ae48353a798bea8f6`. Code: 2f491aa7. Not merged and not pushed.

## What was done

1. The new tests were run on the old code first: 31 of 37 failed. The 6 others say where no `?` stands. The test of the description was made simpler after that.
2. The labels keep off the lines of the cost to make alone. `_boxes` and `_no_maker` are gone.
3. The `?` with its wait of 0.3 seconds.
4. The tests of the old rule are removed or turned round, as the spec names them.
5. 967 stored pictures were played through the code before and after, for the counts in the spec.

## Test results

- `tests/test_market*.py`, `test_covered.py`, `test_needed.py`, the rules' tests and `test_official_web_app_apart.py`, 3 workers: 3098 passed.
- `check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors.
- Not run: the full suite, and anything on Windows.

## What the plan or spec got wrong

- The code of steps 2 and 3 was drafted before the tests, then set aside until they had failed on the old code.
- The request took it that remembered rows keep their labels. Often they do not: one picture without the scroll bar is enough. See the spec's first open decision.

## Records

`plugins/market-analyzer` (description and known gaps), `docs/design.md`, `docs/bundled-plugins.md`, a release note.

## Left

A review of the spec and of the code, the two open decisions, the full run and the run on Windows.
