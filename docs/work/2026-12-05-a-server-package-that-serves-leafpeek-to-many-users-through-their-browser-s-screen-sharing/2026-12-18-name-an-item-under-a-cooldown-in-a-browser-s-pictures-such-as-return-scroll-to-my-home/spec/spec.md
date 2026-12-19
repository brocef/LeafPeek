# Spec: name an item under a cooldown in a browser's pictures

"The band" is the dark area the game draws over the lower part of a slot while its item is on cooldown. "Own capture" is LeafPeek's
own picture of the game, with exact colours. "Row" is a row of the 32 x 32 slot, counted from 0.

## Capability changes

- **Changed:** `leafpeek.capabilities/reading/inventory`: an item on cooldown is named, with its count, also when the game is shared
  from a browser.

## Problem

`slots.cooldown_top` (`leafpeek/builtin/slots.py:107`) answers None for every browser's picture, by its first lines. It must, as it is
written: it and `cooled_alike` (line 120) compare within 1, and a browser's colours are not that near. The slot is then compared with
the undarkened pictures only (`items.nearest`, `leafpeek/tables/items.py:313`), and has no name once the band reaches the part compared
(rows 2 to 17).

### What was measured

Measured on 2026-12-19 with the tests' browser simulation (`tests/browser_like.py`: doubled, noise 2, smooth colours, all four starting
points), and on Chrome's own pictures in the data folder.

**Real pictures under a band: 11, all of "Return Scroll to My Home".** They are the eight learned pictures of the request and three
slots in the recordings. No other item on cooldown was found in the 7,028 recorded frames, the repository's fixtures or the other
pictures in the data folder.

- Today, of the eight, 2 are named in the first run and 6 are not. (The review counted 5 unnamed. One with the band from row 17 is at the
  limit: named in 1 of 20 runs.) No count is read in any.
- The three recorded slots are never named today.

**The band's colour comes through well.** The empty slot's colour under the band is (99, 122, 132), which the known rule for the band
(`slots.cooled`) gives as (100, 122, 132). In the simulation it is at most 3 from the latter, in 21,540 pixels of the real banded pictures. In Chrome's own pictures, flat colours of that brightness are at most 2 off.

**The band's shape.** In all real pictures the two rows above the first fully dark row are darkened by about 11% and 75%. Bands made up
this way differ from the real ones by at most 1 in the part compared, outside those two rows.

**How exactly the first dark row is found**, with the rule below, on all 213 known pictures without a band of their own (100 shipped,
113 learned) with a band drawn from each row 1 to 31:

| Band from | Pictures | Exact | 1 row late | 2 or more late | Early | Not found |
|---|---|---|---|---|---|---|
| rows 1 to 18 | 15,336 | 14,547 | 99 | 456 | 0 | 234 |
| rows 19 to 31 | 11,076 | 9,001 | 405 | 579 | 9 | 1,082 |

It is late, by up to 14 rows, where the item itself hides the slot's background.

**Slots without a band that look as if they had one:**

- known pictures: 0 of 852;
- recorded slots, dark and covered ones included: 4 of 7,598 (three different slots, all without a name in own capture too);
- Chrome's own pictures: 0 of 661.

None of them gets a name from the rule.

## Goals

1. An item under a band is named in a browser's picture, with its count, when the part in view settles it.
2. Never a wrong name, and never a wrong count. Otherwise the slot stays unnamed, or the name has no count.
3. Own capture reads exactly as today.

## Non-goals

- Own capture's reading of a count under a band with the hand over it, which can be wrong today (see Risks). It needs its own item.
- A count when the band begins in rows 19 to 31. Own capture does not read those either, unless the band is below the digits.
- Learning from a browser's pictures, and items on cooldown in shops.

## Design

Everything here applies only while a browser's picture is read.

### 1. Find the band

The band begins at the first row with at least 2 pixels within 3 of (100, 122, 132). There is none when any pixel from that row down is
within 8 (`NEAR_EMPTY`) of the empty slot's own colour. This is today's rule with limits for near colours.

Limits of 5 to 16 were tried, with 1 to 3 pixels. They find the row too early in 1% to 22% of pictures, against 0.03% here.

### 2. Name the item

The undarkened comparison of today comes first and is not changed. Only when it names nothing and a band is found:

- every known picture is darkened from that row, and compared in the same part, leaving out the two soft rows;
- a pixel is off by more than 32 above the band, as today, and by more than 15 in it, since the band halves every difference;
- the nearest picture names the slot when at most 20 pixels are off and the next picture has at least 15 more off.

Today's check for the mouse (`inventory.under_hand`) applies, against the darkened picture. Shipped and learned pictures are compared
together where learned ones are used, as without a band, so a learned picture without a name still leaves its slot unnamed.

20 and not today's 30: with 30, an unknown Blue Hawkeye was named Green Hawkeye, and an Iron Ore Silver Ore. With 20, neither.

