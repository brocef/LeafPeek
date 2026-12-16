# Implement round 1

Branch `worktree-agent-ae77b125c4f28e034`, worktree .claude/worktrees/agent-ae77b125c4f28e034. Merging into main is left to
whoever moves the item on.

## What was done

1. **Failing test first.** tests/test_scroll_verdict.py: `_read_line` draws one description line and reads it with
   `descriptions._line`; `test_a_bow_s_knockback_chance_does_not_stop_its_verdict` checks criteria 1 to 4 on the
   table's War Bow. Before any code change it failed on criterion 1: `judge` returned
   `Unmatched(why="its stats don't match the item table")`. Criterion 4 (the drawn line reads as
   `("Knockback Chance", 20, 0)`) passed already: the reader does take the line for a stat.
2. **The fix.** leafpeek/plugins/market_analyzer/verdict.py: `LEFT_OUT = frozenset({"Knockback Chance"})`, and
   `judge` drops a stat in it when nothing was added to it, before any check. A knockback line with something added still
   gives NO_MATCH (criterion 3).
3. **The pointer back.** leafpeek/tools/tables.py: the comment above `NOT_STATS` says a left-out key whose line a
   description shows must be named in `verdict.LEFT_OUT`.
4. **Documentation Sync.** docs/release-notes/upcoming/2026-12-16-the-market-analyzer-may-judge-every-bow-no-match-because-bows-show-knockback-chance-and-the-equipment-table.md, under "Fixed". No other entry fires (as the plan says).

## Test result

Run just now in this worktree: `.venv/bin/pytest` (the main tree's, by full path): 4034 passed, 112 skipped, exit 0.
`leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors, 0 warnings.

## What the plan or spec got wrong

Nothing in the code disproved them. One thing stays an assumption, as the spec says: that the game writes exactly
"Knockback Chance: 20%" on a bow. No recording in the owner's data folder shows a bow's description; the QA plan asks the
owner to note the wording. Attack speed needed nothing (the reader keeps "Attack Speed" out of the stats); recovery is left
as it was, its wording unknown.

## Records changed

None: capabilities.yaml declares no changes, and no taxonomy term or capability record changed.

## Rejections answered

None; this is the first round.
