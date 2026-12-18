# Plan: every reading's value names sorted into "the player's own" or "withheld"

1. Read each built-in reader's value types, and check for a field of another player's words not withheld. If one is found,
   withhold it, with a test, and say so first in the report.
2. Write `tests/test_reading_privacy.py` (D1–D3): `VALUES`, and three tests (criteria 1–3).
3. See each fail (criterion 4), then pass.
4. Checks: the test file, `check-rules`, `tcw validate`.
