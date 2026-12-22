# Market Analyzer: a shop opened within 2 seconds of another, with its seller not read, is taken for the first one

When a shop's seller is not read, `_seller` (`leafpeek/plugins/market_analyzer/main.py`) uses the visit that is still open, for up to 2 seconds after its seller was last read. That is meant for the mouse covering the name. If the player opens shop B in that time, B's seller is unread, and B's title is unread or the same as A's, then B's rows are taken for A's.

**What the player sees:** for at most 2 seconds, the panel, the labels beside the rows and (once the item on each row's values is merged) "This shop" on the web page name seller A above B's rows. The market value then leaves out A's own prices instead of B's.

**To find out first:** whether B's rows can also be written under A's name, in `Visits.see` (`visits.py`). That was not checked, and would matter more than the display, since it is kept.

A bug. It needs a quick change of shops and an unread name together, so it is probably rare.

## Origin

The code review of `2026-12-21-market-analyzer-shows-each-shop-row-s-recorded-value-and-market-value-beside-its-deal-percent-on-its-web`, 2026-12-21, which reproduced it on made-up pictures. The fallback is older than that change.

## References

- `Analyzer._seller` in `leafpeek/plugins/market_analyzer/main.py`; `Visits.see` in `visits.py`.
- 2026-12-13-market-analyzer-count-every-page-of-a-shop-whose-pages-show-the-same-items-telling-the-pages-apart-by-the: being built on a branch, it changes `Visits.see`. Start after it is merged.
