# Implement round 1

Branch `short-body`, worktree `.claude/worktrees/short-body` on the Windows PC, built from `origin/main` at 176dbfc5.
Merging into main is left to whoever moves the item on.

## What was done

1. **The tests, seen to fail** (plan step 1, with the acceptance's additions 2 to 4).
   - `tests/test_web_page.py`: the helpers `closed_without_answer` (its socket opened with `with
     socket.create_connection(...)`) and `short_post`, and four tests: criteria 1, 2, 5 and 6. The criterion 5 test sets
     `server.socket.settimeout(5)` before `server.get_request()`.
   - `tests/test_browser_check.py` and `tests/test_browser_share.py`: one test each (criteria 3 and 4), importing the two
     helpers from `test_web_page`.
   - The criteria 1, 3 and 4 tests set `idle` back to 10 before their follow-up request.
   - Run by name on `origin/main`'s code, with `-n 0 -p no:randomly`, on Windows: 6 failed.
     - Criteria 1 to 4: `TimeoutError: timed out` from the helper's 5 seconds (`tests\test_web_page.py:192`): the server
       never closed the connection.
     - Criterion 5: `AttributeError: type object 'QuietServer' has no attribute 'idle'`.
     - Criterion 6: standard error held "Exception occurred during processing of request from ('127.0.0.1', 0)" and the
       `TimeoutError` traceback.
2. **The limit** (plan step 2). `leafpeek/host/quiet_server.py`: `idle = 10` with its comment; `get_request` gives the
   accepted socket `settimeout(self.idle)`; `handle_error` is quiet about `TimeoutError` as well as `ConnectionError`. The
   docstring gains a third point, which also says that a server holding a connection open with no data for more than 10 s
   (a long poll, a WebSocket) must set a larger `idle` (acceptance addition 6).
   - The six new tests pass. The two tests that talk to `web_page`'s server take about 1 s each, the two others 0.5 s.
   - With only the `settimeout` line taken out: the five tests of criteria 1 to 5 fail again (criterion 6 passes). With
     only `TimeoutError` taken out of `handle_error`: criterion 6's test fails again, and the other five pass. Both put
     back.
3. **Documentation Sync** (plan step 3). `docs/displays.md`, "On a web page": the sentence of criterion 8, after the
   paragraph on what `/send` answers. No other entry fires, as the plan's table says.
4. **The review's notes on the documents.** The plan's Files table now says four tests in `tests/test_web_page.py`, with
   both helpers (addition 1). The spec's Risks now say that `http.client`'s timeout is on each socket operation, not 4
   seconds in total (addition 5).

## Test result

Run just now in this worktree on Windows, with the main tree's `.venv` by its path:

- `tests/test_web_page.py`, `tests/test_browser_check.py` and `tests/test_browser_share.py`, in one process: 78 passed.
- `leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors.
- `leafpeek run` from this worktree (`PYTHONPATH` set to it), with `LEAFPEEK_DATA` on a scratch folder, in a process
  group of its own: `GET /` and `GET /view` at http://127.0.0.1:8770 answered 200. Ctrl+Break stopped it with exit code 0
  and no traceback.
- **Not run:** the full suite (plan step 4), and `tests/test_run.py` and `tests/test_host.py` (plan step 2). The
  orchestrator asked for only the changed test files, to keep the Windows PC free for the two-computer test. The change is
  in `QuietServer`, which only these three servers use.

## What the plan or spec got wrong

Only the two document slips the acceptance named (the count of tests, and `http.client`'s timeout). Taking
`TimeoutError` out of `handle_error` fails only criterion 6's test, as the plan expected: the standard library's handler
catches a time-out on a read itself, so the other tests never reach `handle_error`.

## Merging

Web app child 3 (`web-app-child3`) also adds tests at the end of `tests/test_web_page.py`. Whichever lands second keeps
both; nothing else overlaps.

## Records changed

None: capabilities.yaml declares no changes, and no taxonomy term or capability record changed.

## Rejections answered

None; this is the first round.
