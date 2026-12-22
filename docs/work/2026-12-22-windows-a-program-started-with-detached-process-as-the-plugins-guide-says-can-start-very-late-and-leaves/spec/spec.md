# Spec: programs started without a console on Windows

## The cause

- A virtual environment's `python.exe` is a small program that starts the real Python. Any program may start another in this way.
- Started with `DETACHED_PROCESS`, it has no console, so the console program it starts needs a new one. Where Windows Terminal is the
  default terminal, as on this Windows 11 PC, Windows asks it for one: it was started by Windows, with one hidden window for each console.
- With `CREATE_NO_WINDOW` the program has a hidden console, and what it starts shares it.

Measured with a script outside the repository: the plugin's group is ended at once, and the program must then write a file. 8 at once, 600 rounds each.

| How the program was started | Busy programs beside it | Median | Slowest | Not within 40 s |
|---|---|---|---|---|
| `DETACHED_PROCESS`, the environment's Python | 0 | 0.18 s | 14.3 s | 0 |
| the same | 16 | 0.76 s | 20.2 s | 48 |
| `DETACHED_PROCESS`, the real Python | 16 | 0.06 s | 0.66 s | 0 |
| `CREATE_NO_WINDOW`, the environment's Python | 0 | 0.09 s | 0.39 s | 0 |
| the same | 16 | 0.35 s | 3.8 s | 0 |

- "Slowest" is of those that wrote. The 48 were still running: they had left the group, and were not ended with it.
- 40 more rounds of the first row, one after another, left 40 hidden consoles. The real Python left none.

## Decisions

- **D1. The guide recommends `CREATE_BREAKAWAY_FROM_JOB | CREATE_NO_WINDOW`** and says why not `DETACHED_PROCESS`. It is still right that a
  program started with either outlives the plugin.
- **D2. The tests take the flags from the guide's example**, so that the two cannot drift apart. `tests/plugins/escapes` uses the same line.
- **D3. Tests that start a program without a console start the real Python** (`sys._base_executable`). These are the one that failed and three that
  use LeafPeek's own detached start.
- **D4. LeafPeek's own detached start stays as it is.** Only `leafpeek/desktop.py` uses it. On Windows it is given two commands, `explorer` and
  `notepad.exe`, and both are window programs, for which the flag changes nothing. Everything else is opened by Windows itself (`os.startfile`). A
  comment beside the flag says so, and a test holds it.

## Criteria

1. `docs/plugins.md`: the text and the example name `CREATE_NO_WINDOW`, and the text says what `DETACHED_PROCESS` does.
2. A program started with the example's flags has a console. Seen failing with `DETACHED_PROCESS`.
3. `escapes` starts its program with the example's line.
4. The failing test passes 40 times on a busy PC, with both flags, and leaves no hidden console.
5. A test fails if LeafPeek's opener on Windows is given another program, or one that is not a window program.
6. The full suite passes on Windows.

## Not in scope

- `tools/measure_breakaway.py` still measures `DETACHED_PROCESS` as it did, so its table can be measured again. Its text says that this leaves hidden consoles.
- Capabilities and release notes: a player sees no change.
