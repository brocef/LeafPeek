# Spec: a check is kept where one picture, a reopened shop or an unread name would lose it

`MA` stands for `leafpeek/plugins/market_analyzer`. Lines are those of commit 13a050c5.

- **Check:** the stats and enhancements left of a piece, read under the mouse and kept for its slot (`docs/design.md`, "Checks of equipment").
- **To ask:** a row asks when it says `hover to check`.
- **The bar:** the shop's scroll bar, which says which page is shown.
- **Alike:** two rows with the same item, price and bundle.
- **To take over:** to give a row the check that an earlier visit made for its piece.

## Capability changes

None. `plugins/market-analyzer` already promises "not be asked again for the same piece when I visit the shop again". No new term.

## Problem

### The five faults

All were played through the real plugin with made-up shops. The helpers were those of `tests/test_market_checks.py`.

| Fault | What happens | Where |
|---|---|---|
| **A.** One picture misreads a row's name or price | The row asks from then on, and in every later visit. The same where that picture is the first of a later visit, and where a sold row reads once as for sale | `MA/checks.py:214-217`; `MA/later.py:256-258`, `277-281` |
| **B.** One picture has the bar of one page with the rows of another | The rows of the page whose bar was shown ask, in later visits too | `MA/checks.py:250-257`, then as A |
| **C.** The last hover on a later page was made with the bar hidden, and the shop closed so and opened again within a minute | In a shop of two pages its row asks, in later visits too | `MA/checks.py:180-184`, `171-174` |
| **D.** A glance in which neither a row nor the bar read | All rows ask, as after a shop seen empty | `MA/later.py:169` |
| **E.** A checked piece is hovered again while its name does not read | The new check replaces the fuller one: (+N), the number behind the name, and the gender are lost. No row asks | `MA/checks.py:91-92`, `340`, `344-345` |

### What the request had wrong

- **B:** it said that all rows ask. Only those of the page whose bar was shown do.
- **C:** in a shop of three pages the check comes back once every page was seen, if no other row is alike. In one of two pages it never does, since nobody can say that no page lies between.
- **D:** with the bar read and the rows covered, nothing is lost. The slots are then stored as in sight and not read.

### Why

- **A and B:** what a slot shows in the newest picture is believed at once. Only a sale is taken back (`Checks._take_back`, `MA/checks.py:227`).
- **C:** a page can be turned unseen while the bar is hidden. So when the bar next shows another page, the hovers made meanwhile lose their slot. A shop that was closed opens at its first page, which looks like such a turn. After more than a minute it is a new visit, and the check keeps its slot.
- **D:** the database holds nothing that tells the two apart.
- **E:** two checks count as one piece only when all four of their numbers are equal, and "not read" equals nothing but "not read".

### How often, on the stored pictures

| | Four-page shop, 2026-12-25 | Chrome on Windows, 2026-12-19 |
|---|---|---|
| Pictures of a player's shop | 479 | 495 |
| Of them with the bar read | 194 | 418 |
| Rows read in those | 937 | 1,404 |
| Page turns with the bar read before and after | 8 | 38 |
| **A:** another row in one reading only | 0 | 0 |
| **B:** the bar of one page over the rows of another | 0 | 0 |
| **C:** visits that end after a description with the bar hidden, on a later page | 1 of 1 | 4 of 79 |
| **D:** visits in which nothing read | 0 of 1 | 0 of 79 |
| **E:** pictures with all numbers read and the name not | 0 of 152 | 3 of 154; no piece had both |

- **C is only a first half:** no stored picture shows such a shop opened again within the minute. So 5 of 80 is the most it can be.
- `own-shop-open` shows the window in which a shop is set up, and `sweatbottom-shop` an NPC's shop. Neither has a player's shop to read.
- **The owner's records** hold 63 visits, none without a row. They are from before checks were stored, so they say nothing of A, B, C and E.
- **So all five are rare.** A to C and E are worth mending because the loss lasts, and the rules are small.

## Goals

- A row or page that one picture alone showed takes no check away.
- A shop closed and opened again within a minute keeps a check as one opened later does.
- A hover that knows less does not replace a check that knows more.
- No more checks than today go to a wrong piece that would not go there if every picture had read right.

## Non-goals

- **D** (section 4).
- **The reader:** misreadings themselves, and reading the bar through a description (the branch `bar-through-box`).
- **What is said of a hovered row** (the branch `checked-before`, with `Numbers.agree`).
- **A page turned while the bar is hidden** in a shop that stays open. Its hovers still lose their slot.
- **Changes in how sales, listings and the page's rows are recorded.** A misread row is still listed, as today.
- **Visits already stored** are not mended (section 6).

## Design

### 1. A and B: a picture that the next one contradicts is taken back

**What is kept.** When a picture with the bar read shows something new, `Checks` keeps what it knew before that picture, and the picture itself. Something new is:

1. a slot with another row than before. A row first shown as sold stays with `_take_back`
2. a slot read for the first time
3. a page whose rows no removal explains (`moves` finds no way)
4. a page never seen before that has just the rows of the page shown before, where these are not all alike.

