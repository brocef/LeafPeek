# browser-check's refused-origin test sometimes fails on Windows with ConnectionAbortedError

`tests/test_browser_check.py::test_what_is_not_its_own_is_refused[origin]` failed 1 run in 3 on Windows, with and without the
`--port` change: the client gets `ConnectionAbortedError` (WinError 10053). The check refuses the request for its origin and
closes, and Windows aborts the connection before the client has sent its body. The refusal itself is right; the test (or the
server, by reading the body it was promised before answering) must not depend on the order. Decide which, and show it passes
many runs in a row on Windows.

## Origin

A bug (an unreliable test), found by the Windows agent while building the browser tools' `--port` item, 2026-12-16.

## References

- leafpeek.work/2026-12-16-the-local-web-page-s-server-waits-forever-on-a-request-whose-body-is-shorter-than-its-content-length — also about reading a request's body before answering.
