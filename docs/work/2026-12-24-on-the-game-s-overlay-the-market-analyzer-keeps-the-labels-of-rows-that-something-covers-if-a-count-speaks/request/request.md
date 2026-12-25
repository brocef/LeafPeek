# On the game's overlay the Market Analyzer keeps the labels of rows that something covers, if a count speaks for it

The owner on 23 December 2026: "Another thing that's been bothering me is how plugins display live data as if they have no memory. For example, when I'm browsing a shop, the items we scanned from the shop disappear as soon as something covers them. We shouldn't immediately forget what we had seen before just because it's not visible now."

They asked for the web page and the overlay. The web page has it since 24 December (`RememberedShop`). The overlay's labels still go by the older rule of `covered.py`.

**First a count,** of the labels on the stored pictures before and after: how many rows gain one, how many lose one or its deal colour, and how many are wrong. The first estimate was that only 20 of 287 covered rows would gain a label, and that covered ones would lose their deal colours. If the count does not speak for a change, close this with the numbers.

**To settle then**

- Whether an old label looks different from one that was read now. A label has no room for an age.
- Whether a label may lie over the box that covers its row.
- What is stored, checked or compared stays as strict as it is.

## References

- `2026-12-23-plugins-keep-showing-what-was-read-before-while-something-covers-it-…`: "What is built when" 3 of its spec, "Later steps" 3 of its plan
- `leafpeek/helpers/remembered.py`, `leafpeek/helpers/covered.py`
