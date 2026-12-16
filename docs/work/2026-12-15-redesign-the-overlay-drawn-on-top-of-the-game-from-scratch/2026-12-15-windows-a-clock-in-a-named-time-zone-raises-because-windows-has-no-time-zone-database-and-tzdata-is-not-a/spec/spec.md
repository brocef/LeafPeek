# Spec: a named time zone never raises

## Changes

- `tzdata` becomes a dependency on Windows only (`tzdata; sys_platform == 'win32'`): Mac and Linux have a system time zone
  database that `zoneinfo` uses.
- `clock_text` writes a moment in UTC followed by " UTC" when its zone is a name this computer does not know (unknown,
  malformed such as "../etc", or empty), for every moment, rather than raise.

## Acceptance criteria

1. `tests/test_ui_parts_display.py::test_clocks` passes on Windows.
2. A new test of unknown zone names ("Nowhere/Nothing", "../etc", "") passes on every system.
3. The full suite passes on Windows and on the Mac.

## Non-goals

Choosing a zone for the player; the clock's format.
