# Spec: the tests' browser pictures should be made as Chrome makes them

Measured on 2026-12-19 from commit 6e204bfb. The commits merged since then (b3623d5e) change only comments in the code that reads browser pictures.

## Words used here

- **Colour block:** the 2 x 2 pixels that share one colour in a browser's picture. Blocks start at the picture's first row and column.
- **Average helper:** `tests/browser_like.py`. A block gets the average colour of its four pixels.
- **Chrome helper:** `tests/chrome_like.py`. A block gets the colour of its left column, the two rows averaged.
- **Lined up:** at double size, each game pixel fills exactly one colour block. "A row off" and "a column off" mean that it does not.

## Decided by the orchestrator (2026-12-19)

- This item is the one helper with real starts, in the tests only.
- Names lost a row or a column off, and an 8 read as a 3, have items of their own: `2026-12-19-item-names-are-lost-when-a-browser-s-picture-starts-one-row-or-column-off-the-game-s-doubled-pixels` and
  `2026-12-19-gain-messages-an-8-over-uneven-ground-is-read-as-a-3-in-a-browser-s-pictures`.
- A wrong reading is marked as a strict expected failure. Where fewer are read, the number for that start is the measured one with a small margin.

## Capability changes

None. Only tests and their helpers change, so `capabilities.yaml` is empty.

## Problem

1. **The colours are not Chrome's.** `tests/browser_like.py:17` averages both columns of a block. Chrome keeps the left one, now shown on real pictures of the inventory, the shop
   and the minimap too (Measurement 1). At double size this matters only when the picture is a column off.
2. **The four starts are one.** `tests/test_inventory.py:153`, `tests/test_shop.py:162` and `tests/test_browser_like.py:32` move the game's pixels and the colour blocks together, and
   `tests/test_browser_recordings.py:58` does the same. All four starts give the same picture, pixel for pixel. So no test of the
   inventory, shops, cooldowns, hand or messages has a double-size picture that is not lined up. The status bar's tests do, since they move the pixels themselves.
3. **Real Chrome sends such pictures.** 2 of 34 real pictures at double size are a row off. In the one with an open inventory, 4 of 15 item names are lost that the next picture gives.
4. **At normal size the average helper shows shops as readable** that are never found with Chrome's colours.

**What this does not show:** wrong readings. In recorded material at double size there are none with Chrome's way, at any start. The limits hold in that sense. What they cost is readings.

## Goals

- One helper makes the tests' browser pictures, with Chrome's colours.
- The four starts are four different pictures.
- Every check that nothing is read wrongly stays as strict as it is, and covers the starts that are off.
- The numbers that tests ask to be read are measured again for each start, and say which start they are for.

## Non-goals

Each of these needs an item of its own:

- **Reading more names when the picture is a row or a column off.** Real Chrome loses names there. One way to try: compare a slot with the kept pictures as Chrome would send them at the
  start already found. Raising `items.SAME` alone is not advised before its wrong names are measured.
- **An 8 read as a 3** in messages over uneven ground (`leafpeek/builtin/gain_messages.py:191` decides it).
- **The inventory and shops at normal size.** That work should measure with Chrome's colours. A shop fails at `ROUGH` (`leafpeek/engine/find.py:10`).
- **Windows and other browsers.** No pictures of them were at hand.
- **Any limit in `leafpeek/`.** None has to change for this item.

## Design

**One helper can replace the other.** The two differ only where the two columns of a block have different colours:

- at normal size, beside every upright edge;
- at double size, only when the picture is a column off.

**The helper that stays:**

- It takes the colour as `tests/chrome_like.py:17` does.
- It keeps the noise of `browser_like` as an option. Real pictures at double size are within 1 step in 99.5% of pixels, so noise is a margin and not something Chrome does.
- It always blends the colour between blocks, as Chrome does. The unblended way (`smooth=False`) goes.

**The start** says where the game's pixels lie against the colour blocks, and the blocks always begin at the picture's corner. A test that moves its pixels by a row then has them a row off. The three
copies of `through_browser` become one.

**The copy of the averaging in `tools/measure_tolerant_reading.py:47`** uses the same helper or says that its numbers come from the average.

**The comment at `leafpeek/tables/items.py:293`** says at most 13 pixels of an item's own picture differ in Chrome's pictures. It should say that this is for pictures that are lined up: a row off it
is 39 in a real one.

