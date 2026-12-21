# Implement, round 1

Branch `test-help`, worktree `.claude/worktrees/test-help`. Answers no rejection (first round).

## What was done

1. **Tests first** (`tests/test_tools_test.py`), 25 new cases:
   - `test_an_option_that_only_prints_leaves_the_timing_pass_out`: 15 cases (the 12 spellings, `-xh`, `-qV`, and `--co` with
     a path and `-k`). Criterion 1.
   - `test_a_value_that_looks_like_such_an_option_keeps_the_timing_pass`: 7 cases (`-k h`, `-kh`, `-ph`, `-p h`, `-- -h`,
     `-k=-V`, `--setup-plan`). Criteria 3 and 4.
   - `test_every_option_that_only_prints_is_one_of_pytest_s`. Criterion 5.
   - `test_the_script_given_an_option_that_only_prints_runs_no_test`: `--help` and `--co`, run as a program in the small
     tree. Criterion 2.
2. **Seen failing before the fix** (criterion 6): `pytest -q tests/test_tools_test.py` gave 18 failed, 88 passed. The 18 are
   the 15 unit cases, the list check (no `ONLY_PRINT` yet), and both program cases, whose output ended with the timing
   pass's "1 passed, 1 deselected". The 7 "keeps the timing pass" cases passed, as they should on the old code; they were
   seen failing (7 failed) against a deliberately broken match that looked at values and took `--setup-plan`, then the
   fixed file was put back.
3. **The fix** (`tools/test.py`): `ONLY_PRINT`, the list of names; `Part.options()`, the options a part gives (each letter
   of short options written together, up to the one whose value follows; none for a path, a value or `--`); and `passes`
   leaves the timing pass out when a part gives one of them, beside the `-n 0` rule. The module docstring says so.
4. **Documentation Sync**: `CONTRIBUTING.md` ("Running the tests") has a short paragraph on the rule. `AGENTS.md`,
   `docs/design.md` and the release notes do not fire (the command, the two passes and what players see are unchanged).

## Test result (run just now)

- `pytest -q tests/test_tools_test.py`: 106 passed.
- `pytest -q tests/test_no_fixed_sleeps.py`: 39 passed.
- By hand on the real tree: `tools/test.py --help` printed pytest's usage line, no "The timing tests" line, exit code 0,
  in 0.35 seconds (it took about 12 before).
- `python -m leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0. `tcw validate`: 0 errors, 0 warnings.

## What the plan or spec got wrong

- The plan did not foresee an existing test: `test_an_option_s_value_is_never_a_path_of_tests` used `--cache-show tests`
  and expected a timing pass. `--cache-show` is the only option besides `--debug` (whose value is a path) that takes an
  optional value, so the case stays, and for an option in `ONLY_PRINT` it now checks that there is no timing pass at all.
- The program test checks for a count such as "1 passed", not the word "passed": pytest's help itself says "(p)assed".

## Records changed

None. `capabilities.yaml` declares nothing; no taxonomy or capability record changed.
