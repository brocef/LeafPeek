---
verdict: accepted
judges: 1
---

# Review round 1

The orchestrator, who did not build it, read the whole difference of implement round 1 (`e50ea580`).

- The change is one rule in `Gains.on_observation`, as the spec's D1 says. With the orchestrator's own script, a picture sent eight
  more times counts each message once in all 16 cases; before, several counted 10 instead of 2.
- **Build instruction 1, measured by the builder:** in the 240 kept browser pictures and 905 recorded ones, no two different pictures
  in a row read as exactly equal lines, and the totals did not change (EXP 5,550, mesos 3,966 in 76 messages, 41 items).
- **The changed test** (`test_the_same_messages_again_are_told_again`) keeps its purpose. Its made lines had exactly equal strengths in
  every picture, which the real pictures never showed; they now vary a little, and a comment says why.
- **Mac, whole suite on main (`841dd09b`), with the picture rate item:** 4,903 passed, 115 skipped, 0 failed; check-rules exit 0; tcw
  validate clean.

## Open

- The owner's QA: in everyday play, the tracker never counts more than was picked up.
- The whole suite on Windows when the owner stops playing.

## Decision

Accepted.
