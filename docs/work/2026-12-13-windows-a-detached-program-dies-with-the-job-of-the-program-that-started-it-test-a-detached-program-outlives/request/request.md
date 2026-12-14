# Windows: a detached program dies with the job of the program that started it

A bug. On the Windows PC, `tests/test_processes.py::test_a_detached_program_outlives_the_group_of_the_program_that_started_it`
fails most runs (4 of 5 on main at c7f3fac, 2 of 3 on the touching-pairs branch, and once more on 8e3e15f), at `assert
alive(editor)` (line 308). The control passes, because the ordinary child ends with the group, but the program started with
`detached=True` ends too. It passed in the Windows whole-suite runs earlier on 2026-12-13, so something changed since.
Suspects: the venv's Python (now 3.14.10 from uv, where `.venv\Scripts\python.exe` is a launcher that starts the real
interpreter); or the 1.5 ms gap before a program is put in its job (`leafpeek/platform/win/processes.py`, module docstring),
which would explain why some runs pass.

What matters to the player: an editor opened from a plugin's settings window must outlive LeafPeek (design section 5).

## Origin

Found while running the whole suite for the minimap touching-pairs item, 2026-12-13.

## References

- leafpeek/platform/win/processes.py:121-136 and leafpeek/platform/win/_jobs.py:72: the breakaway start and the job's limits.
- tests/test_processes.py:285-310: the failing test.
