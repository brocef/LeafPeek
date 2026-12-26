# Player shops: a row that is partly covered is read from the letters still in sight

## What and why

A row of a player's shop is lost as soon as the mouse or a description lies over a part of its text, even where what is left can mean only one thing: "Adamantium Tower Shie" is one item, and "1 for 15,999 m" one price.

**Asked for (25 December 2026):** read such a row from the letters still in sight, and say when that is certain. Also find out whether the letters can be read through a description's box, which is half see-through.

**A wrong item or a wrong price is worse than none.**

## Product changes

- More rows of a player's shop are read while something covers a part of them.
- A program that uses LeafPeek is told which rows were read in this way.
- The Market Analyzer records such a row only when nothing in the visit speaks against it.

## Out of scope

- Naming a row by its icon.
- The count on the icon: what is hidden of it stays unknown.
- Titles and sellers' names.
- NPC shops (the spec says why).

## Constraints

- No row that reads today may read otherwise.
- In play most rows are not covered, and those must cost no more time than now.

## References

- 2026-12-25-shop-rows-recognise-an-item-by-its-icon-where-the-mouse-or-a-description-covers-its-name: the measurement this comes from. It recommends the letters over the icon.
- leafpeek.work/2026-12-06-market-analyzer-a-plugin-that-records-what-player-run-shops-sell-and-at-what-price/2026-12-25-player-shops-read-the-scroll-bar-through-an-item-description-that-lies-over-it: how a description's box lets the picture behind it through.
- 2026-12-13-player-shop-rows-read-rows-covered-only-beyond-their-text-and-counts-beside-icons-that-share-the-pointer-s: today's rule for covered rows.
- 2026-12-23-plugins-keep-showing-what-was-read-before-while-something-covers-it-such-as-the-rows-of-an-open-shop: rows remembered on the web page.
