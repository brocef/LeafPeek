## Changed

- **Market Analyzer:** the prices beside a shop's rows stay on the game while an item's details lie over them. Until now they went. They can hide a part of the details.
- **Market Analyzer:** `?` stands beside a row of a player's shop that something covers and that LeafPeek has not read yet. It goes when the row reads. A row that was read before keeps its prices while something covers it, unless you turned the page since or the scroll bar cannot be seen. To hide it, turn off both Deals and Values.
- **For plugin authors:** each row of `leafpeek.helpers.RememberedShop` has `by_bar`: whether the scroll bar named the row's page when it was read.
