---
verdict: accepted
judges: 1
---

# Review, round 1

Reviewed by the orchestrator. The change is a rename with no change of behaviour, so a separate reviewer was not
spawned.

- The diff of leafpeek/host/settings.py changes only the function's name (`shown` to `written`, line 41) and its five
  calls (lines 92, 100 twice, 119 and 150). Its body and docstring are unchanged, and so is the setting called `shown`.
- A search of leafpeek/, tests/, docs/ (outside docs/work), examples/ and README.md finds no `settings.shown`,
  `declared.shown`, or import of `shown` from the settings module. The only `def shown(` left is
  leafpeek/host/logs.py:45, which keeps its name.
- In a git worktree at HEAD with only this item's patch applied (leafpeek imported from the worktree),
  test_settings.py, test_host_settings.py, test_host.py and test_settings_window.py gave 179 passed.
- The implementer's full run, in the shared tree, gave 1615 passed and 4 skipped.
- check-rules exit 0; `tcw validate` clean.
- The new test, test_a_value_is_written_as_the_player_would_write_it, failed with AttributeError before the rename.

Findings: none. The plan's step 1 heading says "four calls" where there are five calls on four lines; the text under
it is right. This is recorded in the implement round and is not worth an edit.
