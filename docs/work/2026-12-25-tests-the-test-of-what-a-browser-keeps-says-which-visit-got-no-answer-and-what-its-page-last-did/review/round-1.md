---
verdict: accepted
judges: 1
---

# Review round 1

The orchestrator and a fresh reviewer read f494bd1d. The reviewer ran the four browser test files once on the Mac. Two findings, both mended by the orchestrator in the commit after it:

1. **The helper held a killed browser until the next one had started.** On Windows the programs that it started end only once nobody holds it, so they could have met the next browser at the same profile. It is let go at the end of each visit. Suspected by reading, not seen.
2. **A browser that hung for 20 seconds after it was asked to end** used to fail the test, and no longer did. It does again, unless the test failed already.

After that all 61 tests of the five browser files and of the check for fixed waits passed on the Mac, none skipped. No test makes a browser hang at its end. Windows runs them with the full suite before the merge.

## The full runs at 3d9b0403, both items together

- **Mac:** 16,833 passed, 221 skipped; timing 146 passed, 2 skipped.
- **Windows:** 16,521 passed, 517 skipped; timing 144 passed, 5 skipped. The four files of browser tests ran, and passed once more on their own.
