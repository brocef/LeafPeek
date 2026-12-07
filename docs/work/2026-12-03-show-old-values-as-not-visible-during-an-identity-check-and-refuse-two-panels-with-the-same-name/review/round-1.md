---
verdict: accepted
judges: 1
---

# Review, round 1

A separate read-only agent (tcw:reviewer) reviewed this change. The author then checked its findings against the code.

## Checks, run by the reviewer

- `pytest`: 771 passed, 4 skipped. That includes the other items' tests that are in the working tree.
- `check-rules`: exit 0.
- `tcw validate`: 0 errors, 0 warnings.

## Acceptance criteria

1. **Met.** During the check the level stays 41 with visible False, and it is visible again once the check ends. `state.py`
   empties `_visible` only when `_same_character` returns False.
2. **Met.** `analyse` and `Engine(...)` both refuse two different panels with the same name, through `panels_by_name`. The
   same panel object listed twice is accepted.
3. **Met.** On a scratch copy of HEAD with only the new tests copied in, both tests failed (2 failed). With the change, the
   whole suite passes.

The reviewer also confirmed:

- Gap timing does not use `_visible`.
- The frame that ends the check judges the values read in that same frame.
- No current caller can reach the new `ValueError`: every caller passes the built-in panels only, and their names all differ.

## Findings

**Belonging to this change:** none that block. One effect goes beyond the spec, and the author confirmed it in
`leafpeek/helpers/deaths.py`. During a check, HP now counts as out of sight, which sets `_hp_unseen`. So if EXP falls after
the check, "died" is announced, where before the fall was put down to a misread. This is likely the more correct reading,
because the HP shown during a check may belong to another character. It is left as it is, and a follow-up was filed to
choose it on purpose and test it.

**Needing a separate change:**

- A test for a death across an identity check. Filed as
  `2026-12-06-test-and-decide-how-the-deaths-helper-treats-an-exp-fall-right-after-an-identity-check`.
- A value held back as unusual is still shown as visible. This was already true before this change. Filed as
  `2026-12-06-decide-whether-a-value-held-back-as-unusual-should-count-as-visible`.

## Decision

The reviewer ended with DONE. Accepted.
