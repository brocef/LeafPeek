# Implement round 1

Branch `minimap-title`, worktree `.claude/worktrees/minimap-title`, with origin/main (7c28e467) merged in.

## What was done

Only `docs/design.md` changed, outside this item's folder.

1. **6.4**: the listing of `Reader` is what leafpeek/extend.py has. "Readers that run only when needed" became "Every reader runs on every pass",
   with the measured cost.
2. **6.1**: every reader runs on the engine's thread on every pass; a worker for slow readers or analyzers is called not built. The claim that each
   pass's time is recorded is gone, since nothing records it.
3. **6.2, last sentence**: readers see the interface at its normal size and are not given the display mode.
4. **6.7**: one reference to 6.1 removed. **15**: `loop.py` no longer names slow work.
5. **12.6**: "What exists now" brought up to date, the example rewritten with what exists, the worker processes called planned and not built, and what
   an extension receives corrected.
6. **History**: a dated paragraph at the end.
7. docs/plugins.md, README.md, CONTRIBUTING.md, examples/ and guides/ were searched. None names these settings, so none changed.

## Checks

- The search of criterion 2 finds nothing in docs/design.md, and the search of criterion 5 finds nothing in the other documents.
- The example of 12.6, taken from the document and run with made-up pictures, gave `not_open` with no bar, the one buff drawn, and `covered`.
- `tcw validate`: 0 errors, 0 warnings.
- **No test was run.** No test reads the design's text; `tests/test_web_library.py` only names the document in a comment.

## What the spec or plan got wrong

- The spec's first version proposed one paragraph and left the same settings standing in 6.1, 6.2 and 12.6.
- The plan held.

## Records

No capability or taxonomy term changed, as `capabilities.yaml` declares.

## Autonomous decisions

- **No check for change was built** (by the orchestrator): it would save at most about 0.6% of one processor core in usual play.
- **Keeping the letters by their ink was left out** (by the orchestrator), for the same reason.
- **The example of 12.6 was rewritten** instead of being marked not built, so that it can be followed today.
- **No release note**, since nothing changes for a player or a plugin author.

## Found and left as it was

These parts of the design are not built either, and mostly do not say so: the display mode finder (6.2), `movable`, `anchors` and the arguments of
`locate` in the panel's listing, with remembering a panel's place (6.3), the group check's listing, whose method is `agrees` in the code (6.6), other
analyzers (6.7), templates drawn at the display mode (10), adding and removing extensions while running (12.6), and several files of the package layout (15).

## Left for the orchestrator

- The QA plan comment is not posted.
