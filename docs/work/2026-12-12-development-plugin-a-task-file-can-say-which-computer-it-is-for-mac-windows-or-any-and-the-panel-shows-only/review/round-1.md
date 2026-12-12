---
verdict: accepted
judges: 1
---

# Review, round 1

Reviewed by an adversarial code reviewer (DONE, merge with notes), decided by the orchestrator.

## What was checked

- Hidden tasks cannot be reached: Previous/Next, the starting task, the "N of M" count and the buttons use only the tasks
  that fit; a `collected` message for a hidden task changes no count (an existing check in tasks.py).
- `_Process` is built in one place (plugins.py), with `tasks_folder` and `on_collect` by position and `pictures_from` by name.
- Old host with new plugin shows every task with the "not known" row; new host with old plugin ignores the extra key;
  collectors without the attribute are read with `getattr(..., None)`; a plugin without leave to collect never gets the value.
- `true`, `1`, `Mac` and `''` are refused with the exact message; tests/test_tasks.py still loads every real task file.

## Notes accepted and fixed (implement round 1 follow-up)

1. `Panel.__init__` turns any `pictures_from` other than mac or windows into None (it raised KeyError for "linux" when built
   directly); a test tries "linux", "" and 5.
2. docs/recordings.md: the "not known" row appears only when at least one listed task is for one computer.

Not acted on: `LocalCapture.pictures_from` asks the operating system rather than the injected platform (correct today, since
the injected platform is always this computer's); a few tests that pass without the change are kept as guards.

## Checks

- Full suite on the Mac after the follow-up: 1999 passed, 4 skipped. check-rules exit 0; `tcw validate` clean.

## Left for other items

The frame stream must tell a running plugin where its pictures come from, and decide between the picture source and the
computer that stores the results (the frame-stream item of milestone 4 / Windows part 5).
