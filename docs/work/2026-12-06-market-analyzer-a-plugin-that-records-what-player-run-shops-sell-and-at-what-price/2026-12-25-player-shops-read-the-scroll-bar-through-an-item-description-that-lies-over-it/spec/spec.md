# Spec: read a player shop's scroll bar through an item description that lies over it

Measured on 2026-12-25 with trial scripts outside the repository, before any product code changed. Lines are those of commit 1196259b.
Corrected the same day after the spec's review, and again with what building showed: "Corrections after the review" and "Corrections while building" name each change and its reason. The numbers of the rule are those of the built one.

- **Thumb:** the part of the scroll bar that moves. **Track:** what it moves on.
- **Place:** how far the thumb is below the top of its track, 0 to 186 pixels.
- **Box:** the window with an item's description.
- **Own capture:** LeafPeek's own pictures of the game, with its exact colours. **Browser's pictures:** those that Chrome's screen sharing sends, with slightly changed ones.

## Capability changes

- **Changed: `reading/player-shops`.** The thumb's place is read through an item's description, and while the mouse is on the thumb.
- **Changed: `plugins/market-analyzer`.** A hover is tied to its slot also while its description lies over the bar.

No new capability, and no new term.

## Problem

`_scrolled` (`leafpeek/builtin/player_shop.py:280`) knows only a thumb of which every pixel is as drawn. The box changes every pixel behind it, so a thumb under a box is not found.

The owner is right: the thumb can be seen through the box, and what shows is strong enough to measure.

### How often the bar is not read

| Pictures of player shops | All | Read today | Not read |
|---|---|---|---|
| Own capture, the older recordings | 1,395 | 1,393 | 2 |
| Own capture, the owner's four-page shop of 2026-12-25 | 479 | 194 | 285 |
| Browser (Chrome on Windows, double size) | 495 | 418 | 77 |

What hides the thumb in them:

| Cause | Older own | Four pages | Browser |
|---|---|---|---|
| The box, with or without its text and picture | 1 | 209 | 75 |
| The mouse's hand over a part of the thumb or of an arrow | 1 | 15 | 2 |
| The thumb looks otherwise, since the mouse is on it or holds it (mostly with the hand over it too) | 0 | 61 | 0 |
| Another window over the thumb, or a shop cut off at the picture's edge | 0 | 0 | 0 |

- **The third cause was not known before.** The thumb is lighter with the mouse on it, and darker while it is held. A player who turns pages by dragging it sees one of these each time.
- **One real window lies over the bar in 49 browser pictures:** the game's own "To sell" dialog, over the upper arrow and the upper two thirds of the track. The thumb was below it, or the list was short, so all 49 read today.
  With the thumb under it the place cannot be read (see "Made-up pictures"). No picture has the inventory or the equipment window there.

### How the box blends

Measured on 676,000 exact pixels of the track and the thumb behind a box (four-page shop):

| Part of the box | Share let through | Added (blue, green, red) | Thumb against track, in brightness |
|---|---|---|---|
| Its ground | 0.294 (75 of 255) | 57, 10, 8 | 35 of 255 |
| The light panel behind the item's picture | 0.088 | 196, 182, 182 | 10 of 255 |
| The border: one row or column of the box's colour, one of the plain picture, then the box again | as the ground, and 1 | | |
| Text, the item's own picture with its shadow, lines, the job labels | taken as solid | | |

- **It is the same over the whole box,** over the thumb, the track and both arrows, and in every picture.
- **A browser's pictures follow the same numbers.** The brightness is off by 1.7 at most in 99.9% of the pixels under the ground, and by 4.2 under the panel. That is far from 35, and still clear of 10.
- **The worn item's box beside it** lies 8 columns to the right and has the same colours over the shop's white chat (47 browser pictures). It was never seen over the bar.
- **Two boxes on top of each other** were not seen in any picture. The rule does not know that colour, so it would read nothing through it.

## Goals

1. The place is read through a box, in own capture and in a browser's pictures, for any number of pages.
2. It is read while the mouse is on the thumb or holds it.
3. Every place read today stays the same, and no wrong place is added.
4. The Market Analyzer gets more checks with a slot, with none of its rules for checks changed.
5. The sales counted in the player's own shop stay as they are for the same rows read (design 8).

## Non-goals

