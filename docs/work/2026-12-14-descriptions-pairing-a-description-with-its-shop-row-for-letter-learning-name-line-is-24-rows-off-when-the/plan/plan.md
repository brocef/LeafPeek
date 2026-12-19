# Plan

1. Tests (`tests/test_descriptions.py`, with its made pictures): the cases of criterion 1, seen failing first.
2. `leafpeek/builtin/descriptions.py`: `_name_line` checks both points (D1, D2); `why_no_line`'s docstring names the new reason.
3. The 1,661 frames again (criterion 2), with a scratch script; nothing is written in the data folder.
4. Records:
   - the two capability records' descriptions;
   - design, where `name_line` is described;
   - docs/recordings.md "Samples", if it says how a sample is chosen.

   No release note: players do not see samples or letter learning.
5. The full suite, `check-rules`, `tcw validate`.
