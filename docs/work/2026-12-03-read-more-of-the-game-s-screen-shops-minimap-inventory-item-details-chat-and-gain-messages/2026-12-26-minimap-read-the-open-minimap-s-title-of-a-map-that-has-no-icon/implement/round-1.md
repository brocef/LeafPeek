# Implement round 1

The first round. Branch `minimap-title-without-icon`, worktree `.claude/worktrees/world-in-cash-shop`, from main at 3b51b9b1. The cut of the owner's capture came from the session on the Mac.

- **The plan's steps** were done as written: tests first (10 failed), then `_bare_border`, then a browser's pictures.
- **A browser's pictures:** the colour of the scene mixes into the white column when the picture starts a column off, by up to 66, so its brightness decides.
- **A fresh reviewer** found no wrong map in about 9,400 covered pictures, and no title lost or changed. Taken in from the review: the border is looked for right of the last dark edge only, which saves its time beside an icon, and a figure in a comment.
- **Compared:** 11,966 readings of 5,984 stored pictures, the game's and a browser's rules: the same as on main. No stored picture on Windows shows a map without an icon.

## Tests, run on Windows

- The whole suite at e0fe20c7, which is this branch at 4fe36435 joined with `description-name-ends`: 19,228 passed, 647 skipped; timing 150 passed, 5 skipped.
- After the review's change, at 73b92d92: the minimap's three test files, 328 passed, 49 skipped, and the comparison again.
- Records changed: the more-panels capability, the design's section on where the title begins, `docs/compatibility.md`, a release note.