**What takes it back.** Only a picture with the bar read, at most 2 seconds after it:

| The next picture that says something | What is undone |
|---|---|
| The same page, as many rows, and a changed slot shows its old row again | That slot counts as not read in the doubtful picture. All else in it stays |
| The same page, as many rows, and one slot read for the first time shows another row, which no removal explains | The same |
| Case 3, and the same page has its old rows and as many as before | The whole picture |
| Case 3 or 4, and another page's bar has the doubtful picture's rows | The whole picture |
| Case 4, and the same page has none of those rows | The whole picture |

**What ends the doubt:** the slots read alike a second time, also with the bar hidden while the page is known; another page; another number of rows; 2 seconds; the shop opened again.

**Two in a row:** where the next picture takes one slot back and shows something new in another, that is the next doubt.

**Hovers made meanwhile** stay where their slot shows their row. Where the whole picture is undone they stay without a slot.

**What an undone picture leaves behind: nothing.** It ends no check, moves none, and speaks against none of an earlier visit (`Checks.sights`).

**The number of pages** is kept too. `ShopSlots` forgets it at such a picture, but the list was no other one.

**Decided:**

- **Undone, not waited for.** To believe a row only from its second picture would lose a true change in the last picture before the shop closes. A sale is handled the same way.
- **2 seconds.** Nobody takes a piece out and puts another one up in that time. Without a limit, a slot covered for long could show another, alike piece. With 3 seconds, 10 more of 11,106 rows would not ask, which is not worth a looser rule.
- **Not where a removal explains it.** `A B B B B B` and then `B B B B B B` is most likely the first piece gone, and the checks below it move.
- **The first picture of a page counts too.** Else a misreading in a visit's first picture ends the earlier visit's check for good.
- **B is mended although it was never seen.** Once the bar is read through a description, there are many more readings of it, and one wrong one would cost up to six checks.
- **All in `Checks`.** `Places` and `ShopSlots` stay as they are. After such a picture a hover may have to begin anew, which costs a moment.

### 2. C: a shop opened again keeps the slots

When `Visits` goes on with a visit that had ended, the page it stood on before says nothing any more. So the bar at the first page is no page turned unseen, and what was read before stays.

**One exception:** where another page seen has nothing that differs from the page of the hover, all stays as today. There a page can have been turned unseen, and nobody could tell.

This gives a check no more trust than it has today when the shop is opened again two minutes later.

### 3. E: the fuller check stays

Two checks are of one piece when their stats and enhancements left are equal, and (+N) and the gender are equal or not read in one of them.

| The check held | The new hover | What happens |
|---|---|---|
| (+6), F | not read, not read | The held one stays, also one taken over from an earlier visit |
| not read, F | (+6), F | The new one takes its place, as today |
| (+6), F | not read, but other stats or enhancements left | Another piece, as today |
| (+6), F | (+5), F | Another piece, as today |
| (+6), not read | not read, F | Each knows something else. The new one takes its place, as today |

The same question decides whether two visits' hovers speak of two pieces (`later.changed`, `MA/later.py:54`). There only two values that were both read can differ.

**Decided: the two are not joined into one.** A check says what one hover read, at one time, and its time names the piece in every later visit.

### 4. D stays as it is

- **It was not seen:** in none of 80 visits on pictures, and none of 63 stored ones.
- **A rule was tried** that needs no new table: a row in sight and not read is stored as slot 1, not read. It took away nearly all needless hovers after such a glance.
- **But it puts checks on wrong pieces.** Where a shop sold out and was filled with alike pieces, and only a covered glance fell in between, wrong checks rose from 9 to 497 of about 2,300 rows, with alike rows rare.
- **It is right by accident:** the glance does not know that the shop was emptied. But it costs one hover for each piece, once, and the other way costs wrong prices.

### 5. What was measured

The rules were built as a patch outside the repository. Random shops of 2 to 22 pieces were visited on five days, and pieces sold, went, came, changed their price or were swapped for alike ones. The same pictures were played with today's rules and the new ones. 200 shops a line; "asks" counts rows hovered before.

