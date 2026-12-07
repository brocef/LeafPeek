---
verdict: accepted
judges: 2
---
# Review, round 2

A separate read-only reviewer (`tcw:reviewer`) judged round 2's changes: `capabilities.yaml` now names the right
records (`helpers/gain-messages`, `tools/overlay`, `reading/learned-items`), each edited record matches the code,
no other record is out of date, and the tightened test checks what its name says. `tests/test_gain_messages.py`
82 passed; `tcw validate` 0 errors.

Optional notes, not needed for acceptance: the `tools/overlay` wording could say "at most once a minute" for
unread lines (design.md says it); the test could also check the read line's kind.

Belongs to this change: nothing outstanding. DONE.
