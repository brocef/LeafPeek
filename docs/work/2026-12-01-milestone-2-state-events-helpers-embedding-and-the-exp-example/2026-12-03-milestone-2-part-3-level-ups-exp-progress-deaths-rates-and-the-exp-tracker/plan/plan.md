# Plan: level-ups, EXP progress, deaths, rates and the EXP tracker

Each step starts with a failing test.

1. **The interface.** `leafpeek/helpers/__init__.py` (`Helper`), and the engine running helpers in `leafpeek/engine/loop.py`, with the numbering in
   `leafpeek/engine/state.py`. `tests/test_helpers.py`: criteria 5 and 6.
2. **Level-ups and EXP progress.** `leafpeek/helpers/exp.py`: criteria 1 to 3.
3. **Deaths.** `leafpeek/helpers/deaths.py`: criterion 4. This is the riskiest step, since no recording shows a death.
4. **Rates.** `leafpeek/helpers/rates.py`: criterion 7.
5. **The EXP tracker.** `examples/exp_tracker.py`, whose text is made by a function that is tested without a window: criterion 8.
6. **Documents and records.** README, design sections 8, 11 and 12.4, and the four capabilities.

## Documentation Sync

The project declares no documentation entries. Step 6 is the documentation work.

## Verification

The running-game half of criterion 8 and the QA plan need the game open.
