# Implement round 1

Written on 23 December 2026, after the merge, from the commit, the item's comment and the kept logs. Branch `curly-apostrophe-items`, one commit (63ad4645), merged into `main` with ca14bc0e. It answers no rejection.

## What was done

- A player's shop, an NPC's shop and a description's name read the five names with a curly apostrophe. The wider apostrophe is tried only where the usual letters read nothing.
- **Gain messages are not mended.** They still take the straight one's width, and how the game draws the curly one there has not been seen.
- Nothing under `leafpeek/platform/` and no dependency changed.

## Tests

- Three new tests, over the five names and four other texts, and the real row from the owner's report. The commit does not say whether they were seen failing first.
- **Full tests on the Mac,** 87bccb84, which holds this change: 12,201 passed, 156 skipped; the timing tests, 141 passed, 2 skipped.
- **On Windows:** the handoff of 23 December says that 87bccb84 ran clean in full there.

## Not checked

- The Mac's own picture of such a name, and a gain of such an item.
- No trace was found of a review by somebody who did not write the code.

## What the plan or spec got wrong

Nothing is recorded. Both were written afterwards. Of the request's two guesses at the cause, the first was near: the letter was not known, but only by its width.

## Records

No capability or term changes. `docs/design.md` and a release note.