- **Rows read through the box.** A short look is at the end.
- **Other windows' scroll bars.** The inventory's (`leafpeek/builtin/inventory.py:178`) has a reader of its own, and nobody hovers a description to learn its place. No other built-in reader reads a scroll bar.
- **Faults A, B and D** of `2026-12-25-market-analyzer-a-check-is-not-lost-to-one-misread-picture-…`.
- **The number of pages** (`shop_slots.py`), see "Risks".
- **What a report's picture shows of the bar** (`leafpeek/host/plain_view.py:280`). It shows only what is in plain view, on purpose, and stays so.

## Design

### 1. The rule

Today's rule is asked first, unchanged. Only where it gives nothing, the new one is asked:

1. **Each pixel of the track is asked what it can be.** It can be the empty track or a certain pixel of the thumb, each seen in one of three ways: plain, through the box's ground, or through the picture's panel.
2. **A pixel speaks** only where it fits one of the two and not the other. What fits neither is text, the hand or a cover, and says nothing.
3. **All 187 places compete.** The place with the most pixels for the thumb is taken when all of these hold:
   - at least **60** pixels speak for the thumb there (a whole thumb has 321);
   - at most **one eighth** as many there speak for an empty track;
   - at each other place, the pixels explain the picture worse by at least **20**, where a pixel against counts three times;
   - the ten columns **beside the thumb** fit the empty track: at least a third as many pixels there as speak for the thumb, and **each of the ten columns fits in more than half of the rows seen there**, in plain sight or under a box.
     On each side of a row the five columns count only where three of them are seen in the same way, since a letter of the box can have the track's colour by chance.
4. **An arrow must be in sight,** as today: at least 100 of the 154 pixels in which blue and grey differ are of the blue one, in one of the two arrows, and neither arrow is grey.

Otherwise the place is not known.

**Decided: no place is assumed.** With four pages the thumb stands at 0, 62, 124 and 186, with three at 0, 93 and 186, and nobody knows the largest number. So the reader never picks "the nearest of the known places", and 62 or 124 can never
become 93: they are 31 pixels apart, and the rule already tells places 1 pixel apart. A shop with a number of pages not seen yet is read the same way.

**Decided: no use of the rows, the page before or the known number of pages** to choose between places. That would be a guess of the kind that `ShopSlots` makes in the open, and a wrong one would look like a reading.

### 2. A see-through box and a solid window

No search for the box is needed, and none is made. A box shows itself by its two blends, pixel by pixel.

- **A solid window** has its own colours. They fit neither the track nor the thumb, so its pixels say nothing. If it hides the thumb, fewer than 60 pixels speak, and nothing is read.
- **If it hides only a part,** the part in sight decides, if it is enough.
- **A window that brings a whole thumb of its own:** other windows draw the same thumb, on a track that differs at its sides. The columns beside the thumb tell them apart. The first trial did not look there, and believed such thumbs in 5 of 120,000 covers.
  The second looked at each column only where 250 pixels of the thumb or more are in plain sight. With a box over such a window it still believed about 400 of 514 of them. So each column is asked always. One fitting pixel in a column was not enough either: letters gave 2,422 of 262,623 such windows
  one by chance. With more than half of the rows, none of them passes; eight have just half.
  This thumb was found 1,871 times in 5,737 other pictures of the recordings. The only bar there with the same sides is that of the shop's own chat, far to the right.
  One with the same sides, in just these columns, while the true thumb is hidden, would be believed. That is so today, and was never seen.

### 3. Text, the item's picture or the hand on a part of the thumb

- These pixels say nothing. The others decide.
- **The smallest reading has 113 pixels, a third of the thumb** (browser). In own capture it has 123.
- **Ends count most.** The thumb's middle rows look much alike, so a thumb of which only the middle shows can fail to win against the place 1 pixel beside it. Then nothing is read.

### 4. A list too short to scroll

Unchanged: one whole grey arrow **in plain sight**, no blue one and no thumb (`player_shop.py:297`). All 115 stay known. A grey arrow is never read through the box: where a box lies over both, the list is not known to be short, as today.

- The upper arrow stands above the first row, and the game opens the box below the mouse, so the box hardly ever reaches it. No box lay over it in the 974 pictures of the browser and of the four-page shop. The "To sell" dialog did, in 49; there the lower one was in sight.
- **An empty track seen through the box says nothing by itself,** as today for a plain one. It never makes a list a short one.

### 5. The thumb's other looks

