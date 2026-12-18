# Plan: the Debugger draws a value as current only when it was accepted from the newest picture

1. **Tests first**, seen failing, in `tests/test_debugger.py` (criteria 1 to 3; the tests already there cover 4).
2. **`leafpeek/plugin.py`**: `State.picture_time`, taken from the `state` message. **`leafpeek/host/host.py`**: `_step` sends it.
3. **`leafpeek/plugins/debugger/main.py`**: `_current`, used by `boxes`.

## Documentation Sync

- `docs/plugins.md`: the new field, and when a value is current.
- `docs/design.md`, section 7.3: plugins get the time, and the Debugger uses it.
- `docs/release-notes/upcoming/`: a note for players and one for plugin authors.

## Verification

The tests use made values. The owner's QA is the first look in the running game.
