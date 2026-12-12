---
verdict: accepted
judges: 3
---

# Review, round 3

Checked by the orchestrator, as agreed in review round 2 (both reviewers judged the remaining fixes small enough that confirming
each landed is enough; no further full review).

## Confirmed in the code (743c40d)

- Fix 1: the DwmGetWindowAttribute declaration is on its own line in `_system.py`; a Windows test checks every declared
  function's types and fails on round 2's file. No other literal PowerShell escape in code.
- Fix 2: tests/test_os_boundary.py counts os.waitid, os.P_*/os.W*, os.add_dll_directory, os.O_BINARY, os.getloadavg, and
  any hasattr, or getattr with a default, on os, sys or signal; ALLOWED is 16 sites in 7 files, each with the part that empties it.
- Fixes 3-8 as listed in implement/round-3.md; the Windows session reports each rewritten test seen failing on the earlier code.

## Checks

- Windows (the Windows session, game open, LEAFPEEK_LIVE=1): 132 passed, 1 skipped; check-rules exit 0.
- Mac, on the branch merged with main: 2076 passed, 20 skipped; check-rules exit 0; `tcw validate` clean.

## Still for a person

Design section 2 asks a person to review every platform-layer change and dependency against the rules: the QA plan (comment
20261212T162056Z) and the package list in implement/round-2.md are for the owner's QA.
