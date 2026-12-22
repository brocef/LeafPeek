# Implement round 1

Branch `overlay-tables`, worktree `.claude/worktrees/overlay-tables`, commit 4d884da3. No earlier rejection to answer; the item has no spec or plan.

The report is true: the column's width was counted from the button's text without its sides. It is now counted with them, and never less
than the least size to click. Where a table does not fit its card, the columns without a button give up room first.

The rule, the comparison with main, the tests and what was seen beside it are in the first round of
"2026-12-22-on-the-overlay-a-table-wider-than-its-card-draws-its-outside-the-card", built in the same commit. In 1,985 of its 20,000 tables a button was cut on main though the columns' texts fitted the card.

- **Tests for this item:** a button is whole beside short and long texts, with and without a tone, at text sizes 0.6 to 2.5 (32 cases, all
  failing before the change); a row with an `id` is drawn as before.
- **Results:** 886 passed, 1 skipped, 0 failed; timing tests 7 passed, 2 skipped, 0 failed.
- **What the request got wrong:** nothing.
- **Records:** none changes. A release note, and the line in `docs/plugins.md` shared with the other item.
