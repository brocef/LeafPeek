## Capability changes

None. Only a test file changes; the product code is right.

## Problem

`tests/test_collecting.py::test_a_capture_of_a_task_being_discarded_is_refused` (line 1043 after this change) asks for a
discard with `wait=False` and then asks at once for a capture of the same task, expecting it to be refused.

The discard runs on its own thread (`_start_discard`, leafpeek/host/collecting.py:412-437). That thread marks the task as
being discarded (`self._discarding_task = task`, collecting.py:475) only after it has taken the lock and checked the request
(collecting.py:456-475). A capture refuses only if it finds that mark when it takes the lock (collecting.py:374-381).

Nothing in the test makes the discard thread get there first. Under load the test thread can ask for the capture before the
discard thread has run at all, so the capture is saved as `t-3` and the test fails with `('saved', 't-3') != ('refused', '')`.
The `held_move` fixture holds the discard at its move, which is after the mark, but the test never waits for the discard to
reach it.

The product code is not wrong: a capture asked for before a discard has marked its task is a capture that came first, and
saving it is right. The discard then sees a result of the task being written and refuses (collecting.py:467-468).

## Goals

1. The test asks for the capture only once the discard has marked its task, whatever the load.
2. The test still checks the same things: the capture is refused with the same text, nothing is made, one `result` line is
   written, another task is not affected, and the discard ends `discarded`.

## Non-goals

- Changing leafpeek/host/collecting.py.
- Other tests that time threads with fixed waits, beyond the sweep below.

## Design

The `held_move` fixture (tests/test_collecting.py:847) gives an event that, once set, lets the discard's held move go on. It
becomes a `HeldMove`: still that event, plus a second event `reached` that the replaced `_move` sets as soon as it is called.
The move is called only after the mark is set (collecting.py:475, then 479-486), so `reached` being set means the task is
marked. The test waits for `reached` (at most 5 seconds, asserting it came) before it asks for the capture.

Tests that use `held_move` as a plain event (`held_move.set()`) keep working, since `HeldMove` is a `threading.Event`.

Sweep. Every test in tests/ that starts a discard or report with `wait=False` and then acts while it is held
(`grep -n "wait=False" tests/*.py`; only tests/test_collecting.py has any):

- `test_a_slow_move_does_not_hold_the_lock` (line 1154) has the same gap: if the capture of `u` runs before the discard
  reaches its move, the test passes without testing what it names. It cannot fail from this, but it waits for `reached`
  too, so that it tests the held move.
- `test_a_discard_is_answered_from_its_own_thread`, `test_a_second_discard_while_one_runs_is_refused` and
  `test_join_waits_for_a_discard` depend only on the discard thread being alive, which it is as soon as `start` returns, and
  the move being held. No change.
- `test_a_second_report_while_one_is_saved_is_refused` and `test_the_plugin_s_end_does_not_wait_for_a_report`: the refusal is
  decided on the asking thread from the report thread being alive (collecting.py:555-556). No change.
- `test_a_slow_report_does_not_hold_the_lock` (line 624) can, like the slow-move test, pass without testing what it names if
  the capture runs before the report thread holds its frame. It cannot fail from this. Left as it is: it uses another fixture
  (`hold_frames`), and the request is about a test that fails. Noted in the implement round.

## Acceptance criteria

1. With the discard thread made slow before it takes the lock (a temporary wrapper around `collector._lock` that sleeps 0.5 s
   on the thread named "leafpeek discard"), the test as it was fails with `('saved', 't-3') != ('refused', '')`, and the
   changed test passes. The wrapper is removed afterwards.
2. `.venv/bin/pytest tests/test_collecting.py -k "being_discarded or slow_move"` passes 30 times out of 30 runs.
3. The two tests pass while the full suite runs at the same time (loop of the two tests alongside a full run).
4. The full suite passes; `tcw validate` has 0 errors; `.venv/bin/leafpeek check-rules leafpeek/` exits 0.

## Risks

If the discard is refused before its move (a bad request), `reached` never comes and the test fails after 5 seconds on the
`reached` assertion, which names the cause, instead of hanging.