### What happens to the existing tests

The tests of section "Measurement 2" that test the readers (12 files) were run three times, with the helper replaced in memory and no file changed. The tests' own noise was kept.

| Run | Failed | Passed |
|---|---|---|
| As they are | 0 | 961 |
| Chrome's colours, starts as they are | 2 | 959 |
| Chrome's colours, real starts (without `test_status_bar`, which makes its own) | 17 | 766 |

3 tests were skipped in each run. **In none of the failures looked at is a value wrong:** what was asked for is not read.

**With Chrome's colours alone:** `test_a_doubled_browser_picture_one_column_to_the_right_is_read_where_it_shows` (`tests/test_status_bar.py:362`), both cases. The job is not read and is called
covered. **This was the test's own mistake, found while building:** it did not tell the reader that the picture comes from a browser (`browser=True`), as the engine does. Told so, the reader gives the
job in all 20 made pictures, at every start and with noise 0, 1 and 2. An earlier version of this spec called it a fault of LeafPeek.

**With real starts too:**

- `test_browser_like`, 9 tests: they compare with real pictures that are lined up, so they should use that start only.
- `test_a_shop_from_a_browser_is_found_and_read` (`tests/test_shop.py:183`), at all three starts that are off: the player's own selected row is not read.
- `test_an_inventory_from_a_browser_is_read_in_full` (`tests/test_inventory.py:163`), both off: Pumpkin Pie is not named, and its count is not given.
- `test_a_kept_item_under_a_band_is_named_as_itself_or_not_at_all` (`tests/test_browser_cooldown.py:74`): 550 of 700 named, and 595 are asked for.
- `test_a_count_under_a_band_is_read_right_or_not_at_all` (`tests/test_browser_cooldown.py:120`), three cases: 225, 234 and 203 of 300 read, and 240 are asked for.

**What these runs do not show:** the message and hand tests send every picture lined up, so that they pass says nothing about the other starts. Measurement 3 covers those. Goal 2 needs these
tests to take a start.

## Acceptance criteria

1. No file under `tests/` or `tools/` averages the colour of a block's two columns, except where a comment says why.
2. A test shows that the helper's four starts give four different pictures of the same doubled content.
3. A test compares the helper with the real share `20261206-101629`: for each item named in picture 005, picture 001 (a row off) has the same number of pixels off by more than 32 as the helper's
   picture, within 2. It is skipped without the owner's pictures. Today the numbers are equal for all 15.
4. For the inventory, shops, cooldowns, the hand and messages, each test that checks that nothing is read wrongly from a browser's picture runs at all four starts. The hand's and messages'
   tests take no start today. None allows a wrong name, count, price or amount that it refuses today.
5. Where a test asks for a share of readings, the number for each start is in the test, with the share measured.
6. Nothing under `leafpeek/` changes except comments, and the full test suite passes.

## Risks

- **Lower numbers can hide a later loss.** A test that asks for less when the picture is off would not notice a small drop. A number per start, close to what was measured, keeps that small.
- **A wrong reading may turn up** in a test once the starts are real. One is known: party EXP 518 read as 513, a column off, 1 of 4,200 made lines.
  Such a case is reported and gets its own item; the test is not loosened.
- **A picture a column off was never seen from real Chrome.** It is simulated from what Chrome does at normal size.
- **Little real material:** Chrome 158 on one Mac. At normal size, one share with an inventory, in two pictures. The hand and cooldowns were compared between helpers only.
- **The gain messages' limits** come from 240 real pictures from Windows, which are not in this Mac's data folder. Nothing here was checked on them.

## Measurements

### Measurement 1: is the Chrome helper right beyond the status bar? Yes

Recorded windows were put together to match each real picture, chosen by brightness alone, which both helpers treat alike. A pixel counts only
where the brightness around it agrees. "Within 2" is the share of pixels at most 2 steps off in every channel.