Two more pictures of the thumb are kept: held (dark) and with the mouse on it (light). Both count in plain sight only, since no description is open while the mouse is on the bar.

- The held one was cut whole.
- The light one was put together from 18 pictures. In all of them the hand hides its lower right part, so those pixels are left out, as in the pictures of the hand.
- They were seen in own capture on the Mac. From a browser no real picture shows them.

### 6. Both kinds of pictures

| | Own capture | Browser |
|---|---|---|
| Plain | exactly equal | today's limits: 6 in brightness, 24 in colour |
| Through ground or panel | within 1.6 of the worked-out colour (the game rounds) | 3.5 in brightness, 14 in colour |

- **Normal size:** player shops are not read from a browser at normal size at all, and that stays. The bar alone would read there: 636 of 640 four-page pictures, sent as Chrome sends them, and none wrong.
- **Double size,** the same 640: 638, and none wrong.

### 7. Who profits, with no rule for checks changed

- **`hovers.py`:** `Places.where` is known during the hover, so a tie has its slot (`hovers.py:246`), and `page_unknown` is said less often. A row may still be covered: it must be read as before.
- **`shop_slots.py`:** `page` is the bar's own and not "the one before, while the rows agree" (`shop_slots.py:116`). A page turned under a description is seen.
- **`later.py` and `checks.py`:** `Checks.certain` holds in more pictures, so what a visit's slots show is kept by certain numbers.
- **`remembered.py`, the Debugger, `presence.py`:** they know the page sooner. One test's row numbers change from `?+4` to `10?`.

Played through the plugin:

| | Today | With the rule |
|---|---|---|
| Four pages: pictures with a description where the page is known at once, by the bar | 92 of 301 | **287 of 301** |
| Four pages: hovers tied to a slot | 3, and 1 without a slot | **7** |
| Four pages: checks stored | 3 | 4 |
| Browser: the same | 212 of 287 | **272 of 287** |
| Browser: checks stored | 1 | 1 |
| Both: visits, listings, sales | 74, 574, 1 | the same |

In the browser's pictures the hovered row is mostly covered too, and they are seconds apart. So the page alone made no new check there.

### 8. A sale in the player's own shop is not lost

**The fault.** `Visits._at_top` (`leafpeek/plugins/market_analyzer/visits.py:347`) holds a change seen in one picture until the next picture "at the top" shows it too. A picture at the top without news drops what is held.

- Today a picture with a box over the bar does not count as "at the top", so it drops nothing.
- With the bar read, it does. When its box also covers the changed row, it has no news, and drops the change.
- Played: a sold row, covered in every other picture, is confirmed today, and never with the bar read.

**The rule.** A picture in which the changed row is not read says nothing about it.

- What was last read at each place is held, until a picture reads that place again. If it then shows the same, the change is confirmed. If it shows the row as it was, the change is dropped, as today.
- Two readings of the changed row are still needed, with none between them that says otherwise. Nothing read once makes a sale.
- This holds also while two pictures confirm other rows: what they did not confirm goes on waiting. After a sale is confirmed it does not, as before; keeping it there too found 0.02% more in made-up runs.
- **Each reading has its own time.** A sale has the time of the first reading, still waiting, of a row that changed. A row misread long before, or read for the first time long before, does not date it.
  Two sales confirmed by the same pictures have one time, that of the earlier one, since a part of the visit has one beginning.
- A list with another number of places is treated as today.
- A picture in which one changed place is covered and another one is read confirms neither at once, as today.
- **Where covered rows leave two answers,** whether the list moved up or a row changed, the change waits for the covered rows. It is not taken as a change of the list meanwhile.

Made-up runs of a shop, from one start with a box over some rows in many pictures (24,000 runs; 196,875 items sold): today's code counts 185,325 with the bar hidden, 161,954 with the bar read, and the new one 183,887. The few that are still
missing lie in a shop's first seconds, just after the list changed (a row taken out, so that the counts of the rows covered then are not known yet), or where two rows have the same item and price.
After a change of the list they are lost also where all rows differ, and today's code loses them too, with the bar hidden or read. With no misread row it never counts too many.

Counted again after the code review, over 42,000 other runs, half of them with 2% of the pictures misread:

