## What happens

On Windows, a program started with `CREATE_BREAKAWAY_FROM_JOB` (so it is outside its parent's group) is still ended with
that group when the group ends within a few milliseconds of the program's start.

## Why it matters

A plugin that starts a program meant to outlive it, and then crashes at once, may take that program down with it.

## What is asked

Confirm the timing on Windows, decide whether LeafPeek should wait until the program has left the group before going on,
and fix or document it.

## Where it came from

Found by the Windows agent during the test speed-up item's step 6f (implement round 1, branch `test-speed`, 2026-12-17).
