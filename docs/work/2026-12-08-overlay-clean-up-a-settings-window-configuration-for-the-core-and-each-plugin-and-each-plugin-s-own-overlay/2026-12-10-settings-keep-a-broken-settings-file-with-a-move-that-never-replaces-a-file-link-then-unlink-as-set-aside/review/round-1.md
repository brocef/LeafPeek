---
verdict: accepted
judges: 1
---

# Review, round 1

Reviewed by the orchestrator. One loop changed, so a separate reviewer was not spawned.

- `_refresh` builds each `.broken-<stamp>[-n].yaml` name as before, and moves the file with `_move`
  (link, then unlink), which never replaces a file.
- A name taken before or during the move tries the next number. Any other OSError gives today's message, and the
  file is not written.
- `number` rises on every pass, so the loop cannot repeat a name.
- No `rename` is left in settings.py.
- The three tests failed before the change. In the "appears before the move" test, the old rename wrote over the file
  made in between.
- tests/test_settings.py and test_host_settings.py: 161 passed. The implementer's full suite, with only this item in
  the tree: 1818 passed, 4 skipped. check-rules exit 0; `tcw validate` clean.

Findings: none.
