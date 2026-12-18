# Spec: LeafPeek's web servers close a request that stops sending

## Capability changes

None. LeafPeek's page (`tools/plugins-web-page`), `browser-check` (`tools/browser-check`) and `browser-share`
(`tools/browser-share`) still do what their records say. Only a request that stops sending part-way, which no page of
LeafPeek's makes, gets a different end: the server closes it instead of waiting for ever. `capabilities.yaml` declares no
changes, and no taxonomy term changes.

## Problem

All three of LeafPeek's web servers are `QuietServer` (`leafpeek/host/quiet_server.py:15`), a `ThreadingHTTPServer` that
gives each connection a thread of its own. Neither it nor the handlers set a time limit on a connection: `QuietServer` sets
only `allow_reuse_address`, `server_bind` and `handle_error` (`quiet_server.py:22-32`), and none of the three `Handler`
classes sets `timeout` (`leafpeek/host/web_page.py:73-137`, `leafpeek/tools/browser_check.py:129-185`,
`leafpeek/tools/browser_share.py:49-112`). With `timeout` left at the standard library's `None`, every read waits until
the other side sends or closes.

So a request that stops sending holds one thread for as long as the other side keeps the connection open:

- **A body shorter than its `Content-Length`.** The page's `/send` reads `self.rfile.read(int(length))`
  (`web_page.py:135`) once the length passes its checks (`:131-133`, at most `LONGEST_BODY`, 10,000 bytes). `browser-check`
  reads `self.rfile.read(length)` for `/picture` and `/done` (`browser_check.py:168`), and `browser-share` for `/picture`
  (`browser_share.py:103`), each up to `LARGEST`, 40,000,000 bytes.
- **Headers that never end, or a connection that sends nothing.** The standard library reads the request line and headers
  before any `do_GET` or `do_POST` runs (`BaseHTTPRequestHandler.handle_one_request`), with the same lack of a limit. The
  request names only the body; this case has the same cause and the same fix, so it is in scope (step 5's sweep).

Run on Windows, Python 3.14.10, 2026-12-17, against `origin/main` b5e334f3: a `POST` with `Content-Length: 100` and the body
`{}` to the page's `/send`, to `browser-check`'s `/picture` and to `browser-share`'s `/picture`, and a connection to the page
that sends nothing, all got no answer and were still open 3 seconds later. Only this computer can connect
(`127.0.0.1`), and only LeafPeek's own page passes the `Host` and `Origin` checks (`web_page.py:87-88`, `:109`), so a web
site in the player's browser cannot do this. A program on the same computer can, and each such connection keeps a thread
until it goes away.

### What a limit must leave alone

Nothing that LeafPeek's own pages or readers do pauses inside one request:

- **No connection is kept open between requests.** The handlers keep the standard library's `protocol_version`, `HTTP/1.0`,
  so each connection closes after one answer. A limit never cuts a browser's idle kept-alive connection, because there is
  none.
- **Each page sends a body that is ready before the request starts.** The page's `send` posts `JSON.stringify(message)`
  (`web_page.py:24`); `browser-check`'s page posts `"{}"` and a finished PNG (`leafpeek/tools/browser_check.html:77`,
  `:122`); `browser-share`'s page posts a finished PNG (`leafpeek/tools/browser_share.html:103`). Over this computer's own
  connection, a body that is all there is sent without pauses.
- **The longest wait is the server's own, not a read.** `browser-share`'s `/latest` holds a reader's question up to `WAIT`,
  2 seconds, for a newer picture (`browser_share.py:32`, `:84`, `:127-138`). It waits on a `Condition`, not on the
  connection, so a limit on reads and writes does not touch it. Its reader, `latest`, gives up after `WAIT + 2`, 4 seconds
  (`browser_share.py:148-151`).
- **The pages' own polling is short.** The page asks `/view` again 200 ms after each answer (`web_page.py:62`). The web
  library's `PollingConnection` asks 200 ms after an answer and 1 s after a failure, gives up on one request after 2 s and
  says LeafPeek is lost after 10 s (`web/library/src/connection/polling.ts:21-24`). The two browser pages post at most one
  picture a second (`browser_check.html:129`, `browser_share.html:112`).