| Real pictures | Part | Average helper: exact / within 2 | Chrome helper: exact / within 2 |
|---|---|---|---|
| Normal size, 2 pictures of one share | whole inventory (61,017 pixels) | 73.9% / 93.0%, up to 52 off | 98.5% / 100.0%, up to 7 off |
| | item pictures | 65.2% / 90.3% | 98.4% / 99.99% |
| | counts | 54.1% / 82.2% | 99.6% / 100% |
| | title and tabs | 90.8% / 99.4% | 95.2% / 100% |
| | mesos digits (black on white) | 100% / 100% | 100% / 100% |
| Normal size | minimap's buttons and bar (54,849) | 98.2% / 99.4%, up to 24 off | 100% / 100% |
| Double size, 23 pictures | inventory (3.57 million) | 99.1% / 99.99% | the same |
| Double size, 16 pictures | shop (10.1 million) | 99.5% / 100% | the same |
| Double size | minimap's buttons and bar (684,762) | 99.9% / 100% | the same |

**The row-off case is confirmed on a real picture.** In `20261206-101629/001` the Chrome helper gives the same number of differing pixels as the real
picture for all 15 named items, for example Blood Avarice 7 lined up and 39 a row off, Forked Dagger 20 and 34.

**Not shown by any real picture:**

- A double-size picture a column off. Of 34 at double size, 32 are lined up and 2 are a row off.
- A shop at normal size, and an inventory at normal size that starts on an odd column.

### Measurement 2: what uses the average helper

| Tests | Limits in the code | Measured for |
|---|---|---|
| `test_browser_like`, `test_browser_recordings`, `test_inventory` (`through_browser`) | `items.OFF, SAME, GAP` (32, 30, 15); `slots.NEAR_EMPTY`, `BRIGHT, DARK`, `NEAR_HAND`, `NEAR_FILL`; `inventory.NEAR`, `NEAR_TITLE` | Read the inventory and shops from a browser (2026-12-05) |
| `test_shop`, `test_shop_covers` | `shop.NEAR`, `INK_BELOW`, `NEAR_BACKGROUND`, `NEAR_COIN` | the same item |
| `test_shop_row_covered`, covered slots in `test_inventory` | `slots.NEAR_FRAME, NEAR_BLACK, NEAR_SHADOW`; `shop.NEAR_INK`, `shop_rows.NEAR_GAP` | Debugger: a shop row says whether it is covered (2026-12-18) |
| `test_browser_cooldown` | `slots.NEAR_BAND, BAND_SHOWN`, `BRIGHT_UNDER, DARK_UNDER`, `LEAST_UNDER, MOST_UNDER`; `items.OFF_UNDER, SAME_UNDER` | Name an item under a cooldown (2026-12-18) |
| `test_pointer_hand`, counts under the hand in `test_inventory` | `pointer.HAND_SHARE, NEAR_HAND_PICTURE`, `OUTLINE_SHARE`; `slots.SHOWN_SHARE` | The pointer's hand (2026-12-13 and 2026-12-14) |
| `test_gain_messages`, `test_browser_gains` | `gain_messages.BROWSER_SLACK`, `BLUE_GAP`, `LEAD`, `EXTRA` | Gain messages from a browser (2026-12-18) |
| `test_status_bar` | the status bar's | Double-size and normal-size status bar (2026-12-05) |

- `test_learning`, `test_engine`, `test_start_set`, `test_host_process`, `test_browser_share` and `test_browser_check` use it through `through_browser`.
- Several limits were also checked on real Chrome pictures, as their comments say. The cooldown's limits rest mostly on the average helper.
- The gain messages' limits come from 240 real pictures from Windows. Those are not in the data folder, so nothing here was checked on them.
- `tools/measure_tolerant_reading.py` has its own copy of the averaging.

**The four starts are one.** `through_browser` in `test_inventory` and `test_shop`, and `as_browser` in `test_browser_recordings`, move the game's pixels and the colour blocks
together. Measured without noise: starts (1, 0), (0, 1) and (1, 1) differ from (0, 0) by 0 in every pixel.

### Measurement 3: what changes

All different windows in the recordings: 628 inventories, 744 shops and 1,848 message areas. Each was sent each way and compared with the reading of the
recorded pixels. "Tests' way" is the average helper with noise 2, lined up.

#### Double size

No name, count, price or amount is wrong anywhere in this table. A row off, one empty slot of 2,330 is taken for a filled one without a name.

| Sent | Item names unread, of 12,424 | Shop rows unread, of 7,036 | Message lines right, of 5,201 |
|---|---|---|---|
| Tests' way | 191 | 19 | 4,572 |
| Lined up (both helpers alike) | 191 | 19 | 4,584 |
| A row off (both helpers alike) | 950 | 21 | 3,900 |
| A column off, average | 703 | 20 | 3,824 |
| A column off, Chrome | 1,049 | 19 | 3,686 |
| Both off, average | 1,287 | 21 | 3,431 |
| Both off, Chrome | 1,535 | 21 | 3,265 |

