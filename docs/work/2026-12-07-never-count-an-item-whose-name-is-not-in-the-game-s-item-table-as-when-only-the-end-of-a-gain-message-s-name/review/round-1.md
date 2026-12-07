---
verdict: rejected
judges: 1
---
# Review, round 1

A separate read-only reviewer (`tcw:reviewer`) found criteria 1 to 9 met (129 tests in the three files passed) and
the code sound, and rejected for the capability records only:

- **Belongs to this change (accepted):** `capabilities.yaml` named `reading/more-panels` (the minimap and party
  list), which has nothing to do with gain messages; `helpers/gain-messages` was not updated; `tools/overlay` and
  `reading/learned-items` describe behaviour this changes.

Needs a separate change (accepted, filed or noted):

- `with_capital_i` turns a word starting with a lowercase l into a capital I, so "Blue One-lined T-Shirt" reads
  as "Blue One-Iined T-Shirt", and the shortened "Pig Il..." (Pig Illustrated) as "Pig II...". Before this change
  they were counted under a wrong name; now they are not counted, and each drop saves a picture. Filed.
- Optional: cache the bracket and its shadow in `_unread` (0.3 ms a frame now). Not filed: too small to matter.
- Optional: one weak assertion in `test_a_fresh_line_of_another_kind_is_told_as_unread`. Tightened in round 2.
