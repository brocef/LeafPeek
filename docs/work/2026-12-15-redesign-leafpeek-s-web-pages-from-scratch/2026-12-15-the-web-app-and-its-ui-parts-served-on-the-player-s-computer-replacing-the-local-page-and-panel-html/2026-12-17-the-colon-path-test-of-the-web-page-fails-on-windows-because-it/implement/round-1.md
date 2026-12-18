# Implement round 1

Branch `colon-path`, worktree `.claude/worktrees/colon-path` on the Windows PC, rebased onto `origin/main` at 1fa3dda7.
Merging into main is left to whoever moves the item on.

## What was done

1. **The test** (plan step 1). In `tests/test_web_page.py`'s
   `test_a_listed_path_with_a_colon_or_leading_out_through_a_link_is_never_served`:
   - `a:b.js` is written inside `try`/`except OSError` (D1). On Windows, where `a:` names a drive, it is only listed.
   - `colon.js:stream` is written on every system and listed (D2). On Windows it is a hidden stream of `colon.js`.
   - The docstring says what each name checks on Windows and on the Mac. The assertions are unchanged.
2. **Documentation Sync** (step 3). Each row of the plan's table was checked; none fires, and nothing was written.

## Test result

Run just now in this worktree on Windows, with the main tree's `.venv` by its path, in one process:

- `tests/test_web_page.py`: 45 passed (criteria 1, 2).
- **Criterion 3** (step 2). With `or ":" in path` taken out of `_plain` in `leafpeek/host/web_page.py`, the test failed:

  ```
  E       assert [404, 200, 404] == [404, 404, 404]
  E         At index 1 diff: 200 != 404
  1 failed in 0.71s
  ```

  The listed names are, in order, `a:b.js`, `colon.js:stream` and `link.js`. The server served the stream (200), and
  `a:b.js` was still refused (404) without the colon check, as the spec's table says. The code was put back; `git diff
  leafpeek` is empty.
- `leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors.
- **Not run:** the full suite on Windows. It waits until after the owner's two-computer test; the Mac runs it at review.

## What the plan or spec got wrong

Nothing.

## Records changed

None: capabilities.yaml declares no changes, and no taxonomy term or capability record changed.

## Rejections answered

None; this is the first round.
