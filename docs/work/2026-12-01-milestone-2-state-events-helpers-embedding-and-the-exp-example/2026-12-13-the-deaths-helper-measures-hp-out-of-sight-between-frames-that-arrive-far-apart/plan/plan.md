# Plan: the deaths helper measures HP out of sight between frames far apart

1. Tests in `tests/test_helpers.py` (criteria 1 to 3). See them fail on main.
2. `Deaths`: `_hp_seen_at`; the gap rule in `on_observation` (D1); the check's start (D2).
3. Run the deaths tests of 8.3 unchanged (criterion 4).
4. Documents: design 8.3 (a bullet), section 19, the capability `helpers/deaths`, a release note.
5. Checks: the touched test files, the full suite once for the piece, `check-rules`, `tcw validate`.
