# Implement, round 1

Branch `faster-3`, in the worktree `.claude/worktrees/agent-a54de59cc78de9121`, commit f4f77f1a. Not merged.

## What was done

1. `_phrase` asks all 21 layouts at once (`_brighter`), and today's check decides on those left.
2. `_item` asks its last bracket before it works out the line's ink.

## Measured

The reader alone, processor time in ms a picture, the middle of 6 rounds (least to most), old and new by turns:

| Pictures | Before | After |
|---|---|---|
| Grinding, 1366 x 768 | 2.03 (2.01-2.42) | 1.53 (1.52-1.58) |
| Grinding, many gains | 2.35 (2.28-2.79) | 1.58 (1.55-1.67) |

That is a quarter (24.6 %) and a third (33 %) less. The spec asked for at least a quarter, so the first is a hair under it.

## The same answers

10,731 stored pictures, compared with the other changes of the item `2026-12-25-faster-third-round-...`: no value differs, the lines' strengths included.

## Tests

- The full suite with all changes of the branch: 15,381 passed, 241 skipped; the timing tests: 141 passed, 4 skipped.
- The new test fails when the limit for leaving out a layout is raised (1 failed, 413 passed) and when it is today's limit less 1 in `_phrase`'s own check (1 failed, 413 passed).

## What the plan and the spec got wrong

Nothing in the design. The gain of the first shortcut and the second were not measured apart.

## Records

`docs/design.md` (6.2). No taxonomy term or capability changed. The release note is the other item's.
