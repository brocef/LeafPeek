---
verdict: accepted
judges: 2
decided-by: Brian Cefali (standing rule, 2026-12-13)
---

# QA round 1

Accepted for the owner under their standing rule: LeafPeek reads the same as before, only faster, and no feature is added. The results are in review round 1.

- **QA plan, steps 1 to 3: not run by hand.** The tests and the comparisons of both implement rounds found the same values as before, but for the 10 reasons in the browser that criterion 1 excepts.
- **One goal was missed,** as review round 1 says: a player shop without the inventory open got 43% faster at the 95th percentile, not 50%.
- **Two findings of the late review** were mended after round 2 of implement, with 6423a4b9, and are in `main`.
