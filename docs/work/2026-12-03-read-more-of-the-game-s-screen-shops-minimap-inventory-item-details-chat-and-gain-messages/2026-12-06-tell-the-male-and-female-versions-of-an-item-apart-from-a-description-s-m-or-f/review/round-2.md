---
verdict: accepted
judges: 2
---

# Review round 2

**Who reviewed:** the Mac session, on implement round 2 (a93d8b0 and aa330e1).

Round 1's two reviews were both ACCEPT; its verdict was recorded as rejected only so that the adversarial reviewer's five
notes were fixed in a code round. Round 2 fixes each as asked: the "Blue Shark (M)" case (the only test that fails under the
mutation `item.of_gender(name[2]) or item.id`), the test that only the game's own tops, bottoms and overalls carry the digits
0 and 1 (read from each ID's own record, so the coming table refresh must re-check docs/game-data.md's claim), the capability
description, the comment on `Description.name`, and the Cash Shop rule stated as an assumption. The open Cash Shop question is
its own item. Full suite 3091 passed, 0 failed; check-rules exit 0; tcw validate 0 errors.

## Autonomous decisions

- Accepted without another external review: round 2 changes only tests, comments and documents, each checked against the
  reviewer's note it answers.
