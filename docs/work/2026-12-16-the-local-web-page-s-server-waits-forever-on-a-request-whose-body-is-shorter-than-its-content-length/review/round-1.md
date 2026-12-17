---
verdict: rejected
judges: 1
---

# Review round 1

Reviewed on the Mac by a read-only `adversarial-code-reviewer` that did not write the code: branch `short-body` at `d2aab69c`.
It ended DONE: nothing blocks the change. Rejected only so two small fixes land before the merge.

## What holds

- All three servers (`web_page.py:143`, `browser_share.py:114`, `browser_check.py:187`) build through `QuietServer`, and none
  sets `timeout`, so every accepted connection gets the limit.
- With `idle` lowered to 0.5 s nothing healthy was cut off: a `/latest` answered 1.5 s later, a 4,000,000-byte upload sent over
  about 3 s in pieces, and a 40,000,000-byte answer in 0.01 s. `host-process` uses standard input and output, not a socket.
- A fired limit prints nothing and releases the thread and the socket. All six build instructions of the plan review are in.
- Each test fails without the fix; none sleeps; none leaves a thread running. No co-author lines.

## Checks

Full suite on the Mac at `d2aab69c`: 4,321 passed, 112 skipped. `check-rules`: exit 0. `tcw validate`: 0 errors.

## Findings, both for implement round 2

1. `quiet_server.py:25`: the docstring's "a long poll" needs a larger `idle` is wrong (the example came from the plan review's
   instruction): a handler waiting before it answers has no read or write pending.
2. `tests/test_web_page.py`, criterion 5: the three servers are built in one list, so one that raises leaves the first unclosed.
