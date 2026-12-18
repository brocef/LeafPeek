# Implement round 2

Branch `web-host-fixes`, worktree `.claude/worktrees/web-host-fixes`. Merging is left to whoever moves the item on.

## The finding

The field's status was set once, when the view first held the sent value. It then went stale in both directions: "Not saved" stayed
after a later write of the same file worked, and "Saved" stayed after a later view named the value as unsaved.

## What was done

1. `web/library/src/pages/Settings.tsx`: once a view has held the sent value, the field's words come from the newest view each time it
   is drawn. The other statuses are kept as they were.
2. When the value is changed another way, the field keeps its status, which is then about the new value shown. A text field that has
   the focus still shows its old text; it says nothing until it shows the value again.
3. `npm test`, then `npm run build:app`; the built app is committed.
4. The spec: the non-goal that kept the status as it was is gone, and the design, criteria 5 to 7 and the QA plan say the new
   behaviour. The release note and the capability `host/settings` were still true and did not change.

## Test result

- Five new tests in `web/library/test/pages/settings.test.tsx`. Four were seen failing without the change. The fifth, that the other
  statuses do not change, passes without it; it was seen failing with the page changed to let every status follow the view.
- `npm test`: 414 passed in the library, 6 in the local app; the type and import checks passed.
- `test_browser_check.py`, `test_browser_share.py`, `test_built_app.py`, `test_web_page.py`, `test_host_settings.py` and
  `test_os_boundary.py`, run together: 314 passed. `check-rules`: no forbidden names.
- The full Python suite was not run in this round. The orchestrator runs it on the merged result.

## What the plan or spec got wrong

The spec left a status that goes stale as a non-goal. That let the page say something false.

## Records changed

None. No rejection to answer: the finding came from the orchestrator, before any review round was written.
