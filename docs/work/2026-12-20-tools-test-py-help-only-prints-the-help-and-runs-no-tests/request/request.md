# tools/test.py --help only prints the help, and runs no tests

`tools/test.py` (added by the test speed-up item) runs the tests in two passes: the parallel pass, then the speed tests in one process. Given `--help`, it hands the option to pytest, which prints its help for the first pass, and then the second pass still runs the speed tests (20 passed, 2 skipped, about 12 seconds). Asking for help should print the help and run nothing.

## Origin

Seen while merging main into the test speed-up branch (`test-speed-mac`, 2026-12-20): the agent's check that `tools/test.py --help` still starts also ran the timing pass.

## References

- `tools/test.py` (`main` and `passes`, on branch `test-speed-mac` until it is merged).
- The item `2026-12-15-make-the-test-suite-fast-run-tests-in-parallel-wait-on-events-instead-of-fixed-sleeps-and-other-measured`.
- Blocked by that item: `tools/test.py` exists only on its branch until it is merged.
- No user to ask (unattended); no other references in context.
