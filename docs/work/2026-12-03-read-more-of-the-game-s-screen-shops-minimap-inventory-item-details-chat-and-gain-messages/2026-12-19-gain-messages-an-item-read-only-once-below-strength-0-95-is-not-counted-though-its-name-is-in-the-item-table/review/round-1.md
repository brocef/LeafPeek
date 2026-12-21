---
verdict: accepted
judges: 1
decided-by: "orchestrator, 2026-12-19 (autonomous run)"
---
# Review round 1

## How it was checked

- **Who reviewed.** The orchestrator, who did not write it, read the code and the documents. No second reviewer.
- **What was looked for.** Whether a wrong item can now be counted at its first reading, whether right lines are refused, and whether EXP and mesos stay the same.
- **Tests.** One full suite on the Mac on 91970e37, with main merged in: 6548 passed, 117 skipped. `check-rules` exit 0, `tcw validate` 0 errors.

## Findings

- **One of the 27 new items is a repeat** ("Lupin's Banana"), as the implementer reported. Accepted: 26 items that were lost are now counted. The cause is older, counts EXP twice too, and has an item of its own.
- **The cost is close to the limit of 5 %:** 4.5 % and 4.3 % more in two measurements, and 9.6 % in an earlier one on a busy computer. Accepted: it is about 0.2 ms, and only in pictures with an item message.

## Acceptance criteria

Met, with one correction: of the 153 items told, 152 are messages of their own.

## Autonomous decisions

- **A known name counts at its first reading, after three checks** (option E). Not taken: believing it without checks, with the shadow check alone, or from a lower strength. Each lets names through that lost
  their beginning.
- **A name that was put right is not checked again for lit letters,** only its count. Confirmed: it was the only known name that fitted, and the same light would have refused it.
- **Filed:** messages that are told twice.
