## Fixed

- While the game asks you for a price in its window "To sell", the Market Analyzer's labels beside your shop's rows are gone, whatever your items are called and cost. Before, they could lie on the window beside items with a short name and a price below 10,000. This does not work from a browser yet.

## For plugin authors

- New value `to_sell`, while the game's window "To sell" is open: whether its box "SELL IN A BUNDLE" is ticked, and how much room there is beside the window. Its place is in `state.areas`. Name the panel `to_sell` in `reads` to get it. It is not read from a browser. See "What your plugin reads" in docs/plugins.md.
