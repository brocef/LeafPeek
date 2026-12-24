# Plugins keep showing what was read before while something covers it, such as the rows of an open shop

The owner on 23 December 2026: "Another thing that's been bothering me is how plugins display live data as if they have no memory. For example, when I'm browsing a shop, the items we scanned from the shop disappear as soon as something covers them. We shouldn't immediately forget what we had seen before just because it's not visible now. I'd imagine that we could infer that we are on the same shop page by the shop owner name and scroll bar location."

**Wanted**

1. **What was read stays** on the web page and on the overlay while it is only covered: by the mouse, an item's details, or another window of the game.
2. **It goes when it is really gone:** the shop was closed, another shop is open, or the list shows another page.
3. **The owner's idea for telling that:** the same seller and the same place of the scroll bar mean the same page.
4. **It is a way for all plugins** and not only for the Market Analyzer, so that a plugin of somebody else gets it as well.

**To settle in the spec**

- What holds when the seller's name or the scroll bar is itself covered. Today that forgets everything. What else then says that it is the same page: the rows that still read, the title, that nothing in the list moved?
- How long something may be kept that nobody has seen since, and whether it looks different from what is read now, so that an old value never passes for a new one.
- **What is only shown and what is stored are two things.** A row that is remembered may be shown. Whether it may count as a sale, a price or a check stays as strict as today.
- On the overlay, a mark on a row that is covered: does it lie over the box that covers it?
- Which other values it concerns: the inventory, an NPC's shop, the status bar.

## Origin

The owner in chat, after an evening in player shops with the official site.

## References

- `leafpeek/helpers/covered.py` (`remember`) and `leafpeek/plugins/market_analyzer/main.py`, about line 489 — the Market Analyzer keeps covered rows today, but only while seller and scroll bar both read
- `leafpeek/helpers/shop_slots.py` — what is known of each page of a shop
- 2026-12-13-debugger-overlay-keep-drawing-what-was-read-before-when-the-mouse-covers-it-from-the-game-state — the same for the Debugger
- 2026-12-22-player-shop-reader-tell-when-a-window-of-the-game-lies-over-the-shop-such-as-to-sell — a window over the shop
- 2026-12-23-leafpeek-says-what-it-is-reading-now-… — says why a part does not read; this one keeps what was read before

No blockers.
