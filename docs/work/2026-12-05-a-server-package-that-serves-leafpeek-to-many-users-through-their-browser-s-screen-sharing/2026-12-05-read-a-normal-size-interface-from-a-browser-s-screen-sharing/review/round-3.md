---
verdict: accepted
judges: 3
---

# Review round 3

Reviewer: a third separate read-only agent, on implement round 3 only, told beforehand that anything outside its four
fixes goes under "separate" and does not hold the item back. All four fixed correctly; DONE.

Its separate notes, after this verdict:
- Criterion 1 still read "reports job and name as `covered`": the edit meant for it in implement round 1 had not
  matched. Corrected now, wording only.
- Two inner docstrings in `tools/measure_tolerant_reading.py` still contrasted brightness with exact colours. Corrected
  now, wording only.
- Older "covered" wording in the spec's capability section, non-goals and plan step 5 is left: those say what the item
  sets out to do, and the qualifier is given where the behaviour is described.
- The name's "never wrong" rests on `_text_ink` being unchanged, since the test pictures carry no name. Accepted as is:
  that function is untouched, and the item "Tell a covered job or name from a browser's colour noise" owns it.
