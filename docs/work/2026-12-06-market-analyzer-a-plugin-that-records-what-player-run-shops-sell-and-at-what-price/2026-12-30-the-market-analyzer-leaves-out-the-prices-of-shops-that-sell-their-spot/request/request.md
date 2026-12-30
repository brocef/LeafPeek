# The Market Analyzer leaves out the prices of shops that sell their spot

The owner, 30 December 2026: "The second seller was selling a silver ore for 500k, even though the true value is less than 500. This is a common thing people do when they open up shops in a good location, they put one item in the store for a very high price which is the community's way to sell that shop spot. Once all items are bought from a store, the shop closes, and someone else can open up a shop in that spot. The market analyzer plugin should not use the values from these "meta" sales to calculate the item's true value." Another shop had an opal ore for 9,999,999 beside its ordinary wares.

## Today

A value needs 3 shops and is the middle of their prices, without those over 10 times above or below the first middle (`prices::middle`, `JOKE`). That leaves out one spot price among several real ones. It does not do so where spot prices are half of the shops or more, which is likely for a cheap item such as an ore:

- With one real price and two spot prices the middle is a spot price, and it is the real one that is left out.
- The 3 shops are counted before anything is left out, so a value can rest on two shops, or one.

The owner's records hold about 13 rows over 50,000 mesos and over 20 times what other shops ask; 12 of them are of a single piece. Some may be dear pieces of equipment and no spot. No value in the records is wrong by it yet, since few items were seen in 3 shops.

## Wanted

1. A spot's price never moves an item's value, neither the listed one nor the sold one: a spot that was bought was really paid for, but not for the item. Where too few real prices are left, there is no value, and never a wrong one.
2. The rule knows more than the item's other prices, for an item that was seen only as a spot, or mostly. Signs to look at: a single piece of something cheap that usually comes in stacks; the shop's only row, or its last unsold one; a price of the kind 9,999,999 or 500,000; what an NPC pays for the item.
3. It never takes a truly dear item for a spot: a scroll, a rare piece of equipment or a throwing star is sold as a single piece too. In doubt a row counts as before.
4. Such a row says what it is, for example "spot?", where the plugin now shows a percent, on the overlay and on the page. It is no deal and no bad deal.
5. The player's own spot sales are left out of the last own price and of the prices beside the window in which an item is put up for sale.
6. It works for what is already stored, without a change to the records.

## References

- The two captures of the task `seller-info-mac` of 30 December 2026, in the data folder
- `rust/market/src/prices.rs`; `docs/design.md`, "How they are made"
- The Market Analyzer is to be written anew with the plugin kit: the rule has to go there too
