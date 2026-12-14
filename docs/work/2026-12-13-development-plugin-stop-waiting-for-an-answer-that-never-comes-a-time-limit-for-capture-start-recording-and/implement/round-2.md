# Implement round 2: a late `saved` ends only its own recording

Answers review round 1 (rejected): Codex's defect, and the adversarial code reviewer's test gaps and wording fix. Built
2026-12-14 on branch `fix-dev` (build-dev rebased on main), in one commit with the leftovers item's review follow-up.

## What was done

1. **A recording's answers are matched by its name** (Codex's defect; spec decision 3 corrected). `Panel`
   (leafpeek/devtools/development/tasks.py) gains `recording_name`, cleared at Start Recording and when the wait is given up.
   `started` for the task being recorded, the first time, keeps the answer's `name` there as well as setting `since`. A
   `saved`, `failed` or `refused` `record` answer for that task ends the recording only when its `name` is `recording_name`,
   once `started` came; before `started`, only a `refused` ends it. A late `saved` of a recording given up on, arriving after
   the next recording of the same task has started, is shown and recounts, and leaves the new recording and its Stop
   Recording button as they were. Tests in tests/test_development.py:
   `test_a_late_saved_of_a_recording_given_up_on_does_not_end_the_next_one` (a-1 given up at 241, a-2 started at 243, a-1's
   `saved` at 244 leaves a-2 recording with Stop Recording; a-2's `saved` ends it) and
   `test_before_started_only_a_refusal_ends_the_recording`. Checked in a scratch copy: with the old condition (`elif kind ==
   "record" and task == self.recording:`), both fail.
2. **The spec corrected** (spec.md): decision 2 says the host refuses a second recording only while one is running, until
   `Clips._finish`; decision 3 gives the matching by name, and records as accepted with no change the two limits Codex named
   (capture answers cannot be matched to their own request without a request id; an earlier run's report answer can close a
   saving menu); criterion 9 adds the late `saved` case; the risk about a recording still being saved no longer says Start
   Recording is refused meanwhile. docs/recordings.md's "It is refused while another recording is being saved" now says
   "while another recording is running (one that has ended can still be being written as the next one starts)".
3. **The adversarial code reviewer's tests and wording**: `test_a_started_answer_for_another_task_or_a_second_one_changes_nothing`
   (fails with the condition changed to `if self.recording is not None:`), `test_two_captures_of_one_task_are_given_up_one_at_a_time`
   (fails with `pop(0)` replaced by `.clear()`), both checked in scratch copies; docs/recordings.md "the same task (and, for
   a recording or discard, the same result)", with the report's case in a clause of its own.

## Autonomous decisions

- **A `failed` before `started` no longer ends the wait.** The host gives one only on an unexpected error while starting;
  it cannot be told apart from a late `failed` of an earlier recording, which has the same task. It is shown in red, and the
  wait ends at its 30-second limit. Written into spec decision 3.

## Checks

- `tests/test_task_folders.py`, `tests/test_collecting.py`, `tests/test_development.py`, the whole suite,
  `leafpeek check-rules leafpeek/` (exit 0) and `tcw validate`: results in the commit message.
