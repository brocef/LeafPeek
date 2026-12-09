From plan review 1 of the settings window item (2026-12-08).

`leafpeek/host/settings.py:41` (configuration item) defines `shown(value)`, which turns a setting's value into quoted
text. The logs item's plan adds `logs.shown(path)`, which writes a path with the home folder as `~`. The two share a
name but do different things; importing the wrong one would not fail, it would just show the wrong text. Rename one
of them (for example `settings.written(value)` or `logs.shown_path(path)`) once both items have landed, and update
their callers and tests.
