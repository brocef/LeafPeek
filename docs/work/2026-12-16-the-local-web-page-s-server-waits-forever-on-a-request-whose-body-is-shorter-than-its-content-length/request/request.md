# The local web page's server waits forever on a request whose body is shorter than its Content-Length

A `POST /send` that declares `Content-Length: 100` and sends only `{}` makes `rfile.read` wait with no time limit
(`leafpeek/host/web_page.py`, `_message`; the server sets no `timeout`). Each such request holds one of the server's threads
until the other side closes. Only the page itself may post (same origin and the page's own check), so the risk is small, but a
time limit on every request of the page's server would end it. Check the page's own polling and keep-alive before choosing the
limit, and do the same for `browser-check` and `browser-share`, which share `QuietServer`.

## Origin

A bug, found by Codex's review of web part 1, child 2 (the view's additions), review round 1, 2026-12-16. Older than that change.

## References

- leafpeek.work/2026-12-15-redesign-leafpeek-s-web-pages-from-scratch/2026-12-15-the-web-app-and-its-ui-parts-served-on-the-player-s-computer-replacing-the-local-page-and-panel-html/2026-12-16-the-view-s-additions-for-the-web-app-how-reading-goes-the — review round 1 found it.
- leafpeek.work/2026-12-16-browser-app-browser-check-and-browser-share-say-an-out-of-range-port-in-one-line-instead-of-a-traceback — moves the Windows binding into `QuietServer`; whichever lands second merges.