| | Bar | Sold | Counted | Missed | Too many | Time off by more than two pictures |
|---|---|---|---|---|---|---|
| **No misreads:** the code before this item | hidden | 258,705 | 236,951 | 21,754 | 0 | 36,667 |
| the same | read | 258,705 | 238,699 | 20,006 | 0 | 16,825 |
| the new one | read | 258,705 | **244,717** | 13,988 | 0 | 3,399 |
| **2% misread:** the code before this item | hidden | 259,430 | 237,067 | 22,363 | 8 | 38,598 |
| the same | read | 259,430 | 238,818 | 20,612 | 34 | 18,646 |
| the new one | read | 259,430 | **245,083** | 14,347 | 45 | 4,842 |

- "Counted", "missed" and "too many" are items. The last column counts stored sales, against the first picture in which the sale could be read; rows of an item that the shop has twice are left out of it.
- **With misreads the new code counts 11 items too many more than the old one with the bar read, and 37 more than with it hidden,** of 259,430. Probably since more pictures count as ones at the top, so that a misreading is more often confirmed by another one.

## What was measured

### Real pictures

| | Read today | With the rule | Changed | Wrong |
|---|---|---|---|---|
| Older own captures (1,395) | 1,393 | **1,395** | 0 | 0 |
| Four-page shop (479) | 194 | **461** | 0 | 0 |
| Browser (495, short lists included) | 418 | **480** | 0 | 0 |

These are the numbers with each side column asked. The trial, which did not ask them under a box, read 479 and 485: the closer check costs 23 of the 354 places it added (18 and 5), in which text or the hand covers most of a side column. That is accepted,
since a wrong place is worse than none. The hovers tied to a slot are 7 and not the trial's 9 for the same reason.

- **The four-page shop's true pages** come from its rows. The four pages show different rows, and no row read in any picture speaks against its page. 47 pictures show no row at all; there the pictures before and after say it.
- **The trial's 67 new places in the browser's pictures** were each looked at. In 34 the rows fit this page only, in 24 no other picture of the shop shows that page, in 9 no row or seller reads. None speaks against it. The built rule gives 62 of them, all the same.

### Made-up pictures

A thumb at a random one of the 187 places, a short list, or an empty bar. A third in own capture, the rest sent as Chrome does from a Mac and from Windows at the four starts.

| 60,000 of each | Right today | Right with the rule | Not known | Wrong |
|---|---|---|---|---|
| Real boxes | 28,553 | **51,290** | 8,710 | **0** |
| Real boxes and the hand, on or near the thumb | 4,251 | **41,794** | 18,206 | **0** |
| Solid covers of any size | 21,529 | **31,027** | 28,973 | **0** |
| Another window's bar under a real box (right is: no place) | 60,000 | 60,000 | | **0** |
| Solid covers over the whole track | 7,193 | 7,193 | 52,806 | 1, and today the same 1 |

The first four are `tools/measure_shop_bar.py --made 60000`; the last was drawn by the trial's script.

"Right" includes an empty bar that is left unknown.

- **The boxes are real ones,** cut out of the four-page recording with their text and pictures, and laid anywhere over the bar.
- **"Solid covers"** are patches of any size and colour; in the last line they are pieces of real pictures that show no player shop, and cover the whole track, so nearly all that can be right are the short lists and the empty bars.
- **The one wrong place** is a thumb on the same track as this one, pasted there with a piece of a real picture. Today's rule believes it as well.
- **A first version with a limit of 20 pixels** gave one wrong place in 96,000 such covers. So the limit is 60. The weakest true reading has 113, so nothing is lost by it.
- **The lead over the next place lies at the weakest true reading:** 20 is asked, and the weakest have 20, 21 and 27. With a lead of 1, one of 72,000 made-up bars gave a wrong place (186 for 181), so the lead is a limit that keeps wrong places out.
  72,000 with the least set to 1 gave none: 60 is a second guard. Neither is loosened: the few bars that a lower limit would add are not worth a wrong one.
- **The real "To sell" dialog,** cut from the 49 pictures and laid over every place of the thumb: 2,892 right, 6,271 not known, 0 wrong.
- **The hand over the thumb in a browser's pictures** is where most is left unread: its pale colours are near the track's.

### Time

| | Whole shop window | Bar today | The new rule |
|---|---|---|---|
| Own capture | 11 to 14 ms | 0.1 ms | 1 to 2 ms |
| Browser's picture | 20 ms | 0.1 ms | 1 to 2 ms |
| In a browser's own Python (Chromium, the same Mac) | | | 4.6 to 4.9 ms, 8.4 at most |

