# Spec: read player shops from a browser's screen sharing at double size

"Own capture" is LeafPeek's own picture of the game, with exact colours. "The trial reader" is a program in a scratch folder that
was written for this measurement; nothing in `leafpeek/` has changed. "Unread" means that the reader gives None.

## Capability changes

- **Changed:** `leafpeek.capabilities/reading/player-shops`: a player's shop is read from Chrome's pictures at double size too.
- **Changed:** `leafpeek.capabilities/plugins/market-analyzer`: it records shops, and shows its labels, from a shared game too.

## Problem

`PlayerShopWindow.locate` answers "not open" for every browser picture (`leafpeek/builtin/player_shop.py:210`). So the Market Analyzer
records nothing while the game is shared. Every rule behind it compares exact colours, which a browser never sends.

### The pictures measured

- **Real ones:** 495 whole pictures of 2560 x 1440 from Chrome 159 on Windows, taken on 2026-12-19 from 12:33 to 12:44. They are in
  `browser-check/player-shops-20261219-*` in the data folder. They show about 60 shops, then the owner's own shop in the last 142.
- The trial reader was written on the first 353. The last 142 were read afterwards with nothing changed, but show one shop only.
- **Made ones:** 210 windows, every fourth of the 838 different ones in the owner's recordings. They were sent as Chrome on Windows and
  as Chrome on a Mac would send them, at the four starts, with noise of 1 step.
- **What is true in the real ones** was told by eye. Each different row (502), count over 1 (70 of the first 353 pictures), title and
  seller read was compared once with its picture. A row read wrongly as another row that really exists would not be noticed so.

## Findings

### 1. Chrome on Windows does not send the Mac's colours

The helper in `tests/chrome_like.py` uses BT.709 and takes a block's colour from its left column. Chrome on Windows does neither:

- **Matrix:** BT.601, in the whole-number form of the libyuv library, with the two colour values cut down, not rounded.
- **Place:** a block's colour is the average of its four pixels. The share that comes from the second column was measured as 0.50, 0.47
  and 0.51 in three pictures. A made picture gave 0.48 with both columns and 0.22 with the left one; Chrome on a Mac gave 0.12.

How near each model comes to the real pictures, on 117,000 halved pixels of the window that never change:

| Model | Within 1 | Within 2 | Within 4 |
|---|---|---|---|
| The tests' helper (Mac) | 68.8% | 98.1% | 99.7% |
| The Windows model above | 99.2% | 99.5% | 99.7% |

**So the helper is near enough for flat colours and for lined-up pictures, and wrong one column off.** Lined up or a row off, the two
models differ by at most 13 in the part of an item's picture that is compared. One or both off by a column, they differ by up to 63.

**`as_sent` (now on main) has the same limit.** It is made for the Mac. On the 100 kept item pictures, sent as Windows sends them:

| Start (down, across) | Named by its rule | Most pixels more than 32 off |
|---|---|---|
| (0, 0), (1, 0) | 98 and 98 | 0 and 0 |
| (0, 1), (1, 1) | 97 and 98 | 31 and 26 (30 are allowed) |

No wrong name came from it: the one picture nearest to another item's is so at every start. All 495 real pictures start at (0, 0),
where it fits. A Windows variant would be a small item of its own, and is not needed for this one.

### 2. Finding the window

The two shops' coins are alike, so the limit matters. Mean squared difference per value:

| | Real | Made, four starts, both models |
|---|---|---|
| The player shop's coin in a player's shop | 30.1 in all 495 | 31.0 to 144.2 |
| The player shop's coin in an NPC shop | 304.5 and 342.9 | 300.8 to 419.0 |
| Its next best place in a player's shop | 2,537 | |
| The NPC shop's coin in a player's shop | not found | not found |

**The NPC shop's limit of 400 (`shop.py:43`) must not be copied:** most NPC shops would then be taken for a player's shop.

### 3. Text comes through almost exactly in brightness

A doubled pixel of the game fills four pixels of one brightness, and brightness is sent for every pixel. On 1,935 real lines with
nothing over them:

- the background is at most 0.7 from its brightness;
- the ink is at most 1.2 from it in 99.9% of its pixels, and at most 5.2;
- in colour, the background is at most 10 off, and the ink at most 17.

The colours that must be told apart are far from each other: 0 and 215 for a row for sale, 187 and 245 for a sold one.

## What was measured, part by part

### Real pictures

| Part | Right | Unread | Wrong |
|---|---|---|---|
| Rows (name, count, price and sold together) | 1,700 | 793 | 0 |
| of them sold | 316 | | 0 |
| Titles | 468 | 27 | 0 |
| Sellers | 470 | 25 | 0 |
| Scroll bar | 124 | 371 | 0 |

**Why rows are unread.** Of the 613 in the first 353 pictures, 606 certainly have the mouse or a description over them. The other 7:

- 2 show a price so high that the game shortens it ("651 for 439,999,439,999...");
- 1 has a name with the letter "j" (see "Found beside this");
- 4 have the hand beside the row or over its picture.

