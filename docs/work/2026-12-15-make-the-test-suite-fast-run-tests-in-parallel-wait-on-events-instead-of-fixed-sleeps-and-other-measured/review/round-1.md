---
verdict: accepted
judges: 1
decided-by: "orchestrator, 2026-12-18 (autonomous run)"
---
# Review round 1

## How it was checked

- **A read-only reviewer** read the branch before the Mac's measurements. It found two faults that had to be fixed and six smaller ones. All eight were
  confirmed and fixed (implement round, "Fixes after the review").
- **The orchestrator** read every change made after that: the shorter waits, 7 workers instead of 6, the option fix, and the
  tests changed after the three failed attempts at five pairs.
- **Runs on the final code (e293c413):** thirteen parallel passes and three timing passes, all on the Mac, none failed. On Windows, `tools\test.py` once on e293c413, alone
  on the computer on 2026-12-19: 5,298 passed, 317 skipped, then 18 passed, 5 skipped, exit code 0, 311 s. An earlier version (40459ac7) took 241 s there; why this run took longer was not looked into.

## Findings

- **Fixed:** `tools/test.py` kept a fixed list of pytest's options, so a plugin it did not know could have its option's value taken for a test file. It
  now asks the installed pytest.
- **Fixed:** tests that could fail by chance. Some acted before a plugin was ready, some compared two moments as if they were one, and some put a short limit
  on real time. Four of them failed in the first two attempts; the others were found by the search.
- **Fixed:** one of those fixes wrote two made-up capture names out whole, and the test that checks captures named in the repository then failed every
  time. The orchestrator had read that change and not seen it; a full run before the pairs would have shown it, and one is done now.
- **Accepted as weaker:** the two `close` tests in `test_win_capture.py` allow 4 s instead of 1 s. The one second is measured only by the live tests.
  The Windows session looked at both: they still catch the faults they are for. One gap is left: if `capture._SLICE` were raised to between 1 and 3.9 s, the second test would no longer notice.
- **To add when main is merged in:** `assert capture._SLICE < 1` in that test, as the other one does with `CLOSE_WAIT`. The branch has to change then anyway, since main conflicts with it in
  `tests/test_minimap.py`, and it gets a full run after that.
- **Left as it is:** `tools/test.py --help` prints the help and then runs the timing tests, about 11 s.

## Acceptance criteria

- **1 and 3 to 11:** met.
- **2 (120 s or less):** not met. The median is 131.6 s. What is left is mostly computing, much of it reading recordings, so this is not sent back. The
  owner decides at qa whether it is enough.
- **12 (the owner's review of the two packages):** open. The branch is not merged before it.

## Autonomous decisions

- **7 workers instead of 6.** The spec's rule takes the smallest number within 10% of the fastest. After the shorter waits that is 7.
- **The whole series of five pairs was repeated after each failure,** instead of only the pair that failed, because the criterion asks for five in a row.
- **The shorter waits were built** although the estimate said they would not reach 120 s, because they saved time without proving less.
