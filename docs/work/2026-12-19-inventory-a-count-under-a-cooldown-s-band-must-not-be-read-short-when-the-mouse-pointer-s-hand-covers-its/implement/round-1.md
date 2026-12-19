# Implement round 1

On branch `browser-cooldown`, worktree `.claude/worktrees/browser-cooldown`, on top of the item of 2026-12-18 about a browser's pictures. Not
merged.

## What was done

- **Step 1.** Two tests in `tests/test_cooldown.py`: five places of the hand, and the cut-off last column. All six cases failed before the
  change (96 read as 9, 554 as 5, 2000 as 200).
- **Step 2.** `slots.count`: under a band the hand's mask counts too.
- **Step 3.** The same function: a digit cut off at the slot's edge, in a commit of its own.
- **Step 5.** One sentence in `docs/design.md`, and the release note.

## Results

- **The 76,290 places of the hand:** 588 wrong counts before, 0 after. The search had found the hand at all 588, so none is left over.
  Counts read rightly with the hand somewhere near fell from 8,451 to 7,692: in the other 759 places the hand reaches into the next digit's place.
- **Every recorded inventory window,** 628 different ones with 12,082 counts: nothing changed.
- **Counts drawn under a band with no hand,** on every known picture, rows 1 to 18: all 26,838 read before and after. With the slot cut off at 30
  pixels, all 23,004 that were right still are, and the 3,834 of 2000 read as 200 are no longer read.
- **Tests:** 655 passed: cooldown, inventory, items, learning, shops, browser, pointer and tasks. `check-rules` and `tcw validate` pass. The whole
  suite was not run; the orchestrator runs it.

## What the plan or spec got wrong

Nothing was found. The request did not know of the cut-off digit, which the work on a browser's pictures found.

## Records

None changed.

## Autonomous decisions

- **The cut-off digit was repaired here,** though the request is about the hand. It is the same wrong count from the same line, and can only take
  a count away. Its commit can be dropped without the other.

## Left

- The QA plan is at the end of the spec, to be posted by the orchestrator.
