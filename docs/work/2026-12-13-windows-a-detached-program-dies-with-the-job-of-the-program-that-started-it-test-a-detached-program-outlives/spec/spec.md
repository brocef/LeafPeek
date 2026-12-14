# Spec: on Windows, a detached program outlives the program that started it

## Goal

A program LeafPeek starts for the player with `detached=True` (an editor or the file browser, `leafpeek/desktop.py:55-65`)
keeps running when the program that started it, and that program's job, end. Today on Windows it often ends with them.

## What was measured (2026-12-13, Windows PC, comment 20261214T040500Z)

A scratch probe repeated the failing test's scenario (`tests/test_processes.py:285-310`) eight times per variant:

| The editor started | Survived |
| --- | --- |
| as today, through the venv's launcher | 2 of 4, 6 of 8 and 1 of 8, in three batches (9 of 20) |
| as today, with the base interpreter (`sys._base_executable`) | 7 of 8 |
| with `DETACHED_PROCESS` added to `_detached`'s flags | 8 of 8 (the control still ended) |

- The breakaway itself works: with logging on inside the opener, `_detached`'s "refused" warning never appears.
- So the launcher is not the cause.

## Why

- The opener (a plugin, in the test the program the test starts) runs with `CREATE_NO_WINDOW` (processes.py:98).
  - That flag still gives it a console, only a hidden one.
  - The console's host process (conhost.exe) is started for the opener, and it lands in the opener's job when the opener is
    put in it (about 1.5 ms after start, processes.py module docstring). That timing is why some runs pass.
- `_detached` starts the editor with `CREATE_NEW_PROCESS_GROUP | CREATE_BREAKAWAY_FROM_JOB` (processes.py:130).
  - It leaves the job, but still attaches to the opener's console, as any console program inherits its parent's console.
- When the job ends, its kill-on-close ends conhost with it.
  - The console closes, and Windows closes every program still attached to it, the editor included.

## Acceptance criteria

1. `_detached` starts the program with `DETACHED_PROCESS` as well, in both its starts: the breakaway one and the fallback
   when breakaway is refused (processes.py:130 and :136).
2. A test fails reliably without the flag and passes with it.
   - `test_a_detached_program_outlives_the_group_of_the_program_that_started_it` is run 10 times in one test (a loop
     inside the test, each with its own opener), and every run must keep the editor.
   - Without the flag, the editor survived 9 of 20 runs, so the chance that 10 runs all pass by luck is about 0.45^10, below
     1 in 1,000. The current single run passes by chance about half the time.
   - A second test checks the flag itself: the creation flags `_detached` passes to `subprocess.Popen` (monkeypatched)
     include `DETACHED_PROCESS`, for both starts.
3. Everything that starts detached programs still works: `desktop._start`'s tests pass, and the program's output still
   reaches the pipe `desktop._start` gives it (a test reads a line a detached child prints).
4. POSIX is unchanged: the change is in `leafpeek/platform/win/processes.py` only.

## What the starts lose

- Editors and the file browser are GUI programs, which have no console to lose. Their standard streams are still the pipes
  and the empty input `desktop._start` passes, since `DETACHED_PROCESS` does not touch handles given explicitly.
- A console program started this way runs with no console at all. It writes to the pipes it was given, and cannot open a
  window of its own.

## Non-goals

- Console programs that need a console window of their own: they would need `CREATE_NEW_CONSOLE`, which opens a window. No
  caller starts one today. A later item, if one ever does.
- The 1.5 ms before a program joins its job (spec decision 1 of the Windows tests item): unchanged.

## Risks

- A detached GUI program that writes to a console it expects to inherit would now write nowhere visible. None does: the
  callers give pipes.