A browser may open a spare connection ahead of need and send nothing on it for a while. A limit closes it; the browser opens
another for its next request.

### Sweep

Every web server in `leafpeek/` is a `QuietServer`: `rg` for `socketserver`, `HTTPServer`, `socket.socket(`,
`create_server`, `start_server` and `.accept(` finds only `quiet_server.py`, `web_page.py`'s `listen`, `Check` and `Share`.
LeafPeek's own clients already set a limit: `latest` (`browser_share.py:151`, `WAIT + 2`) and `tables update`
(`leafpeek/tools/tables.py:282`, 60 seconds). The web library's build and test servers under `web/` are development tools
(Vite and Vitest), not part of what players run, and are out of scope.

## Goals

1. Every connection to a `QuietServer`, so to all three servers, has a time limit of 10 seconds: on reads, for each pause
   with no data arriving; on writes, for each whole write of an answer (D1).
2. When the limit passes, the server closes that connection without an answer, prints nothing, and goes on answering
   others.
3. Every request LeafPeek's own pages and readers make is answered as it is today.

## Non-goals

- **A limit on a whole request's length.** On reads the limit is on a pause, not on the total. A 40 MB picture that keeps
  moving is read in full, however long it takes. Writes are bounded differently: each whole write has 10 seconds (D1,
  Risks).
- **A cap on connections or threads.** Many connections that each keep sending are not limited. Only this computer can
  connect.
- **An answer to the stopped request** (such as `408`). The other side has stopped sending, so an answer would usually go
  unread; the standard library's own handling of a time-out closes the connection without one.
- **Changing what the servers answer**, their checks, `LONGEST_BODY` or `LARGEST`.
- **Keep-alive** (`HTTP/1.1`), and the web library's own time limits.
- **The web app's new server code** (web part 1, child 3, planned to replace `web_page.py`'s `PAGE`). It keeps `listen`
  and `QuietServer` (its spec, "Serving"), so it keeps this limit. Whichever change lands second merges.

## Design

**D1. The limit lives in `QuietServer`, once for all three servers.** `QuietServer` gets a class attribute `idle`, set to
`10` seconds. It sets that as the time limit of each connection it accepts (`settimeout`), before any handler reads from
it. One server can be given a shorter limit by setting `idle` on it. The tests do that, so that no test waits 10 seconds.

A socket's time limit bounds reads and writes differently. Each `recv` gets its own limit, so a read waits at most 10
seconds for the next data, and a body that keeps arriving is read however long it is. A `sendall` gets one limit for all of
its data: since Python 3.5, the time limit is "the maximum total duration to send all data" (Python's `socket.sendall`
documentation). The handlers' `wfile.write` goes through `sendall` (`wfile` is unbuffered), so each whole write of an
answer has 10 seconds, even while bytes keep moving. Risks says why that is accepted.

**D2. The standard library ends the request.** With a time limit on the connection, a read or a write that waits longer
raises `TimeoutError`. `BaseHTTPRequestHandler.handle_one_request` catches it around both the reading of the request line
and headers and the `do_GET` or `do_POST` call. It reports it through `log_error`, which goes to `log_message`, silenced in
all three handlers (`web_page.py:77-78`, `browser_check.py:130-131`, `browser_share.py:50-51`). Then it closes the
connection. None of the handlers catches `TimeoutError` itself: `_message` catches only `ValueError` and `RecursionError`
(`web_page.py:136`).

**D3. `handle_error` is quiet about a time-out too.** It prints nothing for a `ConnectionError` (`quiet_server.py:29-32`).
`TimeoutError` is not one. If it ever reaches `handle_error` (D2 says it does not), it is just as ordinary: a reader that
went quiet. So it joins `ConnectionError` there.

**D4. Why 10 seconds.** It is five times the longest pause LeafPeek's own side has inside one request: `/latest`'s
2 seconds, which the reader does not even spend on the connection. It is also longer than the web library's 2 seconds for
one request, so no page has given up on a request that the server still holds. It is short enough that a stuck connection's
thread ends well before anyone would look for it.

