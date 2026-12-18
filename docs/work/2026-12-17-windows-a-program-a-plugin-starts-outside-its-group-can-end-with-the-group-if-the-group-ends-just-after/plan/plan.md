# Plan: a program a plugin starts outside its group survives the group's end on Windows

To be built on Windows, on branch `breakaway-console`. Tests first, seen to fail. No product code changes.

1. **A test plugin, `tests/plugins/leaves_at_once`** (D3, criterion 3).
   - It reads its hello, then starts a program with the flags from the guide: on Windows
     `CREATE_BREAKAWAY_FROM_JOB | DETACHED_PROCESS`, elsewhere `start_new_session=True`.
   - It exits with code 4 at once, without waiting for the program.
   - The program writes its process id to a file in the plugin's data folder, then a second file `done` 0.5 s later, and ends.
   - The flags are read from one constant at the top, so that the failing run can use the breakaway flag alone.
2. **The test** in `tests/test_plugins.py`, next to the escapes tests. It starts the plugin and waits for the host's
   `LeafPeek: crashed:` line. It then waits for `done` through `waiting.until`, with a 10 s limit as a safety net, since nothing
   in the host signals it.
   - Windows only, like the job tests near it (skipped on the Mac; POSIX's session leaves at once).
   - Seen failing on Windows with the breakaway flag alone, 5 runs in a row, then passing with the guide's flags, 10 runs in
     a row.
3. **`tests/plugins/escapes`** starts its program with `CREATE_BREAKAWAY_FROM_JOB | DETACHED_PROCESS` (D3). Its docstring
   says why. The escapes tests run 10 times in a row on Windows.
4. **`tools/measure_breakaway.py`** (D4, criterion 4), as committed with this spec. It was run in full on Windows for the spec's
   table.
5. **Documents** (D1, D2):
   - `docs/plugins.md`, the paragraph on a plugin's programs ending with it: the two flags, what goes wrong with the breakaway
     flag alone, and the measured "within about 20 ms" (most within 12 ms, a few at 20 ms, none from 30 ms on).
   - `docs/design.md` section 5: the job paragraph's last sentence gains the console condition. The detached paragraph says
     the cause is measured, naming the tool, instead of "suspected".
   - `leafpeek/platform/win/processes.py`, `_detached`'s docstring: "the suspected way" becomes the measured cause. This is a
     comment only.
   - No capability or taxonomy change, and no release note (spec, "Capability changes" and "Not in scope").
6. **Checks**: `leafpeek check-rules leafpeek/` and `tcw validate`. Then `tools/test.py` on Windows, when the owner is not
   playing. Then implement round 1, push, and tell the orchestrator.
