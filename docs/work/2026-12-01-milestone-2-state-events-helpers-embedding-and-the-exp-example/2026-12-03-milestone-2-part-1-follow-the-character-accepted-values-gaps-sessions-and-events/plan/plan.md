# Plan: follow the character

Each step starts with a failing test.

1. **Rules.** In `leafpeek/extend.py`, add `ValueDefinition`, `Extension.values`, and the acceptance rules of `GroupCheck` (`is_unusual`,
   `resolve`, `identity_signal`, `continuity`), each with the default of design 7.1. Existing tests keep passing.
2. **Accepting values.** `leafpeek/engine/state.py`: `Event`, `GameState.observe()` and `snapshot()`. `tests/test_state.py`: criteria 1 to
   4 and 8, with a small test extension.
3. **The status bar's rules.** In `leafpeek/builtin/status_bar.py`, the level and EXP group and the name's definition.
   `tests/test_state_status_bar.py`: criterion 2.
4. **Sessions and the identity check.** In `leafpeek/engine/state.py`. `tests/test_state_sessions.py`: criteria 5 to 7. This is the riskiest
   step, so it comes after accepting values is tested.
5. **`leafpeek events`.** `leafpeek/tools/events.py`, registered in `leafpeek/cli.py`. `tests/test_events_command.py`, then criteria 9 and 10.
6. **Documents and records.** README (the command), `docs/design.md` (the notes on what exists, and section 13), and the four capabilities.

## Documentation Sync

The project declares no documentation entries. Step 6 is the documentation work.

## Verification

Criterion 10 and the QA plan need the running game.
