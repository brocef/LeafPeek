# Spec: covered rows stay visible

Written on 2026-12-24 with the owner away, and corrected the same day after two reviews. Open points are settled under "Decided".
After a review of the code the rule for a page that comes back was loosened ("Decided" 5), and three smaller rules were added (8 to 10).

## What is built when

1. **First version, this spec:** a helper for a player's shop, and the Market Analyzer's web page.
2. **Later, each by itself:** the Debugger, the inventory, an NPC's shop.
3. **The overlay only if a count speaks for it.** Its labels, the verdict and the panel stay exactly as they are, with their rules and tests. Only 20 of 287 rows would gain a label, and covered rows would lose their deal colours. A step for it begins with a count of labels before and after.

## Capability changes

- **Changed** `plugins/market-analyzer`: covered rows stay on the web page, marked as remembered.
- **Changed** `extensions/helpers`: plugin authors get this memory from LeafPeek.
- **Changed term** `overlay/remembered-part`: also on web pages, and by the rule below.

## Problem

**Measured** on all 495 stored pictures from Chrome on Windows, each with an open shop, played through the Market Analyzer as it was. In 156 of them a row is covered that was read before, and in **78 the web page shows nothing** for at least one such row. By the cause that first took it:

| Cause | Other shops: rows (pictures) | Own shop |
|---|---|---|
| Another page was shown in between | 60 (20) | |
| Scroll bar unread, now or in the picture before | 17 (10) | |
| The seller's name never reads in this shop | 13 (6) | |
| Alike rows: the list "could have moved by a row" | 10 (4) | |
| Every row is covered | 4 (2) | 51 (23) |
| Covered empty places look like more rows | 4 (2) | 22 (14) |
| **Lost, of the rows read before and covered** | **108 of 287** | **73 of 117** |

- **One refusal forgets for good** (`helpers/covered.py`, `remember`), until the row is read again.
- **Covered for:** 1 to 1.5 seconds in the middle, 9 of 10 under 5, at most 6. In the own shop 6.5, at most 24.
- **Never seen:** a seller covered after it was read.

**Which signs hold:**

- **A row in its place:** two pages of one shop agree in 0 of 132 places, two shops in 1 of 16,437.
- **An unread bar proves nothing:** 43 of 70 page turns begin with one.
- **The bar alone does not either:** the list can have changed while another page was open.
- **The title** tells shops apart (2 of 58 belong to two sellers), never pages.

## Goals

1. A row that was read stays on the page while the shop shows its page and something covers it.
2. It goes at once when the shop is closed, another is open or the page is turned.
3. An old value never looks like a new one. **In doubt nothing old is shown.**
4. Any plugin gets this in a few lines.

## Non-goals

- Shops whose seller's name never reads: the page says "The seller's name is not read, so nothing is recorded", as today. They have an item of their own (2026-12-24).
- Changes to the game state, the plugin protocol, `covered.py` or `ShopSlots`, by which stored checks go.
- Reading that a window of the game lies over the shop (an item of 2026-12-22).

## Design

### The same page

The helper holds every page seen since the shop was opened. For each picture:

1. **Another seller or title** than remembered: another shop, and all is forgotten.
2. **The bar reads:** its place names the page.
   - **Its old rows come back only once a row agrees and none differs,** the first time, and each time after the page was left. It counts as left once another page or no shop was in sight, a picture left the page in doubt, or more than 2 seconds passed in which the helper was told nothing.
   - **For 60 seconds that row brings back all rows that were read with it** before the page was left, counted from the newest of them. Rows from an earlier visit to the page need a row of their own, and none replaces what was read since.
   - **After that it speaks for itself and the rows above it.** A row taken out moves only those below it, so these wait for a row of their own.
   - **With every row covered** the old rows stay only if the page was not left since it was last certain. Else they wait, hidden.
3. **The bar does not read:** the page is the one where a row reads the same and none differs. The row must have no other like it on that page.
4. **Two pages that both fit,** or only alike rows: nothing old is shown. The last page does not go first.
5. **Nothing reads:** the item under the mouse counts, where it is by name the row remembered at just that place of the last page. That page must have it once only, and no other page there. Else a page turned unseen, with the mouse on another ring of the same name, would show the wrong page.
6. **Rows that fit no page:** a new page without a name. It gets one from a picture in which the bar **and** one of its rows both read. Else page 1's rows could be called "bottom" and be shown on page 2.

