---
verdict: accepted
judges: 1
---

# Review round 1: task folders and Discard Last, small leftovers

**Who reviewed:** read-only reviewers who did not write the code. The adversarial code reviewer: ACCEPT, with gaps in the
tests and one wording fix, all accepted by the orchestrator and applied in this round's follow-up commit (below). Codex:
ACCEPT for this item (it rejected the time-limit item, on a defect in that item's code alone). The change reviewed: implement round 1,
commit 39ad723 (reviewed together with the time-limit item built on top of it, 290ec5d, which touches the same files).

## Findings and what was done (this round's follow-up commit)

- **A test that the discard's mark is cleared before its answer.** `_discard` (leafpeek/host/collecting.py) clears
  `_discarding_task` before it answers, both after a failed move and after a done one, and again in its `finally`. No test
  showed that the early clears matter: with only the `finally`, a capture of the same task asked for the moment the answer
  arrives would be refused as "a discard of t is being done". New test in tests/test_collecting.py,
  `test_a_capture_asked_for_as_soon_as_the_discard_answers_is_saved`: its `answer` callback asks for a capture of the same
  task as soon as it receives `discarded`, and the capture is `saved` as `t-3`. Checked in a scratch copy: with both early
  clears removed (only the `finally` left), the test fails (the capture is `refused`).
- **Wording in docs/recordings.md** (the events file's paragraph): "no result line comes between a discard's checks and its
  line" was too strong, since a capture refused during the discard writes a `refused` result line in that window. It now
  says "no saved or failed result line".

## Checks

- `tests/test_task_folders.py`, `tests/test_collecting.py` and `tests/test_development.py`: 250 passed, 1 skipped.
- The whole suite, `leafpeek check-rules leafpeek/` and `tcw validate`: run for the follow-up commit (see its message).

## Autonomous decisions

- The verdict: the adversarial code reviewer accepted, and its findings were test gaps and wording, not defects in the
  code, and Codex accepted. Chosen: accepted, with the fixes above applied.
