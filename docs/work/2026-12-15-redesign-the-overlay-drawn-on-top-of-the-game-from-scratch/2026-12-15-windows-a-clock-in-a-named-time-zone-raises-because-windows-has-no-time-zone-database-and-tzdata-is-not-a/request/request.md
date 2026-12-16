## What is wrong

Found by the Windows agent's full suite run on 1044de2 (2026-12-15). `tests/test_ui_parts_display.py::test_clocks` fails in 6 cases on Windows, alone as well as in the full run:
`ZoneInfoNotFoundError: 'No time zone found with key America/New_York'` (also `Pacific/Kiritimati`).

The error comes from `ZoneInfo(zone)` in `clock_text` (`leafpeek/host/ui_parts.py`, about line 913). Windows has no system time zone database, and `tzdata` is neither installed in the virtual environment nor listed in `pyproject.toml`'s dependencies. So a named zone raises on a Windows player's computer, although the docstring promises `clock_text` never raises.

## What is asked

- Add `tzdata` as a dependency on Windows (`tzdata; sys_platform == "win32"`), or for every system, and say which in the change.
- Make `clock_text` keep its promise when a zone cannot be found: fall back to UTC with " UTC", as it does for moments it cannot place, rather than raise.
- A test for the unknown-zone fallback that runs on every system.

## Done when

`test_clocks` passes on Windows (checked by the Windows agent), the fallback test passes everywhere, and the full suite passes on the Mac.
