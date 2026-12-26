## Fixed

- The Market Analyzer no longer counts a sale when you put up fewer of an item than your last shop had left. It now sees from the button "Open Store" whether your shop is open: while you stock it, the panel says
  "Your shop, not open yet" and nothing is recorded, and the record begins when you open. While something covers the button, nothing of your shop is recorded for up to a minute; after that LeafPeek takes the shop to be open. What sells after the opening is counted on every page that you look at. Sales that were counted wrongly before stay.

## For plugin authors

- The value of `player_shop` has a new field, `own_open`: whether the player's own shop is open (`True`) or still being stocked (`False`). It is `None` when the button cannot be read, and in another player's shop.
