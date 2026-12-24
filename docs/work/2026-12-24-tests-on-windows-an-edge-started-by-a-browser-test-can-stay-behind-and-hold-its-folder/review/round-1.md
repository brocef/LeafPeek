---
verdict: accepted
judges: 1
---

# Review round 1

The orchestrator, who had not built it, read the change at 915c0bf7: a browser that a test starts on Windows goes into a job object of the program that started it. Shown by a test that kills that program: it failed before the change, and passes in under a second after it.

**Runs on 915c0bf7.** Windows: Python 14,489 passed, timing 139. Mac: the browser tests, 45 passed; the new test is skipped there, since macOS has nothing of the kind.
