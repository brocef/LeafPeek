# Implement round 1

Branch `web-host-fixes`, worktree `.claude/worktrees/web-host-fixes`, made from main at 643ae761. Merging is left to whoever moves
the item on.

## What was done

1. Three tests in `tests/test_debugger.py`. Without the Debugger's change the refused EXP was drawn "900 99.5%" in green, and "13/20" in
   green though one of its values was old. Without the host's change the message had no `picture_time`.
2. `leafpeek/plugin.py`: `State.picture_time`. `leafpeek/host/host.py`: `_step` sends it.
3. `leafpeek/plugins/debugger/main.py`: `_current`, used for the labels.
4. `docs/plugins.md`, `docs/design.md` (section 7.3) and the release note.

## Test result

`test_debugger.py`, `test_plugins.py`, `test_host.py`, `test_development.py` and `test_remembered_on_real_pictures.py`: 487 passed. The
full suite runs once for the whole branch; its result is in the report to the orchestrator. Not tried in the running game.

## What the plan or spec got wrong

The request says the time it needs was added by the web pages' item. That item added it to the engine only, so a plugin had to be given
it first, which adds one field to the plugin interface.

## Records changed

None. No rejection to answer.
