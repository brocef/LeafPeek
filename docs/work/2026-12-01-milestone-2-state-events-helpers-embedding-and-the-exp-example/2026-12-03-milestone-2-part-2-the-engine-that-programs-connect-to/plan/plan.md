# Plan: the engine that programs connect to

Each step starts with a failing test.

1. **Subscriptions.** `leafpeek/engine/subscriptions.py`: queues, limits, `poll()` and `on()` delivery. The `frequent` mark in
   `leafpeek/extend.py` and `leafpeek/builtin/status_bar.py`. `tests/test_subscriptions.py`: criteria 2 to 5, without an engine.
2. **Inputs.** `leafpeek/engine/inputs.py`: `LocalCapture` and `Replay`. `tests/test_inputs.py`, with the fake game and a made recording.
3. **The engine.** `leafpeek/engine/loop.py`, and the public names in `leafpeek/__init__.py`. `tests/test_engine.py`: criteria 1 and 6 to 8. This is
   the riskiest step, so what it depends on is tested first.
4. **The commands.** `leafpeek/tools/read.py` and `leafpeek/tools/events.py` use the engine. Their existing tests keep passing; criterion 9.
5. **Documents and records.** README (an example program), `docs/design.md` (the notes on what exists), and the two capabilities.

## Documentation Sync

The project declares no documentation entries. Step 5 is the documentation work.

## Verification

The running-game half of criterion 9 and the QA plan need the game open.
