# On the Mac, a program listening on all addresses of a port does not stop LeafPeek's page from binding 127.0.0.1 on it

On the Mac, the page's server keeps `SO_REUSEADDR`. A program already listening on 0.0.0.0, '' or [::] on port 8770 does not
stop `leafpeek run` (or `--page`, or `browser-app`) from binding 127.0.0.1 on the same port. LeafPeek then starts and says it
is at the address, while the other program may answer some of the requests.

Turning `SO_REUSEADDR` off would make an immediate restart fail while the old server's connections close, so the fix is a
trade-off that needs its own decision.

## Origin

Found by the review of `2026-12-16-leafpeek-run-shows-the-web-page-by-default-and-draws-the-overlay-only-when-asked-with-overlay`
(review round 1, finding A). Already true before that change.

## References

- `leafpeek/host/web_page.py` (`_PageServer`, `listen`) and `leafpeek/platform/__init__.py` (`reuse_closing_ports`,
  `bind_alone`) after that item merges.
- That item's capability record `tools/plugins-web-page`, whose port-in-use sentence is narrowed to match.
