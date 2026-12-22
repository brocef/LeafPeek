# Implement, round 1

Branch `detached-programs`, worktree `.claude/worktrees/detached-programs`, built on the Windows PC. Not merged: the owner first reviews the commit that touches platform code.

## What was changed

1. **The guide** (d75b5f1e). `docs/plugins.md` recommends `CREATE_BREAKAWAY_FROM_JOB | CREATE_NO_WINDOW` in the text and the example, and says why not `DETACHED_PROCESS`. `tests/plugins/escapes` uses the same line,
   and the tests read the flags from the example. `docs/design.md` and `tools/measure_breakaway.py` each say it in a sentence.
2. **The tests** (the same commit). `REAL_PYTHON` (`sys._base_executable`) is started where a test starts a program without a console: in the test that failed, and in three that use LeafPeek's own detached start.
3. **Platform code** (16426fdb, a commit of its own): a comment of two lines beside the flag in `leafpeek/platform/win/processes.py`, and a test. **What LeafPeek does is unchanged.**

## Who starts programs detached

- Only `leafpeek/desktop.py`, for the settings window's buttons. On Windows, `WinOpener` gives it two commands: `explorer /select,…`, and `notepad.exe` for a file that has no program set.
- Both are window programs, as their files say; the test reads it there. The flag changes nothing for a window program.
- Folders, addresses and all other files go through `os.startfile`: Windows starts those programs itself, also when a player has set a console editor.

## Tests

- **Seen failing first:** a program started with the guide's flags had no console. The opener's test was broken in three ways (another program, `cmd.exe`, Explorer through `cmd`), each noticed.
- **The test that failed, beside 16 busy programs**, 40 times, 8 at once: passed in 18.2 s and again in 18.1 s, and left no hidden console. The old one, under the same load, also passed both times it was tried, in 127 s and 31 s, and
  left 176 hidden consoles in the second. So its failure was not repeated here with pytest; the script behind the spec's table shows the cause.
- **The full run on the Windows PC**, alone, at e6dc21cd with main c86583d1 merged in, exit 0: 9,997 passed, 480 skipped; the timing tests, in one process: 133 passed, 5 skipped. No hidden console was there after it.
- `check-rules leafpeek/`: no forbidden names. `tcw validate`: 0 errors.
- The terminals that the measurements left were ended by their id, after a look at when they began and what was in them.

## What is left

- The owner's review of 16426fdb.
- The full run on the Mac. Most of the changed tests are for Windows and are skipped there. Not all: some now start the real Python on a Mac too, and `tests/test_processes.py` reads the guide as it loads.
