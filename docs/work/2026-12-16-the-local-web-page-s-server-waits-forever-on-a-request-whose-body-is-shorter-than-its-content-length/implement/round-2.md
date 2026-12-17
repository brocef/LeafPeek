# Implement round 2

Branch `short-body`, worktree `.claude/worktrees/short-body` on the Windows PC, rebased onto `origin/main` at d9ff91f3.
Merging into main is left to whoever moves the item on.

## Review round 1's two fixes

1. **`QuietServer`'s docstring no longer names a long poll.** A handler that waits before it answers has no read or write
   pending, so the limit never applies to it. The docstring now says that a server that waits more than `idle` seconds for
   the other side to send (a WebSocket), or whose one write of an answer can take longer, must set a larger `idle`. It also
   says that a long poll is not limited, and why. The spec and the plan never gave the long-poll example. It stays in round
   1 and in the acceptance comment, which are records of what was said then.
2. **The criterion 5 test makes and closes each server in turn.** It loops over three functions that make the servers,
   so if `Check(...)` or `Share(...)` raises, the servers made before it are already closed.

## The rebase

- `tests/test_browser_check.py` and `tests/test_browser_share.py`: refused-origin's `from test_web_page import
  refused_before_the_body` and this item's import are joined into one line:
  `from test_web_page import closed_without_answer, refused_before_the_body, short_post`.
- `tests/test_web_page.py`: web app child 3's tests and this item's both stay, the web app's first.

## Test result

Run just now in this worktree on Windows, with the main tree's `.venv` by its path, in one process:

- `tests/test_web_page.py`, `tests/test_browser_check.py` and `tests/test_browser_share.py`: 96 passed, 1 failed.
  - The failure is web app child 3's
    `tests/test_web_page.py::test_a_listed_path_with_a_colon_or_leading_out_through_a_link_is_never_served`:
    `FileNotFoundError: [Errno 2] No such file or directory: 'a:b.js'` when the test writes that file, at line 580.
  - It fails the same way on `origin/main` (d9ff91f3), run in a temporary worktree outside the home folder. On Windows a
    name with a colon cannot be made as a file: `a:` names a drive. Not this item's; for the orchestrator to file.
- `leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors.
- **Not run:** the full suite on Windows. It waits until after the owner's two-computer test. The Mac ran it at review
  (4321 passed, 112 skipped).

## Records changed

None.

## Rejections answered

Review round 1 ended DONE with the two fixes above; both are made.
