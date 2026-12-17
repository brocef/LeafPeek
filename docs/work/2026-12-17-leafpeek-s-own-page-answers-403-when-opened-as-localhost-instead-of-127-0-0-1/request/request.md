# LeafPeek's own page answers 403 when opened as localhost instead of 127.0.0.1

The page server checks the request's `Host` header against `127.0.0.1:<port>` only (`leafpeek/host/web_page.py`, `_own`,
about line 88). A player who types `http://localhost:8770` (the name most guides use) gets 403 and an empty page, though it
is the same server on the same computer. The check guards against other websites reaching the page through a name that
points at this computer, so the fix must keep that: allow `localhost:<port>` as well (a name that always means this
computer), and keep refusing any other name. The browser check's and the share's servers may have the same check; look at
them too.

## Origin

Found in passing by the adversarial spec review (2026-12-17) of web app child 3,
leafpeek.work/2026-12-15-redesign-leafpeek-s-web-pages-from-scratch/2026-12-15-the-web-app-and-its-ui-parts-served-on-the-player-s-computer-replacing-the-local-page-and-panel-html/2026-12-16-the-local-web-app-sidebar-overview-plugin-pages-and-settings.
Older than that item.

## References

- That item's spec, "Serving": it rewrites the same file; better done after it merges.

No blockers.
