# Market Analyzer: count every page of a shop whose pages show the same items, telling the pages apart by the scroll bar's thumb

A player shop can list the same items on several pages: the owner was in one on 2026-12-13 whose three pages show identical
rows. Today the Market Analyzer gathers a visit's rows with a maximum per row (`Visit.add`, leafpeek/plugins/market_analyzer/
visits.py:165: each row counts as many times as the most it was seen in one picture), and in the middle of a long list it
joins only rows two pictures in a row agree on. Three identical pages then count as one: a third of what the shop sells.

The player-shop reader already passes on where the scroll bar's thumb is (`scroll_position`, 0 to `SCROLL_END` pixels, or
None; leafpeek/builtin/player_shop.py, its docstring). Pages that look the same but have the thumb in different places are
different parts of the list, so their rows add up; the same thumb place is the same part, so its rows do not.

Notes for the spec (not decided):

- How a page maps to thumb positions (the thumb moves by a step per row or per page, depending on the list's length), and
  what to do when the thumb is not read (the pointer on the bar): the rows of such a picture must not be added twice.
- Scrolling back up over pages already seen must not count them again.
- The `bug` tag: the counts the analyzer writes for such shops are too low.

## Origin

The owner, in chat 2026-12-13, while in such a shop; a collection task (tasks/shop-identical-pages.yaml) asks for a
recording of it, scrolled page by page down and back up.

## References

- leafpeek/plugins/market_analyzer/visits.py: `Visit.add`, `Visits` (the `parted` and `_at_top` handling).
- leafpeek.work/2026-12-06-market-analyzer-a-plugin-that-records-what-player-run-shops-sell-and-at-what-price/2026-12-08-player-shop-reader-give-the-scroll-bar-s-position-so-a-plugin-can-tell-when-the-list-scrolls-in-the-middle
  (completed): the thumb's position this needs.
- leafpeek.work/2026-12-10-market-analyzer-keep-a-covered-row-s-deal-label-while-the-scroll-bar-s-thumb-has-not-moved: also
  uses the thumb to tell that the list has not moved.
