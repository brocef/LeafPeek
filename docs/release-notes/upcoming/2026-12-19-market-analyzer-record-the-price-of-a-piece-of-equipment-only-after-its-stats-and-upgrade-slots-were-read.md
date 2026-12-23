## New

- **Market Analyzer:** equipment has market values on the game. Hold the mouse on a piece in a shop, and its row compares its price with what pieces with the same main stats and enhancements left sold for, of those that you hovered in other shops in the last 30 days. Until 3 shops had sold one, the row says what the piece is and the few prices there are: `DEX 6, 7 left`, `2 shops sold 320K-410K`. Your own shop also shows what shops ask for such a piece: `DEX 7, 7 left`, `880K, market listed 1.00M`. Below a piece that is not `clean, average` stands what a clean, average one goes for.
- **Market Analyzer:** equipment that takes no scrolls has a percent, a market value and your own last price beside its row, by its name, as other items have.
- **Market Analyzer:** the web page has prices for equipment. The list shows what a `clean, average` piece sells for. Open an item to see pieces with other stats: pick one that was seen, or change one number, such as `DEX 6` or `0 left`, and the figures, the history and the shops follow. Pieces you did not hover are listed apart and count for no price.
- **Market Analyzer:** on the web page, equipment that takes no scrolls has its market values and your own last price, as other items have.

## For plugin authors

- New value `equipment_numbers`: the stats and remaining enhancements of the equipment under the mouse, and of the worn piece beside it. It is given also when the item's name, its Type or its Attack Speed cannot be read, as happens often on Windows. The Debugger lists these numbers.
