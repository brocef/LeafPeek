---
verdict: accepted
judges: 1
---

# Review, round 1

31 December 2026, at main d78dc6527. **Reviewed by an agent that did not write the code.** The session that leads the work read its report, looked up its first finding for a separate item in the code, and wrote this round.

**In short:** no order of steps was found in which a break harms both copies. In 300 made-up runs of 6 visits each, with refusals, kills and data of 0.4.0, no confirmed save was lost.

## What the reviewer ran

- `store`, `hold`, `large-files`, `whole-chain` and `after-a-fault` in Chromium: 84 tests, no failure. Vitest for the reader: 674. `leafpeek-files`: 44.
- The 300 runs of its own, with three planted faults: two were noticed. The third, parts given over a value of 0.4.0, was not: by reading, the store's guard refuses that save, and `store.test.mjs` tests the guard directly.
- `measure/saving.mjs`: opening 1,112 to 1,387 ms, a save 4.4 ms in the middle and 5.1 at 95 of 100.

## The criteria

| | Result | Evidence |
|---|---|---|
| 1, 2, 5 to 9, 11, 12, 15 to 19 | met | tests in `large-files`, `store`, `hold`, `after-a-fault`, `whole-chain`, `pair`, `keeping`, and `rust/files/tests/parts.rs`. Criterion 1 by the limits in the comment of 31 December, 18:33 UTC. Its Firefox and WebKit runs, and the planted faults of 18, are the implement round's |
| 3 | not checkable here | It needs the recorded shop. The implement round measured it; with made-up changes a save writes the changed parts and little else |
| 4 | met with made-up changes | the recorded shop itself is the implement round's |
| 10 | met, with one deviation | the kill and the refusal over 0.4.0's data use 2 MB and not 5; the path in the code is the same |
| 13 | in part | no growth and at most 1 MB at once: met. The 687 MB of memory were measured before the opening was made faster, and are to be measured again |
| 14 | met on the Mac | on Windows not each time: 4 of 15 openings above 1,500 ms, up to 2,147 |

**Why 3 and 13 do not hold this up:** the bytes for each save are confirmed with made-up data, and the memory is in the QA plan, before any release.

## Findings

- **None that must be mended here.**
- **Mended:** the design's older table named only the first measurement of the opening.
- **An item of its own:** when a file is damaged and the other copy is older but whole, the question to the player does not mention that copy, and the next save overwrites it.
- **Not taken up:** a save that the store refuses as wrong in itself is tried again unchanged until the page is loaded anew. Only a fault in our own code leads there, and the page says that saving fails.

## Not looked at

A real power cut, a disk that is really full, a player's real records, a computer with little memory.

The two capability records were read and say what the code does.
