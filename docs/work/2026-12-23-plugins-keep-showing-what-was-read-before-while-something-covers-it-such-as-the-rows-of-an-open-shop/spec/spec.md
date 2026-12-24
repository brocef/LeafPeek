# Spec: covered rows stay visible

Written on 2026-12-24 with the owner away: open points are settled under "Decided".

## Capability changes

- **Changed** `plugins/market-analyzer`: covered rows stay on the web page and the game, marked as remembered.
- **Changed** `tools/overlay`: the Debugger keeps a shop's covered rows by the same rule.
- **Changed** `extensions/helpers`: plugin authors get this memory from LeafPeek.
- **Changed term** `overlay/remembered-part`: also on web pages, and by the rule below.

## Problem

**Measured** on all 495 stored pictures from Chrome on Windows, each with an open shop, played through today's Market Analyzer. In 156 of them a row is covered that was read before, and in **78 the web page shows nothing** for at least one such row. By the cause that first took it:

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
- **Overlay, other shops:** for 220 of the 287 the label's place lies under the game's own item details, so none belongs there. Only 20 have a free place and no label.
- **Covered for:** 1 to 1.5 seconds in the middle, 9 of 10 under 5, at most 6. In the own shop 6.5, at most 24.
- **Never seen:** a seller covered after it was read. In the Mac's recordings (1,379 pictures with a shop) the shop never went missing for a single picture. Chrome's cannot tell: each stored one has a shop.

**Which signs hold:**

- **A row in its place:** two pages of one shop agree in 0 of 132 places, two shops in 1 of 16,437.
- **An unread bar proves nothing:** 43 of 70 page turns begin with one.
- **The title** tells shops apart (2 of 58 belong to two sellers), never pages. **The window's place** is always the same.
- **The item under the mouse:** in the 6 pictures where no row and no bar reads, its name read, and was a row of the remembered page.

**An NPC's shop and the inventory** (2 recordings): the Debugger's memory loses 113 of 1,715 unread rows and 48 of 3,300 unread slots, some rightly, as the list had moved.

## Goals

1. A row that was read stays while the shop shows its page, whatever covers it.
2. It goes at once when the shop is closed, another is open or the page is turned.
3. An old value never looks like a new one.
4. Any plugin gets this in a few lines.

## Non-goals

- Shops whose seller's name never reads: the page shows none of their rows, covered or not. That needs its own item.
- Changes to the game state, the plugin protocol, `covered.py` or `ShopSlots`, by which stored checks go.
- Reading that a window of the game lies over the shop (an item of 2026-12-22).

## Design

### The same page of a player's shop

The memory holds every page seen since the shop was opened. For each picture, in this order:

1. **Another seller or title** than remembered: another shop, and all is forgotten.
2. **The bar reads:** its place names the page, also with every row covered. This is the owner's rule.
3. **It does not:** the page is the one where a row reads the same in its place and none differs.
4. **No row reads either:** the page is the one that has the item under the mouse, by name.
5. **Rows read that fit no page:** a new page, named once the bar reads.
6. **In doubt** (no sign, or several pages fit): nothing old is shown and **nothing is forgotten**. The next sign brings it back.

In 3 and 4 the last page goes first. A row is the same by item, price and bundle; its count may fall and it may sell. Where a row differs on a page the bar names, the list changed and that page begins anew. Places past the list's end are remembered as empty.

**Closed** means out of sight for 2 seconds and in two pictures, as a visit ends today. Until then the web page stays and the overlay draws nothing.

**Tried on the same pictures:** all 287 and 117 rows are kept, none wrong. With the bar hidden on purpose but once a page, still all 287 in other shops, none wrong.

### Where it lives

A new helper, `leafpeek.helpers.Remembered`, one for each plugin:

```python
for row in seen.rows(state, "player_shop"):   # or "inventory", "shop.stock", "shop.own"
    row.entry, row.place, row.read_at, row.remembered, row.page
```

`entry` is None where nothing is known; `page` is named as `ShopSlots` names it; `seen.seller` is the last one read. The other three lists keep `covered.py`'s rule, since they move by single rows.

### What the player sees

