---
verdict: accepted
judges: 1
decided-by: the owner
---

# QA, round 1

**The verdict is the owner's.** On 2026-12-20 the owner approved the two new test-only packages (`pytest-xdist` 3.9.0 and
`execnet` 2.1.2) and merging the faster test runs. The item waited at qa for that review, as its spec's "Review before merge"
says. The branch was merged into main as aea37db4, after the runs below.

Scenarios from the revised QA plan of 2026-12-16 (with scenario 2 as changed that day).

## 1. `tools/test.py` on the Mac: passed, but slower than the 2-minute target

- Run on `test-speed-mac` at 5815c3f6 (main at d9244640 merged in), 2026-12-20, 18:13 to 18:17.
- Parallel pass: 8,309 passed, 154 skipped, in 212.71 s. Timing pass: 20 passed, 2 skipped, 8,463 deselected, in 11.08 s.
  Exit code 0, no FAILED or ERROR lines.
- **Time: about 224 s against the target of 120 s.** The earlier measure of 131.6 s (implement round 1) was on 5,515 tests;
  today's run has 8,331, about half as many again, since main gained tests. LeafPeek's `browser-app` was also running during
  it. The owner had already seen that 131 s missed the target and approved the merge.

## 2. Two runs at once: passed (implement round 1)

Not run again in qa. Implement round 1, "Criterion 3 is met on the Mac": on e293c413, five times, two parallel passes were
started together and all ten passed, in 139 to 150 s each. The timing pass also passed beside a parallel pass. No change
since then touches how runs share the machine.

## 3. `tools\test.py` on the Windows PC: passed

- Run by the Windows session on 5815c3f6, 2026-12-21, 00:10:40 to 00:18:44 EST, with MapleStory closed.
- Parallel pass: 8,001 passed, 446 skipped, in 427.20 s. Timing pass: 18 passed, 5 skipped, 8,446 deselected, in 21.02 s.
  Exit code 0, no FAILED or ERROR lines.
- About 8.1 minutes, against 33.5 minutes for the last one-process run on main there.

## 4. `browser-app --port 0`: passed (implement round 1 and the suite)

Not run by hand in qa, so as not to start a second reader of the running share. Implement round 1 found that `browser-app`
already took `--port 0` and printed its page's address when ready, so no product change was made. The test in
`tests/test_browser_share.py` that starts `browser-app --port 0 --share` and reads that line (line 438) passed in both runs above.

## Did not change

No product code changed apart from tests. LeafPeek's `browser-app` ran on main's code from 10:24 on 2026-12-20, reading
the Windows share through a long play session, with no change from this item in it.

## Follow-ups

- `2026-12-20-tools-test-py-help-only-prints-the-help-and-runs-no-tests`: `tools/test.py --help` prints the help and then
  still runs the timing pass.
