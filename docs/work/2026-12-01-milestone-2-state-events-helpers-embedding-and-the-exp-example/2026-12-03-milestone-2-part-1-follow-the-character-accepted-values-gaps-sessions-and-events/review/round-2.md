---
verdict: rejected
judges: 2
---

# Review round 2: follow the character

**Who reviewed:** a separate read-only agent, together with milestone 1 part 1. It recommended `rejected`. The session that wrote the change
reproduced the findings with failing tests and accepts them all.

Criteria 1 to 5, 8 and 9 hold. 6 and 7 hold except for findings 3 to 5. Round 1's findings 1, 2, 5, 6 and 7 are fixed.

## Belongs to this change

1. **Blocks:** rules that compare arrays still lose events. Only an extension with arrays can cause it.
2. **Blocks:** an event's lists are the state's own, so a program can change accepted values. Only an extension with lists can cause it.
3. A short interruption every 25 seconds keeps an identity check going for ever.
4. One unreadable frame at the end of the wait can end the session.
5. A different name first read in that frame can put two characters in one session.
