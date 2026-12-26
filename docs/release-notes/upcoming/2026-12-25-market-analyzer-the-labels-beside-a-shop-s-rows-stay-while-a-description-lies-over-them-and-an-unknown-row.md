## Changed

- **Market Analyzer:** the prices beside a shop's rows stay on the game while an item's details lie over them. Until now they went. They can hide a part of the details.
- **Market Analyzer:** `?` stands beside a row of a player's shop that something covers and that LeafPeek has not read yet. It goes when the row reads. A row that was read before keeps its prices while something covers it, unless you turned the page since, the scroll bar cannot be seen, or the item under the mouse shows that the seller took a row out. To hide it, turn off both Deals and Values.
- **Debugger:** it too no longer shows the old rows of a player's shop from the place on where the item under the mouse shows that the seller took a row out or put one in.
- **For plugin authors:** each row of `leafpeek.helpers.RememberedShop` has `by_bar`: whether the scroll bar named the row's page when it was read. `moved_from` and `under_mouse` say from which place on an open description took the remembered rows away, and which row the mouse is certainly on.
- **For plugin authors:** with `unknown_differs`, `leafpeek.helpers.covered` keeps nothing where a key field is unread in both pictures. Until now it did.