It is asked only where today's rule gives nothing, so a bar in plain sight costs nothing more. The built rule counts over all places at once and works its colours out once. The aim in a browser's own Python was 10 ms.

## What stays unknown

- **The item's own picture over most of the thumb.** The drawing is solid. This was so in all 10 browser pictures that stay unread, and in none of the four-page shop.
  **Here the owner's expectation does not hold:** the bar can be hidden without a window over it. Moving the mouse a little shows it again.
- **A real window over the thumb,** as the owner said. The "To sell" dialog is one, in the player's own shop.
- **A thumb of which only a few middle rows show.**
- **Two boxes on top of each other,** if that ever happens.
- **Both arrows hidden,** for example by a box that the screen's edge pushed far up. Not seen.

## The neighbouring items' cases

`2026-12-25-market-analyzer-hovering-a-shop-s-piece-that-was-checked-before-…`:

| Case there | With this item |
|---|---|
| 4a to 4c: the bar is hidden by the box, with or without the rows | **Solved** wherever the thumb shows through: the page is known, and that item's own rules then speak |
| Section 4, "the page is not known", both lines | The same |
| Section 6, "the scroll bar has not read yet": all rows ask until it does | Shorter: it reads in the first picture, box or not |
| 1 to 3, 5 to 7 | Untouched: they are not about the bar |

The known faults:

- **B, one picture with page 1's bar and page 2's rows: not solved.** The bar in such a picture is read rightly, and the rows are of another page. No such picture is among the 479, with 11 pages turned.
  It can even show more often, since a page turned with a box open now has its bar read. The guard belongs in `checks.py`, in the item that has this fault, and that item stays needed.
- **C, the last hover on a later page with the bar hidden: solved wherever the bar reads through the box.** Played with a made-up shop and today's plugin: with the bar hidden the row asks again, with the bar read it does not. The check then never lacks its slot (`checks.py:180-184` undoes only what came after the bar was last read).
  Under a solid item picture or a window it remains.

## Acceptance criteria

1. Every place and short list read today in the 1,395 older own captures, the 479 four-page pictures and the 495 browser pictures is the same after the change.
2. At least 1,395, 461 and 480 of them are read, and none otherwise than the true page. The true pages of the four-page shop are in the plan, step 1.
3. With a real box over it, a thumb at each of the 187 places is read or left unknown, never otherwise: in own capture, and sent from both systems at the four starts.
4. A thumb at 62 or 124 under a box never reads 93, and one at 93 never reads 62 or 124.
5. No wrong place in 60,000 made-up boxes, nor in 60,000 with a hand, nor in 60,000 of another window's bar under a box. With solid covers, none that today's rule does not give too.
6. Not known: a thumb under a solid cover with fewer than 60 pixels in sight; two whole thumbs; no arrow in sight; a grey arrow with a thumb; an empty track under a box.
7. A short list is known by a grey arrow in plain sight, whatever lies over the rest, and never through a box. An empty track with blue arrows is never a short list.
8. The held thumb and the thumb under the mouse read, in plain sight.
9. A hover on page 2 of a made-up shop, with the bar under the box in every picture, stores its check with its slot. Today it has none.
10. Fault C, played with the bar under the box: the shop closed and opened again within a minute asks for no hover. With a solid item picture over the thumb it does as today.
11. A thumb on another window's track, whose sides differ by one whole column, is not read, in plain sight or under a box; each of the ten columns is tried, and the two real kinds, with column 24 and with columns 23 and 24 different.
12. Where today's rule gives a place, the new one is not run. Where it does not, the bar takes at most 5 ms in own capture and 8 ms in a browser's picture on the owner's Mac. In a browser's own Python the aim is 10 ms; what it takes is measured and said.
13. No code under `leafpeek/plugins/` or `leafpeek/helpers/` changes, but for `visits.py` (design 8). (The docstring of `shop_slots.py` does.)
14. A sold row that a box covers in every other picture is counted as one sale with the bar read, as it is today with the bar hidden. A row read once as sold, then not read, then read as before gives none.

