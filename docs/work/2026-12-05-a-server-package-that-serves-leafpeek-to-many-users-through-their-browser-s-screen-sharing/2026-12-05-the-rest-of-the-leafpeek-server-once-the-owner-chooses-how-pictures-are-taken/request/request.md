# The rest of the LeafPeek server, once the owner chooses how pictures are taken

Parts 3 to 7 of the epic: the Next.js server with Discord sign-in, Postgres and the WebSocket; sharing and plugin
pages; kept between visits; kept pictures with consent; operators' documentation, settings and container. Held until
the owner chooses between readers that tolerate browser pictures and a capture program that players install.

## Origin

The epic's spec, status section, and the spec review's deferred findings (comment of 2026-12-05): B3, B4, S1-S4,
S6-S11.

## References

- ../spec/spec.md: the design, which stays as written.

Waiting for: the owner's choice of how pictures are taken (asked 2026-12-05; no preference yet).

## Added 2026-12-05

The owner decided that the web app is React and that there are no plain HTML pages (epic spec, "Decisions confirmed
by the owner"). This part therefore also replaces and removes `leafpeek/host/web/panel.html` (by a React panel
component; `Host.page()` then answers only for plugins that bring their own page, and `docs/displays.md` and
`examples/web_page.py` change with it) and `leafpeek/tools/browser_check.html` with its command (by a page of the
server that does the same check).
