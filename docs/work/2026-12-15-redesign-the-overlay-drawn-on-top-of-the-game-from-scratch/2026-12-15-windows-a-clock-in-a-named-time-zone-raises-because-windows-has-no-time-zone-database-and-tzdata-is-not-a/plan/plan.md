# Plan

One step, on the Windows PC (branch `win-tzdata`): add the dependency (`pyproject.toml`, and `docs/design.md` section 15's
list), catch `ZoneInfoNotFoundError` and `ValueError` in `clock_text` (`leafpeek/host/ui_parts.py`) with its docstring, and add
the test. Checked by the full suite on Windows, then on the Mac after the merge.
