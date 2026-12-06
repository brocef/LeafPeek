# Implement round 3

Wording only, the four notes of review round 2:

1. Spec, Design item 2: a digit pixel is lowest channel above `WHITE` = 170 or brightness above `DIGIT` = 215; Risks:
   the margins are 237 against 215 (Chrome) and 189 against 215 (recordings).
2. `tools/measure_tolerant_reading.py` docstring: written before the readers used brightness; the third way also does
   not clear the EXP bar's edge.
3. `docs/design.md` and the capability's gap text: name and job are reported covered, "or now and then read right,
   never wrong".
4. Plan step 1: the job reads right or covered, and the name is not read.

Checks: `tests/test_status_bar.py` 139 passed; the script's `--help` runs; `tcw validate` 0 errors. No code changed.
