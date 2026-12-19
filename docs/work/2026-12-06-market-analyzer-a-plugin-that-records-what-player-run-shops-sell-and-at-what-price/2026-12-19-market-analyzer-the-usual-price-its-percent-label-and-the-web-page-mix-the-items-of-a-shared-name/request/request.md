# Market Analyzer: the usual price, its percent label and the web page mix the items of a shared name

The cost to make is no longer given for equipment whose name several items share. The usual price still mixes them, in two places.

1. **The usual price and the web page.** `prices.usual` and the page's `prices.item` take every listing and sale of a name, whichever item it is, and do not say so. The table has 115 names
   that several items share. 60 are read as equipment and get no percent label on the overlay. The rows of the other 55 can get one. Some are harmless: Gloves Attack Scroll: Lesser has two
   IDs with one effect. The others (Red Potion, Blue Potion, Elixir, Old Ring and so on) were not checked: find out which are really different items that players can sell.
2. **A Hero's Gladius row.** The name is both a weapon and an Etc item, so the shop reader gives the row no category (`player_shop._row`). The Market Analyzer leaves out labels only for the
   category "Equip" (`Analyzer._label`), so this row can get a percent label, which equipment must not have, since its price depends on its stats. Four Cash Shop names shared with an Etc or
   Setup item are in the same position.

Found by reading the code and the tables. No wrong label was seen in the recorded listings.

## Origin

The work on 2026-12-14-market-analyzer-the-clean-price-mixes-listings-of-different-items-that-share-one-name ("Found beside this" in its spec).

## References

- That item's `spec/spec.md`: how the shared names were counted. `items.several` in `leafpeek/tables/items.py` came with it.
