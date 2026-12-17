# Implement round 1

Branch `refused-origin`, worktree `.claude/worktrees/refused-origin` on the Windows PC, built from `origin/main` at
f4e09879. Merging into main is left to whoever moves the item on.

## What was done

1. **The helper** (plan step 1, D1). `tests/test_web_page.py`: `refused_before_the_body`, beside `answer_without_a_body`,
   as the plan gives it, and `import http.client`.
2. **The check's cases** (step 1, D2, D3). `tests/test_browser_check.py` imports the helper. In
   `test_what_is_not_its_own_is_refused`, `too_large` calls it with `LARGEST + 1`, `origin` and `host` call it with the
   PNG's length, and `not_png` and `too_many_pixels` keep `post`, without the `host` and `origin` arguments. The assertions
   are unchanged.
3. **The share's cases** (step 2). `tests/test_browser_share.py` imports the helper; `host`, `origin` and `no_origin` are
   one branch calling it with the PNG's length. The other branches and the assertions are unchanged.
4. **The page's two refused requests** (step 3). `tests/test_host.py` imports the helper after its import from `fakes`.
   In `test_the_example_web_page`, the two refused `/send` posts (no `Origin`, then `http://elsewhere.example`) call it
   with the click's length; with the `GET /view` refusal, all three still give 403. The lines after are unchanged.
5. **Documentation Sync** (step 5). Each row of the plan's table was checked; none fires, and nothing was written.

## Test result

Run just now in this worktree on Windows, with the main tree's `.venv` by its path:

- `tests/test_web_page.py`, `tests/test_browser_check.py`, `tests/test_browser_share.py` and `tests/test_host.py`, in one
  process: 141 passed, 1 skipped (criterion 4).
- **Criterion 3, once, for `Check`.** A line reading the body (`self.rfile.read(<Content-Length>)`) was put first in
  `do_POST`, above the `Host`/`Origin` check: the same order the plan's move gives, in one line. Then
  `tests/test_browser_check.py::test_what_is_not_its_own_is_refused[origin]` failed after 10.01 s:

  ```
  E           TimeoutError: timed out
  ...\Lib\socket.py:729: TimeoutError
  1 failed in 10.71s
  ```

  The line was taken out again; `git diff leafpeek` is empty.
- **Criterion 2, the probe**, from a script outside the repository, against `Check`, `Share` and `web_page.listen(0)`
  from this worktree (`leafpeek` imported from the worktree). The body was 22,030 bytes for the two tools and the
  70-byte click message for the page:

  | Refusal | Headers, a 2 ms pause, then the body | Headers only |
  |---|---|---|
  | Check, wrong Origin | 100 of 100: `ConnectionAbortedError` | 300 of 300: 403 |
  | Check, wrong Host | 100 of 100: `ConnectionAbortedError` | 300 of 300: 403 |
  | Share, wrong Origin | 100 of 100: `ConnectionAbortedError` | 300 of 300: 403 |
  | Share, wrong Host | 100 of 100: `ConnectionAbortedError` | 300 of 300: 403 |
  | Page, no Origin | 100 of 100: `ConnectionAbortedError` | 300 of 300: 403 |
  | Page, wrong Origin | 100 of 100: `ConnectionAbortedError` | 300 of 300: 403 |

- `leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors.
- **Not run: criterion 5, the full suite on Windows.** As agreed at plan acceptance, it waits until after the owner's
  two-computer test, which needs this PC free; the Mac runs the full suite at review.

## What the plan or spec got wrong

Nothing. Criterion 3's planted change was one line that reads the body first, rather than moving the `Content-Length`
parsing; the order it tests is the same.

## Merging

The short-body item (under review) adds `from test_web_page import closed_without_answer, short_post` at the same place in
`tests/test_browser_check.py` and `tests/test_browser_share.py`. Whichever lands second keeps both lines (or joins them
into one import).

## Records changed

None: capabilities.yaml declares no changes, and no taxonomy term or capability record changed.

## Rejections answered

None; this is the first round.
