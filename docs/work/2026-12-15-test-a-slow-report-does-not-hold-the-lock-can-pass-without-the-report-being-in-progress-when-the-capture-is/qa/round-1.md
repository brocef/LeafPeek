---
verdict: accepted
judges: 1
decided-by: "orchestrator, 2026-12-21, under the owner's standing rule that non-feature items at qa are accepted for them"
---

# QA, round 1

**No QA plan.** This item changes two tests and nothing a player or plugin author uses, so it was checked against the
request and the spec's acceptance criteria instead.

## Checks

- **The request.** The slow-report test now waits until the report has begun its slow part before it asks for the capture,
  and the refused-report test no longer needs the fixed `asking.join(0.3)`; its exception is gone from
  `tests/test_no_fixed_sleeps.py`. Passed, by the diff merged into main.
- **Criteria 1 to 3** (the old tests pass with the defect put in, the new ones fail): passed, by the evidence table of
  implement round 1. Not repeated in qa, since only the merge with main changed since then, and it touched neither test.
- **Criterion 4.** The whole suite on the Mac on bdbb20a1 (main at 4679f38a merged in), 2026-12-21, 00:20 to 00:24:
  8,309 passed, 154 skipped in 211.97 s, then the timing pass 20 passed, 2 skipped; exit code 0, no FAILED or ERROR lines.
  On Windows, `tests\test_collecting.py` on bdbb20a1, three runs one after another: 121 passed each time, in 3.8 to 4.2 s,
  no failures. Passed.
- **Criterion 5.** `git diff --stat` from main before the merge (4679f38a) to the merge lists nothing under `leafpeek/`; only
  `tests/test_collecting.py` and `tests/test_no_fixed_sleeps.py` change. Passed.
