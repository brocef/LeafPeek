# Player shops: the number on a row's picture may be items and not bundles, so stock and sales of bundles are counted too high

The reader calls the number on a row's picture "bundles in stock" (`leafpeek/builtin/player_shop.py`), and the Market Analyzer multiplies it by the bundle's size for stock and for sales (`visits.py`, lines 264
and 284).

In all 5 different rows for sale with a bundle over 1, seen on 2026-12-19, the number equals the bundle's size: 800, 690, 329, 11 and 3. "800 for 999,999 mesos" with an 800 on its picture is most likely one
bundle of 800, but counts as 640,000 items. The price for one item is not affected.

## Asked for

1. Settle what the number means: a row whose number differs from its bundle's size, or a recorded purchase of one bundle of several.
2. If it is items, correct the reader's meaning and the Market Analyzer's stock and sales. Say what happens to sales recorded too high before.

## Origin

Found while planning the reading of player shops from a browser (2026-12-19-player-shops-read-them-from-a-browser-s-screen-sharing-at-double-size).
