# Market Analyzer: remember the last price the player listed an item for, and show it on the web page and on the game

Requested by the project owner on 2026-12-19, through the session on the Windows computer:

> Also the market analyzer, when it has seen you open your own shop, should remember the last price you listed items for. Then it should display the last listing price in the web UI and overlay UI.

## What is there already

- Listings of the player's own shop are stored like any other's, and marked: `visits.own` is 1 for the player's own shop, 0 for another's, and empty when not known (`store.py`, `visits.own`).
- Nothing shows the last price of an own listing, on the page or on the game.

## Suggestions, not the owner's words; the spec settles them

1. **The last price** is the asking price for one item (price divided by bundle) in the newest visit to the own shop that lists the item, with its date. It stays after the item sold or the shop closed.
2. **On the web page:** in the item's own view, beside the usual price.
3. **On the game:** where the player sees the item. Beside the rows of other players' shops, where a label is drawn already, needs nothing new. The item under the mouse in the inventory while the own shop is
   being set up would help most, but waits for captures (see References).
4. **Names shared by several items, and scrolled equipment:** a shop row shows no stats, so the last price of a scrolled piece must not look like that of a clean one. Say what is shown then.
5. **When the character's name is not read,** the shop is not known to be the player's own. Then nothing is claimed.
6. **Several characters:** say whether a price from another character of the same player counts.

## Good to know

- With the game shared from a browser this needs player shops to be read there first. With `leafpeek run` it does not.
- No picture of the owner's own shop from a browser exists yet.
- It is a feature, so it waits at qa for the owner.

## References

- 2026-12-19-player-shops-read-them-from-a-browser-s-screen-sharing-at-double-size: needed for it to work over a share.
- 2026-12-08-market-analyzer-overlay-the-market-value-of-the-inventory-item-under-the-mouse-while-the-player-sets-up-…: the place on the game where the price is chosen; waits for captures.
- 2026-12-08-read-the-player-s-own-shop-too-and-mark-it-as-theirs-in-the-market-analyzer: how the own shop is known.
- 2026-12-15-the-market-analyzer-s-web-page-as-ui-parts-search-figures-history-chart-and-listings: will redraw the page this adds to.

## Added 2026-12-19

A rule from the project owner, the same day, through the session on the Windows computer:

> All equipment items should require a hover to see if the stats are not the clean, average stats and also scroll slots

**How it is read here (an assumption, to be confirmed by the owner):** a shop row's name does not say whether a piece of equipment is clean. So a last price counts as that of a clean or of a scrolled piece only
after the player held the mouse on it and LeafPeek read its stats and its remaining upgrade slots. Until then the player is told that it was not checked and that holding the mouse on it checks it.

**Not settled:** whether "all" also means the plugin's other prices of equipment (the usual price on the page, for instance). On the game, equipment rows in other players' shops get no deal label already. This
item covers the last own price only, until the owner says more.

**A limit:** on Windows only 3 of the 19 descriptions seen so far had stats that read in full, and from a browser descriptions are untested (`docs/compatibility.md`). So many hovers would end in "could not be
read" there today. Say what the player sees then.

**Pictures of the owner's own shop** exist now, taken on 2026-12-19 from 12:39:31 to 12:45:53 (Windows clock), more than 107 pairs of a browser's picture and LeafPeek's own capture, in the Windows computer's
data folder. In all of them the seller's name is read and equals the character's name. They include the shop being filled, row by row, from 12:41:19 to 12:44:10.

**Settled by the owner later the same day; this replaces the assumption and the "Not settled" part above:** the rule is about recording, and it holds in every shop, the player's own and other players'. It has an
item of its own: 2026-12-19-market-analyzer-record-the-price-of-a-piece-of-equipment-only-after-its-stats-and-upgrade-slots-were-read. The last own price of a piece of equipment builds on that one. Items that are not equipment do not wait for it.
