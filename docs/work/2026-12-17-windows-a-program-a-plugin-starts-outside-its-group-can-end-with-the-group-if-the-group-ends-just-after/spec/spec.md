# Spec: a program a plugin starts outside its group survives the group's end on Windows

Written on Windows, on branch `breakaway-console` from main (e4681af0). The measurements come from `tools/measure_breakaway.py`,
added on this branch. It starts a stand-in plugin as LeafPeek starts one: no console window (`CREATE_NO_WINDOW`), in a job made
by `leafpeek.platform.win._jobs`. The stand-in starts a program with the flags tested, and the job is ended a set time later.

## Capability changes

None. LeafPeek's behaviour does not change. `host/manage-apps` already says that a plugin's programs still in its group end
with it, and says nothing about how to leave the group, so its record stays as it is.

## The cause, measured

Three runs: 5 rounds at each delay, then 20 near the edge, then 10. The program counts as surviving when it is still running
one second after its start.

| How the plugin starts the program | Group ended 0–10 ms after the start | 12 ms | 15 ms | 20 ms | 30 ms and later |
|---|---|---|---|---|---|
| No flags (control: stays in the group) | 0 survived | 0 | 0 | 0 | 0 |
| `CREATE_BREAKAWAY_FROM_JOB` alone | **0 survived** (70 of 70) | 1 of 20 | 26 of 30 | 33 of 35 | all |
| `CREATE_BREAKAWAY_FROM_JOB` + `DETACHED_PROCESS` | all survived (50 of 50) | — | all | all | all |
| `CREATE_BREAKAWAY_FROM_JOB` + `CREATE_NO_WINDOW` | all survived (50 of 50) | — | all | all | all |

- The program does leave the job: once it has started, the group's end never takes it.
- It dies only when it shares the plugin's console. A plugin is started with `CREATE_NO_WINDOW`, so it has a hidden console. A
  console program started with no console flag shares its starter's console. The console's host process (`conhost`) starts
  in the plugin's job and ends with it. A program still connecting to that console when it ends dies before it runs its first
  line: none of the programs that died wrote `started`.
- With a console of its own (`CREATE_NO_WINDOW`) or none (`DETACHED_PROCESS`), it survived every time, even when the group
  ended at once. `CREATE_NEW_CONSOLE` would work too, but opens a window, so it was measured only briefly and is not advised.
- LeafPeek's own detached start (`Processes.start(detached=True)`, used to open an editor) already adds `DETACHED_PROCESS`. It
  was added for this suspected cause (design section 5, "suspected"), and is now confirmed.

## Ways weighed

- **Wait until the program has left the group** (the request's question). There is nothing to wait for: the program is outside
  the job from the moment `CreateProcess` returns. What ends it is the console, and LeafPeek neither starts nor sees the plugin's
  programs.
- **Start plugins with `DETACHED_PROCESS` instead of `CREATE_NO_WINDOW`.** Every console program a plugin starts would then open a
  console window of its own (`git`, `ffmpeg`, `python`), unless the plugin passes `CREATE_NO_WINDOW` itself. That breaks every
  plugin that runs a helper program, to help the rare plugin that starts one meant to outlive it.
- **Keep the plugin's console alive after the job ends.** The console's host is in the job by design: the job is what makes a
  plugin's programs end with it.
- **Document it (chosen).** Only the plugin chooses its program's flags. The fix for its author is one more flag, and the
  plugins guide already tells how to leave the group, so it is the place to say it.

## Decisions

- **D1. Document, no change to how plugins start.** `docs/plugins.md`, where it says a program started with
  `CREATE_BREAKAWAY_FROM_JOB` is not ended, adds the flags to use and why. The guide's words: on Windows add `DETACHED_PROCESS`
  (no console) or `CREATE_NO_WINDOW` (a hidden console of its own). With the breakaway flag alone, the program shares the
  plugin's hidden console, and it ends with the plugin if the plugin ends within about 20 ms of starting it.
- **D2. The design says it is confirmed.** In design section 5, the detached paragraph's "suspected" becomes the measured cause.
  The job paragraph's "A program leaves the job only by..." gains the console condition.
- **D3. The test plugin follows the guide, and a test holds the guide to it.** `tests/plugins/escapes` starts its program with
  `CREATE_BREAKAWAY_FROM_JOB | DETACHED_PROCESS`. A new Windows test plugin starts its program with the guide's flags and ends
  at once, without waiting for the program to start. The test then checks the program runs to its end. The existing escapes
  tests, which wait for the program's number, stay as they are.
- **D4. The measuring tool stays** as `tools/measure_breakaway.py`, so the numbers above can be measured again.

## Criteria

1. `docs/plugins.md` names both flags, says what happens with the breakaway flag alone, and says by how much.
2. Design section 5 states the console as the cause, with no "suspected".
3. On Windows, a plugin that starts a program with `CREATE_BREAKAWAY_FROM_JOB | DETACHED_PROCESS` and ends at once leaves that
   program running. The test fails with the breakaway flag alone: seen failing, then passing.
4. `tools/measure_breakaway.py` runs on Windows and prints the table's rows. It opens no window, and refuses to run elsewhere.
5. The full suite passes on Windows. On the Mac, the new test is skipped.

## Not in scope

- A LeafPeek helper that starts a program for a plugin (a plugin API). Nothing asks for one.
- POSIX: a program that starts a session of its own already leaves at once (the escapes tests).
- A release note: nothing a player would notice changes.
