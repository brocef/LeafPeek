## Steps

1. **Show the failure.** In tests/test_collecting.py, put a temporary wrapper around `collector._lock` in
   `test_a_capture_of_a_task_being_discarded_is_refused` that sleeps 0.5 s on the "leafpeek discard" thread before taking the
   lock. Run the test; it fails with `('saved', 't-3') != ('refused', '')` (spec criterion 1, first half).

2. **Let tests wait for the held move.** In tests/test_collecting.py add the class `HeldMove(threading.Event)` with a
   `reached` event, make `held_move` yield one, and set `reached` at the start of the replaced `_move`. In
   `test_a_capture_of_a_task_being_discarded_is_refused` and `test_a_slow_move_does_not_hold_the_lock`, assert
   `held_move.reached.wait(5)` right after the discard is asked for. With the wrapper of step 1 still there, the test passes
   (criterion 1, second half). Every test using `held_move` passes.

3. **Remove the wrapper** from step 1.

4. **Repeat and load.** 30 runs of the two tests (criterion 2), and a loop of them while the full suite runs (criterion 3).
   Then the full suite, `tcw validate` and `check-rules` (criterion 4).

## Documentation Sync

Every entry in `tcw work docs` was checked. None fires: no command, exported name, plugin interface, display, design
decision, contributor or agent workflow, recording practice, game table, item picture or compatibility row changes, and a
test change is not user-visible.

## Verification

Nothing is left that the tests cannot check. Windows is not run here; the fix uses only `threading.Event`, which behaves the
same there.
