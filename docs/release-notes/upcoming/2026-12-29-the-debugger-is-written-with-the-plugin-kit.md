## For developers

- In `leafpeek run` and `leafpeek host-process` the Debugger needs Node 24. Without it the Debugger is off, and once you turn it on its page says so.

## For plugin authors

- **`RememberedShop` and `ShopSlots` have `copy()`.** It gives another one that knows the same, and what either is given
  from then on changes nothing in the other. A plugin with `every_picture` can show a picture between two looks with a
  copy, and remember nothing of it.
