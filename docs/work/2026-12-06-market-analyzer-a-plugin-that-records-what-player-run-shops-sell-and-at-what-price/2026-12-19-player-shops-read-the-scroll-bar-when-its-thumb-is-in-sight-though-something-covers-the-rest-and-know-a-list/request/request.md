# Player shops: read the scroll bar when its thumb is in sight though something covers the rest, and know a list too short to scroll

`_scrolled` in `leafpeek/builtin/player_shop.py` gives the thumb's position only when the whole track is free. In play a description or the mouse usually lies over part of it, so the Market Analyzer seldom
knows which part of a list it sees.

Counted on 279 exact captures from Windows, 2026-12-19:

| | Captures |
|---|---|
| Position read, all at an end (0 or 186) | 53 |
| Not read, though the whole thumb is in sight, exactly as cut | 133 |
| Not read, the thumb not whole in sight | 93 |

25 of the 133 have the thumb in the middle, all at 93. No thumb in other colours was seen.

## Asked for

1. **Read the position from one whole, exact thumb,** whatever covers the rest of the track. Measure what that could read wrongly: a thumb's picture elsewhere on the track, two thumbs, a cover that cuts the
   thumb. A wrong position is worse than none, since the Market Analyzer tells a shop's pages apart by it.
2. **A list too short to scroll.** Its track is empty from end to end and both arrows are grey. Recorded for the first time on 2026-12-19 (12:33:04, 12:33:43 and 12:37:01, two items each). Its first row is
   certainly visible, yet `first_row_visible` is None. Say how the two kinds of empty track are told apart when the thumb is only covered.
3. **Correct the docstring,** which says that no such list was recorded and that every row was 1 per bundle. A row with "11 for 1,999,999 mesos" was seen at 12:37:01. Check that such rows, for sale and
   sold, are read right: one of the two in that picture was read, and it was not looked into why the other was not.

The captures are in the Windows computer's data folder (`browser-check/player-shops-20261219`). They show players' names, so only cut pieces without names may be committed.

## Origin

Found by the session on the Windows computer while collecting pictures for reading player shops from a browser.

## References

- 2026-12-19-player-shops-read-them-from-a-browser-s-screen-sharing-at-double-size: changes the same file; this one comes after it or is done with it.
- 2026-12-13-market-analyzer-count-every-page-of-a-shop-whose-pages-show-the-same-items-…: uses the position.
