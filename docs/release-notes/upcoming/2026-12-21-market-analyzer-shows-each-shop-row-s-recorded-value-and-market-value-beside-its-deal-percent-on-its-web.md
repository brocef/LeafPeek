## New

- Beside each row of another player's shop, the Market Analyzer now also shows on the game the price it read there and the item's market
  value, both for one item: `1,050, market 1,190`. While it knows too few prices, it says `market -`. Equipment whose stats
  were not read shows its recorded price and `market -`, since its market value depends on them. To hide the
  two values, turn off **Values** for the Market Analyzer in the overlay's Settings window.
- The Market Analyzer's web page shows, under "Shop open now", each row of the player shop open now, your own too, with its recorded price, its
  market value and what that rests on, or why there is none, and how far apart the two are.

## Changed

- The last price you listed an item for now stands on a line of its own, below the percent. With a text size above 132% there is no
  room for two lines, and it stands on the same line where it fits.
- `lookback_days` also sets how many days "Shop open now" on the web page looks back. The rest of the page always uses 7.

## Fixed

- The last price you listed an item for no longer covers the end of the percent before it.
- The last price you listed an item for is no longer drawn over an open item description.
