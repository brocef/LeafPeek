# Player shops: a price is read when only its end, "esos", is covered

## What and why

A row of a player's shop is lost as soon as the mouse or a description lies over a part of its text, even where what is left can mean only one thing: "1 for 15,999 m" is one price.

**Asked for (25 December 2026):** read such a row from the letters still in sight, and say when that is certain. Also find out whether the letters can be read through a description's box, which is half see-through.

**A wrong item or a wrong price is worse than none.** So, after two reviews of the spec, only the price is read in this way (`spec/review-round-1.md`).

## Product changes

- More rows of a player's shop are read while something covers the end of their price.

## Out of scope

- Naming an item from the first letters of a covered name, or by its icon.
- Reading letters through a description's box.
- The count on the icon, titles, sellers' names and NPC shops.

## Constraints

- No row that reads today may read otherwise.
- In play most rows are not covered, and those must cost no more time than now.

## References

- 2026-12-25-shop-rows-recognise-an-item-by-its-icon-where-the-mouse-or-a-description-covers-its-name: the measurement this comes from.
- 2026-12-13-player-shop-rows-read-rows-covered-only-beyond-their-text-and-counts-beside-icons-that-share-the-pointer-s: the rule for covered rows until now.
