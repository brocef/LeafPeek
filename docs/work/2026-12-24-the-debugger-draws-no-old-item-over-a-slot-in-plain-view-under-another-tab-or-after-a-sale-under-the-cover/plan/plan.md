# Plan

1. Tests that fail, in `tests/test_debugger.py`: one for each rule, each with a case in which the old place still has to be drawn.
2. `leafpeek/plugins/debugger/main.py`: `Remembered.keep`, and what `_remembered` tells it.
3. Count before and after on the stored pictures, and look at each place that goes.
4. `docs/design.md` and a release note.