**Why titles and sellers are unread.** Something lies over them (often the seller's own figure, over the name), except:

- three titles with "$", "]" or "~", which the Windows letters lack;
- one seller whose name begins with "j".

**Why the bar is unread.** A description or the hand covers it, except in 27 of the first 353 pictures, which show an empty bar with no
thumb. Those are short lists: see "Found beside this".

### Made pictures

| | Rows right | Unread | Wrong |
|---|---|---|---|
| Plain, each of the 4 starts and 2 models | 1,249 of 1,249 | 0 | 0 |
| With a hand at a random place, Windows | 1,036 to 1,070 | 179 to 213 | 0 |
| With a hand at a random place, Mac | 1,034 to 1,053 | 196 to 215 | 0 |
| The exact reader under the same hands | 1,073 | 176 | 0 |

Every title (209), seller (210) and bar (206) that the exact reader reads was read right at every start, in both models. Under the
hand, 32 bars were unread. None was wrong.

**The count is the part most easily read short**, as 1 for 119. So the hand was put 12 times over each of the 44 different real rows
with a count over 9, at two starts: 157 right, 899 unread, 0 wrong.

## Goals

1. From a browser's pictures at double size, everything in the `player_shop` value is read, with the same form as today.
2. Never a wrong price, count, name, seller or title. What is not certain is None.
3. Own capture reads exactly as today.

## Non-goals

- The interface at normal size. It has its own item.
- The verdict on a scrolled item under the mouse. It needs item descriptions, which were never measured from a browser.
- The letters and the short list below, which own capture shares.
- A Windows variant of `as_sent`.

## Design

Everything here applies only while `from_browser()` is true.

### 1. The window

The nearest place of the coin, under a limit of 220: the middle between 144.2 and 300.8.

### 2. Near colours are put onto the exact ones, then today's rules run

A copy of the window is made. In each part, a pixel takes one of that part's own colours when it is near it in brightness (within 4) and
in colour. Any other pixel takes a colour that no part uses, so that it counts as a cover. Today's rules then read the copy, with all
their checks: what follows a covered name, the title's first column, the centring of the seller's name.

| Part | Its colours | Limit in colour |
|---|---|---|
| Name and price, for sale | black on (227, 217, 205) | 24 for ink, 12 for background |
| Name and price, sold | grey 187 on (248, 245, 242) | 12 and 12 |
| Title | black on white | 24 and 12 |
| Seller | white on each line's blue | 40 and 40, brightness within 6 |

A row is sold when its name line has a pixel of the sold background, as today.

**Why not the NPC shop's way** (the largest channel difference only, or dark against bright)? Brightness is the part that comes through
exactly, so a tight limit there costs nothing and leaves less room for a cover to pass. Limits of 1.5 to 8 in brightness read 439 to 445
of the 658 rows tried; 20, with 40 in colour, read 410. No limit tried gave a reading that was not among those checked by eye.

### 3. The count

`slots.count` already has rules for a browser, and they are used as they are. The hand is looked for only in a strip beside the counts
(48 columns of the window, from row 150): all 2,493 rows read the same as with a search of the whole window, and no count was wrong.

### 4. The tier of a scroll

The exact fingerprint never fits. The row's picture is compared with the four tiers' pictures, or their sold forms. A pixel is off by
more than 32, or 12 for a sold row. The nearest names the tier when at most 30 pixels are off and the next has at least 15 more.

On the 263 real scroll rows, 218 of them named only by their picture: own picture at most 25 pixels off, the next at least 129 more. All
263 fit the tier in the row's text or, where the text is cut off, the picture's colour by eye.

### 5. The scroll bar

Each line of the track must be near the empty track or the thumb: within 6 in brightness and 24 in colour. The thumb's place is then
known to the pixel, as today.

### 6. Covered rows

`shop_rows.covered` already knows a browser's gap colour. It gets the window's own colours, and which pixels design 2 recognised.

## What the Market Analyzer needs

Its code needs no change to work. These are the rules that rest on exact readings:

| Rule | With near colours |
|---|---|
| Sellers are compared letter by letter (`visits.py:190`) | Safe. The letters must fit the font exactly after design 2. No seller had two readings or two titles. |
| A row of another player's shop is kept from a single picture (`visits.py:214`) | **The greatest danger:** one misreading would be stored. None was seen. |
| A picture seen twice must not confirm itself (`main.py:139`) | It goes by when the shop was read. The build must check that a picture the share sends again does not count as new. |
| The own shop is cut into parts only when the bar shows the list's first row (`visits.py:219`) | Works less often: the bar was read in 124 of 495 pictures. |
| A covered row keeps its label only while the bar is read and unchanged (`main.py:218`) | Labels of covered rows vanish more often. None is wrong. |
| The own shop is known by the character's name | If the name is not read from the share, the own shop counts as another player's, and its prices enter the market price. To be checked in the build. |

The visit rules were run over the 495 readings in order: 74 visits, 608 rows kept, and one sale, of a Sapphire Ore at 80. That row was
seen for sale and later as sold.

**An option, not advised now:** keep a row from a browser only when two pictures in a row read it alike. In these pictures that keeps 304
of the 608 rows. (Only changed pictures were stored, so a real share would keep more.) It would not help against a hand that lies
still, and no wrong row was found that it would have stopped.

## Cost

Taken on this Mac with a load of about 5 to 7 from other programs, OpenCV on one thread, median of 9 or more:

| | Milliseconds |
|---|---|
| Finding the coin, with or without a shop | 0.5 |
| The hand in the whole window, as today's code would do it | 119 to 183 |
| The hand in the strip beside the counts | 8 to 10 |
| The whole trial reading with the strip, 8 pictures | 35 to 75 |

Most of the rest is fitting letters. The trial reader fits each line twice, which the built one need not do. The share sends about two
pictures a second, so this is affordable. With the hand looked for in the whole window, the one picture timed took 186 ms.

## What to build first

**All of the above in one go.** The Market Analyzer records nothing without a seller, so rows alone would be of no use to it. All
parts use the same copy of near colours, and none was read wrongly.

What can follow, each as an item of its own: the verdict on a scrolled item, normal size, and the findings below.

## Found beside this, also true of own capture

1. **The number on a row's picture may be items, not bundles.** The reader calls it "bundles in stock" (`player_shop.py:157`), and the
   Market Analyzer multiplies it by the bundle's size (`visits.py:264` and `284`). In all 5 different rows for sale with a bundle over
   1, the number equals the bundle's size: 800 and "800 for 999,999 mesos", then 690, 329, 11 and 3. That is one bundle, but is counted
   as 640,000 items of the first. The price for each item is not affected; sales and stock are. One picture of a shop that sells
   several bundles of one item would settle what the number means.
2. **A short list has no thumb.** The bar is then empty, so the first row is "not known". An own shop with a short list is therefore
   never cut into parts, and its sales are not recorded while it stays open. 27 pictures show this, with 0 to 6 rows.
3. **The Windows letter "j" stands one column too near the letter before it.** "Blue Polka-Dot Pajama P..." is unread for it. The
   seller whose name begins with "j" probably is too, since the centring check uses the same number.
4. **The Windows letters lack "$", "]", "~" and "[".** Titles with them are unread.

## Acceptance criteria

1. On the real pictures in the data folder, the built reader gives at least 1,700 rows, 468 titles, 470 sellers and 124 bars, and no row
   that is not among the 502 checked ones. The test keeps items, prices and counts, never a seller or title, and is skipped where
   the pictures are absent.
2. The exact windows of the owner's recordings, sent as both models send them, at the four starts: each row, title, seller and bar is
   the exact reader's, or None; without an added cover none is None that the exact reader reads.
3. Each form of the hand over counts of two and three digits, at the four starts: never a wrong count.
4. An NPC shop's window, at the four starts in both models, is never found as a player's shop, nor the reverse.
5. `tests/chrome_like.py` can send a picture as Chrome on Windows does. A test shows that it is within 1 of a real picture in at least
   99% of the window's unchanging pixels.
6. A scroll's tier is told for sale and sold at the four starts, for all four tiers.
7. Tests that need no data folder cover criteria 3, 4 and 6 with the pictures already in the repository.
8. Own capture: `tests/test_player_shop.py` and the other player shop tests pass unchanged, and the 838 different recorded windows read
   the same before and after.
9. A picture that the share sends again is not taken in twice by the Market Analyzer.
10. `docs/design.md`, `docs/compatibility.md` and the two capabilities say what is read from a browser, and from which system it was
    measured.

## Risks

- **All real pictures start at (0, 0), and the window was always in one place.** Other starts rest on made pictures.
- **No real player's shop from Chrome on a Mac was measured.** The Mac rests on made pictures, whose model was checked on other windows.
- **A list in the middle of scrolling** was seen at one place of the thumb only (93), always with something over the bar.
- **What was true was told by eye.** An exact capture of the same moment from the Windows computer would be better evidence.
- **A cover of exactly the background's brightness and nearly its colour** cannot be seen. In own capture only exactly its colour
  passes. The line around a row, (247, 246, 245), is such a colour on a sold row. Nothing drawn over a shop is known to be so.

### Pictures still missing

- a start one row or one column off, from Windows;
- a player's shop from Chrome on a Mac;
- a long list scrolled step by step, with the mouse away from the bar;
- a shop window at another place, and partly outside the picture;
- a shop that sells several bundles of one item.

## QA plan (for the orchestrator to post)

- **Product change:** while the game is shared from Chrome at double size, the Market Analyzer records the player shops that are opened.
- **How to check:** share the game, open a few players' shops, scroll, and move the mouse over some rows. The Debugger shows each row's
  item, count and price as the game does, or nothing. The Market Analyzer's page lists the shop with the right seller and prices.
- **Own shop:** it is shown as "your shop".
- **Should not change:** LeafPeek's own capture. An NPC shop is never recorded as a player's.
- **Not tested:** the interface at normal size, other browsers, and the verdict on a scrolled item.
