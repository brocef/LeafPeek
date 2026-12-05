# Plan: rename the project from MapleSyrup to LeafPeek

Before step 1: suite result recorded (575 passed, 4 skipped, run for commit 82c550d).

1. **Rename the work items with the old name in their folder names** with `tcw work rename`:
   `2026-12-04-shut-maplesyrup-down-with-a-button-on-the-game` → `…-shut-leafpeek-down-…`,
   `2026-12-05-a-server-package-that-serves-maplesyrup-…` → `…-serves-leafpeek-…`, and its part
   `…-the-rest-of-the-msy-server-…` → `…-the-rest-of-the-leafpeek-server-…`. Done when `tcw validate` reports 0
   errors.
2. **Move the package**: `git mv maplesyrup leafpeek`; delete `maplesyrup.egg-info`.
3. **Replace the text** in every tracked text file except this item's folder, in the spec's order (criterion 1).
   Read the diff of `docs/work/…server…/spec/spec.md:3` and of the three renamed slugs by hand.
4. **Reinstall**: `.venv/bin/pip install -e .`; remove the old console script if pip leaves it. Done when criteria
   2 and 3 hold.
5. **Run the checks**: criteria 4, 6 and 7.
6. **Move the data folder**: `mv ~/MapleSyrupData ~/LeafPeekData` (criterion 5).
7. **Commit** the rename.
8. **Squash** (owner's leave in chat, 2026-12-05): `git branch before-leafpeek`, then a single root commit with the
   rename commit's tree, and main moved to it (criterion 8). No push.

## Documentation Sync

`tcw work docs` names no entries and CLAUDE.md has no Documentation Sync section. The documents that name the
project (README, CLAUDE.md, `docs/*.md`, taxonomy, capabilities) are covered by step 3. The project's memory notes
for Claude, outside the repository, are updated by hand after step 3.

## Verification

- Hands-on: `leafpeek --help`, `leafpeek doctor` (no game needed to see it start), and `leafpeek read` on a recording
  from `~/LeafPeekData`.
- Not checkable here: the GitHub and folder renames, which the owner does.