| Shops | Alike rows | Rows | Ask, today | Ask, new | Wrong, today | Wrong, new |
|---|---|---|---|---|---|---|
| No fault in them | rare | 3,720 | 98 | 98 | 6 | 6 |
| No fault in them | common | 3,739 | 298 | 298 | 15 | 15 |
| No fault in them | every row | 3,829 | 493 | 493 | 150 | 150 |
| A: 5 of 100 looks at a page misread a row | rare | 3,648 | 294 | 202 | 8 | 9 |
| A: 5 of 100 looks at a page misread a row | common | 3,703 | 539 | 423 | 15 | 18 |
| A: 5 of 100 looks at a page misread a row | every row | 3,755 | 845 | 708 | 136 | 150 |
| B: 3 of 10 page turns have such a picture | rare | 3,704 | 640 | 93 | 4 | 4 |
| B: 3 of 10 page turns have such a picture | common | 3,664 | 595 | 469 | 11 | 11 |
| B: 3 of 10 page turns have such a picture | every row | 3,779 | 728 | 714 | 156 | 156 |
| C: closed and reopened after 4 of 10 hovers | rare | 3,702 | 180 | 70 | 2 | 2 |
| C: closed and reopened after 4 of 10 hovers | common | 3,748 | 359 | 239 | 19 | 19 |
| C: closed and reopened after 4 of 10 hovers | every row | 3,760 | 605 | 599 | 143 | 145 |
| C, and pages turned unseen | rare | 4,277 | 763 | 713 | 11 | 11 |
| C, and pages turned unseen | common | 4,205 | 1,091 | 1,028 | 14 | 14 |
| C, and pages turned unseen | every row | 4,550 | 1,488 | 1,482 | 245 | 245 |
| A to D and changes while open, together | rare | 3,682 | 1,001 | 857 | 6 | 6 |
| A to D and changes while open, together | common | 3,650 | 1,297 | 1,204 | 15 | 15 |
| A to D and changes while open, together | every row | 3,736 | 1,495 | 1,458 | 116 | 119 |

**More rows keep a check, so a few more are wrong.** With A, 1, 3 and 14 more, by how common alike rows are. In a shop looked into, the piece had been swapped for an alike one between two visits, which no visit can see. Today a misreading happens to end such a check.

**The better question** is whether a wrong check would be there too if every picture had read right. The same shops were played so with today's rules. Wrong checks beyond those, over these lines, E's, and shops that only change while open:

- where alike rows are rare or common: 2 today, 1 with the new rules
- where every row is alike: 206 today, 210 with the new rules. 150 of them come from pages turned unseen, which no picture can show there.

**Too quick a swap** does fool the rule: another piece shown, taken out and an alike one put up, all within 2 seconds of the first look. In shops made of such swaps wrong checks rose from 4 to 280 of 3,347 rows. From 2.2 seconds on, there was none more. No person is that quick.

**Every order of three events** was played too: read right, misread, covered, bar hidden, truly changed, closed. No check was there that the same pictures without the misread one do not give, but for true changes undone within 2 seconds.

**E:** where the name was hidden in 2 of 5 pictures of a hover, checks without (+N) fell from 670 to 576, 684 to 592 and 660 to 609. Wrong ones stayed at 5 and 15, and went from 104 to 107 where every row is alike.

**Time:** a picture costs `Checks.see` 8 microseconds in place of 5, and 69 in place of 55 where every second one misreads.

### 6. The database

- **No table changes,** and an older LeafPeek reads all that is written.
- **Visits already stored** keep what they say. A check that a misreading ended stays ended, and one hover makes a new one. Which of the ended ones were misread, nothing stored tells.
- A piece whose fuller check was replaced has its (+N) again after one hover with the name read.

### 7. What remains

- **A misreading in the last picture before the shop closes,** or one that stands for two pictures or more than 2 seconds.
- **A misreading and a true change** in the same slot, one right after the other.
- **Two rows misread at once in the first picture of a page,** and a page that lost or gained a row for one picture.
- **D,** and a page turned unseen in a shop that stays open.
- **The own shop's visit cut into parts** just between the two pictures: the doubt is not carried over.

Once the bar is read through a description, C and D become rarer, since both need a hidden bar. A and B then rest on more readings, so their rules matter more. Nothing here relies on that branch.

## Acceptance criteria

"Asks" is asked in the same visit and in the next two, a day apart. Each holds at 0.25 and 1.3 seconds a picture.

1. One picture with another price, another name, or a sold row for sale: no checked row asks. The same for two misread rows, and for one after the other in the next picture.
2. One misread row in the first picture of a later visit, with the check from the visit before: it does not ask.
3. The same with the slot covered, or the bar hidden, in the pictures between, when the row reads again within 2 seconds. Later than that the row asks.
4. Two pictures in a row with the other row, the second also with the bar hidden: it asks, as today, and the check is stored as ended.
5. The bar of page 1 with the rows of page 2, and the other way round, for one picture, in shops of two and three pages, with that page seen before or not: no checked row asks.
6. `A B B B B B`, then `B B B B B B` within 2 seconds: the check below the first row ends, as today.
7. A sale in the doubtful picture, in another slot, is kept. A hover made between the two pictures keeps its check.
8. Hovered on the last page of two with the bar hidden, closed, and opened after 20 seconds: the row does not ask. With both pages alike in every row, it asks.
9. The table of section 3, in one visit and across two.
10. After a visit in which neither a row nor the bar read, all rows ask, as today.
11. In 300 random shops, each played also with every picture read right: where not every row is alike and no page is turned unseen, no check is wrong that is right or missing in that other play.
12. The database has the same tables and columns as before.

## Risks

- **A wrong check stays longer,** where a misreading ended it by luck. Section 5 has the numbers.
- **The whole state is put back,** so a field added to `Checks` later must be put back too. All fields are taken but a named few, and a test asks that each one is in one of the two lists.
- **Made-up shops are not play.** The rates of the faults in the table are far above what was seen, to have something to count.
