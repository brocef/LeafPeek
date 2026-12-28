## Fixed

- On the Mac, while the game asks you for a price in its window "To sell", the Market Analyzer's labels beside your shop's rows are gone, whatever your items are called and cost. Before, they could lie on the window beside items with a short name and a price below 10,000. On Windows this was not tried yet, and from a browser it does not work.

## For plugin authors

- New value `to_sell`, about the game's window "To sell", on the Mac: whether its box "SELL IN A BUNDLE" is ticked, and how much room there is beside the window. The window is open while `state.areas` has `to_sell`, which says where it is. Name the panel `to_sell` in `reads` to get it. It is not read from a browser. See "What your plugin reads" in docs/plugins.md.
