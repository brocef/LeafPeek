# Spec: on Windows, a detached program outlives the program that started it

## Goal

A program LeafPeek starts for the player with `detached=True` (an editor or the file browser, `leafpeek/desktop.py:55-65`)
keeps running when the program that started it, and that program's job, end, except in the fallback below. Today on
Windows it often ends with them.

## What was measured (2026-12-13, Windows PC, comment 20261214T040500Z)

A scratch probe repeated the failing test's scenario (`tests/test_processes.py:285-310`) eight times per variant:

| The editor started | Survived |
| --- | --- |
| as today, through the venv's launcher | 2 of 4, 6 of 8 and 1 of 8, in three batches (9 of 20) |
| as today, with the base interpreter (`sys._base_executable`) | 7 of 8 |
| with `DETACHED_PROCESS` added to `_detached`'s flags | 8 of 8 (the control still ended) |

- The breakaway itself works: with logging on inside the opener, `_detached`'s "refused" warning never appears.
- So the launcher is not the cause.

## Why (the suspected mechanism)

What the probe shows: the editor leaves the job (no "refused" warning), and it survives every time once it has no console.
What it does not show: which process ends the editor. The mechanism below fits every result, but is suspected, not observed:
conhost's job membership and the timing were not measured.

- The opener (a plugin; in the test, the program the test starts) runs with `CREATE_NO_WINDOW` (processes.py:98). That
  flag still gives it a console, only a hidden one, served by a console host process (conhost.exe).
- `_detached` starts the editor with `CREATE_NEW_PROCESS_GROUP | CREATE_BREAKAWAY_FROM_JOB` (processes.py:130). It leaves
  the job, but attaches to the opener's console, as a console program inherits its parent's.
- Suspected: the console host ends with the opener's job, the console closes, and Windows closes the programs still
  attached to it, the editor included. Some runs pass, perhaps because the host is not always in the job, or not always
  ended first.
- The base-interpreter row rules the launcher out as the only cause; it does not show the launcher plays no part.

## Acceptance criteria

1. `_detached` starts the program with `DETACHED_PROCESS` as well, in both its starts: the breakaway one and the fallback
   when breakaway is refused (processes.py:130 and :136).
2. The deterministic guard: the existing flags test (test_processes.py:357-380, with its `Refusal(5)` helper) records
   every `subprocess.Popen` attempt and expects `DETACHED_PROCESS` in both, and never `CREATE_NO_WINDOW`.
3. Stress coverage, not a proof (the rounds are not shown to be independent): on Windows the outlives test runs 10 rounds,
   each with fresh ready and release files and its own opener. Every wait is bounded. In each round the editor must still
   run over a short bounded interval (1 s) after the opener's job ends, not at one check. The POSIX case keeps its single
   round. Without the flag, 9 of 20 probe runs survived, so 10 rounds all passing by luck would be rare.
4. Everything that starts detached programs still works: `desktop._start`'s tests pass, and a detached child's printed
   line still reaches the pipe it was given.
5. POSIX is unchanged: the change is in `leafpeek/platform/win/processes.py` only.

## The fallback

When breakaway is refused, the program stays in the job LeafPeek was started in, as today. `DETACHED_PROCESS` removes the
console there too, but the program can still end with that outer job, if that job ends its programs. This is the one
case where the goal does not hold; `_detached`'s warning already says so in the log, and it is not a job of LeafPeek's.

## What the starts lose

- Editors and the file browser are GUI programs, which have no console to lose. Their standard streams are still the pipes
  and the empty input `desktop._start` passes, since `DETACHED_PROCESS` does not touch handles given explicitly.
- A console program started this way starts without a console. It writes to the pipes it was given (it may still make
  windows, or a console of its own, if it asks for one).

## Non-goals

- Console programs that need a console window of their own: they would need `CREATE_NEW_CONSOLE`, which opens a window. No
  caller starts one today. A later item, if one ever does.
- The 1.5 ms before a program joins its job (spec decision 1 of the Windows tests item): unchanged.

## Risks

- A detached GUI program that writes to a console it expects to inherit would now write nowhere visible. None does: the
  callers give pipes.
