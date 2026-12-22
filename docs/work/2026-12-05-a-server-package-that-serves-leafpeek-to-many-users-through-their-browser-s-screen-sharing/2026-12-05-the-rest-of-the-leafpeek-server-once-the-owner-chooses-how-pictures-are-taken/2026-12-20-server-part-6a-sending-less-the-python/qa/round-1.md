---
verdict: accepted
judges: 6
---

# QA round 1

Accepted by the orchestrator: the QA plan holds nothing for the owner, since no player sees a change.

- **Steps 2 and 3**, sending less and a message that is lost, are covered by the automated tests of the host process with `--less`, on both computers. They were not done again by hand.
- **Step 1:** the second review compared `P` and `R` without `--less` with main, byte for byte. `leafpeek run` was not started by hand from this branch.
- **Step 4** was done in implement round 5: no reading differs, 3.57 megabits a second at worst.

**Not tried:** a real browser as the sender and a real upload, which belong to part 6b.
