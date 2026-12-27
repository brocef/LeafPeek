## New

- **Party Quester,** a fourth plugin, shows how many of a party quest's items you hold: Glowing Dust in The Dimlit Path, and Coupon and Pass in the first and last stage of Kerning City's quest. Open the Etc tab, point at the item once and hold the
  mouse still. With the inventory closed it keeps the number and says how old it is. You can also type it on the plugin's page. It is off until you turn it on, because the counts of your party are still to come, and Kerning City's part was made without
  a picture of that quest.
- Glowing Dust is known by its picture.

## Fixed

- With the mouse on an item in your inventory, `leafpeek run` could give its name to an item right above it that looks exactly the same; now neither gets a name while it is not sure.

## For plugin authors

- An item in the inventory that looks exactly like others now has its `count`, and in `could_be` the names it can have. Its `name` stays empty until the mouse is on it, which now works from a browser too.
