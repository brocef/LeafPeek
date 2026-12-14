---
verdict: accepted
judges: 1
---

# Review round 1

The reviewer was Codex, read-only, for the Mac session. It did not write the code. It reviewed the change at e196496, and
its two points are fixed in 66ea6df. The author (the Windows session) checked those fixes.

## Checks

- On 0f63f6a (now 66ea6df after a rebase onto main), `tests/test_processes.py` and `tests/test_desktop.py`: 40 passed,
  2 skipped. The outlives test ran its 10 rounds.
- Whole Windows suite on 95ce224 (the same code, before the test-only and wording fixes): 2390 passed, 249 skipped,
  0 failed.

## Criteria

1. **Met.** `_detached` passes `DETACHED_PROCESS` in both starts (`leafpeek/platform/win/processes.py`). Codex found no
   defect in the flags or their callers.
2. **Met.** The flags test records every attempt with `Refusal(5)`. It expects `DETACHED_PROCESS` in both starts and
   `CREATE_NO_WINDOW` in neither, and it failed before the fix.
3. **Met.** The outlives test runs 10 rounds on Windows and 1 on POSIX, with fresh files each round, bounded waits and a
   1 s survival check. It failed before the fix and passes in every run since.
4. **Met.** `test_on_windows_a_command_as_one_string_is_given_to_the_program_as_written` still reads a detached child's
   output from its pipe, and `test_desktop.py` passes.
5. **Met.** Only `leafpeek/platform/win/processes.py` changes among the code.

Capabilities: none changed, as `capabilities.yaml` says.

## Fixed during review (Codex)

- `docs/design.md` section 5 presented the console's part as observed. It now says "suspected", as the docstring and spec
  do.
- In the outlives test, the wait for the editor to end sat outside `finally`, so a failing round could leave the editor
  running. It is now in `finally`, bounded at 15 s, and asserted after it. The problem was there before this change.