In doubt nothing is forgotten: the next sign brings it back.

**A row is the same** by item, price and bundle. Its count may fall and it may sell. Places past the list's end are known to be empty.

### A row taken out or put in

Then **every page is forgotten**, as `ShopSlots` does. It is noticed where:

- a row reads otherwise on the page that the bar names;
- a row reads past the list's end, or the list ends before a row it had;
- the bar shows that the list has another number of pages.

**Not every change can be seen.** `ABCDEF` can become `ACDEFG` while page 2 is open and no later picture of page 2 shows it.

- **Within 60 seconds** `A.....` then shows `ABCDEF`, marked, until a row reads otherwise: `..C...` does so at once.
- **Later** the rows below the one that agrees wait (2 above): `A.....` brings back nothing.

### Another shop

- **Closed** means out of sight for 2 seconds and in two pictures, as a visit ends today. A pause of 2 seconds closes it too.
- **The seller does not read, though it did before:** another shop can have been opened within the 2 seconds. Old rows are shown only while the title and a row both read as remembered. Nothing read meanwhile is kept, and afterwards a row must agree again.
- `_seller` stays as it is: it says whose rows the page shows.

### Where it lives

`leafpeek.helpers.RememberedShop`, one for each plugin:

```python
shop.follow(state)              # every state, those without a shop too
for row in shop.rows:           # the places of the list as they can be shown now
    row.entry, row.read_at, row.remembered, row.covered_since, row.left
```

- `entry` is None where nothing is known. `shop.page` and `shop.pages` are named and counted as `ShopSlots` does.
- `left` says that the row's page was left, or can have been, since it was read.
- **It is told of every state** before `_shop`'s early returns, so that it notices a closed shop.
- **The same state asked twice** is one picture.

### One thing decides the page

- **On the web page it is the helper.** Every drawn row, also one read now, takes its slot from the helper's page. So a row that reads again does not say "hover to check", and opened details do not fold.
- **It names pages by `ShopSlots`' own code,** and asks a `ShopSlots` of its own whether the list changed. It gives that one only certain pictures, and no covered empty places, which the plugin's takes for a changed list.
- **In doubt** the rows read now keep the last page while each of them was read there, as `ShopSlots` has it. Only old rows are hidden. Else a shop full of alike rings would say "hover to check" under each description.
- **Without a page the slot is None.** The row then has the details and the check of a row whose slot is not known, as today.
- **Where a `ShopSlots` starts anew,** the checks are `Checks`' own affair, as today: it moves, loosens or ends them by what the rows show. The page asks it for the check of each row by the helper's page. No old row is shown then, so none can have a check of the list before.

### On the web page

- **For less than a second** a covered row stays as it is, or the hand would change each row that it passes. **A row of a page that was left is marked at once,** until it is read again.
- **Then its name and its price take the look's tone `remembered`** (violet).
- **The words stand below its recorded price:** "covered now", and from 10 seconds "10 s ago", in steps of 10, then of a minute.
- **An equipment row's stats** stay as they are below its name. The words do not join them.
- **A bundle's row** has "700 for 299,999" below its price already. It has the tone alone, and the words when it is pointed at.
- **The deal's chip keeps its colour.** The row itself has no tone, since a web page gives that to a chip without one of its own.
- **A sold row** says "SOLD", also when covered.
- **Row heights and the order never change.** Measured in Chrome with the page's styles, from 380 to 1,200 pixels wide: no row and no column changes its size.
- A covered place never read stays "Not read". Empty places are no rows.

**What counts as "N good deals on screen":** nothing changes. That line is the panel's on the game, and counts the rows with a label there. The web page has no such line.

### Shown is not stored

`Analyzer.step` and `_check` take only the reader's value, as today. Only `_page_shop` asks the helper.

### Time

- Nothing is saved, so a restart begins empty.
- **After more than 2 seconds in which the helper was told nothing,** the old rows wait for a row that agrees. So a plugin that asks it only while a shop is open does not see the last shop's page again. The host tells of a state every tenth of a second, so in the Market Analyzer this costs nothing.

## Decided

