# Plan: a level worked out from the EXP gives way

1. Run the request's case on main through the state and helpers (done: both counts, 900,000).
2. Tests in `tests/test_helpers.py` (criteria 1 to 4, 6) and `tests/test_progression_tracker.py` (criterion 5). See them fail.
3. `GameState`: `_Held.worked_out`, `_Unit.before` and `undoing`, `_judge` passing whether a reading was completed, and
   `_undo` (D1, D2, D6).
4. `ExpProgress`: remember the values before the last level-up and what was counted since; the change back takes it back
   (D3).
5. Documents: design 7.2 (a paragraph), 8.2 (a bullet), section 19; the capabilities `state/values` and
   `helpers/exp-progress`; a release note.
6. Checks: the touched test files, the full suite once for the piece, `check-rules`, `tcw validate`.
