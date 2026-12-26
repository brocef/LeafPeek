# Spec: a partly covered shop row is read from the letters still in sight

Measured on 25 December 2026 with trial scripts, on every stored picture with a player's shop. **Recommendation: build part 1. Build part 2, which looks through a description's box, only after part 1 is merged.**

## Capability changes

- **Changed:** `reading/player-shops` (more covered rows are read, and marked), `plugins/market-analyzer` (when such a row is recorded).
- No new taxonomy term.

## Problem

Something lies over a row, and today its line is read only when it is certainly complete (`_complete`, `leafpeek/builtin/player_shop.py:475`): a whole price, a name ending in "...", or a whole name with more than 7 empty columns after it.

| | Chrome, 495 pictures | Mac, 1,874 pictures |
|---|---|---|
| Rows with an item that are not read | 603 | 1,157 |
| **Part 1, letters in sight, gives** | **381** | **243** |
| of these, not read whole earlier in the visit | 138 | 0 |
| **Part 2, through the box, adds** | **63** | **389** |
| of these, not read whole earlier in the visit | 17 | 0 |

The Mac's pictures show few different shops, over and over, so nothing there was new. No row given by either part disagreed with the same place read whole at another time. For 60 names and 40 prices in Chrome's pictures there was no such whole reading to compare with.

The numbers differ a little from the first trial's 390 and 260. That one did not ask for 12 letters (rule 5 below).

## Goals

1. A covered row is read when what is in sight fits one item and one price only.
2. Whoever uses the row can tell that it was read so.
3. A wrong reading does no lasting harm in the Market Analyzer.

## Non-goals

- **NPC shops.** A part of their own, later. The first trial found that the letters would give name and price of 698 of 1,698 rows on the Mac. But their text can be white, their counts were not looked at, and no picture from Chrome has a covered NPC row.
- **Letters right of the cover** (the hand in the middle of a line). Plain letters on both sides would add 42 rows in Chrome's pictures and 88 on the Mac. This was counted, but not tried for mistakes.
- Names with a quotation mark or a bracket (62 of 5,250). The font lacks these signs, so such rows do not read today either.
- The count, the title and the seller.

## Design

### Part 1, the name

The new rule runs only where today's gives nothing, so no row that reads today can change.

1. **What is certain.** Only the columns left of the cover count, less the last one, which can be the hand's black outline. The cover begins at the first column with a colour that is neither the text's nor the row's own.
2. **Compared as drawn.** Every name of the table is drawn as the game would show it, and compared with these columns. So no letter has to be found first, and I and l, which look the same, are the same.
3. **The last letter in sight proves nothing.** It must fit, but it does not rule out another name. A cover can have a strip of the row's own colour at its edge, which nobody can see, and such a strip cuts exactly that letter: an "m" can look like an "r". All letters before it are whole.
4. **One name must be left.** The empty columns after the last letter rule out nothing either. So "Orange" before a cover can also be "Orange Striped Trainer", and is not read, unless today's rule of 7 columns reads it.
5. **At least 12 letters** before that last one. This guards against new items (below). Without it, 9 more rows of Chrome's and 14 of the Mac's would read.

**How the game shortens a name:** at most 150 columns, else as many letters as fit with "...". This gave the right text for all 240 different names in the pictures, once spaces before the dots are dropped. It is needed to draw the names.

**Special names:**

- **One name begins another** (303 names): only a letter that tells them apart decides.
- **(M) and (F)** (10 names): not read until that letter and the one after it are in sight.
- **Scroll tiers:** when only the four tiers of one kind are left, the icon decides, as today (`items._by_tier`).
- **Several items with one name** (115 names): the name is read and the ID is None, as today.

### An item that the table lacks

New items come with each patch. Such a row could be taken for the one known item that begins the same. Each item in turn was taken out of the table and covered after each letter:

| Letters in sight | Right, item in the table | Wrong, item missing |
|---|---|---|
| 2 to 5 | 858 | 503 |
| 6 to 11 | 9,396 | 2,631 |
| 12 to 14 | 6,376 | 1,017 |
| 15 and more | 10,317 | 765 |

So 12 letters make the mistake rarer, but do not exclude it. **Therefore each such row is marked** `completed: true` in the value, and it teaches LeafPeek nothing. (Learning looks only at the inventory and the NPC shop today, `leafpeek/engine/learning.py`.) A name that the game shortened has the same weakness today.

### Part 1, the price

The price is read when the text before the cover is "N for P m": the whole "m" is in sight, and the commas stand where they must. Bundles need nothing more, as N stands first. The "m" can only be the one of "mesos", so all digits are in sight.

### The count

The count is read as today, never completed. In the rows gained it was missing once.

**A wrong reading found:** where a cover begins exactly between two digits, `slots.count` reads "1" of "12" (made-up covers, exact and as from a browser). Part 1 is safe from the cover that it reads beside, which begins right of 12 letters or of a whole price. Part 2 needs a rule for it, below.

### Part 2, through the see-through box

**Yes, the row's letters can be read there.** Behind the box the text's black and the row's ground stay about 63 of 255 apart in brightness, in a sold row 17 (`GROUND` in `leafpeek/builtin/shop_bar.py:40`).

