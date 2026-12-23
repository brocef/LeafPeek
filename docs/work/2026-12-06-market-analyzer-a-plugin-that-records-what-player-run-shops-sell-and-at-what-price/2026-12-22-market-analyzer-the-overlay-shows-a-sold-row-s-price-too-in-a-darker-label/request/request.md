# Market Analyzer: the overlay shows a sold row's price too, in a darker label

## What and why
The owner, 2026-12-22, in chat with the session on the Windows computer:

> I can't help but notice we don't show the scanned price in the overlay next to items which were sold. [...] I think we should show it whether or not the item is sold, but we could perhaps darken the info tooltip next to the item if it's sold.

Seen on their screen: a shop with five rows, two of them sold. The three for sale have their label ("800K, market ?"), the two sold ones have none.

The cause is in `leafpeek/plugins/market_analyzer/main.py`: rows that are sold are passed over when labels are drawn. It was meant so (criterion 7 of the spec that brought the recorded and the market value to the rows), so this item replaces that criterion.

## Product changes
On the game, a sold row of another player's shop has its label too, with the recorded value and the market value, in a darker look than a row for sale.

## For the spec
- The darker label's colours. They live in `leafpeek/look/look.json` alone, and must be readable on the game's window and told apart from a row for sale at a glance.
- Whether a sold row shows the deal percent. Lean: no, only the recorded and the market value, as the web page does ("Sold" stands in place of the percent there).
- Sold rows stay out of the counts of good and bad deals.
- What the player's own shop shows for a sold row (2026-12-22-market-analyzer-in-the-player-s-own-shop-show-each-row-s-recorded-value-and-market-value-on-the-game-too).
- A row that sells while the shop is open: its label turns dark and does not blink away.

## References
- `leafpeek/plugins/market_analyzer/main.py`, `page.py`
- 2026-12-21-market-analyzer-shows-each-shop-row-s-recorded-value-and-market-value-beside-its-deal-percent-on-its-web
