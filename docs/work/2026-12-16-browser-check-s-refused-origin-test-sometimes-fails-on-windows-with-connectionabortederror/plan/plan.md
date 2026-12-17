# Plan: the refusal tests read a refused request's answer without sending its body

Built in a worktree under `.claude/worktrees/` on a branch of its own, from `origin/main`, on Windows. Tests run with the
plain command from the worktree (`..\..\..\.venv\Scripts\pytest`).

## Files

| File | Change |
|---|---|
| `tests/test_browser_check.py` | the helper `refused_before_the_body` (D1); the `origin`, `host` and `too_large` cases use it (D2, D3) |
| `tests/test_browser_share.py` | imports the helper; the `host`, `origin` and `no_origin` cases use it (D2) |

No product file changes.

## Step 1: the helper, and the check's cases

**Changes** `tests/test_browser_check.py`:

- After `post` (`:27-37`), add:

  ```python
  def refused_before_the_body(address, path, host, origin, length):
      """The status of a POST whose headers promise `length` bytes that are never sent. A server that refuses before reading
      answers at once; one that waited for the body would never answer, and the 10-second limit fails the test. The body is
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

- In `test_what_is_not_its_own_is_refused` (`:99-116`): the `too_large` branch becomes
  `status = refused_before_the_body(check.address, "/picture", check.address, f"http://{check.address}", browser_check.LARGEST + 1)`.
  A new branch for `origin` and `host`:
  `status = refused_before_the_body(check.address, "/picture", "evil.example" if change == "host" else check.address,
  "http://evil.example" if change == "origin" else f"http://{check.address}", len(png))`. The `else` branch keeps `post`
  for `not_png` and `too_many_pixels`, with the `host` and `origin` arguments dropped (they are now always `None` there).
  The assertions after the branches are unchanged.

**Done when:** `pytest tests/test_browser_check.py` passes. Criterion 3, once, for `Check`: in
`leafpeek/tools/browser_check.py`, move the `Content-Length` parsing and `body = self.rfile.read(length)` (`:160-168`)
above the `Host`/`Origin` check (`:157-159`). Then `pytest "tests/test_browser_check.py::test_what_is_not_its_own_is_refused[origin]"`
fails with a `TimeoutError` after 10 seconds. Put the code back (`git diff leafpeek` is empty) and copy the failure into
the implement round.

## Step 2: the share's cases

**Changes** `tests/test_browser_share.py`:

- Beside `from test_status_bar import frame_with` (`:20`), add `from test_browser_check import refused_before_the_body`.
- In `test_what_is_not_its_own_is_refused` (`:168-185`), the `host`, `origin` and `no_origin` branches become one:
  `status = refused_before_the_body(share.address, "/picture", "evil.example" if change == "host" else share.address,
  {"host": f"http://{share.address}", "origin": "http://evil.example", "no_origin": None}[change], len(PNG))`.
  The other branches and the assertions are unchanged.

**Done when:** `pytest tests/test_browser_share.py` passes (criterion 4, with step 1).

## Step 3: many runs in a row

Run on Windows, from the worktree, in Git Bash:

```bash
for i in $(seq 50); do ../../../.venv/Scripts/pytest -q -p no:randomly tests/test_browser_check.py tests/test_browser_share.py \
  -k test_what_is_not_its_own_is_refused || { echo "failed on run $i"; break; }; done
```

**Done when:** all 50 runs pass (criterion 2). Write the count in the implement round. Also run the probe from the spec
(headers only, 300 tries for each of the four cases) and write its result there.

## Step 4: documentation sync (one block)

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

## Step 5: final checks

- The full suite on Windows. Any failure already on `origin/main` is named in the implement round, with its test id.
- `leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: no errors (criterion 6).

Commit steps 1 and 2 together, after step 3.

## Traceability

| Criterion | Step |
|---|---|
| 1 | 1, 2 |
| 2 | 3 |
| 3 | 1 |
| 4 | 1, 2 |
| 5 | 5 |
| 6 | 5 |

## Verification the tests cannot do

- **A busy machine.** The old failure came from timing under load, about 1 full-suite run in 3. The new cases send no body,
  so no order is left to depend on; the spec's probe is the evidence. Whether a full suite on Windows ever shows the old
  error again is seen over the next runs, not in one.

## For the orchestrator

- **The short-body item** changes `QuietServer` and adds tests to `tests/test_browser_check.py` and
  `tests/test_browser_share.py`, near the end of each. This plan changes the top helpers and the refusal tests. Whichever
  lands second merges both.
- **Skipped here, as agreed:** `tcw work comment` (the QA plan, in my report) and `tcw work advance`. No blocker to record.
