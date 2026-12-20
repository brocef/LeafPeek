---
verdict: accepted
judges: 1
decided-by: "orchestrator, 2026-12-19 (autonomous run)"
---
# Review round 1

## How it was checked

- **The orchestrator,** who did not write it, read the spec and all of the code and tests. No second reviewer.
- **Full test suite** on the Mac at 438b35c3, with main and both branches (eight-three, type-words) merged in: 6749 passed, 117 skipped, exit code 0.
- Nothing under `leafpeek/platform/` and no dependency changed.

## Findings

None to fix. **Accepted:** one wrong number stayed in 24,000 fresh made lines (39 read as 33), and its cause was not looked into. None of the 495 real pictures from Chrome on Windows shows a message, so the rule was never
tried on a real browser picture. The time, 1.12 times as long for six messages, was taken on a computer that was not quiet.

## Acceptance criteria

All met, by the builder's figures with the built code: the 60 made cases are not read, all 5,201 recorded readings are the same, the 85 is no longer read as 35, 82 wrong numbers became 1 in fresh made lines, and 0.11 % of the
right exact ones are lost (at most 0.3 % allowed).

## Autonomous decisions

- **The line is refused, and no other digit is chosen:** choosing gave back few lines and left more wrong ones.
- **The rule holds for LeafPeek's own capture too,** since the fault was found there as well (8 of 72,000 made lines).
