---
verdict: accepted
judges: 1
---

# Review round 1

**Who reviewed:** a separate, read-only `tcw:reviewer` agent that did not write the code. It loaded the stage text itself and ended `DONE`. The orchestrator checked its findings and wrote this round.

## Checks run (by the reviewer, on 2de36696)
- **Tests:** `pytest -q tests/test_tools_test.py tests/test_no_fixed_sleeps.py`: 145 passed.
- **Rules:** `check-rules`: exit 0.
- **TCW:** `tcw validate`: 0 errors, 0 warnings, 0 unresolved.
- **By hand:** `tools/test.py --help` exits 0 in 0.46 s with no timing pass. `tools/test.py --co -q` lists 8529 tests, timing tests included, with no timing pass.
- **Without the fix:** with main's `tools/test.py` and the new tests, 23 failed and 83 passed.
  - Of those, 18 are the new cases.
  - The other 5 are an older test, edited to name `ONLY_PRINT`, failing only because the name is missing.
  - The 7 "keeps the timing pass" cases passed there, as they should.
- **The platform check (by the orchestrator):** empty.

## Criteria
1. **Met:** each option that only prints leaves the timing pass out, including joined letters like `-xh` and `-qV`.
2. **Met:** `--help` and `--co` run no test, as the program tests and the runs by hand show.
3. **Met:** a value never counts as such an option (`-k h`, `-kh`, `-p h`, `-ph`, `-- -h`, `-k=-V`). The reviewer probed many more against the real option table, and every one came out right.
4. **Met:** `--setup-plan` keeps the timing pass.
5. **Met:** every listed name is one of pytest's options (pytest 9.2.0, xdist 3.9.0).
6. **Met:** the tests fail without the fix.
7. **Met:** the script's description and CONTRIBUTING.md, "Running the tests", say it.

**The list of options:** nothing is missing. Nothing listed needs the timing pass:
- `--co`: xdist turns itself off, so the first pass lists the timing tests.
- `--fixtures`: collects in the main process.
- `--setup-plan` and `--setup-only` are left out on purpose, as the spec says.

**Capabilities:** none declared, which is right for a developer tool. `tcw validate` passes.

## Findings
- **Defects:** none.
- **Optional, not acted on:**
  - The spec's line numbers for xdist are off by two.
  - `--fixtures` still starts workers in the first pass for nothing, as it did before this change.
