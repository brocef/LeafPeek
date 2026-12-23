## New

- The Market Analyzer now knows two market values of an item: what it **sold** for, from rows found sold and sales it noticed, and what it is
  **listed** for. Each needs prices from 3 different shops, and each is always shown with its word.
- Your own shop shows both beside each row, on a line below its price: `market sold 1,190, listed 1,300`, with `-` for one that is not known.
- On the web page an item has both values, with how many shops they rest on and how long ago the newest sale was seen, how often it was seen sold and
  listed, and its sold rows on the chart.

## Changed

- Beside a row of another player's shop stands `market sold 1,190` in place of `market 1,190`. What shops ask is no longer shown there.
  The percent, its colour and the good and bad deals compare with what the item sold for, everywhere. What sells was mostly priced low, so more rows can read as dear.
- Where too few were seen sold, `-` stands in place of the percent, or what the piece is beside equipment that you hovered, and the row says `market -`. At first that will be most rows.
- Some market values change or go: a shop that sold out of an item no longer counts with the older price it had for it, and no longer stands under
  "Listed now". Ten noticed sales no longer take the place of what shops ask.
- On the web page the columns "Sold" and "Listed" of "Items recorded" are the two values, with the counts under them, and "Usual price" is gone. Your own shop
  has a column for each value. "Against usual" is now "Against sold".
- Equipment has no "~" price on the web page any more: it mixed clean and scrolled pieces. Its lowest, highest and average prices and its chart are still there.
- What a scrolled item would cost to make, there and in `leafpeek price`, uses only what scrolls and clean pieces are listed for, never what they sold for.
