---
verdict: accepted
judges: 2
decided-by: "orchestrator, 2026-12-18 (autonomous run)"
---
# Review round 1

Reviews implement rounds 1 and 2 (2b108dc2, 76818835), read by the orchestrator, who did not write them.

## Checks run now

On the Mac, with main (c5d5612a) merged in:

- `tests/test_processes.py`, `test_plugins.py`, `test_system_help.py`, `test_python_version.py` and `test_ui_parts_host.py`: 361 passed, 6
  skipped, all six for Windows only.
- `leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors, 0 warnings, 0 unresolved.

On Windows, by the builder: the full suite on round 1 (4,690 passed, 310 skipped), and the same five files on round 2 (363 passed, 4
skipped). LeafPeek's own code changes only in a docstring.

## Finding, fixed in round 2

**The guide's example gave a program the plugin's message pipes.** With only `stderr` given, the program also got the plugin's real
input and output. Run on the Mac, its output arrived as a plugin message and it swallowed a message meant for the plugin. The
builder saw the same on Windows. All three streams are now given, the guide says so for every program a plugin starts, and a test on
both systems holds it.

## Acceptance criteria

1. **The guide:** met. It names both flags, what happens with the breakaway flag alone, and the 20 milliseconds.
2. **The design:** met. Section 5 gives the console as the cause, without "suspected".
3. **The program survives:** met, with a change. The test ends the group at the job and not through a plugin that ends at once. Through a
   plugin, the program still survived in 6 runs of 8 with the breakaway flag alone, so that test could not fail reliably. The test kept
   failed 3 times of 3 with that flag alone, and passed 5 times of 5 with the guide's flags.
4. **The measuring tool:** met. It refuses on the Mac (exit status 1). Its table was measured on Windows.
5. **The suite:** met, as above. The new Windows test is skipped on the Mac.

No capability changes, and none should: LeafPeek behaves as before.

## Autonomous decisions

- **No outside advisor.** The change is documents and tests, and the reviewer did not write it.
- **No full suite on the Mac for this item alone.** The next merge's full run covers it.
