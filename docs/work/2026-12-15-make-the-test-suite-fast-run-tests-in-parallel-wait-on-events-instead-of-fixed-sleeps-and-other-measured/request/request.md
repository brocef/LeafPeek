# Make the test suite fast: run in parallel, no fixed sleeps, and whatever else measurement shows

## Why

The full suite (about 3,950 tests) takes 12 minutes on a quiet Mac and 16 or more when other runs share the machine. Every
change runs it at least once before merging, often twice, so it is the slowest step in every item. Agents running several
suites at once make each slower, and timing tests then fail under load.

## What is asked (owner, 2026-12-15, high priority)

1. **Measure first.** A run with `--durations=50` on a quiet machine, and the time per test file, written into the spec, so
   each change below is judged by what it saves.
2. **Run in parallel.** Use pytest-xdist (`-n auto`, as a development dependency), or an equivalent, so the suite uses the
   machine's cores. Make every test safe to run beside others: its own temporary folders, no fixed ports or shared files, and
   the guard in `tests/conftest.py` (thread check, refused writes) working per worker. Timing tests (for example the shop
   recording's 50 ms frame test and the minimap's speed test) must not fail because of other workers: run them in their own
   pass, or measure them so load cannot decide them.
3. **No fixed sleeps.** The owner's rule: tests never wait a fixed time. Replace every `time.sleep` in the tests (77 today)
   and every fixed wait in test helpers with waiting on the event itself (an event, a condition, a file appearing, a line of
   output, a process ending), with a time limit only as a safety net that fails the test. Add a check (a test or a
   `check-rules`-style scan) that refuses `time.sleep` in `tests/`, with any real exception named and explained.
   Look for fixed sleeps in the product code the tests wait on, too.
4. **Anything else the measurement points to:** for example sharing one started program across tests where that is safe,
   cheaper start-up for the programs tests start, fewer repeated expensive fixtures, or a quick set for development and the
   full set before merging. Each with its measured saving.
5. **Document how to run the tests** (CONTRIBUTING.md, AGENTS.md, the implement rule in `.tcw/tcw-config.yaml`): the parallel
   command, the timing pass, and the quick set if there is one. Works on Windows too (`.venv\Scripts\pytest`).

## Done when

The full suite on a quiet Mac takes a small fraction of today's time (the spec sets the target from the measurement), passes
repeatedly in parallel, has no fixed sleeps in `tests/`, and the documents say how to run it.

## Ideas to gather

Ask Codex for ideas once it is available again (its usage limit ends 2026-12-19); until then the local model and a reviewer
agent may be asked.
