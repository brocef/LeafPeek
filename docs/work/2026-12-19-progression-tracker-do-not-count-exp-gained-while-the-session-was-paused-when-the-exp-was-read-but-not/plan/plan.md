# Plan

1. **`tests/test_progression_tracker.py`**: tests for the spec's criteria, through the real `GameState` and helpers. Done when those for
   the fault fail, and those for ordinary use pass, on the code as it is.
2. **`leafpeek/plugins/progression_tracker/main.py`** and its **`plugin.yaml`**: keep the old EXP at the click instead of the two flags,
   and ask for `stint_started`. Done when every test in the file passes.
3. **Break the new code** in one way at a time and see a test fail each time. Done when the file is back as it was.
4. **Mesos and items**: run a message first read after Resume through the gains helper, and write down what happens.

## Documentation Sync

- `docs/release-notes/upcoming/`: a note for players, as they can see the change.
- `docs/design.md` 7.3: name the tracker among what goes by `picture_time`.
- No other entry fires: the plugin interface, commands and compatibility stay as they are.

## Verification

The tests of the tracker, game state, helpers and host, `check-rules leafpeek/` and `tcw validate`. The orchestrator runs the full suite.
