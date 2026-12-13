# Every long-running leafpeek command limits NumPy's OpenBLAS threads, not only run, record and browser-app

`leafpeek/cli.py`'s `LIMITED` names `run`, `record` and `browser-app`: those start NumPy's OpenBLAS with one thread. Every
other command imports NumPy too, and several run beside the game for minutes or longer: `browser-share` (it sends the game's
screen to a browser for as long as it runs), and perhaps `overlay`, `collect`, `read` without a recording (follows the game
until Ctrl+C), `browser-check` and `doctor`. Each would decide whether it belongs in `LIMITED`, or whether every command should
be limited (a short command loses nothing from one thread either).

Measured on the Windows PC (16 logical processors), 2026-12-13: a Python that only imports NumPy, with no matrix multiply,
commits 500 MB with 19 threads without `OPENBLAS_NUM_THREADS`, and 17 MB with 4 threads with it set to 1. So the cost is paid
on import, whether the command does any heavy number work or not.

## Origin

The Mac session's adversarial review of
leafpeek.work/2026-12-01-milestone-6-windows/2026-12-12-plugins-on-windows-decide-whether-leafpeek-limits-numpy-s-openblas-threads-for-plugin-processes-and-document,
2026-12-13, which limited `browser-app` and left the rest out of scope.

## References

- leafpeek/cli.py `LIMITED` and `limit_threads`; tests/test_cli_openblas.py (`test_other_commands_leave_it_alone` lists
  `info`, `overlay` and `read` as left alone today).
- docs/plugins.md "NumPy's threads"; design.md section 12.