- **Counts:** 4 unread in every way of sending. In shops, 15 counts are unread a row off, and none when lined up or with Chrome's way a column off.
- **Read only after sending:** 46 to 74 names and 150 to 185 message lines that the recorded pixels did not give, such as slots the mouse
  covers a little. Nearly all agree with a recorded picture near by. Those that could not be confirmed so (up to 5 names and 8 lines) appear in the tests' way too, except one:
  51 mesos, which is right by eye, as the next picture shows it.
- **Finding the windows:** the start and both windows were found in all of 8 whole pictures at all four starts, with both helpers.
- **Slots said to be in plain view:** up to 29 instead of 10 where the recorded pixels leave it open. A sample of each kind was looked at: all are in plain view.

#### Made slots at double size (100 kept pictures)

| Sent | Named in plain view, of 700 | Named on cooldown, band from rows 1 to 18, of 3,600 | Wrong |
|---|---|---|---|
| Tests' way | 672 | 3,274 | 0 |
| A row off | 609 | 2,724 | 0 |
| A column off, Chrome | 609 | 2,678 | 0 |
| Both off, Chrome | 567 | 2,440 | 0 |

- **The pointer's hand** was found in all 5,850 places in every way. No count beside it was read short, with or without a cooldown.
- **Unknown items:** each item's own picture was taken away in turn. Only the two boar teeth are taken for each other, which is known, in the same number as in the tests' way.

#### The wrong readings

| Where | Shown | Read | Average helper at the same start |
|---|---|---|---|
| Double size, a column off, made line on noisy ground (1 of 4,200 lines) | party EXP 518 | 513 | right |
| Normal size, recorded, `auto-level-up-20261206-012118/000066` | 85 mesos | 35 | right |
| Normal size, made lines (1 or 2 of 4,200 at each start) | EXP 68844, 1827 | 63844 or 68344, 1327 | none of these, but others |

In all of them an 8 is read as a 3 over uneven ground. The average helper has the same kind of error at normal size: a recorded EXP 19 read as 13.

#### Normal size (not supported for these readers)

- **Shop:** never found with Chrome's way, 0 of 744, at any start. With the average helper all 744 are found. The coin's whole score is good enough (247 to 291, limit 400), but
  single pixels are up to 64 off, and `Finder.near` first asks for at most 40 (`ROUGH`).
- **Inventory:** 3,103 to 4,119 names unread, against 2,175 to 4,068 with the average helper. No wrong name or count. Up to 70 empty slots of 2,330 are taken for filled ones
  without a name, with both helpers.
- **Messages:** party EXP lines are nearly all unread, 7 to 10 right of 1,499, against 203 to 243 with the average helper.
- **On cooldown:** Iron Ore is named Silver Ore in 2 of 3,600: with Chrome's way at two of the four starts, with the average helper at all four.

### Why names are lost

A picture is named when at most 30 of its 288 compared pixels are off (`items.SAME`). An item's own picture is above that for 2 of the 100 kept items when lined up, 11 a row off,
11 a column off and 17 both off.

The limit does its work: it refuses, and does not name wrongly. The comment above it (`leafpeek/tables/items.py:293`) says that an item's own picture differs in at most 13 pixels in Chrome's pictures. That
holds only when lined up: in the real picture a row off it is 39.

### Seen on the way

LeafPeek's own capture reads "Orange Potlon" for Orange Potion in `gameplay-2026-12-03/000528`, line 3. The browser's way reads it right.

### How it was measured

With scripts outside the repository, in a temporary folder. They cut every different window out of the recordings and compare its reading before and after it is sent. Whole frames were not kept.

## QA plan (text to post as a comment)

> QA plan
>
> This change is for LeafPeek's own tests. Nothing in the product changes, so there is no scenario to try.
>
> Confirm that nothing changed: share the game from Chrome on the Mac at 2560 x 1440 with the inventory and a shop open. Expected: items, counts, shop rows and mesos are shown as before.
>
> Needed: Chrome on the Mac and the game. Not tested: Chrome on Windows, other browsers, and the game at normal size.
