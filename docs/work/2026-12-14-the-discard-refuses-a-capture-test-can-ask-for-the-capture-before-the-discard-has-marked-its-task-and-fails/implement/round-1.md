# Implement round 1

Branch `worktree-agent-aaf8b92fb4e97b0c2`, worktree `.claude/worktrees/agent-aaf8b92fb4e97b0c2`. Merging into main is left to whoever moves the item on.

## What was done

Plan step 1: I put a temporary wrapper around `collector._lock` in the test that sleeps 0.5 s on the "leafpeek discard" thread
before it takes the lock. The test as it was then failed with `AssertionError: assert ('saved', 't-3') == ('refused', '')`, the
failure seen under load. (A first try, slowing `newest`, did not fail: `newest` runs inside the lock, so the capture waited
for the lock and still found the mark. The delay has to come before the lock is taken.)

Plan step 2: tests/test_collecting.py gained `HeldMove`, a `threading.Event` with a second event `reached`. The
`held_move` fixture yields one and sets `reached` as soon as the replaced `_move` is called, which is after the discard has
set `_discarding_task`. `test_a_capture_of_a_task_being_discarded_is_refused` and `test_a_slow_move_does_not_hold_the_lock`
assert `held_move.reached.wait(5)` right after asking for the discard. With the wrapper still there, the test passed.

Plan step 3: the wrapper was removed. Plan step 4: below.

## Test results (run just now)

- 30 runs of `pytest tests/test_collecting.py -k "slow_move or being_discarded"`: 30 passed out of 30.
- Under load: a loop of the two tests (with the shop recording's 50 ms test) while the full suite ran: 566 rounds out of 566 passed.
- Full suite: `/Users/brian/Projects/LeafPeek/.venv/bin/pytest -q -p no:cacheprovider`: 3458 passed, 46 skipped (704 s).
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.
- check-rules: the worktree's own checker (`PYTHONPATH=<worktree> .venv/bin/python -m leafpeek check-rules leafpeek/`) prints
  "No forbidden names found." and exits 0. The main tree's `.venv/bin/leafpeek check-rules leafpeek/`, run in the worktree, exits 1:
  it skips only its own copy of leafpeek/tools/rules.py (`_THIS_FILE`, rules.py:186), so it flags the worktree's copy, which
  holds the list. That is a gap in running check-rules from a worktree, not in this change.

## What the plan or spec got wrong

Nothing in the design. The spec's way of showing the failure (criterion 1) names the lock wrapper; that is what worked, after
the first try described above.

## Records changed

None. capabilities.yaml declares no changes; only a test file changed.

## Rejections answered

None. This is the first round.
