# Spec: the player's own shop shows each row's recorded value and market value on the game

`MA` stands for `leafpeek/plugins/market_analyzer`. "Recorded value", "market value" and "percent" mean what they mean in the spec of
`2026-12-21-market-analyzer-shows-each-shop-row-s-recorded-value-…` ("the earlier item").

## Capability changes

- Changed: `leafpeek.capabilities/plugins/market-analyzer`. Beside each row of the player's own shop, too, the game shows the recorded
  value, the market value and the percent between them.

No taxonomy term and no setting is new.

## Problem

The game shows these three beside the rows of other players' shops only; for the own shop just the web page has them. The owner wants them
on the game there too (2026-12-22).

At large text sizes there is a second fault, in other players' shops: a bundle's row can show the percent and `yours 429 each`, but
not the market value, because `market 435 each` is a little too wide and the own price is not.

## What is drawn in the own shop

- **Percent, recorded value, market value,** by the same rules of place, width, bundles, `market ?` and open descriptions as in other shops.
- **The percent is black,** at every size: cheap is good for a buyer, not for the seller. The web page keeps it neutral too.
- **The market value leaves out this shop's own prices,** as the page does, so both show the same figures.
- **Sold and unread rows** stay empty.
- **Settings:** `show_values` turns the two values off, `show_deals` the percent, as in other shops.
- **The panel** says "Your shop", with no count of deals. No verdict is drawn below a description there, as today.

**The own last price is not drawn there.** The shop on the screen is itself recorded, and the last price is taken from the newest record. So it
would differ from the row only until the open shop is written (about 10 seconds), and then vanish; or, for an item standing there at two
prices, repeat the rows. What the player asked before this opening of the shop would need the older records: not here.

## The game's "To sell" dialog

While the player sets up their shop, the game's dialog for the price lies over the right part of about four rows and over the chat box, where
the labels stand (seen in LeafPeek's own Windows captures of 2026-12-19). Covered rows are remembered while the list has not moved, so
their labels would lie on the field the player types the price in.

**So nothing is drawn in the own shop while three or more rows are covered and no description is read.** The pointer's hand does not cover
three rows, so a row under the mouse keeps its label as elsewhere. An open description can cover three, but then its box is known and kept clear.

**What is left:** a row with a short name and a price of up to four digits can still be read under the dialog. With two or more such rows
fewer than three count as covered, and labels can lie on the dialog. Only the reader could see the dialog for certain; that is an item of its own.

## Large text, in every shop

On one line, the own last price is left out where a known market value was asked for and found no room. With no market value, or with
`show_values` off, the own price stands as before. On two lines nothing changes.

## Non-goals

The web page, the inventory's values while a shop is set up, two values for equipment, the reader, and anything under `leafpeek/platform/`.

## Acceptance criteria

Area 512 × 400 at (100, 50), scale 1, text size 1, unless said.

1. Own shop, row at 1,050, market value 1,190: `-12%` and `1,050, market 1,190`, both black on white, at the places they have in another shop.
2. The percent is black there far below, at and far above the market value; the panel says "Your shop" and counts nothing.
3. Equipment, a name of different items and an item with too few prices show `… market ?` and no percent; a bundle shows `429 each, market 435`.
4. Sold and unread rows show nothing. A row under the mouse keeps its labels while the list has surely not moved.
5. The shop's own earlier prices do not count for the market value.
6. The own last price is never drawn there, whether it equals the row's price or not.
7. `show_values` and `show_deals` each turn off their own part there, in all four combinations.
8. Values keep clear of an open description there, and no verdict is drawn.
9. With three rows covered and no description read, nothing is drawn in the own shop; with two covered, the labels stay. In another
   player's shop nothing changes.
10. Text size 2, a bundle of 700 for 299,999, market value 435, own price 429, another player's shop: `-1%` alone. With `show_values` off:
    `-1%` and `yours 429 each`. Without a market value: the own price, as before.
11. The page's data is the same as before the change.

## Risks

- **More of the own shop's chat is covered,** where buyers write. `show_values` and `show_deals` give it back.
- **Not tried on the running game.**

## For the QA plan

- **Your own shop:** open it with LeafPeek's overlay on. Beside each row for sale stand its price for one item and "market" with a price or
  "?". Where there is a price, a black percent stands before it.
- **While setting up:** drag an item into the shop. While the game asks for the price, no label should lie on its dialog.
- **Off:** `show_values` turns the values off there too.
