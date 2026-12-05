# Plan

1. `PushInput` in `leafpeek/engine/inputs.py`, and the picture's size in the engine's state.
2. `leafpeek/host/host.py`: `Host` with `view()`, `send()` and `page()`. Plugins' `data`.
3. `leafpeek/host/screen.py` draws from a view and sends messages. What records by itself moves to a `Watcher` that only `leafpeek run` uses.
4. `leafpeek overlay`: the overlay as a program of its own.
5. `leafpeek/host/web/panel.html`, tried in a browser.
6. docs/plugins.md, README, design and capabilities.

## Documentation Sync

The project declares no documentation entries. Step 6 is the documentation work.
