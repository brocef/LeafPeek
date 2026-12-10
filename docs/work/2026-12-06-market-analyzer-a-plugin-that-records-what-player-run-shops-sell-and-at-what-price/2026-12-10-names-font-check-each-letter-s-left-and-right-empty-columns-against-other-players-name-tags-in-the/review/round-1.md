---
verdict: accepted
judges: 1
---

# Review, round 1

Reviewed by the orchestrator. The change is guard tests and documentation only, with no code, so a separate
reviewer was not spawned.

- tests/test_names_font.py holds two things:
  - a table of each confirmed character's left and right empty columns: 63 characters, and 62 on the right because
    X's right is unconfirmed;
  - the "1 f" and "1," gap tests.
- The file holds single characters, spacings and those two short texts only. No name appears.
- The tests are guards. They pass before and after, since no letter is wrong. Breaking a scratch copy of names.json
  makes them fail: f's right set to 0, and 1's right set to 2, which also fails the "1 f" gap test. The repository's
  names.json was never touched.
- Design section 9 gains a paragraph on name tags. The capability's Gaps keep the old text, with one sentence added
  naming Q, U, j, 8 and X's right edge.
- tests/test_names_font.py: 19 passed. The implementer's full suite: 1821 passed, 4 skipped. check-rules exit 0;
  `tcw validate` clean.

Findings: none.
