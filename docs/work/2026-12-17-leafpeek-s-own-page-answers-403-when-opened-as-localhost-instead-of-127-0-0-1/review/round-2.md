---
verdict: accepted
judges: 2
---

# Review round 2

Reviewed on the Mac by the orchestrator: implement round 2, `79d14753`.

- Findings 1 and 2: `"localhost:8770"` is among the refused Origins, and `"localhost:8770:8770"` in `REFUSED`. On Windows, with the
  scheme check taken out, exactly that case failed (1 failed, 37 passed).
- Findings 3 and 4: `docs/displays.md` names the pages of `browser-check`, `browser-share` and `browser-app`, says readers keep
  `127.0.0.1`, and calls them "the two names for this computer".
- Mac, after merging into main: `tests/test_quiet_server.py` 38 passed; `check-rules` exit 0. No co-author lines.

## Open

- Criterion 7, Safari on the Mac at http://localhost:8770 with a plugin's button clicked: the owner's check.
- The full suite on Windows, after the owner's two-computer test.

The item stays at qa until both are done.

## Decision

Accepted.
