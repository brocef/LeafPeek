---
verdict: rejected
judges: 1
---

# Review, round 1

Separate read-only reviewer (adversarial-code-reviewer), on the uncommitted tree, which holds only this item's work.

## Checks

- Full suite: 1927 passed, 4 skipped. check-rules exit 0; `tcw validate` clean.
- The wheel, rebuilt from a copy: 233 `leafpeek/` files, nothing under `devtools/` or `tasks/`. The repository's
  egg-info is unchanged.

## What held up

- **Clips.**
  - A task recording, a moment recording and `--record` refuse each other both ways.
  - Every failure clears the queue, the task flag and the recording's name.
  - `close` finishes a task recording when LeafPeek stops.
  - The `seconds` limit always ends it.
  - `started` is always the writer's first act, and no answer is sent while Clips holds its lock.
- **The permission, development mode and packaging hold.**

## Findings

### Belongs to this change

1. **A result's number can be reused.** The docs (docs/recordings.md:92, design.md:1469, the spec) promise a number is
   never used again. But `next_name` (collecting.py:31-37) takes the highest present plus one. So deleting `t-2` makes
   the next result `t-2` again.
2. **A task recording that fails part way is kept and counted, which nothing documents.** The panel does not recount on
   `failed`, so it disagrees with itself until the next start. A failed recording can turn a task green.

### Also fixed in round 2, since each is small

- `capture_to` updates `_capturing` outside the lock.
- Turning the Development plugin off does not end a task recording.
- A shell that exports LEAFPEEK_DEVELOPMENT=1 changes how some tests build.

### Fixed by the orchestrator

The two work items the first tasks serve now name their tasks, as docs/recordings.md step 1 asks.
