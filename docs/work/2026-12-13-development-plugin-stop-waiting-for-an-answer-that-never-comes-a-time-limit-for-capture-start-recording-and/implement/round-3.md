# Implement round 3: a failure before `started` ends the wait, unless it belongs to a recording given up on

Answers review round 2 (rejected): Codex's point 1, accepted as a defect, and point 2, accepted as a limit. Built 2026-12-14
on branch `fix-dev3` (`fix-dev` rebased on main).

## What was done

1. **A `failed` before `started` ends the recording's wait at once** (point 1). `Panel`
   (leafpeek/devtools/development/tasks.py) gains `given_up`, a set kept for the whole run of the plugin: when `tick` gives up
   a recording after its `started`, the recording's name (`recording_name`) is added to it. In `Panel.answered`, before
   `started`, a `refused` or `failed` `record` answer for the task being recorded ends the wait unless its `name` is in
   `given_up`; a `saved` still does not. After `started`, only an answer with the recording's own name ends it, as before
   (a name in `given_up` can never be that name, since result names are not reused).
2. **Tests** in tests/test_development.py:
   - `test_a_failure_before_started_ends_the_recording_at_once`: Start Recording, then `failed` for `a-1` at 1 second; the
     row shows Start Recording and the red answer at once.
   - `test_a_late_answer_of_a_recording_given_up_on_never_ends_the_next_one`, for `failed` and `saved`, before and after the
     next recording's `started`: `a-1` is given up at 241, Start Recording is pressed at 242, and `a-1`'s late answer at 244
     leaves the new recording waiting with Stop Recording. Before `started`, the new recording's own `failed` then ends it.
   - `test_before_started_only_a_refusal_ends_the_recording` is renamed
     `test_before_started_a_saved_leaves_the_recording_waiting_and_a_refusal_ends_it`, since a failure now ends it too; its
     body is unchanged.
   Checked in scratch copies. On the code before this round, `test_a_failure_before_started_ends_the_recording_at_once` and
   the two "before `started`" cases of the late-answer test fail (they end on the new recording's own `failed`, which the old
   code ignored). The two "after `started`" cases pass on the old code too: matching by name after `started` came in round 2,
   and they guard it. On a version that lets any `failed` before `started` end the wait with no `given_up` set, the
   "before `started`, `failed`" case fails, which is the case the set exists for.
3. **The spec** (spec.md): decision 3 says a `refused` or `failed` before `started` ends the wait unless it names a recording
   given up on, describes `given_up`, and records point 2 beside the other accepted limits (a delayed `started` from an
   earlier run can claim a new run's wait for the same task; it needs a restart within the moment between the host starting
   its writer thread and that thread's first statement). Criterion 9 adds the cases above.

## Autonomous decisions

- **Only names given up on after `started` go into the set.** A recording given up on before its `started` has no name the
  panel knows, so nothing can be added for it. If its late `started` arrives while a newer recording of the same task is
  waiting for its own, it can claim that wait; this is the same kind of mix-up as point 2, and the wait still ends at its
  limit. Left as it is, under the rule that this is the item's last round.
- **A `failed` before `started` that the panel cannot place still ends the wait.** One from an earlier recording that was not
  given up on (for example from an earlier run of the plugin) can end the new recording's wait early. The host still refuses
  a second recording while one runs, and the answer is shown, so nothing is lost; it is the same kind of limit as the ones
  already accepted in decision 3.
- **The set is never emptied during a run.** It holds one short name per recording given up on, which is a handful at most.

## Checks

- `tests/test_development.py`, `tests/test_collecting.py`, `tests/test_task_folders.py`, the whole suite,
  `leafpeek check-rules leafpeek/` (exit 0) and `tcw validate`: results in the commit message.
