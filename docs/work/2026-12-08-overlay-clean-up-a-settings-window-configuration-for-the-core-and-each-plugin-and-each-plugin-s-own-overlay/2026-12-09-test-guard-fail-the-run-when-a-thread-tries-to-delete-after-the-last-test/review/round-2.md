---
verdict: accepted
judges: 2
---

# Review, round 2

Separate read-only reviewer (tcw:reviewer), on the uncommitted tree against efff7c4. Round 1's scratch tests were rerun
with the new conftest.py copied in, and HOME set to a scratch folder.

## Checks

- Full suite: 1638 passed, 4 skipped, in 300.0 s.
- test_conftest.py and test_clips.py: 65 passed.
- check-rules exit 0; `tcw validate` clean; HEAD and git status unchanged.
- ~/LeafPeekData: the owner's live `leafpeek run` had only its four log files open. A listing taken before and after
  the run, leaving out logs/, was identical, and `find -newer <marker>` printed nothing at all.

## Round 1's findings

- A (links): fixed.
  - All 28 cases round 1 refused are still refused, and the link-removal hole is now refused too.
  - Also refused, with nothing changed:
    - remove, unlink, rename and replace of a link pointing out;
    - lchmod, lchown, and chmod or utime with follow_symlinks=False on such a link;
    - chmod, chown, utime and open("a") through a link pointing in;
    - rename, remove, rmdir, symlink and link through a folder link into the protected folder.
  - With round 1's rule put back, the three new cases of criterion 2 fail.
- B (threads started outside Python's threading module): fixed. Round 1's dummy-thread file now passes with exit
  status 0.
- E: both limits are named in the spec's Non-goals, AGENTS.md and the conftest docstring. They still get through, as
  named.
- C (criterion 12, restated): met, and the measurement is a fair basis for it.
  - Under the same load (runs 4 to 8), HEAD's median was 289.14 s and this change's 309.85 s: 20.7 s, or 7.2%.
  - The bound is 37.0 s (10% plus 8.1 s for the new tests). Back-to-back pairs gave +4.9%, +8.0% and +6.5%.
  - The spread on each side (about 3 and 8 s) is well inside the 16 s of margin.

## Nothing round 1 got right has broken

- Late threads are still blamed on the right test.
- Threads after the last test are refused, and the run exits 1.
- A temporary folder inside the home folder ends the run with a clear message (exit status 4).

## Findings

Belongs to this change; recorded here, no code change:
1. The guard also refuses os.lchmod on a link outside the protected folder that points into it, though that changes
   only the outside link. Stricter than needed, and harmless, like the reverse case round 2 names.

Named limits, beside round 1's finding D; noted, not filed:
2. A refusal by a thread that Python's threading module did not start is still refused, but it is blamed on whichever
   test is running then. Nothing waits for such a thread after the last test, so the end-of-run check may not see it.