1. Each pixel says "ink", "ground" or nothing. The box's own text, the item's picture and the hand say nothing.
2. All names, and all prices that can be written, compete. The best one must have **no pixel against it**, and every other at least **4 pixels**.
3. For a name, at least 60% of the line's pixels must say something.
4. In LeafPeek's own pictures the light panel behind the item's picture counts too. **In a browser's it does not:** there it gave wrong names and prices.
5. The box must begin right of where the row's text begins. Else it can lie over the count. This leaves out 54 rows of Chrome's and 1 of the Mac's.

**Is it worth it?** Yes, but second. It gives few rows that were never seen (17 in 80 visits). Its use is that rows stay read while a description is open, which is when the player looks at them. It is also safer against new items, since most of the name is seen: with rule 3, a missing item got a wrong name in 0.8% of the tries in exact pictures and in 1% as Chrome on Windows sends them.

### What follows in the Market Analyzer

**The same picture always gives the same mistake,** so "two pictures alike" (`confirmed`, `visits.py:165`) is no protection. A wrong completed row that is later read whole and differs would do this harm today:

- Both rows would be recorded, the wrong one with a price (`Visit.add`, `visits.py:283`).
- The own shop would seem changed, and its visit would be cut in two without its sales.
- `ShopSlots` and `RememberedShop` would forget the shop's pages, and checks of pieces would be loosened.

**So a completed row can be shown, but it never speaks for or against anything:**

| Where | Rule |
|---|---|
| Labels, web page, Debugger | Shown like a read row |
| `ShopSlots`, `RememberedShop`, checks (`checks.py`, `later.py`) | Taken as a row that does not read |
| The row under the mouse | Counts as read when the description's whole name is the same |
| The own shop's visits | Taken as a row that does not read |
| Another player's shop | Kept apart, by its slot, until the visit is written |

**When it is recorded.** A kept row is written with the visit only when:

- its slot is known, and was never read whole in the visit;
- its slot never showed a whole name that the table lacks (the reader's reason `not_known`);
- every completed reading of the slot was the same;
- the list did not change meanwhile (`ShopSlots.number`).

It gets a mark in the records (a new column `completed`), so that it can be found again if the table was too old. It counts in prices, but never in sales.

### Time

- **A row that is not covered:** nothing new runs.
- **A covered row, part 1:** 0.2 ms for a name and 0.2 ms for a price on the Mac. `@kept` remembers the answer.
- **Once for each font set:** 0.1 s to draw all names, and 1.7 MB.
- **Part 2:** the trial took 6 ms a row, which is too slow for six rows in a moving picture. It must come down (criterion 8).
- In a browser's WebAssembly nothing was timed.

## Acceptance criteria

1. **Nothing changes that reads today:** over all stored pictures with a player's shop, every row that reads before the change reads the same after it, without the mark.
2. **The gain:** part 1 gives at least 375 of the 603 rows and 240 of the 1,157. None differs in name, price or bundle from the same place of the same shop read whole at another time.
3. **Made-up covers, part 1:** every name of the table that the font can draw and at least 5,000 prices, with both letter sets, exact and as Chrome sends them from Windows and from a Mac. Covers: the box, a window, the hand in all its forms, a black outline, and strips of the row's own colour 1 to 14 columns wide, at every column over the run. **No wrong name and no wrong price.**
4. **Named cases:** "Orange" before a cover is not read; "Blue Moon" before a strip that hides " Pants" gives no completed row; fewer than 12 letters are not enough; four tiers with a covered icon are not read.
5. **A missing item:** with an item taken out of the table, its row can get another name only with `completed: true`.
6. **The Market Analyzer:** a completed row that is later read whole and differs leaves nothing in the records, the checks, the sales or the page's memory. One that nothing speaks against is recorded with the mark.
7. **Part 2:** at least 60 more rows in Chrome's pictures and 380 on the Mac, none against a whole reading. No wrong one in 20,000 made-up rows under real descriptions, for each of: exact, Chrome on Windows, Chrome on a Mac. A count of two digits with the box beginning at any column over it is never read short in a completed row.
8. **Time:** a picture without covered rows takes no longer than before, within 2%. Six covered rows take at most 3 ms more in part 1 and 10 ms in part 2, on the Mac.

**Tried already, with the trial scripts:**

| | Rows tried | Names read | Prices read | Wrong |
|---|---|---|---|---|
| Part 1, exact | 260,600 | 108,088 | 108,809 | 0 |
| Part 1, as from a browser | 97,640 | 40,486 | 40,448 | 0 |
| Part 2, exact | 13,140 | 12,505 | 10,160 | 0 |
| Part 2, as from a browser | 11,900 | 10,652 | 7,835 | 0 |

Part 1 was tried without the 12 letters, so the real rule is stricter. Part 2 was tried before rules 3 and 5, with what 263 real lines under a description on the Mac let through. With a lead of 1 pixel in place of 4 it gave 8 wrong readings from a browser.

## Risks

- **A new item** is the one known way to a wrong name. The mark and the rules above limit what it can do.
- **A strip of the row's own colour that cuts more than one letter,** because its edge is slanted, was not tried. No such cover is known.
- **The rule for shortening** rests on 240 names. If it is wrong for one, that row mostly does not read.
- **Few shops:** Chrome's pictures are of one day, so the shares can differ elsewhere.
- **LeafPeek's own capture on Windows** has no stored covered shops, so only made-up covers prove it there.
