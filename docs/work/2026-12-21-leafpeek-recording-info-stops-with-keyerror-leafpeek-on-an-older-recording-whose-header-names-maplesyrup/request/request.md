# leafpeek recording info stops with KeyError 'leafpeek' on an older recording whose header names maplesyrup

`leafpeek recording info <recording>` crashes with `KeyError: 'leafpeek'` on recordings whose header names `maplesyrup`
(the project's earlier name) instead of `leafpeek`, for example `m0-p2-dell-2-2026-12-03` in the Mac's data folder. It
should read the older header, or say plainly what it cannot read, rather than stop with a traceback. Other recording
tools may read the same header field.

A bug.

## Origin

Found on 2026-12-21 by the worker writing `tools/investigate/shop_pages.py` for the identical-pages item, while trying the
existing commands on that recording.

## References

- leafpeek.work/2026-12-06-market-analyzer-a-plugin-that-records-what-player-run-shops-sell-and-at-what-price/2026-12-13-market-analyzer-count-every-page-of-a-shop-whose-pages-show-the-same-items-telling-the-pages-apart-by-the
