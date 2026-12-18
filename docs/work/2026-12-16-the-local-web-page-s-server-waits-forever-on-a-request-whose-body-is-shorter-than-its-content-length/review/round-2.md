---
verdict: accepted
judges: 2
---

# Review round 2

Reviewed on the Mac by the orchestrator: implement round 2, `560dbf96`, rebased onto `d9ff91f3` (web app child 3 and
refused-origin on main).

- Finding 1: the docstring now says a WebSocket or a slow write needs a larger `idle`, and a long poll is not limited.
- Finding 2: the criterion 5 test makes and closes each server in turn.
- The rebase joins refused-origin's import into `from test_web_page import closed_without_answer, refused_before_the_body,
  short_post` in `test_browser_check.py` and `test_browser_share.py`; child 3's tests and these both stay in `test_web_page.py`.

## Checks

- Mac, from the branch: `test_browser_check.py`, `test_browser_share.py`, `test_web_page.py`, `test_host.py`, `test_run.py`:
  206 passed. `check-rules`: exit 0. `tcw validate`: 0 errors.
- Windows (implement round 2): the three changed files, 96 passed, 1 failed. The failure is web app child 3's colon-path test,
  which fails the same way on `origin/main`; filed as its own item.
- No co-author lines.

## Open

The full suite on Windows waits until after the owner's two-computer test. The item stays at qa until it is run.

## Decision

Accepted.