### 3. Read the count

When the band begins at row 18 or above, the count is wholly under it, as own capture has it. This also applies to a slot that the
undarkened comparison named.

- The digits are told by brightness, with today's limits darkened as the band darkens them: 150 becomes 89, and 60 becomes 47.
- The number is not given when something may hide a further digit: the hand's mask reaches into the place after the last digit, a pixel
  there has the hand's colours, or a pixel there is darker or brighter than the band allows (19 to 138, with 6 to spare).
- Nor is it given when a further digit is cut off at the slot's right edge, as in the window's last column. (Added while building: 2000
  was read as 200 there.)

The check of brightness is needed. Without it, a hand drawn with the small mouse picture made 11 and 17 read as 1 in 4 of 43,245 reads.

### What the rule gives

| Pictures | Right | Unnamed | Wrong |
|---|---|---|---|
| The 11 real ones, 20 runs each | 220 | 0 | 0 |
| Known items with a name, band from rows 1 to 18 (today 1,167 right) | 12,568 | 1,040 | 0 |
| The same, rows 19 to 31 (today 9,561 right) | 9,561 | 267 | 0 |
| Chrome's own pictures, band drawn over them, rows 1 to 18 (today 1,190 right) | 9,872 | 1,306 | 0 |

- **Counts of the real ones:** the same as own capture's in every run. Two have none in own capture either.
- **Drawn counts** (8, 17, 96, 100, 552, 1000) on every named picture, rows 1 to 18: 24,743 right, 266 not read, 0 wrong.
- **The hand** in each of its nine forms, at every place where it reaches the count's part of the slot, over five banded slots (76,290
  pictures, one starting point each): no wrong name and no wrong count.
- **Slots without a band:** nothing changes in the 7,604 recorded slots but the real banded ones, nor in Chrome's 661.
- **Unknown items**, each known item's own picture taken away: only Fire Boar's Tooth and Wild Boar Tooth are taken for each other,
  as they are today without a band (docs/items.md, "A known limit").

With the shipped pictures alone, 91% of the shipped items are named from rows 1 to 18, and none wrongly. What stays unnamed:

- items that a known picture is too near to: the two boar teeth always, Magic Potion mostly;
- items that leave too little of the slot's background in view, so that no band is found: Black Kitty, AP and SP Reset Scroll;
- items whose own picture the browser changes in more than 20 pixels under the band: Steel Shield, The Green Relaxer, Bazlud, Item
  Megaphone. Nothing else is near these, but a higher limit would let unknown items be named wrongly (design 2).

## Acceptance criteria

1. The eight learned pictures and the two uncovered recorded slots, through the simulation from all four starting points, read "Return
   Scroll to My Home" with own capture's count (none for the one whose band begins at row 19).
2. Every shipped picture under a made-up band from each row 1 to 31, from all four starting points, is named as itself or not at all.
   From rows 1 to 18, at least 85% are named.
3. With an item's own picture taken away, no shipped picture is named as another, except the two boar teeth.
4. No shipped picture without a band is taken for one under a band in a browser's picture.
5. A count drawn under the band is read right or not at all. With every form of the hand at the places around it, it is never read
   wrong; the test includes the places where 11 and 17 were read as 1 without design 3's check of brightness.
6. A learned item is named under a band, and a learned picture without a name leaves its slot unnamed there.
7. Own capture: the tests in `tests/test_cooldown.py` pass unchanged, and all distinct recorded slots read the same before and after.
8. `docs/design.md`, `docs/items.md`, `docs/compatibility.md` and the inventory capability no longer say that an item under a band has no
   name in a browser's pictures. The full suite, `check-rules` and `tcw validate` pass.

## Risks

- **No picture of a band sent by a real browser exists.** The evidence is the simulation, and bands drawn over Chrome's own pictures.
  Chrome's real errors are somewhat larger than the simulation's (7.3% of pixels more than 15 off, against 5.8%). One recording of a
  shared game with an item on cooldown would settle it.
- **Only one item has ever been seen on cooldown.** That the band looks the same over others is an assumption, as it already is in own
  capture.
- **An unknown item that looks much like a known one** can be named as it, as today without a band. No new pair was found.
- **Found beside this, in own capture today:** with the hand over the digit after the first ones, a count under a band is read short (96
  as 9, 554 as 5) in 588 of 76,290 made-up places. `slots.count` ignores the hand's mask under a band (line 207). It needs its own
  item, since this one must not change own capture.
- **Time** was not measured. The extra comparison runs only for a slot that has no name and shows a band.

## QA plan (for the orchestrator to post)

Share the game from a browser, open the inventory, and use an item with a cooldown, such as Return Scroll to My Home. Its name stays in
the Debugger while the band runs. The count is there while the band covers the whole count, and may be missing while the band's edge
crosses it. No slot shows another item's name. Not tested: other items with a cooldown, and the interface at normal size.
