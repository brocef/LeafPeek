# Spec: a hover on a piece that was checked before says so, and asks for nothing

`MA` stands for `leafpeek/plugins/market_analyzer`. Lines are those of commit 1196259b.

- **Check:** the stats and enhancements left of a piece, read under the mouse and kept for its row (`docs/design.md`, "Checks of equipment").
- **Row in question:** a row that the mouse can be on, by the place of the description (`MA/hovers.py:122`, `in_question`).
- **The host's line:** LeafPeek's own line on the overlay about a part that does not read (`leafpeek/host/now.py`).

## Capability changes

Changed: `plugins/market-analyzer`. A player is told, on the overlay and the page, that the row under the mouse is checked already.

No new capability, and no new term: "check" is `leafpeek.taxonomy/equipment-check`.

## Problem

### What was seen

Played through the real plugin, the real overlay layout and the host's line, with made-up shops. A Blue Avenger was hovered and checked, the shop closed, and opened again a day later.

| The second hover | The row's mark | Overlay | Page | Host's line |
|---|---|---|---|---|
| 1. All reads | none | nothing | `Kept for this row.`, with the second picture | nothing |
| 2. The row is covered | none | nothing | name and stats only | nothing |
| 3. A stat does not read | none | nothing | `Stats not read` | **`“Knockback Chance” does not read`** |
| 4a. The bar is hidden, other rows read | none | nothing | `Kept for this row.` | nothing |
| 4b. The bar and all rows are covered | none | nothing | name and stats only | nothing |
| 4c. As 4b, and a stat does not read | none | **`Blue Avenger: “Knockback Chance” does not read`** | **`… so its stats are not kept.`** | nothing |
| 5. The box is at the picture's edge | none | nothing | name and stats only | nothing, or as 3 |
| 6. Each of these in the first visit, 9 seconds later | the same | the same | the same | the same |
| 7. An item that needs no check (Opal, Red Potion) | none | nothing | its name only | nothing |

Two more:

- **The pointer lies on the name.** Overlay and page ask to move the mouse up or down, though the row is checked (`MA/main.py:672-673`).
- **Other numbers than the check's.** With the row read, a new check is made and `Kept for this row.` is said. With the row covered, nothing is said.

### The request's claims

All hold. The one marked "to be confirmed" is confirmed: the host's line speaks over a checked row, since `UnderMouse.tells` (`MA/under_mouse.py:223`) gives no parts when no reason is given.

### Why

- `KEPT` has no words for the overlay (`MA/under_mouse.py:194`).
- `_tell` knows when every row in question is checked, and then gives no reason at all (`MA/main.py:670-671`).
- `KEPT` needs a tie-like answer from `Places` and numbers that read in full (`MA/main.py:668-669`, `682-685`).

## Goals

- With the mouse on a row that is certain and checked, the overlay and the page say so.
- There, neither the Market Analyzer nor the host's line asks for a hover, a movement or a better reading, or says that a part does not read.
- "Checked" is never said where the numbers that read are not the check's, or where the row can be one of two pieces.

## Non-goals

- **Making or keeping more checks.** No rule of `MA/hovers.py` or `MA/later.py` that decides a check changes, and nothing stored changes.
- **The three faults in carrying checks over** (section 6). They need an item of their own.
- **Pricing a piece from its check** where its description does not read in full. `No cost to make: not all of its details read` (`MA/main.py:762`) is about the cost of scrolling, and asks for nothing.
- What is said over a row whose check is of another piece while the row is covered: nothing, as today.

## Design

### 1. The words

| When | Overlay | Page, third line |
|---|---|---|
| The row is checked already | `Blue Avenger: checked already` | `This row is checked already.` |
| The same, without a name or without room for it | `Checked already` | the same |
| The hover has just made the check | nothing, as today | `Kept for this row.`, as today |
| The item needs no check | nothing | `This item needs no check.` |

- **The page's fourth line** (what to do) is blank: there is nothing to do.
- **The page's second line** (the stats) has what reads now. Where the stats do not read it is blank, and not `Stats not read`. The check's stats stand in the table below, at the row.
- **The sentence is about the row,** which is what LeafPeek knows. So it stays true if the box is of something else.
- The overlay's line is in the group `checks`, as the others.

