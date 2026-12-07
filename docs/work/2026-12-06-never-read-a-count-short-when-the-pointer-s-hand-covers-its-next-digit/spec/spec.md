# Spec: never read a count short when the pointer's hand covers its next digit

Written during an unattended run (2026-12-06). The design was found by measurement before this spec was written; the spec
records what was measured.

**Scope narrowed after review round 3 (the owner's decision, 2026-12-06).** This item closes the hole on the Mac. In
browser pictures it makes short reads rarer and loses no count, but some remain. They are moved to
`2026-12-06-never-read-a-count-short-in-browser-pictures-when-the-pointer-s-hand-covers-its-next-digit`.

## The problem

`slots.count` reads digits from the left and stops at the first place where no whole digit matches. It then refuses the
count if the pointer's hand covers that place (`hand_pixels(after) >= HIDES`, 20 pixels) or if `_partly_hidden` sees the
upper or lower four rows of a further digit. When the hand covers most of the next digit, fewer than 20 of its pixels may
fall in the 8-pixel strip looked at, and the rows of the digit left showing are neither its top four nor its bottom four:
the count is read short (63 as 6, 700 as 70).

## Design

1. **On the Mac, a sliver of tinted fill shows a further digit.** The lower rows of every count digit's fill have colours of
   their own (`FILL` rows 5 to 8: peach to orange; each row its own colour). Anywhere in the 8 columns of the place where a
   further digit would be, 2 or more pixels of exactly those colours, each in its own row's colour, mean a digit is there:
   the count is left unread. (Changed after review round 1: the first version looked only at the first 3 columns and also
   used row 4's colour. A 2, 3, 5 or 7 has little fill on its left, so with the hand at odd pixels 5 counts were still read
   short; and row 4's colour, 255, 255, 238, is nearly white, so once the whole place was looked at, an item picture's line
   of it lost 362 counts of "1".)
2. **A digit that fits wherever the hand leaves it showing**, on the Mac and in a browser's pictures. Only where the hand's
   colours are inside a further digit's place: the hand, widened by one pixel for its outline (and the browser's blur), may
   cover any part of the digit. On the Mac, every pixel of the digit left showing must be exactly right (fill in its row's
   colour, outline black), 3 at least. In a browser's pictures, where colours are not exact, at least 80% of them must be
   right (fill bright, outline dark); none need be fill. Away from the pointer nothing changes. Colours are not exact in a
   browser's pictures, and some item art comes within the browser's tolerance of the tinted colours in scattered pixels,
   so rule 1 is for the Mac only (measured with it in the browser: Horny Mushroom Cap 145 and Stiff Feather 91 lost).
   (Changed after review round 2. Before, this rule was for the browser only and needed 70% right and 4 fill pixels. Its
   reviewer moved the hand 1 pixel at a time over one slot and found a 1, 2, 4 or 7 whose lower stroke the hand covers
   shows almost no fill: 150 short reads on the Mac, and about 240 in browser pictures, for example 17 as 1 and 554 as 55.)
3. Nothing else changes: the hand count and `_partly_hidden`'s rows stay as they are.

Rejected during the design, by measurement over the same sweep and the recordings below:
- Refusing on 1 or 3 hand pixels beside the count: no short counts in the sweep, but 26.6% to 28.3% of the counts read in
  the recordings lost (the hand's colours are common in item pictures and the counts' own outline area).
- A strip of the digit's full height from its left or right side: 14 short counts were left.
- In browser pictures, rule 1 with the browser's tolerance (lost counts in the recording sample), and a run of 3 tinted rows
  in one column (a "3" seen through the browser has none: Red Potion 63 still read as 6).

## Acceptance criteria

1. **The known cases.** With the pointer's hand at each of the 17 places where the old reader read a count short (a test
   over a generated inventory, `test_a_count_whose_next_digit_the_hand_hides_is_never_read_short`; 22 places since review
   round 1 added the 5 found at odd offsets), every count is either
   right or unread, on the Mac and in browser pictures. The test fails before the change.
2. **The sweep.** The hand at every place 2 pixels apart over the inventory, at each of the four starting offsets (even or
   odd x, even or odd y; 7,500 places each): no count read wrong, on the Mac and in browser pictures. (Widened after review
   round 1, which found short counts at odd offsets.)
3. **Nothing lost on the Mac.** Over every frame of the recordings `auto-session-20261204-105026` and `sweatbottom-shop`
   showing the inventory or a shop, no count read before is lost or read differently (at most 1% lost is the request's
   limit; measured: 0 of 23,487).
4. The existing tests, including the browser recordings', pass.
5. **Every place over one slot.** The hand at every place, 1 pixel apart, where it overlaps one slot, over counts ending in
   each digit 0 to 9 (1x, 4x, 8x, 10x and 55x): no count read wrong on the Mac. In browser pictures, the counts the test
   names are not read wrong (noise seed 0); short reads elsewhere are left to the browser item. A test covers the counts
   the earlier rules read short. (Added after review round 2; narrowed to the Mac after review round 3.)
6. **Nothing lost in browser pictures.** Browser-like copies of every 15th frame of the two recordings read every count
   the Mac reads (measured before: 1,585 read, 0 lost).

## Records

`reading/inventory` and `reading/shops` (shops read their counts with the same code): their gaps gain "A count partly
under the mouse pointer is left unread; from a browser's screen sharing a few such counts are still read short."
(`reading/shops` added after review round 2, which found it missing; the browser clause after review round 3.)
