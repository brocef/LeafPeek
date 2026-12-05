# Implement round 1: `leafpeek host-process`

## What was done

1. `leafpeek/host/process.py`: `Host(PushInput(), FOLDER, plugins)` driven by framed messages (a 4-byte length,
   then a 1-byte kind) on standard input and output. In: `P` pictures, `M` display messages, `G` page requests. Out:
   `V` views (when they change, at most 10 a second), `G` pages, `E` problems. Standard output is kept for messages
   by duplicating it and pointing descriptor 1 at standard error.
2. Input JSON refuses NaN, Infinity, numbers too large to be finite, and nesting deep enough to exhaust the stack.
   An answer that cannot be encoded becomes a problem answer.
3. Ending: input closed → exit 0; a message over 64 MB or of an unknown kind → `E`, then exit 2; nobody reading the
   output → exit 2 (the views thread wakes the main thread with SIGINT); SIGINT or SIGTERM → exit 130. Signals
   interrupt only while the process waits for input. Elsewhere they are noted, so `host.stop()` is never cut short,
   and once it has finished they are ignored. Plugins always get their 2 seconds to save.
4. The command `host-process` is added to `leafpeek/cli.py`.
5. `tests/test_host_process.py`: criteria 1 to 6, plus refused NaN, `1e999` and deep nesting; a reader that goes
   away; SIGTERM after a session (state saved, exit 130); and SIGTERM from 0 to 400 ms into stopping (never killed by
   the signal itself).
6. Records: capability `host/process` (Supported), taxonomy `host-process`, and "A host in a process of its own" in
   `docs/displays.md` with the table of messages.
7. By hand: a recorded 2560 × 1440 picture gave views at scale 2, with level 43, EXP, HP, MP, name and job in the
   Debugger, and exit 0.

## Test result

`.venv/bin/pytest -q`, run just now: 575 passed, 4 skipped. The host process tests also passed in three copies run
at once. `leafpeek check-rules leafpeek/` exits 0; `tcw validate`: 0 errors.

## What the plan or spec got wrong

- The spec gave no rule for a reader that goes away, or for signals. Both are now defined and documented.
- The spec did not say that a parent that closes the input must keep reading the output; `docs/displays.md` now
  says so.
- Windows has no `signal.pthread_kill`: there, a reader that goes away is noticed only when the input closes.

## Rejections answered

None (first round).
