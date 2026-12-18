# Plan: LeafPeek 0.1.0

Built in the worktree `.claude/worktrees/version`, on branch `version-0.1.0`, from main 1bcc831e.

## Steps

1. **The test first.** New `tests/test_version.py` (spec D2). Done when it has been seen to fail on the old files.
2. **The number.** `leafpeek/__init__.py` says 0.1.0; `pyproject.toml` takes it from there (D1). The example log line in
   `docs/plugins.md` shows the new number.
3. **The notes.** New `docs/release-notes/v0.1.0.md` (D3). Check each claim against the README, `docs/compatibility.md` and the
   capability records. Delete the 23 waiting notes, and list where each went for the implement round.
4. **The README**: the version line, a link to the notes, and one sentence in "Install" saying that the steps get the newest code.
5. **`CONTRIBUTING.md`**: "Making a version" (D4, D5), and "Reporting problems" asks for the version.

Steps 2 to 5 are one commit, since the test passes only once the number, the notes and the README agree.

## Verification

- Change each place alone and see the test fail (criterion 3).
- Clone the branch into a temporary folder. Build the package there, and once more with a line in `leafpeek/__init__.py`
  that makes importing it fail (criteria 1 and 2). Nothing is then left behind in the worktree.
- Follow the README's Mac install steps in that clone and run `leafpeek --version`.
- Check that each link in the notes names a file and a heading that exist (criterion 5).
- Run the test files that mention the version, release notes, `pyproject.toml` or the README, then check-rules and
  `tcw validate`. The whole suite runs after the review.

## Documentation Sync

| Document | Change |
|---|---|
| `README.md` [Public-API] | Step 4. |
| `CONTRIBUTING.md` [Development-Workflow] | Step 5. |
| `docs/plugins.md` | Only the number in the example log line. |
| `docs/design.md` [Design-Decision] | None: section 1.3 already says "unstable, version 0.x", and stays true. |
| `AGENTS.md` [Agent-Rules] | None: it already sends agents to `CONTRIBUTING.md`. |
| `docs/release-notes/upcoming/` [User-Visible] | No note of its own: the version's notes are this item's result. Its README still agrees. |
| The others | None: no command, interface, reader or supported system changes. |
