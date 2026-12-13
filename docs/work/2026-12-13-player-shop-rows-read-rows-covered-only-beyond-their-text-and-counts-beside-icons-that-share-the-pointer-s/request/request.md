# Player shop rows that are left unread for no good reason

In one picture of another player's shop (Windows, 2026-12-13, recording `shop-now-164558` in the owner's data folder), only one
of six rows read, though the text of five was in full view. Two causes:

1. **A cover beyond the text.** An item's description, open beside the shop, reached about 9 pixels into the right end of the
   last three rows: past the end of their text, but inside the row's own colour. `player_shop._line` refuses a line unless
   everything that isn't ink is the row's colour, since a cover might hide more letters. Here it can't: the game shortens a
   long name with "...", which ends a few pixels before the cover began. The same holds for a price line beside the pointer's
   hand, where the hand overlaps the row's end but not the price.
   Wanted: a line is read when whatever covers it starts beyond the furthest column the game ever draws text in (to be
   measured from shortened names and the longest prices), and still refused when a cover could hide a letter.

2. **An icon in the pointer's colours.** "Shoes Speed Scroll: Lesser" shows a count of 1, which `slots.count` reads, but then
   counts 23 pixels of the hand's colours where a second digit would be, and so takes the count as possibly hidden by the
   pointer (`HIDES` is 20; the code says items have at most 14). They are the scroll's own art: (204, 204, 187) and
   (204, 187, 170) are two of `HAND`'s colours. The hand's main fill (255, 255, 221) isn't there.
   Wanted: such an icon no longer looks like the hand, for instance by asking for some of the hand's light colours too, with
   the pictures where the pointer really does hide a digit still refused.

## To consider: where the pointer is

The owner's idea: LeafPeek could ask the operating system where the mouse pointer is (on Windows `GetCursorPos`, as the
overlay already does to keep away from it; on the Mac its own call) and use that to know whether the pointer can be over a row
or a count at all. A question about the pointer is not one about the game, so the rules allow it, as for the overlay. Points to
weigh in the spec:
- The game draws its own pointer into the picture, and the position is asked a little before or after the picture is taken,
  so a fast-moving pointer may be some way off: it could only rule out the pointer when it is far from an area.
- It must come through the platform interfaces (Mac and Windows), not a platform check in the readers.
- From a browser's screen sharing (`browser-share`) there is no such position, so the readers must still work without it.
- Recordings would need to store the position with each frame for tests and replays to use it.

## Test material

The shop picture's rows, cut to the row alone (no seller's name or shop title), as test crops: the row with the scroll count,
the three rows with the description over their end, and the one beside the hand.

## Origin

The owner, in the game on Windows, 2026-12-13: "Why are the four items in the shop unreadable right now even though the hover
item details panel is not covering any part of the text?" and "the Shoes Speed Scroll in slot 1 isn't recognized".
