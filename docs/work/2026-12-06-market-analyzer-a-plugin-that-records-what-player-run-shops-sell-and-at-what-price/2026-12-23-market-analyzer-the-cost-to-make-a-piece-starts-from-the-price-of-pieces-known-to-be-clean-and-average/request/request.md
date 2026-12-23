The verdict on a scrolled piece ("Cost to make") and the command `leafpeek price` take the price of a clean piece from all listings of that name, also from pieces that nobody hovered. They should take it from pieces known to be clean and average, where there are enough of them.

This was part 2 of the item "a price of equipment counts only within its price group" and was taken out on 23 December 2026: it needs three shops with a checked clean, average piece of the item, and the owner's records have none yet (79 hovers, one group in two shops). Until they do, nearly every verdict would only gain the word "about".

**As planned there:**
- `Analyzer.low` and `leafpeek/tools/price.py` ask a new `prices.clean(…)`: the listed value of the clean, average group, else the lowest of the listings that are not known to be uneven, marked `about`.
- `verdict.lines`, `sentence` and the command say which of the two it is.
- A test for both ways: three checked clean shops win against cheaper listings that were not checked; two of them do not.

**When:** once some names have three such shops in 30 days. The Windows session can count it on a copy of the owner's records.
