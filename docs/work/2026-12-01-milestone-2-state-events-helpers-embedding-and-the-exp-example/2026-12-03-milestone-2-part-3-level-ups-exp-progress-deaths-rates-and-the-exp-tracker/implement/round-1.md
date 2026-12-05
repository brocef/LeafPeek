# Implement round 1: level-ups, EXP progress, deaths, rates and the EXP tracker

The first implement round; there is no earlier rejection to answer.

## What was done, by plan step

1. **The interface:** `leafpeek/helpers/__init__.py`. The code that runs helpers is in `leafpeek/engine/helping.py`, not in `loop.py`, so that it can be tested alone.
2. **Level-ups and EXP progress:** `leafpeek/helpers/exp.py`.
3. **Deaths:** `leafpeek/helpers/deaths.py`.
4. **Rates:** `leafpeek/helpers/rates.py`.
5. **The EXP tracker:** `examples/exp_tracker.py`.
6. **Documents and records:** README, design sections 8 and 11, and the four capabilities.

## Acceptance criteria

1 to 7. **Met:** `tests/test_helpers.py`, and `test_helpers_run_in_the_engine` in `tests/test_engine.py`.
8. **Partly met:** on the running game the tracker's text was right for 45 seconds (EXP, rate, time to the next level). The window itself, and a recording shown in it,
   have not been tried; the QA plan covers the window.

## Test results (run just now, 2026-12-03)

`.venv/bin/pytest -q`: 241 passed, 4 skipped. `check-rules` and `tcw validate` are clean. Thirteen behaviours were broken on purpose, one at a time. One was not noticed
at first; its test was corrected, and all are noticed now.

## What the plan or spec got wrong

The spec makes `helpers/deaths` Supported. It is Partial, because no recording shows a death.

## Records changed

`helpers/exp-progress` and `helpers/rates` Supported; `helpers/deaths` and `extensions/helpers` Partial. The project declares no documentation entries.
