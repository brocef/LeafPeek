# check-rules forbids psutil's process and connection functions and WinRT AppDiagnosticInfo

The rules check (design section 2, `leafpeek check-rules`) lists the system functions that reach another program's process or its
network connections, but not the ways a Python author would most likely use: `psutil` (`process_iter`, `Process(...)` and its
`memory_maps`, `connections`/`net_connections`, `pids`), on every platform, and the Windows Runtime's `AppDiagnosticInfo`, which
leads to process information through snake-case methods. Add them, with tests, and say so in design section 2.

## Origin

The code review of the Windows platform layer, 2026-12-12 (review round 1 of
leafpeek.work/2026-12-01-milestone-6-windows/2026-12-12-windows-platform-layer-find-the-game-window-capture-it-with-windows-graphics-capture-and-the-rules-check-s),
listed it as a separate change.

## References

- leafpeek/tools/rules.py; tests/test_rules.py; docs/design.md section 2.
- Build after the Windows platform layer is merged, since that branch changes rules.py.
