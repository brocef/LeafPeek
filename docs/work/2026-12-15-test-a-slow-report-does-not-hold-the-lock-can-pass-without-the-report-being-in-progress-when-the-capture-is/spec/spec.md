## Capability changes

None. Only tests change; the product code is right.

## Problem

`tests/test_collecting.py::test_a_slow_report_does_not_hold_the_lock` (line 633) starts a report with `wait=False` and then asks
for a capture, which must be answered while the report is being written.

The report is written on its own thread (`_write_report`, leafpeek/host/collecting.py:595). `report` returns as soon as that
thread is started (collecting.py:578-580). The test does not wait for the thread to come to its slow part, the held frame
write, so the capture can be answered before the report has begun. The test then passes whatever the report does with the lock.

`test_a_report_never_lands_between_a_result_and_its_complete_line` (line 688) has the same gap in another form. It starts a
thread that asks for a report, waits 0.3 s, and takes "the thread is still alive" to mean "it is waiting for the lock". On a busy
computer the thread may simply not have come to the lock yet.

## Goals

1. The capture is asked for only once the report is in its slow part, however busy the computer is.
2. The refused report is seen waiting for the lock, not only seen not to have ended.

## Non-goals

- Changing anything under `leafpeek/`.
- Tests outside tests/test_collecting.py: no other file uses `hold_frames` or `wait=False`.

## Design

`hold_frames` (line 495) returns an event that also has a second event, `reached`, set when a held frame write begins. This is
what `held_move` already has, so both use one class, `Held` (until now `HeldMove`). The slow-report test waits for `reached`.

For the second test, the collector gets a lock, `WaitedLock`, that sets an event when a thread finds it taken. The test waits
for that event instead of 0.3 s. Its entry in the exceptions of tests/test_no_fixed_sleeps.py goes.

The other tests that use `hold_frames` or `wait=False` do not have the gap:

- `test_a_second_report_while_one_is_saved_is_refused`: the refusal needs only the report's thread to be alive. It is alive once
  `report` returns, and cannot end while the frame is held.
- `test_the_plugin_s_end_does_not_wait_for_a_report`: the report cannot end until `held` is set, after `end` has returned, so an
  `end` that waited for it would be seen wherever the thread had come to.
- `test_join_waits_for_a_report_being_saved`: the frame is let go only from inside the thread's `join`, so the report cannot end
  before that.
- `test_a_result_still_being_written_cannot_be_discarded` and `test_a_discard_is_refused_while_any_result_of_its_task_is_written`:
  the result is marked as being written on the asking thread (collecting.py:374-378), before `ask` returns.
- `test_a_discard_is_answered_from_its_own_thread` and `test_a_second_discard_while_one_runs_is_refused`: they need only the
  discard's thread to be alive, which it is once `discard` returns, and it cannot end while its move is held.
- `test_a_capture_of_a_task_being_discarded_is_refused`, `test_a_slow_move_does_not_hold_the_lock` and
  `test_join_waits_for_a_discard` already wait for `reached`.

## Acceptance criteria

1. With a 2 s delay before the report begins its slow part, the old slow-report test passes, and a record of the order shows
   that the capture was answered before the slow part began. The new test passes with the same delay, and the order is reversed.
2. With that delay and the lock held during the report's slow part, the old test passes and the new one fails.
3. With a 2 s delay before a refused report's line and that line written without the lock, the old second test passes and the
   new one fails. With the delay alone the new one passes.
4. The two changed tests pass 30 times, and tests/test_collecting.py and tests/test_no_fixed_sleeps.py pass.
5. Nothing under `leafpeek/` is changed.

## Risks

`WaitedLock` stands in for the collector's `threading.Lock`. It supports only `with`, the one way collecting.py uses the lock.
