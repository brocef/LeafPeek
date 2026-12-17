# Plan: LeafPeek's web servers close a request that stops sending

Built in a worktree under `.claude/worktrees/` on a branch of its own, from `origin/main`. Tests run with the plain command
from the worktree (`..\..\..\.venv\Scripts\pytest` on Windows, `../../../.venv/bin/pytest` on the Mac).

## Decisions made while planning

- **Where the limit is set: `QuietServer.get_request`.** It calls the standard library's `get_request` (which accepts the
  connection) and gives the accepted socket `settimeout(self.idle)` before returning it. Every request goes through it,
  before the handler's `setup` makes `rfile` and `wfile`. The handlers' `timeout` stays `None`, so `setup` leaves that
  limit in place (`socketserver.StreamRequestHandler.setup` sets one only when `timeout` is not `None`).
- **How a test sees the default limit without a thread.** A test binds a server, connects a plain socket to it, and calls
  `server.get_request()` itself. That accepts the connection and returns the socket the handler would get, whose
  `gettimeout()` is read. No server thread runs, so nothing waits.
- **How a test sees a request closed.** A helper sends the request's bytes on a socket with its own 5-second limit, then
  reads until the server closes it. An orderly close (`recv` gives `b""`) and a reset (`ConnectionResetError`, or
  `ConnectionAbortedError` on Windows) both count as closed. A `TimeoutError` after 5 seconds means the server never closed
  it, and fails the test. The server under test has `idle` set to 0.5 seconds, so a passing test takes about half a second.
  No test sleeps.

## Files

| File | Change |
|---|---|
| `leafpeek/host/quiet_server.py` | `idle = 10`, `get_request` sets it, `handle_error` quiet about `TimeoutError`, docstring |
| `tests/test_web_page.py` | the helpers `closed_without_answer` and `short_post`, and four tests (criteria 1, 2, 5, 6) |
| `tests/test_browser_check.py` | one test (criterion 3) |
| `tests/test_browser_share.py` | one test (criterion 4) |
| `docs/displays.md` | one sentence in "On a web page" (criterion 8) |

## Step 1: the tests, seen to fail

**Changes** `tests/test_web_page.py`, `tests/test_browser_check.py`, `tests/test_browser_share.py`. No product code yet.

In `tests/test_web_page.py`, after the `page` fixture's section:

- `closed_without_answer(port: int, data: bytes) -> bytes`: opens `socket.create_connection(("127.0.0.1", port),
  timeout=5)`, sends `data` (which may be empty: then it sends nothing), and reads with `recv(4096)` until it gets `b""` or
  a `ConnectionResetError` or `ConnectionAbortedError`, gathering what came. It returns what came. A `TimeoutError` passes up
  and fails the test. The other two test files import it with `from test_web_page import closed_without_answer,
  short_post`, as both already import helpers from another test module (`from test_status_bar import ...`,
  `tests/test_browser_check.py:13`, `tests/test_browser_share.py:20`).
- `short_post(port: int, path: str, body: bytes) -> bytes`: the bytes of a `POST` to `path` with `Host:
  127.0.0.1:<port>`, `Origin: http://127.0.0.1:<port>`, `Content-Length: 100` and `body`, which is shorter than 100 bytes.
  The other two files build theirs with it.
- `test_a_body_shorter_than_its_length_is_closed_without_an_answer(tmp_path, capfd, monkeypatch)` (criterion 1): a host as in the `page`
  fixture, whose `send` is replaced by one that records each message (`monkeypatch.setattr(host, "send", ...)`); a server from
  `web_page.listen(0)` with `server.idle = 0.5`, then `web_page.start(server, host)`. `closed_without_answer(port,
  short_post(port, "/send", b"{}"))` is `b""`. Then `GET /view` (`urllib.request.urlopen`, `timeout=10`) answers 200. No
  message was recorded. After `capfd.readouterr()`, standard error is empty and standard output holds only `start`'s line
  (`The plugins are at ...`). Shut the server down and close it in a `finally`.
- `test_a_connection_that_sends_nothing_is_closed(tmp_path)` (criterion 2): the same server set-up, and
  `closed_without_answer(port, b"")` is `b""`.
- `test_every_leafpeek_server_limits_each_connection_to_ten_seconds(tmp_path)` (criterion 5): `QuietServer.idle == 10`.
  For each of `web_page.listen(0)`, `browser_check.Check(tmp_path, 0).server` and `Share(port=0).server`, none started: a
  plain socket connects to `server.server_address`, then `connection, _ = server.get_request()`, and
  `connection.gettimeout() == 10`. Close both sockets, then the server, in `finally` blocks.
- `test_a_time_out_is_ordinary_and_prints_nothing(capsys)` (criterion 6): a server from `web_page.listen(0)`; inside
  `try: raise TimeoutError("timed out")` / `except TimeoutError:`, call `server.handle_error(None, ("127.0.0.1", 0))`.
  `capsys.readouterr().err == ""`. Close the server.

In `tests/test_browser_check.py`:

- `test_a_picture_shorter_than_its_length_is_closed_without_an_answer(check)` (criterion 3): `check.server.idle = 0.5`
  (the `check` fixture has started the server, but `idle` is read at each accepted connection, so setting it before
  connecting is enough). `closed_without_answer(port, short_post(port, "/picture", b"\x89PNG\r\n\x1a\n"))` is `b""`, with
  `port = check.server.server_port`. Then a `GET /` with `Host: <check.address>` (`http.client.HTTPConnection`,
  `timeout=10`) answers 200, and `check.results == []`.

