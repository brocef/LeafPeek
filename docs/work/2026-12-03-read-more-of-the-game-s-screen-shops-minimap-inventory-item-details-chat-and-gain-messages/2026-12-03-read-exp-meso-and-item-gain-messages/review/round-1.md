---
verdict: rejected
judges: 1
---

# Review round 1: gain messages

**Who reviewed:** a separate read-only agent that did not write the code, on 3f38ee6..10ccb59. Every finding was checked against the code and the recordings.

## Acceptance criteria

1, 2, 4 and 5 are met. **3 is not met:** a message can be told twice.

## Findings

1. **Accepted, fix now.** A late or missing picture makes `gains` tell a message twice. Reproduced: leaving out one picture of `gains-bright-2` gave too much EXP in 7 of 359 cases.
2. **Accepted, fix now.** During an identity check the last lines are compared with themselves, which counts as the second reading of an item's name.
3. **Accepted as a limit.** Below 4 pictures a second, readable messages are missed when many come quickly.
4. **Accepted as a limit.** After the status bar was away for over 10 s and the name cannot be read, messages are missed until it is (design 7.4).

## What implement must do

Findings 1 and 2, each with a test.
