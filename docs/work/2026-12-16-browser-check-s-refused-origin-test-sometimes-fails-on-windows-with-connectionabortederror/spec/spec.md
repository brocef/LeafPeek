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
  throws away the answer it had already received, so `getresponse` raises `ConnectionAbortedError`. A second form has the
  same end: the body arrives after the server has read the headers but before it closes, and is left unread, so the close
  is a reset. Sending no body ends both.
- **`http.client` sends the headers and the body in two sends**, whatever the body's type: `HTTPConnection._send_output`
  sends the headers (`http/client.py:1141`, Python 3.14.10), then each piece of the body, with Nagle's delay off. So
  `urllib` and a plain `request(..., body)` have the same race as the tests' own two-step sends.

Checked on Windows, Python 3.14.10, 2026-12-17, `origin/main` b5e334f3, with a script outside the repository (`Check` and
`Share` on port 0, a wrong `Origin` or a wrong `Host`):

| How the client sends | Check, wrong Origin | Check, wrong Host | Share, wrong Origin | Share, wrong Host |
|---|---|---|---|---|
| headers, then the body at once (as the tests) | 300 of 300: 403 | 300 of 300: 403 | 300 of 300: 403 | 300 of 300: 403 |
| headers, a 2 ms pause, then the body | 100 of 100: `ConnectionAbortedError` | 100 of 100 | 100 of 100 | 100 of 100 |
| headers, a 20 ms pause, then the body | 100 of 100: `ConnectionAbortedError` | 100 of 100 | 100 of 100 | 100 of 100 |
| headers only, no body | 300 of 300: 403 | 300 of 300: 403 | 300 of 300: 403 | 300 of 300: 403 |

LeafPeek's own page server refuses `/send` before reading too (`leafpeek/host/web_page.py:109-111`). The same probe,
2026-12-17, against `web_page.listen(0)` on the branch's base, posting the 70-byte click message of `tests/test_host.py`:

| How the client sends | Page, no Origin | Page, wrong Origin |
|---|---|---|
| headers, then the body at once | 300 of 300: 403 | 300 of 300: 403 |
| headers, a 2 ms pause, then the body | 100 of 100: `ConnectionAbortedError` | 100 of 100 |
| headers, a 20 ms pause, then the body | 100 of 100: `ConnectionAbortedError` | 100 of 100 |
| headers only, no body | 300 of 300: 403 | 300 of 300: 403 |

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
- `tests/test_host.py::test_the_example_web_page` (`:501`) posts two refused `/send` requests with the click message as
  their body, through `urllib`: one with no `Origin`, one with a wrong `Origin`. `http.client` sends the body in a send of
  its own after the headers (Why), and the page's server refuses before reading, so these face the same race (the second
  table). Changed. The third request on that line, `GET /view` with a wrong `Host`, and every other plain `GET` refusal
  send no body and are not at risk.
- LeafPeek's own page server refuses before reading too (`leafpeek/host/web_page.py:109-111`). No test other than the one
  in `test_host.py` posts to it with a wrong `Host` or `Origin` (`rg -n "evil|elsewhere" tests`).

## Goals

1. The seven refusals named above (five cases in the two tools' tests, two requests in `test_the_example_web_page`) read the
   server's answer without sending the body, so their result no longer depends on timing.
2. They still check the same refusals: the same status range, nothing kept, nothing taken.

## Non-goals

- Changing either server: they still refuse before reading the body (Which side to change).
- The other cases of the two tools' tests, and the `GET` on `tests/test_host.py:501` (Sweep).
- Answering a refused request with `Connection: close` or any other header: the standard library already closes the
  connection after each answer (`HTTP/1.0`).

## Design

**D1. A helper that sends only the headers.** In `tests/test_web_page.py`, beside `answer_without_a_body`, which already
sends a refused `/send` without its body, `refused_before_the_body(address, path, host, origin, length)` opens
`http.client.HTTPConnection(address, timeout=10)`, puts the request line, `Host`, `Origin` (left out when `origin` is
`None`) and `Content-Length: <length>`, calls `endheaders()`, sends no body, and returns `getresponse().status`.
`tests/test_browser_check.py`, `tests/test_browser_share.py` and `tests/test_host.py` import it (`from test_web_page import
refused_before_the_body`), as test modules here already import helpers from one another.

**D2. The cases use it.** `test_browser_check`'s `origin` and `host` cases, and `test_browser_share`'s `host`, `origin` and
`no_origin` cases, call `refused_before_the_body` with the PNG's length, in place of `post` and `ask`. Their assertions are
unchanged: the status is a 4xx (check) or not 204 and below 600 (share), nothing was kept (`check.folder`,
`check.results`), and nothing was taken (`latest(share)` answers 204). In `test_the_example_web_page`, the two refused
`/send` requests call it with `Host: 127.0.0.1:<port>`, no `Origin` and then `http://elsewhere.example`, and the click's
length; with the `GET /view` refusal, all three still give 403. The click is still not taken: the test's next lines check
that the tracker still shows only "Start session".

**D3. The check's `too_large` case** sends headers only already. It uses the new helper too, with `LARGEST + 1`, so all
its refusals of a body read the same way.

## Acceptance criteria

1. The seven refusals (`test_browser_check`'s `origin` and `host`; `test_browser_share`'s `host`, `origin` and `no_origin`;
   the two refused `/send` requests in `test_host.py::test_the_example_web_page`) and the check's `too_large` case send no
   body: each goes through `refused_before_the_body`.
2. On Windows, the spec's probe, run again outside the repository against the three servers on the branch: for each of the
   six kinds of refusal in the two tables, headers then a 2 ms pause then the body gives `ConnectionAbortedError` in 100 of
   100 tries (the race is there to be lost), and headers only gives the refusal in 300 of 300. The results are written in
   the implement round. A loop of the tests themselves cannot show the difference: on a quiet PC the old tests passed too.
3. A change to a server that reads the body before refusing makes the changed cases wait for a body that never comes.
   Each then gets no 4xx answer within 10 seconds (a time-out, or a closed connection once the short-body item's limit is
   in), and fails instead of passing. The implement round shows this once, for `Check`, by moving the body read above the
   `Host`/`Origin` check, running the `origin` case, and putting the code back.
4. The rest of `tests/test_browser_check.py`, `tests/test_browser_share.py` and `tests/test_host.py` passes unchanged.
5. The full suite passes on Windows, with any failure that is already on `origin/main` named in the implement round.
6. `leafpeek check-rules leafpeek/` exits 0 and `tcw validate` reports no errors.

## Risks

- **The short-body item**, which gives each server connection a 10-second limit, is planned at the same time. With it, a
  server that read the body first would close these connections after 10 seconds instead of waiting for ever. The test
  still fails then (criterion 3), since the answer is not a refusal. The two changes touch different lines, apart from one
  import line each in `tests/test_browser_check.py` and `tests/test_browser_share.py`, where both import from
  `test_web_page`.
- **No run of the tests proves the race gone.** On a quiet PC the old tests passed too. The new cases send no body, so no
  order is left to depend on; the probe (criterion 2) is the evidence.
