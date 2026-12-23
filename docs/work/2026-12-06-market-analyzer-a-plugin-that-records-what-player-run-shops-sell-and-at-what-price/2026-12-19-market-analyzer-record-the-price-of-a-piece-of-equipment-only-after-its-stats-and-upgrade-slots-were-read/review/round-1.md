---
verdict: accepted
judges: 4
---

# Review round 1

23 December 2026, after the merge of ca14bc0e. Written by the orchestrating session from the reviews that the implement rounds record; their reports themselves were not kept in the item.

## Who reviewed

| What | Where it stands | Result |
|---|---|---|
| The reader's half, part 1 | `implement/round-1.md` | Read in full by the orchestrator, who had not written it: nothing to fix |
| The price groups on the game | `implement/round-2.md`, "After the code review" | Findings settled there |
| The web page, and both parts joined | `implement/round-4.md`, "The review's points" | Findings settled there |
| What the percent compares with, and the group's name in the own shop | The review of 2026-12-22-market-analyzer-two-market-values-sold-and-listed-in-place-of-one | DONE |

## Acceptance criteria

- **1 to 10: met,** by `tests/test_market_groups.py`, which names each by its number. Criterion 6 got its last sentence, the name beside a listed value, with 3d8ccfa8.
- **11 and 12: met,** by `tests/test_market_page_groups.py`.

## Runs of the full tests, on dbf7829a

- **Mac:** 12,190 passed, 156 skipped; the timing tests, 141 passed, 2 skipped.
- **Windows:** 11,850 passed, 480 skipped; the timing tests, 139 passed, 5 skipped.

## Open with the owner

Whether Accuracy on gloves and Evasion on shoes count for the price. Built without, by the owner's list.

**Capability** `plugins/market-analyzer`: it says that equipment is compared by its stats.
