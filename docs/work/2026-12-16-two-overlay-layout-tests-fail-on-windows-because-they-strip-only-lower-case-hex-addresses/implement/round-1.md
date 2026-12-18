# Implement round 1

Branch `layout-hex`, worktree `.claude/worktrees/layout-hex` on the Windows PC, built from `origin/main` at 3e131164.
Merging into main is left to whoever moves the item on.

## What was done

1. **The helper's test, seen to fail.** `tests/test_overlay_layout.py`: after `without_addresses`,
   `test_an_address_is_taken_out_whatever_the_case_of_its_letters`, with a small class `Written` whose `repr` is the text
   it keeps. Run by name with today's pattern, on Windows, it failed on the upper-case address:

   ```
   E       AssertionError: assert '[<function>,...1E4282B3A00>]' == '[<function>, <function>]'
   E         - [<function>, <function>]
   E         + [<function>, <function g.<locals>.h at 0x000001E4282B3A00>]
   ```

2. **The pattern.** `without_addresses`'s `0x[0-9a-f]+` became `0x[0-9A-Fa-f]+` (D1). The docstring is unchanged. Steps
   1 and 2 are one commit.
3. **The spec's Sweep**, as the plan's acceptance asked: one more line, saying `tests/test_task_folders.py:183`
   (`[0-9a-f]{7,}`) matches a git commit id, which git writes in lower case on every system.
4. **Documentation Sync.** Each row of the plan's table was checked; none fires, and nothing was written.

## Test result

Run just now in this worktree on Windows, with the main tree's `.venv` by its path, in one process (`-n 0`):

- The new test: 1 passed.
- `tests/test_overlay_layout.py -k "wrapped_row_that_fits or every_line_shown_draws_as_today"`: 2 passed, in each of 5 runs
  in a row (criterion 1). Before the fix these two failed on Windows.
- The whole of `tests/test_overlay_layout.py`: 109 passed, 2 skipped (criterion 3).
- `leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors.
- **Not run: the full suite (plan step 4, criterion 4).** The orchestrator asked for only these tests, to keep the Windows
  PC free for the two-computer test. The change is one regular expression in one test helper and one new test, both in
  this file.

## What the plan or spec got wrong

Nothing beyond the Sweep line the acceptance named.

## Records changed

None: capabilities.yaml declares no changes, and no taxonomy term or capability record changed.

## Rejections answered

None; this is the first round.
