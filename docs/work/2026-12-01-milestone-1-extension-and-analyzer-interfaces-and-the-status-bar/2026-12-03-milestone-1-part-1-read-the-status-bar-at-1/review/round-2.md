---
verdict: rejected
judges: 2
---

# Review round 2: read the status bar at 1×

**Who reviewed:** a separate read-only agent, together with milestone 2 part 1. It recommended `rejected`. The session that wrote the change
reproduced both findings with failing tests and accepts them.

Criteria 1 to 5 and 7 hold, and 6 holds on the recording. Round 1's findings 1, 3, 4 and 6 are fixed. 208,040 random covers on made-up names gave
no wrong name.

## Belongs to this change

1. **Blocks:** a check that answers with an array, or a panel without a name, still stops all reading. Only a faulty extension can cause it.
2. A name of identical letters followed by a stray mark takes over half a second to refuse.
