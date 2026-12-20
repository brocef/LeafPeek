# Plan: the EXP need check just after a level-up

1. `tests/test_exp_need.py` and `tests/test_helpers.py`: tests for criteria 1 to 6, and one for the size of the rounding at 0.50%.
   Those for criteria 1 and 2 must fail on today's code.
2. `leafpeek/builtin/exp_need.py`: `may_be_same` compares the ranges; `compare_needs` becomes part of `relation`.
   `leafpeek/builtin/status_bar.py`: `LevelAndExp.complete` uses `may_be_same` while the accepted percentage is below 0.5%, 0.00%
   included. An accepted EXP of 0 keeps today's answer, with a comment that says so.
3. Break the rule on purpose, in a copy outside the repository, to see the tests of criteria 3, 4 and 6 fail.
4. Replay all recordings in the spec's five ways with the code before and after, from the readings already kept (criterion 8).
5. The tests of the status bar, the state, the helpers, the Progression Tracker and the need; `check-rules`; `tcw validate`.

## Documentation Sync

- `docs/design.md` [Design-Decision]: section 7.2 (criterion 9), and a line in section 19.
- `docs/release-notes/upcoming/` [User-Visible]: one note.
- No other entry fires: no name, command, setting, plugin interface or limit changes.

## Verification

Nothing is left that needs the running game.
