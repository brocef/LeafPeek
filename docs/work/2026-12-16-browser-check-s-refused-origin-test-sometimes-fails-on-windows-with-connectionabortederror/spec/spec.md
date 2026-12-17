# Spec: the refusal tests read a refused request's answer without sending its body

## Capability changes

None. A test-only change: `browser-check` and `browser-share` refuse what is not their own exactly as today. No capability
or taxonomy term changes; `capabilities.yaml` declares no changes.

## Problem

`tests/test_browser_check.py::test_what_is_not_its_own_is_refused[origin]` failed about 1 run in 3 of the full suite on
Windows (the request): the client got `ConnectionAbortedError` (WinError 10053).

### Why

- **The servers refuse before reading the body.** `Check`'s `do_POST` answers 403 when the `Host` or `Origin` is not its
  own, before it reads the `Content-Length` (`leafpeek/tools/browser_check.py:157-159`; the body is read only at `:168`).
  `Share`'s does the same (`leafpeek/tools/browser_share.py:92-94`; read at `:103`). After the answer the standard
  library closes the connection.
- **The tests send the body after the headers, in a second send.** `tests/test_browser_check.py`'s `post` (`:27-37`) sends
  the headers (`endheaders`), then the body (`connection.send(body)`), then reads the answer. `tests/test_browser_share.py`'s
  `ask` (`:50-59`) does the same. The body is a 22,030-byte PNG (`frame_with("level-41")`).
- **So the result depends on which comes first.** If the body arrives before the server closes, the test reads its 403. If
  the server has answered and closed first, the body is sent to a closed connection. Windows then aborts the connection and
  throws away the answer it had already received, so `getresponse` raises `ConnectionAbortedError`.

Checked on Windows, Python 3.14.10, 2026-12-17, `origin/main` b5e334f3, with a script outside the repository (`Check` and
`Share` on port 0, a wrong `Origin` or a wrong `Host`):

| How the client sends | Check, wrong Origin | Check, wrong Host | Share, wrong Origin | Share, wrong Host |
|---|---|---|---|---|
| headers, then the body at once (as the tests) | 300 of 300: 403 | 300 of 300: 403 | 300 of 300: 403 | 300 of 300: 403 |
| headers, a 2 ms pause, then the body | 100 of 100: `ConnectionAbortedError` | 100 of 100 | 100 of 100 | 100 of 100 |
| headers, a 20 ms pause, then the body | 100 of 100: `ConnectionAbortedError` | 100 of 100 | 100 of 100 | 100 of 100 |
| headers only, no body | 300 of 300: 403 | 300 of 300: 403 | 300 of 300: 403 | 300 of 300: 403 |

With the pause, `send(body)` itself succeeds and `getresponse()` raises the error. In the full suite the machine is busy,
so the test's body sometimes comes after the server's close. That is the 1 run in 3.

### Which side to change

The request asks whether the test or the server should change. **The test.**

- **The server's order is right.** Refusing before reading means a request that is not LeafPeek's own costs nothing:
  `Check` and `Share` take bodies of up to 40,000,000 bytes (`LARGEST`), and reading one only to refuse it would spend that.
  The `too_large` case of the same test already asks for this ("the server must refuse before reading it",
  `tests/test_browser_check.py:102`).
- **Nobody is harmed by the abort.** Only a web page of another site, or a program, is refused here. A web page of another
  site cannot read the answer either way, and the request is refused either way. LeafPeek's own pages always send their own
  `Host` and `Origin`, so they are never refused.
- **The test can stop depending on the order** by sending only the headers, with a `Content-Length` that promises a body,
  and reading the answer. That is the order the server works in, so the answer is never thrown away (the last row above),
  and it checks more than today: the refusal came without the server waiting for the body.

### Sweep

Every test that sends a request one of LeafPeek's servers refuses before reading its body:

- `tests/test_browser_check.py::test_what_is_not_its_own_is_refused`, cases `origin` and `host` (`:112-113`, through
  `post`). The `too_large` case already sends no body (`:102-108`). `not_png` and `too_many_pixels` are refused after the
  body is read, so they do not depend on the order.
