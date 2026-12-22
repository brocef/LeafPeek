Found by the Windows session on 2026-12-22, after `tests/test_processes.py::test_a_program_started_as_the_plugins_guide_says_outlives_a_group_that_ends_at_once[DETACHED_PROCESS]` failed once in a full run.

**What happens**
- A virtual environment's `python.exe` is a small starter that starts the real Python. Started without a console, its Python needs a new one, and Windows 11 asks Windows Terminal for it. That can take long on a busy computer.
- Of 600 programs started beside 16 busy ones, 48 had written nothing after 40 seconds. With `CREATE_NO_WINDOW` none was lost, and the slowest took 3.8 seconds.
- Each round left a hidden console in Windows Terminal: 40 rounds, 40 consoles.

**Wanted**
1. `docs/plugins.md`: recommend `CREATE_BREAKAWAY_FROM_JOB | CREATE_NO_WINDOW` in the text and the example, and say why not `DETACHED_PROCESS`. The test that uses the example's flag follows.
2. The failing test starts the real Python (`sys._base_executable`) with `DETACHED_PROCESS`. A longer wait alone would not do.
3. `leafpeek/platform/win/processes.py`, `_detached`: find out who calls it and whether it can start a console program. If so, the same change. **Platform code: a commit of its own, which the owner reviews before a merge.**