**Existing tests whose expected values change** (57 cases failed with the trial in place, 1,076 passed, in seven test files): `test_player_shop.py` (the hand on the thumb, a thumb with one pixel or its first or last line covered, frame 000305),
`test_player_shop_browser.py::test_the_scroll_bar_gives_its_place_or_nothing` (48 of its cases, the thumb with a strip over it), and `test_remembered_on_real_pictures.py` (three pieces that now read, and the row numbers of one).
Each asked for "not known" where the true place is now read.
One more was found by the full run: `test_showable.py`, on the owner's own pictures from Chrome, asked that a report's picture still shows every place that reads. It does not show a thumb under a description (non-goals), so the test now allows for that one.

## `docs/compatibility.md`

It changes. The line for player shops from Chrome on Windows says that the place is read in 303 pictures and a short list known in 115. It becomes 365 and 115 of 495, with what stays unread. The line for Chrome on a Mac still
rests on made-up pictures. The systems, sizes and settings that work do not change.

## Risks

- **The limits were set on the same pictures that they were measured on.** The weakest true reading has a lead of 20 over the next place, where 20 are asked, and fits a side column in 0.52 of the rows, where more than 0.5 are asked. So some bars will stay unread in play. The recordings on the Windows computer, which had no part in this, are the check of it, and the merge waits for them (plan, step 7).
- **A game update that changes the box's blend** makes the new rule read nothing. It does not make it wrong: colours that fit nothing say nothing.
- **More pages than were seen.** `ShopSlots` takes the fewest pages that fit (`shop_slots.py:129`). In a shop of five pages the middle place is 93 too, so until another place is seen, page 3 is called page 2, and called certain.
  That is so today. With more bars read it can come up more often, and it is put right as soon as another place is seen. A check made on that page can meanwhile be given to another slot. It has an item of its own,
  `2026-12-25-market-analyzer-a-check-made-on-the-middle-page-of-a-five-page-shop-is-not-given-to-another-slot`, and is not mended here.
- **The rule must be as exact in a browser's own Python.** The same code runs there, and `tests/test_reader_in_browser.py` compares it.
- **On Windows** the bar's own pictures are the same. 493 own captures from there, none used for the limits, were read on 2026-12-25 (plan, step 7): 345 places before, 481 now, none changed and none wrong.
  All five new places in the middle of the bar under a description are 93, so 62 and 124 rest on the four-page recording alone.

## Corrections after the review

| What | Why |
|---|---|
| Each side column is asked under a box too (design 1, criteria 2 and 11) | Another window's thumb behind a box was believed in about 400 of 514 trials |
| `visits.py` changes (design 8, goal 5, criteria 13 and 14) | With the bar read, a sale in the player's own shop could go unrecorded |
| The lead of 20 is named beside the limit of 60 | It too lies at the weakest true reading |
| Criterion 7 | It said that a short list is known under a box; the rule is, and stays, a grey arrow in plain sight |
| Time in a browser's own Python | It was not measured, and players there have the slowest computer for it |
| The check on Windows' recordings is a step that holds the merge | No picture from there had a part in the limits |

## Corrections while building

| What | Why |
|---|---|
| Each side column has to fit in more than half of the rows seen there, and not in one pixel | A box's letters gave another window's columns a fitting pixel by chance. The first made-up test of the built rule found it |
| 461 and 480 places instead of 474 and 481, 7 hovers instead of 9, 4 checks instead of 5 | What that costs |
| Design 8: a change with two answers waits for the covered rows | Made-up runs lost sales there |
| The track begins one line below the arrow | The trial counted from the arrow, so its places were off by one in the drawing, not in the results |
| The tool's fourth made-up kind is another window's bar under a box | That is where a wrong place was found; covers of the whole track gave nothing that today's rule does not give |

## Corrections after the code review

| What | Why |
|---|---|
| Design 8: a reading waits also while other rows are confirmed | A row's first count was dropped, and its sale then missed |
| Design 8: each reading has its own time | A sale read at 40 s was stored as at 2 s, the time of another row's misreading |
| Design 8: where sales are still lost | The list's changes were not named |
| The tool numbers folders, and tells pictures with one file name apart | A folder's name can be a shop's; two folders can each have a 000001.png |

## A short look: the rows through the box

Not part of this item. The black text of a row for sale is 63 of 255 from its ground through the box, more than the thumb is; a sold row's grey text is only 17.
Putting just these four colours back in the four-page recording raised the rows read under a box from 696 to 789 of 1,806, none wrong, without any care for the counts beside the pictures.
The box's own text covers much of the list, so many rows would stay unread. It is worth an item of its own.
