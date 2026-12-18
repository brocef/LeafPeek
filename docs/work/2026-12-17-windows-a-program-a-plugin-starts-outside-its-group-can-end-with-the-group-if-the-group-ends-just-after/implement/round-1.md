# Implement round 1

Built on Windows, on branch `breakaway-console` from main e4681af0. It follows the plan, with the orchestrator's two changes and
one change of my own, explained below.

## What was done

- **The test** is `tests/test_processes.py::test_a_program_started_as_the_plugins_guide_says_outlives_a_group_that_ends_at_once`.
  It is Windows only, parametrized over `DETACHED_PROCESS` and `CREATE_NO_WINDOW`, with 5 rounds each (criterion 3).
  - A stand-in plugin is started by `platform.processes().start`, as LeafPeek starts a plugin. It starts a program with
    `CREATE_BREAKAWAY_FROM_JOB` and the flag tested, then prints `started`.
  - The test ends the group as soon as `started` comes. It waits for the program's number, which a program that ended with
    the group never writes. Then it makes `asked`, and the program answers with `done` and ends. So the program is seen
    running after its group ended. The program ends by itself after 30 s, so it is never left behind.
  - Seen failing with the breakaway flag alone: 3 runs out of 3, each time in the first round. Seen passing with the guide's
    flags: 5 runs out of 5, about 3.7 s for both.
  - It waits through `read_number` and `until`, the polling helpers `tests/test_processes.py` has on main. `tests/waiting.py`
    is only on `test-speed` (orchestrator, change 1).
- **Change from the plan: the test is at the job, not through a test plugin.** The `leaves_at_once` plugin of plan step 1 was
  built first, ending with `os._exit(4)` right after starting its program. With the breakaway flag alone, the program still
  survived in 6 runs of 8. The host notices a plugin's end only at its next step, about 20 ms later in the tests, and by then the
  program has its console. So the plugin test could not fail reliably, and it was removed. Ending the job at once, as
  `tools/measure_breakaway.py` does, fails every time. This is also the orchestrator's change 2: the program writes its
  number, waits to be asked, and has its own limit.
- **`tests/plugins/escapes`** starts its program with `CREATE_BREAKAWAY_FROM_JOB | DETACHED_PROCESS`, and passes
  `stderr=sys.stderr`. A program with no console of its own inherits no standard handles unless they are given. Checked:
  the escapes program wrote "child still here" to the plugin's log 21 times in 3 s with the handle given, and the same
  program without it writes nothing. So the silencing tests still have something to silence.
- **`docs/plugins.md`**: a paragraph after the one on leaving the group gives both flags, and what happens with the breakaway
  flag alone (the program ends before it runs if the plugin ends within about 20 ms). It also says to pass `stderr=sys.stderr`,
  and gives a two-line example (criterion 1).
- **`docs/design.md` section 5**: the job paragraph gains the console condition, and the detached paragraph states the cause as
  measured, with no "suspected" (criterion 2). The `_detached` docstring in `leafpeek/platform/win/processes.py` does the same;
  only its text changed.
- **`tools/measure_breakaway.py`** was committed with the spec (criterion 4).

## Test result

On the Windows PC, the full suite (`.venv\Scripts\pytest -q`) passed with exit 0: 4690 passed, 310 skipped, in 1014 s. Before
that, `tests/test_processes.py`, `tests/test_plugins.py` and `tests/test_system_help.py` gave 120 passed and 4 skipped.
`leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors, 0 warnings.

## What the plan or spec got wrong

- Plan step 1: a test plugin cannot end its group fast enough to show the fault reliably (above).
- The spec left out that a program with no console, or one of its own, has no standard handles unless they are given. The
  guide and the escapes plugin now say so.
- `tests/test_processes.py::test_a_program_that_leaves_the_group_on_purpose_is_not_ended` still starts its program with the
  breakaway flag alone. It passes on main because it polls for the program's number every 50 ms. `test-speed` changes the same
  test, so it is left alone here, to keep the two branches from colliding.

## Records changed

None, as the spec says.
