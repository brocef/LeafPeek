---
verdict: accepted
judges: 1
---

# Review round 1

The orchestrator, who had not built it, read the change at 440f43e3 with one question above all: can it delete anything but the folder that this very run made? It cannot: the name comes from the process's own mkdtemp, and it is deleted only at the very end and only when nothing failed.

**Runs on 440f43e3.** Windows: Python 14,495 passed, timing 139, and neither run left a folder. Mac: tests/test_conftest.py and tests/test_no_fixed_sleeps.py, 126 passed.
