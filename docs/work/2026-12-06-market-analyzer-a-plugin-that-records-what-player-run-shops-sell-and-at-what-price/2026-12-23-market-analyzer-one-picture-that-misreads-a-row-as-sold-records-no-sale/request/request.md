In another player's shop, one picture that misreads a row as sold records a sold row in the listings, though the next pictures show it for sale.

**What it does:** such a row counts in the "sold" value of an item that needs no hover, and stands on the web page among what was sold. It enters no price group of equipment: since 23 December 2026 a check is taken back when the next reading of its slot has the row for sale.

**Found** on 23 December 2026 while mending that (`implement/round-2.md` of the item on prices by group). The place is `Visit.add` in `leafpeek/plugins/market_analyzer/visits.py`, older code. How often the reader misreads a row so is not known: count it first, in the kept pictures of player shops and in the owner's records (a row sold and for sale again in one visit).

**Asked for:** a row seen sold in one picture and for sale in the next is no sale. A sale seen just before a shop closes must not be lost.
