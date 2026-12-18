# Implement round 1

Branch `web-host-fixes`, worktree `.claude/worktrees/web-host-fixes`, made from main at 643ae761. Merging is left to whoever moves
the item on.

## What was done

1. The tests, seen failing without the change: four in Python (no `unsaved`), three on the Settings page ("Saved" where "Not saved;
   see the notices." is asked) and the view reader's.
2. `leafpeek/host/settings.py`: `File.unsaved`. `leafpeek/host/host.py`: the view's `unsaved`.
3. `web/library/src/read/view.ts` reads it, and `web/library/src/pages/Settings.tsx` uses it.
4. `npm test`, then `npm run build:app`; the built app is committed.
5. `docs/displays.md`, the capability `host/settings`, and the release note.

## Test result

- `npm test`: 408 passed in the library, 6 in the local app; the type and import checks passed.
- `test_settings.py`, `test_host_settings.py`, `test_host.py`, `test_host_process.py`, `test_web_page.py` and `test_built_app.py`: 379
  passed. The full suite runs once for the whole branch; its result is in the report to the orchestrator.

## What the plan or spec got wrong

Nothing found. Two existing tests that list every key of a view had to name the new one (`tests/test_host.py`,
`web/library/test/view.test.ts`).

## Records changed

`leafpeek.capabilities/host/settings`. No rejection to answer.

## For whoever works on the web code in a worktree

`node_modules` there was copied from another worktree whose packages match `package-lock.json`; nothing was installed.
