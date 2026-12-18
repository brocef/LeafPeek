---
verdict: accepted
judges: 2
---

# Review round 1

An adversarial code reviewer read implement round 1 (HEAD `1fa73cf9`); the orchestrator checked implement round 2 (`8f863cd3`).

- **Adversarial code reviewer: no defect in the code; one wording correction.** All criteria met, apart from what only QA can show.
  No wrong name on the 213 usable item pictures put through the browser simulation, also darkened, lightened and under a band. Of 12
  rules taken out one at a time in a copy, each made a test fail. 20 to 21 ms more for a picture with 30 filled slots (limit 30).
- **The wording, done in implement round 2:** `covered` False was said to mean an item LeafPeek does not know. A known item can also
  stay unnamed in plain view, under a cooldown or when it looks too much like another.
- **Mac, after merging into main (`f9f00f80`):** the eleven affected test files: 692 passed; check-rules exit 0; tcw validate clean.
  Before the merge, the whole suite on `241b9cc7`: 4,715 passed, 112 skipped.

## Filed separately

- "Name an item under a cooldown in a browser's pictures": older than this change.

## Open

- The owner's QA: the real game through Chrome on Windows.
- The whole suite on main once the gain-messages item is merged too, and on Windows when the owner stops playing.

## Decision

Accepted.
