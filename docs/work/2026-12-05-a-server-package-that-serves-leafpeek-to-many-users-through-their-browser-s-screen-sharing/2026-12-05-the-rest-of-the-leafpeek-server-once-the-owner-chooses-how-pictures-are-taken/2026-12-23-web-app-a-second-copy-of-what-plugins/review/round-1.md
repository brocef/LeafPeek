---
verdict: accepted
judges: 1
---

# Review round 1

Codex had reached its limit, so a second reviewer agent took its place, as the owner allowed on 23 December 2026.

| Reviewer | What it read | Result |
|---|---|---|
| The orchestrator | Every change up to 975ab7bb | Right after the mends below |
| A reviewer agent, new to it | de4c83c1 to c9cd3407 | Three findings before the merge, some that can wait |
| Another one, for the join with "Use it here" | 4d95c42e | Nothing that blocks; one finding, mended before the merge |

## Mended after the review

- **The page's mark was read too early.** What an old page deleted while the reader loaded came back. The reader asks for the mark now when it finds the first copy empty.
- **No test had real damage while the deleting rule was active.** All kills run with the mark gone now.
- **The empty save of a deletion could be too low** when a copy did not answer.
- **The order of a deletion:** a full second copy first, then the small database, then a full first copy. Each wrong order makes a test fail.
- **What somebody deletes while a reader loads it** is not put back, nor marked as kept again (found by the review of the join).

## Tests

- **Killed browsers on the Mac, at 975ab7bb:** two times 900. A copy was dropped 98 times, and no confirmed save was lost. In the second run the small database was gone in each of the 30 drops of the first copy.
- **Edge on Windows:** 100 kills, nothing lost. Edge dropped no copy, so this says nothing about a damaged one there.
- **The whole suite,** with "Use it here": in review round 1 of the item on two tabs.

## Known and left

In the spec under "known": a rollback behind this version after a damage, a first copy that refused saves while an old tab goes on, an old page that is closed in the middle of its deletion, and the size shown after an old tab's save.

Merged into `main` on 23 December 2026, 5672c1ca. Online at the official site since 23 December 2026, 23:29 EST (a1cd146f).