- **Web page:** the row stays in its place in the look's tone `remembered`, with "covered now" under its name, and from 10 seconds "covered now, read 20 s ago", in steps of 10. A covered place never read stays "Not read". Empty places are no rows.
- **Overlay:** the same labels, dark on the `remembered` colour (contrast 8.1), without green or red (2.2 and 2.8 there). The panel ends with "2 rows covered, read 3 s ago".
- **Never over what the player reads:** no label on an item's details, as today. New: with three or more rows covered and no details read, a remembered row has no label in any shop.
- **The Debugger** looks as today: violet, with the age.

### Shown is not stored

`Analyzer.step` and `_check` take only the reader's value, as today; only the drawing asks the memory. A verdict on a scrolled item uses a remembered row only while the bar reads.

### Other values

- **NPC's shop, inventory:** the Debugger's memory, now for every plugin. No other built-in plugin shows them.
- **Status bar, minimap:** no gain. The game state keeps the last value and its time.
- **The Progression Tracker's item** (2026-12-24) counts only slots read now. It may show a covered slot by the helper, never count one. Neither item waits for the other.

### Time, restart, pause, gap

- About 2 microseconds a picture in the trial, at most 13; the plugin takes 1.7 milliseconds.
- Nothing is saved, so a restart begins empty. A pause counts as closed after 2 seconds.
- After a gap between two pictures of a shop, the signs decide.

## Decided

1. **A helper, not the game state:** filled rows there would change what every program receives, sales included (design 7.3).
2. **No shift test in a player's shop:** its bar turns whole pages (the owner, 2026-12-22). The item of 2026-12-10 on the thumb can then be closed.
3. **All pages, not only the last:** the largest cause in other shops.
4. **In doubt, hide:** a wrong price costs more than a moment without one, and no stored picture is left in doubt.
5. **No limit in time** while the page is certain: the age says it.
6. **A seller covered for longer than the visit lasts:** the web page keeps the shop, all rows remembered, while the title or a row fits. The overlay draws nothing. No picture shows this case, so it gets no more.
7. **Violet also under the pointer's hand:** that row is not read either.

## Acceptance criteria

With made-up shops, unless it says otherwise.

1. Two of six rows covered, seller and bar read: the page shows six, two as remembered with the values they had. The same with all six covered.
2. Page 1, page 2, page 1 with rows covered: page 1's rows are back, none of page 2's.
3. Bar unread: a row that agrees keeps the page; one that differs shows no old row.
4. Bar and rows unread: old rows show only if the item under the mouse is one of them. Otherwise the next sign brings them back.
5. Another seller, or the shop out of sight for 2 seconds and two pictures: no old row, also when the same shop opens again.
6. Two rows and four empty places, then all covered: two remembered rows, no "Not read".
7. A remembered row has the tone on the page and its colour on the overlay, never green, red or white.
8. No label lies in an item's details. With three rows covered and no details, no remembered row has one.
9. **Stored is the same.** `visits`, `listings`, `sales`, `checks` and `slots` are equal, row for row, with a helper that makes up a row for every covered place. Over the 495 pictures they are equal before and after (today 73, 556, 1, 1 and 550 rows), and so is what `tools/count_hovers.py` prints.
10. Over the 495 pictures a new `tools/count_remembered.py` says 274 of 287 and 117 of 117 rows on the web page, none wrong. The other 13 are in shops whose seller never reads.
11. The Debugger's tests for the inventory and an NPC's shop, and `tests/test_covered.py`, pass unchanged.

## Risks

- **A page turned unseen,** with bar and rows covered, to one that also has the item under the mouse: old rows show, marked, until something reads. The item was also on another page in 9 of 70 comparisons.
- **The own shop's last page** can begin anew with its bar in the same place. Old rows then show under the "To sell" window until one reads.
- **One evening, one browser:** the Mac's recordings have only 9 pictures with an unread row.
- **More violet than the owner likes** as the hand passes over rows. Only play can tell.

## QA plan

On the web page and with the overlay, in the game, with a few players' shops, one of them of two pages.

1. **Hold the mouse on a row.** All rows stay on the web page, the covered ones violet with "covered now". On the game no label lies on the details.
2. **Turn to page 2 and back, and hover at once.** Page 1's rows are there; on page 2 none of them was.
3. **Close the shop and open another.** Nothing of the first stays.
4. **Put an item up for sale in your own shop.** The rows stay on the web page, and nothing is drawn on the "To sell" window.
5. **Look at the shop's records.** No sale or price that you did not see.

**Not tested:** a seller's name covered in the middle of a visit; a browser at normal size, where shops are not read.
