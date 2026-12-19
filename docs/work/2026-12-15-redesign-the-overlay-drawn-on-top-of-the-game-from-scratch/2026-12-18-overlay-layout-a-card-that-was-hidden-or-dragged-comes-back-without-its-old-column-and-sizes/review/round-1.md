---
verdict: accepted
judges: 2
decided-by: "orchestrator, 2026-12-19 (autonomous run)"
---
# Review round 1

## How it was checked

- **An independent review** on the Windows computer, before round 2. Its findings are answered there.
- **The orchestrator** read the whole change, both overlay items together.
- **On Windows,** by the builder at c00180b9: 6,227 passed, 354 skipped, 1 failed. The failure is a test of the port check that main already had; it is dealt with on its own.
- **Full test suite** on the Mac at 4a9c6c1e, with main and the two branches told-twice and card-memory merged together: 6567 passed, 117 skipped, exit code 0.
- Nothing under `leafpeek/platform/` and no dependency changed.

## Findings

None to fix. **Accepted:** in made-up scenes with cards that come and go, a few scenes have more moves than before, while the total falls. Round 1 traces them.

## Acceptance criteria

All met. Criterion 6 in total, with the single scenes named in round 1.

## Autonomous decisions

- **Missing for less than 3 s is the same card;** 3 s or more is a new one.
- **A drag that begins or ends drops the memory at once.**
