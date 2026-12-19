# Item names are lost when a browser's picture starts one row or column off the game's doubled pixels

At double size each game pixel is 2 x 2 in the picture, the same size as the blocks in which a browser sends colours. When the two do not line up, two game pixels share a block and their colours
mix. Real Chrome did this in 2 of 34 pictures at double size, both one row off, and in one of them 4 of 15 item names were not read.

Measured on 12,424 item names in recorded inventories, sent as Chrome sends them: 191 unread when lined up, 950 a row off, 1,049 a column off, 1,535 with both. No name was wrong.

The cause is the limit `items.SAME`: an item's own picture may differ in at most 30 of 288 compared pixels. A row off, 11 of the 100 kept pictures are above that. The comment beside the limit says
at most 13, which holds only when lined up.

## Asked for

Read these names without naming any item wrongly. One way to try: compare a slot with the kept pictures as Chrome would send them at the start that was already found. Raising the limit alone is not
advised before its wrong names are measured.

## Needs first

The tests' helper with real starts: 2026-12-19-the-tests-browser-pictures-take-a-block-s-colour-from-both-columns-but-chrome-takes-it-from-the-left-one, whose measurements found this.