1. **A helper, not the game state:** filled rows there would change what every program receives, sales included (design 7.3).
2. **No shift test in a player's shop:** its bar turns whole pages (the owner, 2026-12-22).
3. **In doubt, hide.** A wrong price costs more than a moment without one.
4. **No limit in time** while the page is certain: the age says it.
5. **One row that agrees brings back the rows read with it for 60 seconds** (the orchestrator, 2026-12-24, after measuring; before, the rows below it always waited).
   - **What it gives:** on the stored pictures it keeps 248 covered rows of other players and loses 2, instead of 208 and 45. None is wrong.
   - **What it costs:** `ABCDEF` can come back for `ACDEFG`. On made-up shops that change every 6 seconds it shows 2,162 more rows, 116 of them wrong. This is accepted, since they are marked.
   - **After 60 seconds** the rows below the one that agrees wait, as before.
6. **The words stand below the price,** not in the note below the name. There an equipment row's stats fill the line, and more words would add one.
7. **`RememberedShop`, not `Remembered` with a list's name:** the other lists move by single rows and keep `covered.py`'s rule, so they are another helper's work.
8. **Rows of a page that was left are marked at once.** They could look freshly read for up to a second.
9. **The item under the mouse is a sign only where it stands once on the page.** It costs one row on the stored pictures.
10. **A gap is time in which the helper was told nothing,** not time between two new pictures. Going by new pictures would lose 12 more rows of other players and 27 of the own shop on the stored pictures, which are up to 5 seconds apart within a shop.

## Acceptance criteria

With made-up shops, unless it says otherwise.

1. Two of six rows covered, seller and bar read: the page shows six. The same with all six covered.
2. Page 1, page 2, page 1 with rows covered: within 60 seconds one row that agrees brings all of page 1 back, and none of page 2's. Later only the rows down to it. They are marked at once.
3. Bar unread: a row that agrees keeps the page. One that differs, two pages that fit, or alike rows show no old row.
4. `ABCDEF` became `ACDEFG` while page 2 was open. A row that differs shows none of `ABCDEF`. Where only A reads, `ABCDEF` is shown for at most 60 seconds after it was last read, and each covered row is marked at once.
5. Page 1's rows, read without the bar, are not shown on page 2.
6. Another shop within 2 seconds, its seller or title unread: no row of the first.
7. Bar and rows unread: old rows show only if the item under the mouse is the row remembered there, and stands once on the page.
8. Two rows and four empty places, then all covered: two rows, no "Not read".
9. A covered row looks as before for less than a second. Then it has the tone and the words, its chip its colour, a sold one "SOLD", and no row another height.
10. A row that reads again has the check it had, and its details stay open.
11. **An evening of shopping** from beginning to end, at 0.5 and 1.3 seconds a picture: never an old value for a new one.
12. **Stored is the same.** `visits`, `listings`, `sales`, `checks` and `slots` are equal, row for row, with a helper that makes up a row for every covered place, also under the verdict on a scrolled item and in the own shop, and over the 495 pictures before and after. So is all that is drawn on the game.
13. `tools/count_remembered.py` says kept, lost, wrong and "cannot tell" over the 495 pictures: none wrong. Every third shop is counted apart: the rule was settled without looking at them.

## Risks

- **A page turned unseen,** with bar and rows covered, to one that has the same item just there and was never seen: old rows show until something reads. Nothing says that the page was left, so they are marked only after a second.
- **A row taken out while another page was open** can be shown for up to 60 seconds after it was read, marked.
- **More than 60 seconds on another page:** rows wait until one below them reads. Play must tell whether that disturbs.
- **The list changes under the cover:** in the own shop 12 of 118 kept rows read otherwise when they were next read. They were marked as covered.
- **One evening, one browser.**

## QA plan

On the web page, in the game, with a few players' shops, one of them of two pages.

1. **Hold the mouse on a row.** All rows stay on the web page, the covered ones violet after a second. No row moves.
2. **Move the mouse quickly down the rows.** Nothing flickers.
3. **Turn to page 2 and back.** On page 2 none of page 1's rows was; back on page 1 its rows come as something reads.
4. **Close the shop and open another at once.** Nothing of the first stays.
5. **Put an item up for sale in your own shop.** The rows stay on the web page.
6. **Look at the game.** The labels are as before.

**Not tested:** a seller's name covered in the middle of a visit; a browser at normal size, where shops are not read.
