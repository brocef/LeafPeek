---
verdict: accepted
judges: 1
---

# Review round 1

Reviewed by the orchestrating session, reading the diff of commit 3d9a1f1 against its spec and plan.

- **Cause.** Agreed: the test asked for the capture before the discard thread had marked its task, so under load the capture
  could come first and be saved, which is correct behaviour. The product code is unchanged.
- **Fix.** `held_move` now yields a `HeldMove` whose `reached` event is set in the patched `_move`, which the discard reaches
  only after marking its task. The refused-capture test waits for it, and so does the slow-move test, which had the same gap.
- **Evidence.** The builder reproduced the failure by delaying the discard thread by 0.5 s (old test failed with
  `('saved', 't-3')`), then ran the fixed tests 30 of 30 times with the delay, and 566 rounds alongside a full suite.
- **Left alone.** `test_a_slow_report_does_not_hold_the_lock` can pass without testing what it names, but cannot fail; it uses
  another fixture. Filed separately rather than widened here.
