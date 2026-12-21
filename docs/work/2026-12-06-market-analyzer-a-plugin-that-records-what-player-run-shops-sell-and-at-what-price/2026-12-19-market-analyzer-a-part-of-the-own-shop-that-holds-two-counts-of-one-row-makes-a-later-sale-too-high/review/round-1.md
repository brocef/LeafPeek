---
verdict: accepted
judges: 1
decided-by: "orchestrator, 2026-12-19 (autonomous run)"
---
# Review round 1

## How it was checked

- **The orchestrator,** who did not write it, read the spec, all of the code and the tests. No second reviewer.
- **Full test suite** on the Mac at f16aad55, with main and the scroll bar change merged in: 7327 passed, 150 skipped, exit code 0.
- Nothing under `leafpeek/platform/` and no dependency changed.

## Findings

None to fix. **Accepted:**

- In the sixth row in view a real sale is missed when the item has several stacks at that price. A stack taken out looks the same.
- 98 items too many are left in the harder made-up shops with equal stacks (176 before). They were not sorted one by one.
- In a list that is scrolled, a second stack with fewer left is listed only once the first is seen again.

## Acceptance criteria

All met, by the builder's figures. In the six kinds of made-up shops 38,725 of 55,830 sold items are recorded and 2 too many, against 31,936 and 87 before. Over the 1,890 real pictures every stored row is the same.

## Autonomous decisions

- **A row is known by its stock only falling, with a guard for the last place in view.** Without the guard more sales that did not happen were recorded than before.
- **A rule added while building is accepted:** a part counts no sale of an item of which it holds more rows than any one picture showed. So adding to a stack cannot make a sale too many.
- **Stored records and `main.py` stay as they are.** No made-up shop got a sale too many from an old record.
