---
verdict: accepted
judges: 1
---

# QA round 1

This is a developer tool, not a feature. Under the owner's standing rule, a non-feature item at qa is accepted for the owner. The orchestrator ran each scenario on the owner's Mac, in the branch's worktree at d724c0e0, with the project's `.venv`, just now.

1. **Passed.** `tools/test.py --help`:
   - Exit 0. The first line is "usage: python -m pytest [options] [file_or_dir] ...".
   - No "The timing tests, in one process:" line, and no test-count line.
2. **Passed.** `tools/test.py --co -q`:
   - Exit 0, ending with "8529 tests collected in 0.63s".
   - The list includes the timing test `test_lookups_are_quick`.
   - No timing-pass line.
3. **Confirmed unchanged:**
   - **With no options:** `tools/test.py` ran both passes. The first gave 8353 passed and 154 skipped. Then came "The timing tests, in one process:", with 20 passed and 2 skipped. Exit 0. This was the full run on 2de36696.
   - **With `--setup-plan`:** `tools/test.py --setup-plan -q tests/test_tools_test.py` still printed "The timing tests, in one process:" and ran that pass, exit 0.

**Not tested:** Windows. The change is plain Python with no code for one system.
