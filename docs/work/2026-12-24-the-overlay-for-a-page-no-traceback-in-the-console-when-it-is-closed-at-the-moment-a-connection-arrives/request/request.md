On Windows, when `leafpeek overlay --page` is closed at the very moment connections arrive, the package `websockets` can raise `OSError` (WinError 10038) from `select` in its `serve_forever`. `PageLink._serve` in `leafpeek/host/page_link.py` lets it out, so Python prints a traceback in the console. Everything still ends as it should, and nothing is told wrongly. But an overlay that ends cleanly and prints a traceback looks like a crash.

Measured on 2026-12-24 with `websockets` 17.4: 5 of 60 closings with connections arriving, and none of 200 without.

Wanted: while the link is closing, that error is passed over. While it is not closing, the port has failed: that is told as today. `page_link.py` is a file that a person reviews at each change.
