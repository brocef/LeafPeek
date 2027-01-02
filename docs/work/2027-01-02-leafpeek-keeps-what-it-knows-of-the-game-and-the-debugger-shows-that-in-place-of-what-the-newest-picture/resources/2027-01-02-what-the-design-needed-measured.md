# What the design needed measured

Measured on 2 January 2027 at commit `d77db20a8`, in release builds of a scratch copy.

- **Pictures:** 10,000 recorded ones in the game's own pixels ("game's"), the same turned into a browser's form ("as sent"), and 545 that Chrome really sent ("browser's"; 495 show a player's shop).
- **Times:** milliseconds for one picture, middle of 7 rounds, WebAssembly in Node, not Chromium. The Mac's load was 4 to 9 of 18 cores. In brackets: the slowest picture.

## 1. The player's shop without its coin

**Yes, the whole picture can be searched, and only a player's shop has the marks.** Sure for the windows recorded.

| | Game's | Browser's |
|---|---|---|
| Open shops with an arrow in sight | 2,314 of 2,314 | 495 of 495 |
| With SELLER INFO | 492 | 332 |
| Marks in pictures of an NPC's shop | 0 of 744 | 0 of 16 |
| Marks outside a player's shop | 0 | 0 |
| Most marks in a picture | 5 | 5 |

- **The shop's window has a second bar,** that of its chat, with the same arrows at (496, 155) and (496, 359) from the corner. So an arrow alone gives two possible corners.
- **Coin hidden, size readable:** 144 pictures. An arrow of the chat was in sight in all 144, one of the list in 2, SELLER INFO in none. Today's rule looks at the last two only. 142 are one scene, "Options" over the shop. In the browser's pictures it was never hidden.
- **SELLER INFO fails** as sent at normal interface size: its colours are too far off.

| Picture | Four arrows, game's | Four arrows, as sent | SELLER INFO, as sent | Whole reading, as sent |
|---|---|---|---|---|
| 1280 × 720 | 0.34 (0.42) | 1.17 (1.29) | 0.41 (0.66) | 5.3 (12.0) |
| 1920 × 1080 | 0.73 (1.24) | 2.47 (3.15) | 1.03 (1.63) | 11.7 (13.5) |
| 2560 × 1440 | 0.32 (1.30) | 1.05 (4.20) | 0.43 (2.02) | 11.2 (24.3) |

- **Scenes matter little.** The slowest have no status bar and so are not halved.
- **A cheap first pass** failed: one search for what the arrows share gave up in 181 of 187 pictures.

## 2. The hand on a description

**Leaving the memory out costs about 2 ms, seldom.**

| | Searched in | Time |
|---|---|---|
| Game's | 8 of 10,000 pictures | 0.04 to 0.17 |
| As sent | 8 of 9,983 | 0.8 to 1.5 |
| Browser's | 6 of 545 | 1.6 to 2.4, of 11 to 12 for the whole reading |

Sure of the cost. A mouse resting at the edge would need it in each picture; the longest run recorded was 5.

## 3. The Cash Shop in every picture

**It costs 0.02 ms (0.05) at 2560 × 1440, and nothing at other sizes,** where it is not compared.

- **None taken wrongly** among 2,400 large pictures, 7 of them with neither status bar nor book. Three marks of 0.8 are needed; the best single mark had 0.35, the best third one 0.17.
- **Not tested:** a real Cash Shop. None is recorded here.

## 4. From the scroll bar to the row

**The bar gives the exact first row once the list's length is known. Alone it does not.**

| List | Seen | Rule |
|---|---|---|
| Inventory | Only 15, 90 and 166: rows 0, 1 and 2 of a tab with 8 rows. All 11 changes of place agreed with the slots | 15 + 151 × row / (rows − 6) |
| NPC's stock | 16 items in 3 visits: all 15 changes fit | 184 × row / (items − 6) |
| NPC's shop, own side | 16 of 20 changes fit one length, 38. In 4, repeated or unread names did not decide | the same |
| Player's shop | 0, 62, 93, 124, 186 | whole pages: 186 × page / (pages − 1) |

- **Enlarged tabs:** every scrolling tab recorded has 8 rows, of use and etc. For 7 to 20 rows the rule is assumed: steps of 10 pixels or more, so a known length gives one row. Without it, 51 of 65 places fit several: 90 can be row 1 of 8 or 7 of 20.
- **No reader gives the bar of an NPC's shop today.** Its handle looks as in a player's shop.
- **A sold row stays.** Of 524 pictures with a sold row, 400 have one for sale below it; the one sale seen in sight left its row in place. When the owner takes one out, those below move up (seen once).

## 5. Look-alikes, and the time between looks

**Two slots with one name and one count are common; with one scroll tier, undecided.** Mostly one player's recordings.

| Tab | Different looks | With two slots of one name and count | Mostly |
|---|---|---|---|
| use | 118 | 117 | full stacks of potions, throwing stars |
| equip | 101 | 48 | two pieces of one name, whose stats can differ |
| etc | 94 | 45 | full stacks of ore |

- **Scrolls:** in 35 looks, 3 with two of one tier, whose counts did not read.
- **Items with a `could_be` list:** 93 looks, never two alike.

**Time between two new pictures from a browser,** by when the files were written (19 December, an older page):

| | Gaps | Middle | 95 of 100 | Over 2 s |
|---|---|---|---|---|
| Same shop before and after | 411 | 0.51 s | 4.2 s | 73 (18 %) |
| Another shop | 71 | 1.5 s | 8.0 s | 15 |

Pictures without a shop are missing, so the second line says little. Today's page reads the last picture again after 1 second; it was never recorded.

## 6. Size and time of a message

**Five tabs of 96 slots, each field with value, time, origin and standing, take 2.3 ms in place of 0.1.** Made-up items beside a real picture with shop, inventory and description.

| State | Bytes | Write | Reader's worker unpacks | Pass on | Plugin parses |
|---|---|---|---|---|---|
| Today | 12,310 | 0.08 | 0.01 | 0.01 | 0.02 |
| 24 slots, by field | 67,052 | 0.56 | 0.06 | 0.01 | 0.13 |
| 48 slots, by field | 110,322 | 0.95 | 0.10 | 0.02 | 0.21 |
| 96 slots, by field | 197,077 | 1.71 | 0.21 | 0.04 | 0.37 |
| 96 slots, one mark for each slot | 86,773 | 0.61 | 0.08 | 0.01 | 0.15 |
| 96 by field, 20 slots a tab with 52 names each | 389,477 | 2.61 | 0.36 | 0.05 | 0.46 |

This is for each look and each plugin that gets all.
