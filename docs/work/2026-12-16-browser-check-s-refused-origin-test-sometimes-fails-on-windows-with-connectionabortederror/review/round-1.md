---
verdict: accepted
judges: 1
---

# Review round 1

Reviewed on the Mac by the orchestrator, who did not write the code: branch `refused-origin` at `4e1d8cc2`.

## What changed

- `refused_before_the_body` (`tests/test_web_page.py`) sends a POST's headers with a `Content-Length` and no body, and returns
  the status.
- The seven refusals the spec names, and the check's `too_large` case, go through it. Each sends the same `Host` and `Origin`
  as before (the old `post` helper's defaults included); only the body is no longer sent. Every assertion is unchanged.

## Checks

- Mac: the four changed files from the branch, 142 passed. `check-rules`: exit 0. `tcw validate`: 0 errors.
- Windows (implement round 1): the same files, 141 passed, 1 skipped. Criterion 3's planted body-read failed with
  `TimeoutError` after 10.01 s. Criterion 2's probe: 100 of 100 aborted with a 2 ms pause, 300 of 300 refused with headers only.
- No commit carries a co-author line.

## Open

Criterion 5, the full suite on Windows, waits until after the owner's two-computer test. The item stays at qa until it is run.

## Decision

Accepted.
