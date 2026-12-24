# Market Analyzer: a player's shop whose seller cannot be read still shows its rows

In a player's shop whose seller's name does not read, the Market Analyzer shows only "seller not read": no row on the web page and no label on the overlay, though the rows themselves read.

**How often:** 16 of 495 pictures from Chrome on Windows (19 December 2026). There the name never read, however long the shop was open.

**Asked for**

1. Find out why these names do not read (their letters, their length, what lies behind them), and mend it where that is simple. This helps the records too.
2. The rows that read are shown with their market values all the same, and it is said that nothing is recorded, and why. Nothing is stored without a seller, as today.

## Origin

Found on 24 December 2026 while measuring for 2026-12-23-plugins-keep-showing-what-was-read-before-while-something-covers-it-such-as-the-rows-of-an-open-shop, whose spec leaves it out.

## References

- `leafpeek/plugins/market_analyzer/main.py`, `_shop` (`seller is None`)
- `leafpeek/builtin/player_shop.py` — reads the seller

No blockers. The names in the stored pictures are other players' names: they are never written down.
