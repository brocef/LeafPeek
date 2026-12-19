# A plugin gets the events of the first picture, however late it starts

When LeafPeek starts, it can read the first picture before a plugin is told of events. The events of that picture then never reach the plugin:
`game_window_found`, `stint_started` and the first values' events. The plugin still gets the state, so it can read the values, but a plugin that begins
its work at `stint_started` waits for nothing. The Debugger's panel, for example, stays empty until the next event.

**To decide in the spec:** whether the first picture waits until the plugins that started in time are told of events, or a plugin that joins late is given
the events it needs to know where things stand. `docs/plugins.md` should then say what a plugin can rely on.

**A smaller thing of the same kind:** a click that reaches a plugin before its first state is answered as taken and then does nothing, because the plugin
has no buttons yet. A player can hardly cause it, since the button is not drawn then. It may be possible after a plugin restarts, while its old
drawing is still shown. Look at it in the same spec, and leave it if it cannot happen.

## Origin

Found on 2026-12-18 while looking for the cause of two test failures on a busy computer, in
2026-12-15-make-the-test-suite-fast-run-tests-in-parallel-... (implement round 1, "Failures beside a second run, and their causes").
With a delay of 0.3 s before the Debugger's subscription, its panel never came.

## References

- `leafpeek/host/plugins.py`: where a plugin's process is started, subscribed, and passed clicks and states.
- `leafpeek/engine/loop.py`, `subscribe`.
- `tests/test_debugger.py`, the `host` fixture, which waits for the subscription once the test speed-up is merged.
- docs/design.md 7.6, the rules for subscriptions.
