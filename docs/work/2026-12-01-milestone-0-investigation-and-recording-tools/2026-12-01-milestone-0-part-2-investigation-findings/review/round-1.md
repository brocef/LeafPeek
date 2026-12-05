---
verdict: rejected
judges: 1
---

# Review round 1: Milestone 0 part 2, investigation findings

**Who reviewed:** a separate read-only agent that did not write the change. It recommended `rejected`. The session that wrote the
change checked each finding against the repository and accepts all seven that belong to this change.

Checks run by the reviewer: `.venv/bin/pytest -q` 91 passed, 4 skipped; `check-rules` exit 0; `tcw validate` 0 errors.

## Acceptance criteria (the epic's 10 to 12)

- **10. Not met.** Questions 2, 6 and 9 lack evidence or an effect on the design.
- **11. Not met.** See findings 1 to 4.
- **12. Met.** Both tables of scores were reproduced exactly.

`capabilities.yaml` declares no records, which fits the change.

## Belongs to this change: accepted, implement must fix

1. Design section 6.2 contradicts itself on unknown and unsupported display modes.
2. The rule about frames that must not be read, handed over from part 1, is in neither document.
3. "Drawing size" has two meanings in the design.
4. Design section 5.3 still waits for answers milestone 0 has given.
5. Question 8 leaves out 1280 × 720 and slower results.
6. The one-pixel shift also happens within a recording.
7. A comment in `leafpeek/platform/mac/windows.py` says full screen was not checked live.

## Needs a separate change

- A frame shifted by one pixel probably loses a row or column at the game's edge.
- `tools/investigate/layout_measure.py` does not know about full screen.

No defect was found in the capture code.
