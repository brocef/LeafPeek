---
verdict: rejected
judges: 3
---

# Review round 3: follow the character

**Who reviewed:** a separate read-only agent, as the quick review the project owner asked for. The session that wrote the change reproduced both findings with
failing tests and accepts them. Both came in with commit 2788c78.

## Belongs to this change

1. After one misread name, if the name then stays unreadable for 30 seconds, the same character's session ends.
2. An out-of-date answer about level and EXP can put another character into a session whose name was never read.

## No defect

No realistic identity check that never ends was found, and the other ordinary cases hold.