**Decided: an earlier visit is not told from this one.** To the player both mean the same: no hover is needed. A second wording would have to be explained.

**Decided: an item without a check gets a sentence on the page only.** Else a player who hovers a potion in a scanned shop cannot tell "nothing needed" from "not noticed". On the overlay it would stand there for every potion, and nothing is missing.
It is said only for a name in the item table, and not for one that a piece has too (Hero's Gladius) while its stats do not read. Nothing says that such a row "was recorded": that would be another subject than the check.

**Decided: `Kept for this row.` stays for a check that this hover made.** It answers another question: "did it work?" It does not turn into "checked already" while the mouse stays on that item.

### 2. When a row counts as checked already

All of these hold in the newest picture:

1. **One row only.** Every row in question was read on this page, now or before, and exactly one of them can be the hovered item (`Numbers.may_be`).
2. **No other window** may lie there: `Hover.clear_above` for that row.
3. **It is not an old description** left over a turned page or a changed row (`Places._old` is None).
4. **The row has a check now,** made or taken over before this picture's own hover is counted.
5. **No number speaks against it.** Of the stats, the enhancements left, the (+N) and the gender, each that reads is the check's.
6. **The page is known** (`Places.where`). Where it is not: every slot of the shop was read in this visit, and only one row of the shop can have this name. The place is then that of the page before, as `Places._last_page` gives it.

**The edge** needs no rule of its own. More rows are in question there, so it is said where only one of them can be the item.

**Where neither the name nor the stats read,** the place alone speaks. Then it is said only where one single row is in question, which is mostly where the pointer's hand is seen, and only with the page known.

**It comes before every other reason,** `stats_unread`, `edge`, `mouse_moved` and `name_covered` among them.

### 3. When it comes and goes

- **With the first picture,** where all numbers read and are the check's. Name, place, numbers and check then agree, and to wait would tell nothing more.
- **With the second picture,** where a number does not read. One picture alone can show the text of the row before. The host's line needs a second as well (`now.py:35`), so it never comes first.
- **It stays** while the mouse is on that row, also when a stat reads in one picture and not in the next.
- **It goes** with the first picture of another item or row, of other numbers, or in which the row has no check any more.
- **After the box has closed** it stays for 2 seconds, as the other sentences do.

### 4. Where it is not said

| Case | What is said | Why |
|---|---|---|
| The numbers read and are not the check's | As today: `Kept for this row.` once a new check is made, `Hold the mouse still for a moment` while it moves, else nothing | It is another piece |
| Two rows in question can be the item, both checked | Nothing, as today | Which of the two is not known |
| The same, one of them not checked | As today, for example `Not sure which row: move up or down within it` | A check can be missing |
| The page is not known, and another page can have such an item | As today | It can be the other page's row |
| Nothing of the box reads, not even its place | As today: `The pointer hides the name: move up or down` | LeafPeek does not know which row the mouse is on |

**Decided: in these cases the host's line may still say that a part does not read.** The Market Analyzer says nothing there that would replace it, and somebody must say it (`now.py`, "Who else says it").

### 5. The host's line

While "checked already" stands on the overlay, that line is marked (`Explains`) with every part of the hovered item that does not read: its name, stats, requirements and jobs. The host then leaves its own sentence out, by the way it has today.

- Parts of the worn item's box beside it are not marked. The host has no short line for those (`now.py:239`).
- **With the group `checks` hidden** the host says it, as today: the player then sees no line of the Market Analyzer.

### 6. Where a second visit asks again

Played with made-up shops of two or three pages. "Asks" means that the row says `hover to check`.

| Case | What happens | Needed? |
|---|---|---|
| First picture of the visit, all reads | no row asks | – |
| The title has not read yet | all ask, until the picture in which it reads | Yes: the title says whether it is the same shop |
| The map does not read; one row does not read | no row asks | – |
| The scroll bar has not read yet | all ask, until it does | Yes: the rows can be another page's |
| The last page was not looked at yet | no row asks | – |
| The same, and a piece was taken out | the row that moved up to the first page asks, until the last page is seen | Yes: it can be one of two |
| The price changed | that row asks | Yes: another piece can stand there |
| **A. One picture misreads a row's price or name** | that row asks from then on, and in every later visit | **No** |
| **B. One picture has the bar of page 1 with the rows of page 2** | all rows ask from then on | **No** |
| **C. The last hover on a later page was made with the bar hidden, the shop closed so, and opened again within a minute** | its row asks, in later visits too. A day later instead, it does not ask | **No** |
| **D. A glance in between, in which neither a row nor the bar read** | all rows ask | A known limit (`MA/later.py:169`) |

**The causes**

- **A and B:** a slot that shows another row in one picture ends the check at once (`MA/checks.py:216-217`), or is kept as a sight that speaks against it (`MA/later.py:256-258`, `281`). A sale that one picture alone shows is taken back
  (`Checks._take_back`); another price or name is not.
- **C:** a visit that goes on is treated as a page turned while the bar was hidden (`MA/checks.py:180-184`). The check loses its slot, and in a shop of two pages such a check never counts.
- **D:** the database does not tell a shop seen empty from one of which nothing read.

**Decided: A to D belong in an item of their own.** They change which check a row gets, so they can put one on a wrong piece. They need their own made-up shops at every order of events, and a review. How often they happen in play is not measured.
Nothing in this item depends on them. That item is not filed yet; the orchestrator is asked to.

### 7. What was tried

The rules of sections 2, 3 and 5 were built in a copy outside the repository.

- All cases of the first table then say "checked already", but 4b and 4c where the shop has more pages than were seen, and 7.
- With an alike piece without a check in the row below, at all 36 heights of the mouse on either row, with and without the line naming the maker, read and covered, with and without stats: it was said in 40 of 72 places on the checked row, and **never on the other**.
- 1,500 random hovers over alike pieces, played with this change and without it, left the same database, byte for byte.
- Of the 2,147 tests in `tests/test_market_*.py`, 34 failed, in the seven tests that the plan names. Each asks for the silence or the words that this item changes.

## Acceptance criteria

"Said" means both lines of section 1. Each holds in a later visit and in the same one, at 0.5 and 1.3 seconds a picture.

1. All reads: said with the first picture, and `Kept for this row.` is not.
2. The hovered row and the next are covered: said with the first picture.
3. A stat, a requirement or the jobs do not read, with the row read or covered: said from the second picture on, and the host's line is empty in every picture of five.
4. The bar is hidden: said where other rows of the page read. With all six rows covered it is said in a shop of one page, and not in one with a page not seen, or with another Blue Avenger on another page.
5. The box is at the edge: said where one row in question can be the item, and not where two can.
6. The name does not read: said with the numbers read. With nothing read, said where the hand shows the row. In both cases no line asks to move the mouse.
7. The mouse moves within the row: said in each picture, and `Hold the mouse still for a moment` in none.
8. With other stats, enhancements left or (+N) than the check's: never said, with the row read or covered.
9. Beside a piece of the same name without a check, at every height of the mouse on either row: never said while the mouse is on that other row.
10. After a page turned under the mouse, with the old description still there: not said.
11. The first hover of a piece says `Kept for this row.`, and goes on saying it while the mouse stays there.
12. It goes with the first picture of another item, and 2 seconds after the box has closed.
13. An Opal gives `This item needs no check.` on the page, and nothing on the overlay. Hero's Gladius with unread stats gives neither.
14. No check, slot or visit in the database differs between playing the same pictures with this change and without it.
15. Every line on the overlay has at most `LETTERS` letters, for the longest name too.

## Risks

- **The player's own inventory over the list.** A piece of the same name, just over the checked row, with stats that do not read, gets the sentence. It is true of the row, and stores nothing. Where its stats read and differ, it is not said.
- **A wrong check is now said aloud.** A check that was carried over to a swapped piece (measured before: up to 1.8 of 100, on made-up shops) is shown beside the row already. Where the numbers read, the sentence is not said, and a new check takes its place.
- **More lines on the overlay.** One stands there for each checked piece under the mouse. The owner asked for it, and the group `checks` hides it.
