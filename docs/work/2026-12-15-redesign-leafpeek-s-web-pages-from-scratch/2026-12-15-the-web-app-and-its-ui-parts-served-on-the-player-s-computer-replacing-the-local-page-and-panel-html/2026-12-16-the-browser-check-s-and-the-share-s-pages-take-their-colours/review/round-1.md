---
verdict: rejected
judges: 1
---

# Review round 1

Reviewed at 9ad3519c by the orchestrator (reading the diff) and Codex (read-only, four bounded questions; `sandbox:
read-only`, HEAD and the tree unchanged after). Codex checked every `var(--…)` the pages use against `look.css`: all 33 and 23
exist. The local model was not run on so small a change.

## Accepted finding, to fix

1. **The "read at each request" tests cannot catch a cache.** `tests/test_browser_check.py:76` and
   `tests/test_browser_share.py:145` make one request after replacing the look's reader. A server that kept the stylesheet from
   its first request would pass. Request once, change what the reader returns, request again, and check the second answer.

## Rejected

- **A missing or broken `look.css` closes the connection without an answer.** True, but the page route already does the same
  with `PAGE.read_bytes()`, and `look.css` is package data listed in `pyproject.toml`. Not a defect of this change.