- `tests/test_browser_share.py::test_what_is_not_its_own_is_refused`, cases `host`, `origin` and `no_origin` (`:170-175`,
  through `ask`; a missing `Origin` is refused at `browser_share.py:92` too). `not_png` and `reader_without_header` read
  first or are a `GET`; `options` has no body.
- `tests/test_host.py:501` posts a refused `/send` with a wrong `Origin`, through `urllib`. `http.client` sends a body given
  as bytes in the same send as the headers, and the click message is a few dozen bytes. The page's server reads the request
  through a buffered reader that takes both at once, so nothing is left unread and nothing is aborted. Not changed. Plain
  `GET` refusals send no body and are not at risk.
- LeafPeek's own page server refuses before reading too (`leafpeek/host/web_page.py:109-111`). No test other than the one
  in `test_host.py` posts to it with a wrong `Host` or `Origin` (`rg -n "evil|elsewhere" tests`).

## Goals

1. The five refusal cases named above read the server's answer without sending the body, so their result no longer depends
   on timing.
2. They still check the same refusals: the same status range, nothing kept, nothing taken.

## Non-goals

- Changing either server: they still refuse before reading the body (Which side to change).
- The other cases of the two tests, and `tests/test_host.py:501` (Sweep).
- Answering a refused request with `Connection: close` or any other header: the standard library already closes the
  connection after each answer (`HTTP/1.0`).

## Design

**D1. A helper that sends only the headers.** In `tests/test_browser_check.py`, `refused_before_the_body(address, path,
host, origin, length)` opens `http.client.HTTPConnection(address, timeout=10)`, puts the request line, `Host`, `Origin`
(left out when `origin` is `None`) and `Content-Length: <length>`, calls `endheaders()`, sends no body, and returns
`getresponse().status`. `tests/test_browser_share.py` imports it (`from test_browser_check import
refused_before_the_body`), as it already imports helpers from other test modules.

**D2. The cases use it.** `test_browser_check`'s `origin` and `host` cases, and `test_browser_share`'s `host`, `origin` and
`no_origin` cases, call `refused_before_the_body` with the PNG's length, in place of `post` and `ask`. Their assertions are
unchanged: the status is a 4xx (check) or not 204 and below 600 (share), nothing was kept (`check.folder`,
`check.results`), and nothing was taken (`latest(share)` answers 204).

**D3. The check's `too_large` case** sends headers only already. It uses the new helper too, with `LARGEST + 1`, so all
its refusals of a body read the same way.

## Acceptance criteria

1. The five cases (`test_browser_check`'s `origin` and `host`; `test_browser_share`'s `host`, `origin` and `no_origin`) and
   the check's `too_large` case send no body: each goes through `refused_before_the_body`.
2. On Windows, `pytest tests/test_browser_check.py tests/test_browser_share.py -k test_what_is_not_its_own_is_refused` passes
   in each of 50 runs in a row (a shell loop that stops at the first failure), with the run count written in the implement
   round.
3. A change to either server that reads the body before refusing makes the changed cases wait for a body that never comes.
   Each then fails at the connection's 10-second limit instead of passing. The implement round shows this once, for
   `Check`, by moving the body read above the `Host`/`Origin` check, running the `origin` case, and putting the code back.
4. The rest of `tests/test_browser_check.py` and `tests/test_browser_share.py` passes unchanged.
5. The full suite passes on Windows, with any failure that is already on `origin/main` named in the implement round.
6. `leafpeek check-rules leafpeek/` exits 0 and `tcw validate` reports no errors.

## Risks

- **The short-body item**, which gives each server connection a 10-second limit, is planned at the same time. With it, a
  server that read the body first would close these connections after 10 seconds instead of waiting for ever. The test
  still fails then (criterion 3), since the answer is not a refusal. The two changes touch different lines.
- **Criterion 2's 50 runs are on a quiet PC**, where the old test also passed almost always. The new cases send no body, so
  no order is left to depend on; the probe's last row (300 of 300 for each case) is the evidence, not only the loop.
