---
verdict: accepted
judges: 2
---

# Review round 1

23 December 2026. The orchestrating session wrote this round.

## Who reviewed

| What | By | Result |
|---|---|---|
| The first build, 58486b7a | A code reviewer that did not write it | Five findings. Four were mended in round 2; the fourth, cards that move for one stray picture, was only described |
| The mends, e075a36b | Another code reviewer, with 6,000 made-up deaths at each pace | One defect: at 1 picture a second a death could be lost. No other in the mends |
| The mend of that | The orchestrating session made it, with two tests seen failing without it | It is the change the reviewer proposed. The reviewer asked for no further round |

## Acceptance criteria

- **1 to 7 and 9 to 11** are held by `tests/test_picture_rate.py`, which passes on both computers.
- **8,** deaths told as before at 2, 4 and 5 a second: met. The second reviewer found no difference in 6,000 made-up deaths at each of these paces. The last mend touches only pictures that come more than 1 second apart.

## Runs of the tests

At 721d7418, which is what was merged:

| Where | Parallel part | Timing tests |
|---|---|---|
| Mac | 12,332 passed, 156 skipped | 141 passed, 2 skipped |
| Windows | 11,992 passed, 480 skipped | 139 passed, 5 skipped |

## Known limits

- At 1 picture a second, a death with its revival inside about 3 seconds can be missed (design 8.3).
- Where pictures come more than 1.25 seconds apart, as in a hidden browser tab, one picture without the shop can end a long visit. The item for the reader in the browser settles it.
- The browser's reader does not use the number yet.
