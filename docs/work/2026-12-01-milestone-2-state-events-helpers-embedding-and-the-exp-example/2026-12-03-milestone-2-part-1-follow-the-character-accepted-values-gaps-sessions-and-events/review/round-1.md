---
verdict: rejected
judges: 1
---

# Review round 1: follow the character

**Who reviewed:** a separate read-only agent that did not write the change. It recommended `rejected`. The session that wrote the change
reproduced all seven findings with failing tests and accepts them.

Checks run by the reviewer: 161 passed, 4 skipped; `check-rules` clean; `tcw validate` 0 errors.

Criteria 1, 2, 3, 5, 7, 8 and 9 are met. **4 is not met** (finding 2), and **6 is not met** (findings 1, 5 and 6). 10 rests on the live run in the
implement round.

## Belongs to this change

1. The 30-second wait for the name also ran while the status bar was hidden, so another character's values could enter the old session.
2. A reading that was thrown away ended the gap, so the next change did not say it crossed one.
3. A value that is an array stopped every event after it.
4. Programs and rules could change the accepted values.
5. With no name read yet, HP and MP (which cannot tell) ended a session before the level and EXP were visible.
6. Two wrong names read in turn kept an identity check going for ever.
7. Extensions' groups were announced before the built-in name and job. Gaps' start and end are not recorded.

## Needs a separate change

- Switching characters in under 10 seconds when a name is unreadable and the new level is higher: no check starts.
- With an unreadable name, one misread lower level silences every value for 30 seconds.
