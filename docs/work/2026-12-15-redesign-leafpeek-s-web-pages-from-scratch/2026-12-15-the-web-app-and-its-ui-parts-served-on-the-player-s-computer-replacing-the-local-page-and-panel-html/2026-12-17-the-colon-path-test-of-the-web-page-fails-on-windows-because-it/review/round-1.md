---
verdict: accepted
judges: 1
---

# Review round 1

Reviewed on the Mac by the orchestrator, who did not write the code: branch `colon-path` at `13c65a72`.

- `a:b.js` is written where the system allows it and listed everywhere; `colon.js:stream` is written and listed everywhere. The
  assertions are unchanged.
- Mac: `tests/test_web_page.py` from the branch, 45 passed. With `or ":" in path` taken out of `_plain` in a throwaway copy, the
  test failed with `[200, 200, 404] == [404, 404, 404]`: on the Mac both colon names depend on the colon check.
- Windows (implement round 1): 45 passed; with the check taken out, `[404, 200, 404]`, the stream served, as the spec says.
- No product file changed; no co-author lines.

Accepted.
