# Plan: the refusal tests read a refused request's answer without sending its body

Built in a worktree under `.claude/worktrees/` on a branch of its own, from `origin/main`, on Windows. Tests run with the
plain command from the worktree (`..\..\..\.venv\Scripts\pytest`).

Revised after the plan review of 2026-12-17 (REVISE): `tests/test_host.py`'s two refused `/send` requests are added, the
helper moves to `tests/test_web_page.py`, criterion 2 is the probe instead of 50 runs, and step 1's planted failure is
worded for a time-out or a closed connection.

## Files

| File | Change |
|---|---|
| `tests/test_web_page.py` | the helper `refused_before_the_body` (D1), beside `answer_without_a_body` |
| `tests/test_browser_check.py` | imports the helper; the `origin`, `host` and `too_large` cases use it (D2, D3) |
| `tests/test_browser_share.py` | imports the helper; the `host`, `origin` and `no_origin` cases use it (D2) |
| `tests/test_host.py` | imports the helper; `test_the_example_web_page`'s two refused `/send` requests use it (D2) |

No product file changes.

## Step 1: the helper, and the check's cases

**Changes** `tests/test_web_page.py`, after `answer_without_a_body`:

```python
def refused_before_the_body(address, path, host, origin, length):
    """The status of a POST whose headers promise `length` bytes that are never sent. A server that refuses before reading
    answers at once; one that waited for the body would give no answer within 10 seconds, which fails the test. The body is
    not sent because a server that has answered and closed makes Windows abort the connection when it then arrives, and
    throw the answer away."""
    connection = http.client.HTTPConnection(address, timeout=10)
    try:
        connection.putrequest("POST", path, skip_host=True)
        connection.putheader("Host", host)
        if origin is not None:
            connection.putheader("Origin", origin)
        connection.putheader("Content-Length", str(length))
        connection.endheaders()
        return connection.getresponse().status
    finally:
        connection.close()
```

(`import http.client` added at the top of `tests/test_web_page.py`.)

**Changes** `tests/test_browser_check.py`:

- Beside `from test_status_bar import EXPECTED, frame_with` (`:13`), add `from test_web_page import refused_before_the_body`.
- In `test_what_is_not_its_own_is_refused` (`:99-116`): the `too_large` branch becomes
  `status = refused_before_the_body(check.address, "/picture", check.address, f"http://{check.address}", browser_check.LARGEST + 1)`.
  A new branch for `origin` and `host`:
  `status = refused_before_the_body(check.address, "/picture", "evil.example" if change == "host" else check.address,
  "http://evil.example" if change == "origin" else f"http://{check.address}", len(png))`. The `else` branch keeps `post`
  for `not_png` and `too_many_pixels`, with the `host` and `origin` arguments dropped (they are now always `None` there).
  The assertions after the branches are unchanged.

**Done when:** `pytest tests/test_browser_check.py tests/test_web_page.py` passes. Criterion 3, once, for `Check`: in
`leafpeek/tools/browser_check.py`, move the `Content-Length` parsing and `body = self.rfile.read(length)` (`:160-168`)
above the `Host`/`Origin` check (`:157-159`). Then `pytest "tests/test_browser_check.py::test_what_is_not_its_own_is_refused[origin]"`
fails with no 4xx answer within 10 seconds: a `TimeoutError` today, or a closed connection (`RemoteDisconnected`,
`ConnectionResetError`) once the short-body item's limit is on `main`. Put the code back (`git diff leafpeek` is empty)
and copy the failure into the implement round.

## Step 2: the share's cases

**Changes** `tests/test_browser_share.py`:

- Beside `from test_status_bar import frame_with` (`:20`), add `from test_web_page import refused_before_the_body`.
- In `test_what_is_not_its_own_is_refused` (`:168-185`), the `host`, `origin` and `no_origin` branches become one:
  `status = refused_before_the_body(share.address, "/picture", "evil.example" if change == "host" else share.address,
  {"host": f"http://{share.address}", "origin": "http://evil.example", "no_origin": None}[change], len(PNG))`.
  The other branches and the assertions are unchanged.

**Done when:** `pytest tests/test_browser_share.py` passes.

## Step 3: the page's two refused requests

**Changes** `tests/test_host.py`:

- Add `from test_web_page import refused_before_the_body` after `from fakes import FakeClock, FakeGame, fake_platform`,
  the file's import from another test module.
- In `test_the_example_web_page`, line 501's assertion becomes:

  ```python
  page = f"127.0.0.1:{server.server_port}"
  assert refused_before_the_body(page, "/send", page, None, len(click)) \
      == refused_before_the_body(page, "/send", page, "http://elsewhere.example", len(click)) \
      == ask("/view", Host="elsewhere.example")[0] == 403
  ```

  The next lines, which check that the tracker still shows only "Start session" and that the page's own `Origin` is taken,
  are unchanged.

**Done when:** `pytest tests/test_host.py` passes (criterion 4, with steps 1 and 2).

## Step 4: the probe

Run the spec's probe again on Windows, from a script outside the repository, against `Check`, `Share` and
`web_page.listen(0)` from the worktree: for each of the six kinds of refusal in the spec's two tables, 100 tries of headers,
a 2 ms pause, then the body, and 300 tries of headers only.

**Done when:** each kind gives `ConnectionAbortedError` in 100 of 100 with the pause, and its refusal in 300 of 300 with
headers only (criterion 2). Write the counts in the implement round.

## Step 5: documentation sync (one block)

| Entry | Fires? | Why |
|---|---|---|
| `README.md` [Public-API], [Public-CLI-API], [Public-Engine-API]; `examples/` | no | No product change. |
| `examples/web_page.py`, `docs/displays.md` [Public-Display-API] | no | The servers do not change. |
| `docs/plugins.md` [Public-Plugin-API] | no | No plugin change. |
| `docs/design.md` [Design-Decision] | no | No design decision: the servers keep refusing before reading. |
| `CONTRIBUTING.md` [Development-Workflow], `AGENTS.md` [Agent-Rules] | no | How tests are run does not change. |
| `docs/recordings.md`, `docs/game-data.md`, `docs/items.md` | no | Not touched. |
| `docs/compatibility.md` [Compatibility] | no | No reader's limit changes on any system. |
| `docs/release-notes/upcoming/` [User-Visible] | no | Tests only. |

**Done when:** each row is checked, and nothing needs writing.

## Step 6: final checks

- The full suite on Windows. Any failure already on `origin/main` is named in the implement round, with its test id.
- `leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: no errors (criterion 6).

Commit steps 1 to 3 together.

## Traceability

| Criterion | Step |
|---|---|
| 1 | 1, 2, 3 |
| 2 | 4 |
| 3 | 1 |
| 4 | 1, 2, 3 |
| 5 | 6 |
| 6 | 6 |

## Verification the tests cannot do

- **A busy machine.** The old failure came from timing under load, about 1 full-suite run in 3. The new cases send no body,
  so no order is left to depend on; the probe (step 4) is the evidence. Whether a full suite on Windows ever shows the old
  error again is seen over the next runs, not in one.

## For the orchestrator

- **The short-body item** changes `QuietServer` and adds tests near the end of `tests/test_web_page.py`,
  `tests/test_browser_check.py` and `tests/test_browser_share.py`, and an import from `test_web_page` at the top of the
  last two. This plan adds an import beside it in those two, a helper in the middle of `tests/test_web_page.py`, and
  changes the refusal tests. Whichever lands second merges the import lines.
- **Skipped here, as agreed:** `tcw work comment` (the QA plan, in my report) and `tcw work advance`. No blocker to record.
