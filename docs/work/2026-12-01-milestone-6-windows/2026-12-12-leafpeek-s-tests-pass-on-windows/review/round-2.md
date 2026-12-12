---
verdict: rejected
judges: 1
---

# Review, round 2

A check that round 1's sixteen fixes landed (94bc7e5 against 7452c98), by an adversarial code reviewer (read only; HEAD and status
unchanged), decided by the orchestrator. Fourteen landed cleanly. The nesting scanner is linear (100,000 \" pairs in 0.012 s) and
matched a byte-by-byte reference on 200,000 random inputs. Two landed with a problem, both belonging to this change:

1. Fix 5 is not applied everywhere: tests/test_processes.py:117, the child program that is the model of a stop handler, still
   installs handle(stop.set) and waits on stop.wait(0.1), the pattern fix 5 bans. Use the list-append pattern with time.sleep.
2. Fix 16 lets plugins be touched from two threads. After STOP_WAIT runs out, stop() calls _plugins.close() and engine.stop()
   while the host thread may still be inside _step; when that step moves on, Plugins.step / Running.step can see a process that
   close is ending, call crashed() and process.end(0.0) from the second thread, reopen the reap race posix.py:46-49 closes, write
   to closed plugin logs, or start a plugin again after shutdown. Have Plugins.step (and Running.step) return at once when
   Plugins._closed is set, and correct the _Process.end docstring (plugins.py:376-380). Add a test: a step held past STOP_WAIT,
   then released after close, starts and ends nothing.

Also, small: test_browser_share.py:291 asserts until(answers, 20); base.py:195-196 names the Windows case for end_all's False
(Windows refused to end the job).

Next: these four, then the orchestrator checks they landed (round 3).
