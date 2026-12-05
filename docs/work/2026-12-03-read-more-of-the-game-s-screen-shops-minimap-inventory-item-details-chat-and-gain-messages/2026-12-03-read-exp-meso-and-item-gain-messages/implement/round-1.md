# Implement round 1: read EXP, meso and item gain messages

The first implement round; there is no earlier rejection to answer. Commit 45ffa65.

## What was done, by plan step

1. **Letters:** punctuation, and the game's spacing of "A" and shape of "f", in `names.json`. Names and jobs use the letters and digits only.
2. **The reader:** `leafpeek/builtin/gain_messages.py`.
3. **Values that are not announced:** `ValueDefinition.announced`.
4. **The helper:** `leafpeek/helpers/gains.py`.
5. **Example, documents and records:** `examples/gains.py`, README, design 8.4, and the new capability.

## Acceptance criteria

1. **Met:** the messages of `gameplay-2026-12-03` add up to 4,679 EXP. The 51 that are missing came while an item's details covered the messages.
2. **Met:** `tests/test_gain_messages.py`.
3. **Met:** `tests/test_gains.py`.
4. **Met:** tested, and `leafpeek read` and `leafpeek events` print the same as before on `m0-smoke-2026-12-01`.
5. **Met:** tested.

On `m0-smoke-2026-12-01`, which was not used for tuning, the messages and the status bar both give 40 EXP.

## Test results (run just now, 2026-12-03)

`.venv/bin/pytest -q`: 307 passed, 4 skipped. `check-rules` and `tcw validate` are clean. Ten behaviours were broken on purpose; two were not noticed. One got a test, and the other only saves time.

## What the plan or spec got wrong

The reader was written together with its tests, not after them.

## Not known

- No name or job beginning with "A" has been recorded, so the new spacing of "A" is unproven in the status bar.
- Meso and item totals have nothing to be compared with, unlike EXP.

## Records changed

`helpers/gain-messages` added, Partial. The project declares no documentation entries.