**D5. Documentation.** `docs/displays.md`'s part on LeafPeek's own page ([Public-Display-API]) gets one sentence: a
request that stops sending for 10 seconds is closed without an answer. `QuietServer`'s docstring gets the limit as a third
thing it does. No player sees this, so [User-Visible] does not fire, and there is no release note.

## Acceptance criteria

Each test-based criterion is a test in the named file. The tests set `idle` to 0.5 seconds on the server they start, and
read the answer through a socket with its own 5-second limit, so that the test fails instead of hanging.

1. **The page (`tests/test_web_page.py`).** A `POST /send` with correct `Host` and `Origin`, `Content-Length: 100` and the
   body `{}`: the server closes the connection (`recv` gives `b""`, or the connection is reset), and no answer bytes
   come. Then a `GET /view` to the same server answers 200. The host's `send` was never called, and nothing was written to
   standard output or standard error (`capfd`).
2. **A connection that sends nothing (`tests/test_web_page.py`).** A connection to the page's server that sends nothing is
   closed by the server, as in 1.
3. **`browser-check` (`tests/test_browser_check.py`).** As 1, against `Check`'s `/picture`, with `Content-Length: 100`
   and 8 bytes of the PNG signature. Then `GET /` answers 200, and no picture was added to `check.results`.
4. **`browser-share` (`tests/test_browser_share.py`).** As 1, against `Share`'s `/picture`, with the same partial body.
   Then `GET /` answers 200, and `share.arrived` is still 0.
5. **The limit everywhere.** `QuietServer.idle == 10`, and a server from `web_page.listen(0)`, a `Check` and a `Share`
   each give the connection a handler gets a time limit of 10 (`connection.gettimeout() == 10`, read in a test through a
   handler that records it, or through the server's accepted socket).
6. **Quiet on a time-out.** `QuietServer.handle_error` prints nothing when the error being handled is a `TimeoutError`, as
   it does for a `ConnectionError` (a unit test calling it inside `except TimeoutError`, with `capsys`).
7. **Nothing else changes.** The rest of `tests/test_web_page.py`, `tests/test_browser_check.py`,
   `tests/test_browser_share.py`, `tests/test_run.py` and `tests/test_host.py` pass unchanged, and the full suite passes on
   Windows, with any failure that is already on `origin/main` named in the implement round.
8. **The documents.** `docs/displays.md` says, in the part on LeafPeek's own page, that a request that stops sending for
   10 seconds is closed without an answer, and `QuietServer`'s docstring names the limit.
9. `leafpeek check-rules leafpeek/` exits 0 and `tcw validate` reports no errors.

## Risks

- **An answer that takes more than 10 seconds to write is cut off part-way, after its headers** (D1: a write's limit is
  on the whole write). Every reader of these servers is on this computer. The largest answer is one picture from
  `browser-share`'s `/latest`, and its reader, `latest`, gives up itself when one read waits more than 4 seconds
  (`browser_share.py:148-151`; `http.client`'s timeout is on each socket operation, not on the whole answer). The page's
  answers are a few kilobytes. So it does not happen to LeafPeek's own readers. Accepted **(decided at spec review,
  2026-12-17)**.
- **A slow computer pauses longer than 10 seconds inside one request.** Only between two pieces of one request over this
  computer's own connection, which carries a whole body at once (Problem, "What a limit must leave alone"). A browser that
  is stalled that long would already have given up under the web library's 2 seconds. Accepted.
- **A test that depends on the limit is slow or flaky.** Mitigation: each test sets `idle` to 0.5 seconds and waits on the
  socket, not on a fixed sleep. A server that never closes fails the test at the socket's 5-second limit instead of
  hanging the run.
- **On Windows, a connection the server closed while data was still unread may show as a reset, not an orderly close.**
  The criteria accept either.
- **Merging with web part 1, child 3**, which rewrites `web_page.py`. This change touches `quiet_server.py`, tests and one
  sentence of `docs/displays.md`, not `web_page.py`'s code, so the merge is small.
