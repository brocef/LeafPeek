# Implement round 1: plugins on Windows keep the OpenBLAS thread limit, on purpose

The first implement round; there is no earlier rejection to answer.

## What was done, by plan step

1. **browser-app limited.** tests/test_cli_openblas.py: `["browser-app"]` added to the limited commands; it failed first.
   leafpeek/cli.py: `LIMITED` gains `"browser-app"`; `limit_threads`' docstring names it, says plugins inherit the setting,
   and why `host-process` is left alone.
2. **The plugin test.** A test plugin, tests/plugins/threads/, records as its first lines `OPENBLAS_NUM_THREADS` and
   `"numpy" in sys.modules`, writes them to `seen.json` in its own folder, then waits for its input to end. It reports through a file, not through the plugin kit, because the kit imports
   NumPy.
   `test_a_plugin_starts_with_the_core_s_setting_and_without_numpy` sets the variable to `1` (monkeypatch), starts LeafPeek's
   real `Host` with that plugin (as test_logs.py's spills test does), and asserts `["1", False]`; `host.stop()` in `finally`;
   a bounded 20-second wait. It passed on its first run (the behaviour exists). With the variable dropped from the plugin's
   environment at leafpeek/host/plugins.py:247 it failed (`[None, False] == ['1', False]`); the file was put back.
3. **The documents.** docs/plugins.md, a section "NumPy's threads" after "Writing one"; design.md section 12's sentence.

## Acceptance criteria

1. **Met.** `leafpeek browser-app` limits OpenBLAS (`test_run_record_and_browser_app_start_openblas_with_one_thread[arguments4]`).
2. **Met.** The plugin sees `"1"` and no NumPy before its own code; it fails with the variable dropped from the launch (above).
3. **Met.** docs/plugins.md gives the opt-in (plain assignment, only from `"1"`, before NumPy, `cv2` or `leafpeek`), the cost
   and where it applies (OpenBLAS: Windows, Linux, Macs without Apple silicon or with older builds; Accelerate does nothing
   with it), `cv2.setNumThreads`, and the program that builds `leafpeek.Host` itself.
4. **Met.** design.md section 12 names `run`, `record` and `browser-app`, says plugins inherit the setting and can raise it,
   and that `host-process` is left alone.
5. **Met** on Windows: the suite and check-rules below. The Mac's run is asked of the Mac session at review.

## Test results (run just now, 2026-12-13, Windows, CPython 3.14)

- `pytest tests/test_cli_openblas.py`: 15 passed.
- The whole suite: 2202 passed, 246 skipped.
- `leafpeek check-rules leafpeek/`: "No forbidden names found."; `tcw validate`: 0 errors.
- The guide's opt-in, measured (a Python that imports `leafpeek.plugin`, then NumPy, and multiplies two 300x300 matrices,
  started with `OPENBLAS_NUM_THREADS=1`; committed memory read with Get-Process): without the snippet 53 MB, 4 threads; with
  the guide's snippet 149 MB, 7 threads (3 more OpenBLAS threads, about 32 MB each).

## What the plan or spec got wrong

- Nothing in the design. The test uses `Host`, which builds `Plugins` and starts each plugin through the same launch code
  (plugins.py:247), rather than `Plugins` alone as the spec named: `Host` needs no stand-ins and the spills test already shows
  how to stop it cleanly.

## Records changed

None (capabilities.yaml declares no change). Documents: docs/plugins.md, design.md section 12.

## Documentation Sync

CLAUDE.md has no Documentation Sync section and the project declares no `work.documentation`. Evaluated against the whole
change: docs/plugins.md and design.md updated; docs/displays.md describes `browser-app` but not its threads, unchanged;
README.md unchanged.

## Autonomous decisions

See the spec's decisions (A, `browser-app` limited, the test). None taken in this round beyond the `Host` choice above.
