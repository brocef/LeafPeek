# Request: tests run in a Git worktree must test that worktree's code

## What and why

The project's rule for the implement stage says to do each change in a Git worktree under `.claude/worktrees/`. But all
worktrees share one virtual environment, `.venv/`, and LeafPeek is installed there as an editable install that points at
the main working tree. So `.venv/bin/pytest` run inside a worktree imports the main tree's `leafpeek` package, not the
worktree's. A code change made in a worktree is then tested against the unchanged code, and its tests can pass without the
new code ever running.

This was found on 2026-12-15 by a full test run in a worktree: three tests failed (the two check-rules tests in
`tests/test_rules.py`, and `tests/test_windows_fonts.py::test_every_template_file_is_packaged`), each because the tests'
own files came from the worktree while `leafpeek` came from the main tree.

The orchestrator asks for:

- tests run inside any worktree import that worktree's own code, with as little setup as possible;
- programs the tests start (`python -m leafpeek`, the `leafpeek` command, host processes, plugins) use that code too;
- a guard: the test run stops at the start, with a plain message, if `leafpeek` was imported from outside the tree being
  tested, so this can never happen silently again;
- the implement-stage rule in `.tcw/tcw-config.yaml`, and CONTRIBUTING.md or AGENTS.md, say how to run tests in a worktree
  if anything beyond the plain command is needed.

## Product changes

None. This changes only how the project's own tests run; players and plugin authors see nothing different.

## Out of scope

- Changing how LeafPeek is installed for players.
- Removing old worktrees or branches left by earlier work.
- Making the tests run in folders that are not a copy of this repository.

## Constraints

- One shared `.venv/` is used by the owner and by every agent; any fix must not break the main tree's test run.
- The tests must still run on Windows (`.venv\Scripts\pytest`).
- `tests/test_conftest.py` copies `tests/conftest.py` into temporary folders for its inner test runs; whatever is added must
  not break those runs.
- This item is done in the main working tree, not a worktree, because it is the fix for worktree testing.

## References

- The item's comment of 2026-12-15 (`tcw work show`): the evidence and the three failing tests.
- `.tcw/tcw-config.yaml`, `work.stages.implement.prompt`: the rule that sends all implementation work to worktrees.
- `.venv/lib/python*/site-packages/__editable___leafpeek_0_0_1_finder.py`: the editable install that points at the main
  tree.
- Further reference material: asked; none provided beyond the orchestrator's brief.