In `tests/test_browser_share.py`:

- `test_a_picture_shorter_than_its_length_is_closed_without_an_answer(share)` (criterion 4): as above with
  `share.server.idle = 0.5`, then `ask(share, "GET", "/")`'s status is 200 and `share.arrived == 0`.

**Done when:** each of the six new tests fails on `origin/main`'s code. The four that talk to a server fail with a
`TimeoutError` from the helper's 5 seconds (or, for criterion 5's test, an `AttributeError` for `idle`, or `None != 10`).
Criterion 6's fails with the traceback on standard error. Run them by name, with `-p no:randomly`, and copy the failures
into the implement round. Do not commit them alone: step 2 follows in the same commit, so that every commit passes.

## Step 2: the limit in `QuietServer`

**Changes** `leafpeek/host/quiet_server.py`:

- `idle = 10`, a class attribute, with a comment: seconds; each read waits at most this long for data, and each write of an
  answer has this long in all (a socket's limit on `sendall` is on the whole write).
- `get_request(self)`: `connection, address = super().get_request()`, `connection.settimeout(self.idle)`, return both.
- `handle_error`: `isinstance(sys.exc_info()[1], (ConnectionError, TimeoutError))`.
- The class docstring gets a third point: a connection that stops sending for `idle` seconds, or one answer that takes
  longer than that to write, is closed without an answer; the standard library's handler catches the `TimeoutError` and
  logs it through `log_message`, which LeafPeek's handlers silence.

**Done when:** the six new tests pass, and `tests/test_web_page.py`, `tests/test_browser_check.py`,
`tests/test_browser_share.py`, `tests/test_run.py` and `tests/test_host.py` pass (criterion 7, in part). Then, with only
the `settimeout` line taken out, the five tests of criteria 1 to 5 fail again; with only `TimeoutError` taken out of
`handle_error`, criterion 6's test fails again. Put both back. Commit step 1 and step 2 together.

## Step 3: documentation sync (one block)

The project's documentation entries, each checked against this change:

| Entry | Fires? | What to do |
|---|---|---|
| `README.md` [Public-API] | no | Nothing a player sees changes. |
| `README.md` [Public-CLI-API] | no | No command or option changes. |
| `README.md` [Public-Engine-API], `examples/` | no | No exported name changes. `QuietServer` is not exported. |
| `examples/web_page.py` [Public-Display-API] | checked | It calls `web_page.serve` unchanged. Run it once (step 4) to see the page still shows. |
| `docs/plugins.md` [Public-Plugin-API] | no | Plugins are not touched. |
| `docs/displays.md` [Public-Display-API] | yes | In "On a web page", after the paragraph on what `/send` answers (the one ending "such a body is not read at all."), add: "A request that stops sending for 10 seconds, such as one whose body is shorter than its `Content-Length`, is closed without an answer, and so is an answer that takes longer than 10 seconds to write; LeafPeek's own page never does either." |
| `docs/design.md` [Design-Decision] | no | The design does not describe the web servers' connections; the decision is in the spec and in `QuietServer`'s docstring. |
| `CONTRIBUTING.md`, `AGENTS.md` | no | How people and agents work does not change. |
| `docs/recordings.md`, `docs/game-data.md`, `docs/items.md` | no | Not touched. |
| `docs/compatibility.md` [Compatibility] | no | No system, picture source or reader limit changes. |
| `docs/release-notes/upcoming/` [User-Visible] | no | No player or plugin author would notice; the spec's D5. |

**Done when:** `docs/displays.md` holds the sentence (criterion 8), and `QuietServer`'s docstring names the limit (step 2).

## Step 4: final checks

- The full suite on Windows (and on the Mac at review). Any failure already on `origin/main` is named in the implement
  round, with its test id.
- `leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: no errors (criterion 9).
- `python examples/web_page.py` is not run: it needs the game. Instead, `leafpeek run` started with the data folder pointed
  at a scratch folder (`LEAFPEEK_DATA`) answers `GET /` and `GET /view` with 200 at http://127.0.0.1:8770, and stops on
  Ctrl+C (Windows: Ctrl+Break) with no traceback.

**Done when:** all of the above, with each result copied into the implement round.

## Traceability

| Criterion | Step |
|---|---|
| 1 | 1, 2 |
| 2 | 1, 2 |
| 3 | 1, 2 |
| 4 | 1, 2 |
| 5 | 1, 2 |
| 6 | 1, 2 |
| 7 | 2, 4 |
| 8 | 2, 3 |
| 9 | 4 |

## Verification the tests cannot do

- **A real browser.** That LeafPeek's page, `browser-check`'s and `browser-share`'s pages still work in Chrome over a few
  minutes, with the limit in place: the item's QA plan. The tests cover the servers' side with plain sockets only.
- **An answer cut off after 10 seconds** (the spec's accepted risk). Not tested: no reader of LeafPeek's writes that slowly,
  and making one would need a reader that stops reading for 10 seconds.

## For the orchestrator

- **Merging with web part 1, child 3**, which rewrites `web_page.py` and `tests/test_web_page.py`. This plan adds tests near
  the end of `tests/test_web_page.py` and changes no line of `web_page.py`, so whichever lands second keeps both.
- **Skipped here, as agreed:** `tcw work comment` (the QA plan, sent in my report), `tcw work edit --blocked-by` (no
  blocker: the port-checks item this one referred to is merged) and `tcw work advance`.
