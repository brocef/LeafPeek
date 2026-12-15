Found by the review of the tables refresh (2026-12-14, item 2026-12-14-bring-the-item-and-map-tables-up-to-osms-s-current-files-...).

The player-shop reader looks a row's name up across every category (`items.shown_anywhere`, called in
`leafpeek/builtin/player_shop.py`). After the refresh to OSMS's files of 2026-12-09:

- "Maplemas Wreath" is now both an Equip item (1007530) and a Setup item (3992026, renamed from "Christmas wreath"), so a
  shop row of either gives the name with no item (no ID, no category), and the Market Analyzer, which keys listings and
  prices by name, puts both items under one name.
- The new Use coupons "Green Christmas Recharger Chair Exchange Coupon" and "Red Christmas Recharger Chair Exchange Coupon"
  begin with the whole names of the Setup chairs "Green/Red Christmas Recharger Chair", so every shortened shop row of a
  chair is now dropped (row None), and a coupon cannot be named from a shortened row either (it needs 30 to 32 letters
  before "...").
- Shorter clashes, less likely to matter: Checkered Resort Shirt, Christmas Tree Chair, Chef's Hat, Conch Cap, Crested
  Eye Patch, Maplemas Light Hairband, Maple Snail, Winter Supply Bundle, Worn Wooden Chest.

LeafPeek never guesses between items (design 6.4), so the answer today is the documented rule working. Something the row
shows might settle it without guessing: the row's picture (as the tier icons do for scrolls), or the shop's own tab. Not
yet measured: where a shop row cuts these names. The full list of readings that changed is in the refresh item's
implement round.
