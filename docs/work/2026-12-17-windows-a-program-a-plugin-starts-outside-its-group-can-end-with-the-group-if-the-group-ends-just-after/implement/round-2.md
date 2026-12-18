# Implement round 2

The orchestrator's review of round 1 (2b108dc2) found one fault, in the guide's new example:
`subprocess.Popen(command, stderr=sys.stderr, **leave)` also gives the program the plugin's real input and output, which carry
its messages.

## The fault, seen on Windows

A scratch run with a stand-in plugin on pipes, which swaps `sys.stdout` as `leafpeek/plugin.py` does, started a program with
`CREATE_BREAKAWAY_FROM_JOB | DETACHED_PROCESS`. The program prints a line and reads one.

- **`stderr=sys.stderr` only:** the program's line came out on the plugin's message pipe, and the program read the message
  meant for the plugin. The plugin read nothing. On Windows, `subprocess` fills the streams not given from the plugin's real
  ones (`GetStdHandle`).
- **All three given (`stdin=subprocess.DEVNULL, stdout=sys.stderr, stderr=sys.stderr`):** nothing reached the message pipe, the
  program read nothing, and the plugin read its message.

## What was done

- **`docs/plugins.md`**: a paragraph before the one on a plugin's programs ending with it, so that it is read for any program a
  plugin starts, on every system. It gives the three streams, and says why: a plugin's input and output carry its messages. A
  program given none of them takes the plugin's own, and on Windows one given only some gets the plugin's own for the rest.
  The breakaway paragraph refers to it. Its example now shows its imports, gives all three streams, and is wrapped.
- **`tests/plugins/escapes`** starts its program with the same three streams, and its docstring says so.
- **A test for the streams**,
  `tests/test_processes.py::test_a_program_a_plugin_starts_as_the_guide_says_keeps_off_the_plugin_s_messages`, on both systems.
  A stand-in plugin, started by `platform.processes().start` on pipes, swaps `sys.stdout` and starts a program with the
  guide's call, leaving its group as the guide says. The program prints a line and reads its input. The test sends the plugin a
  message and reads its output to the end. The test checks four things: the output is empty, the program's line is on the
  plugin's standard error, the plugin read its message, and the program read nothing. It was seen failing on Windows with
  `stderr=sys.stderr` only (the program's line was on the message pipe), and passing as the guide says.

## Test result

On Windows: `tests/test_processes.py`, `tests/test_plugins.py`, `tests/test_system_help.py`, `tests/test_python_version.py` and
`tests/test_ui_parts_host.py` (the tests that name docs/plugins.md) gave 363 passed and 4 skipped. `leafpeek check-rules
leafpeek/`: exit 0. `tcw validate`: 0 errors, 0 warnings. No full suite, as the orchestrator asked.

## Notes

- origin/test-speed and this branch both change `tests/plugins/escapes/main.py`. This branch merges first, and whoever brings
  test-speed up to main keeps both changes (orchestrator).
- The older `test_a_program_that_leaves_the_group_on_purpose_is_not_ended`, which uses the breakaway flag alone, stays as round 1
  said.

## Rejections answered

- The guide's example gave the program the plugin's message pipes: fixed as above, with the reason in the guide and a test.
