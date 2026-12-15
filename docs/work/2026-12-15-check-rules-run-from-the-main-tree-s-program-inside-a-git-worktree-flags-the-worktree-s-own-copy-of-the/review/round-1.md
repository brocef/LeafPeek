---
verdict: accepted
judges: 1
---

# Review round 1

Reviewed by the orchestrating session, reading commit 6504c7c against its spec and plan.

- **Cause confirmed:** the checker skipped only the running program's own copy of `tools/rules.py` (`_THIS_FILE`), so the
  main `.venv`'s editable install flagged a worktree's copy (138 names).
- **Fix:** `_list_file` takes the outermost folder named `leafpeek` holding `__init__.py` among the scanned folder and its
  parents, and skips only its `tools/rules.py`. Folders below the scanned one are never taken as the package, so a plugin's
  scan skips nothing; the outermost wins, so a nested fake package is still checked.
- **Tests:** a copy of the tree in another folder passes; real uses in a new file, a `plugins/rules.py`, a moved copy of the
  list and a nested fake package are still caught; nothing is skipped outside a package. The builder broke the fix four ways
  and the tests failed each time.
- **Acceptance criterion 5**, checked after the merge: the main tree's `.venv/bin/leafpeek check-rules leafpeek/` exits 0
  inside the shared look's worktree, and on main.
