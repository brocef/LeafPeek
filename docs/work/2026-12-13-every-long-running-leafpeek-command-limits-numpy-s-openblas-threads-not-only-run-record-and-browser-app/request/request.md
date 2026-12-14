# Every long-running leafpeek command limits NumPy's OpenBLAS threads, not only run, record and browser-app

(Written 2026-12-14 from the evidence below, with the owner away. Each inference is marked *Assumption*.)

## What and why

On Windows, NumPy's OpenBLAS (the library NumPy uses there for matrix arithmetic) starts one thread per logical processor as
soon as NumPy is imported, and each thread reserves memory. `leafpeek run`, `leafpeek record` and `leafpeek browser-app`
tell it to start one thread instead, through the environment variable `OPENBLAS_NUM_THREADS` (`leafpeek/cli.py`, `LIMITED` and
`limit_threads`), unless the player already set it. Every other `leafpeek` command imports NumPy too, and several of them run
beside the game for minutes or longer: `browser-share` (it sends the game's screen to a browser for as long as it runs), and
perhaps `overlay`, `collect`, `read` and `events` without a recording (they follow the game until Ctrl+C), `browser-check`
and `doctor`. Those commands take hundreds of MB of the game's computer's memory for threads they never use.

Measured on the Windows PC (16 logical processors), 2026-12-13: a Python that only imports NumPy, with no matrix multiply,
commits 500 MB with 19 threads without `OPENBLAS_NUM_THREADS`, and 17 MB with 4 threads with it set to 1. So the cost is paid
on import, whether the command does any number work or not.

The change: decide which commands get the limit (each long-running command, or simply every command, since a short command
loses nothing from one thread either), and make it so.

## Product changes

None that a player can see on the screen. On Windows, the `leafpeek` commands that do not have the limit today use about
480 MB less memory on the game's computer while they run. *Assumption (no requester to ask): no command depends on NumPy
using several threads; the spec checks this against the code.* On a Mac with Apple silicon and current NumPy, NumPy uses
Apple's Accelerate library and the setting changes nothing.

## Out of scope

- `leafpeek host-process`: it runs on a server, not beside the game, and was left alone on purpose by the earlier item
  (below). *Assumption: that decision stands.*
- Programs that build LeafPeek's host themselves, without the `leafpeek` command (`examples/web_page.py`): they own their
  environment, as docs/plugins.md already says.
- Other libraries' thread pools (OpenCV's, OpenMP, MKL, numexpr).
- What plugins get: already decided and documented (they inherit the core's setting; docs/plugins.md, "NumPy's threads").

## Constraints

- LeafPeek runs beside the game on the same computer: memory it takes is memory the game doesn't get.
- The setting only counts if it is in place before NumPy is first imported in the process; OpenBLAS reads it once, then.
- A value the player set before starting LeafPeek is kept, as today.
- It must work on Windows and the Mac. Windows cannot be checked in this session (the Windows PC's session is not running);
  the plan says which checks wait for it.

## References

- Asked; the owner is away, so this request was written from the evidence below.
- leafpeek/cli.py `LIMITED` and `limit_threads`: today's limit and the commands it names.
- tests/test_cli_openblas.py: `test_other_commands_leave_it_alone` lists `info`, `overlay` and `read` as left alone today.
- docs/plugins.md "NumPy's threads" and design.md section 12: where the limit is described.
- leafpeek.work/2026-12-01-milestone-6-windows/2026-12-12-overlay-and-leafpeek-run-on-windows, spec decision 10: where the
  limit was first decided, for `run` and `record` only ("other commands are left alone: they are short and the memory does
  not matter there"), and its measurement in `leafpeek run` on Windows (40 MB against 523 MB at 20 seconds).
- leafpeek.work/2026-12-01-milestone-6-windows/2026-12-12-plugins-on-windows-decide-whether-leafpeek-limits-numpy-s-openblas-threads-for-plugin-processes-and-document:
  the item that added `browser-app`, kept the limit for plugins, and left `host-process` alone. Its adversarial review on the
  Mac, 2026-12-13, is where this item came from.
