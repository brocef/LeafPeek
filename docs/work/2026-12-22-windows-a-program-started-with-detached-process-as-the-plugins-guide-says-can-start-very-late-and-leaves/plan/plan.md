# Plan: programs started without a console on Windows

Branch `detached-programs`, on the Windows PC.

1. **Tests first** (`tests/test_processes.py`, `tests/test_desktop.py`): the flags read from the guide's example, a program started with them has a console,
   `escapes` uses the same line, and the opener is given window programs only. The first is seen failing before the guide changes; the last is broken on purpose.
2. **The guide, the example, `escapes`** and `docs/design.md`'s sentence on programs that leave the job.
3. **The real Python** in the tests that start a program without a console.
4. **The comment** in `leafpeek/platform/win/processes.py`, in a commit of its own with its test: platform code, for the owner's review.
5. The failing test 40 times beside busy programs; hidden consoles counted before and after; then the full run, alone.
