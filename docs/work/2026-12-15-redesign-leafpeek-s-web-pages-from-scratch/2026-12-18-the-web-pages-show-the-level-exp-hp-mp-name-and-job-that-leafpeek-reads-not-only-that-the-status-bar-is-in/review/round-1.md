---
verdict: accepted
judges: 2
---

# Review round 1

An adversarial code reviewer read implement round 1 (`c99b1bd0...c42cc860`); the orchestrator checked implement round 2
(`192e76f9`, `2de5dfdc`).

- **Adversarial code reviewer: DONE, no defect.** Criteria 1 to 16 met. A value is current only when it was accepted from the
  newest picture; the engine sets the values before the time, and the host reads the time before the values. Of 19 rules taken out
  or changed one at a time in a copy, tests failed for 17; the two others were the write order and a style line. The built app
  rebuilt to identical files.
- **Two optional notes, both done in implement round 2:** a test for the write order (it alone fails when the order is swapped),
  and Decision 4's sentence on opening the game again (a browser's share never reports the window as gone).
- **Mac, after merging into main (`501db1af`):** tests/test_host.py, test_web_page.py, test_built_app.py, test_engine.py and
  test_reading_status.py: 228 passed; check-rules exit 0; tcw validate clean. Before the merge: `npm test` 410 passed.

## Open

- The owner's QA: the real page during play, a browser's share, a change of character, and the second computer (QA plan, comment
  20261218T143211Z).
- The whole Python suite on main, once the learned-items item is merged too, and on Windows when the owner stops playing.

## Decision

Accepted.
