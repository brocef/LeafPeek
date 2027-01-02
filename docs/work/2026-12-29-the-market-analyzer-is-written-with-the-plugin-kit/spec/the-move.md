# Spec, second part: the Market Analyzer moves to TypeScript

1 January 2027, corrected after a review. The first part, [spec.md](spec.md), says how the records are kept. "Records' step 2" means a step there. More stands in [the lists for builders](../resources/2027-01-01-the-move-for-builders.md).

## In short

- **Thirteen steps.** Players stay on the Rust version until step 12. Each step is compared with Rust and merged by itself.
- **The same prices, labels and page,** but for differences that are named with their reason.
- **Speed is measured early,** after step 7, before the labels and the page are built on it.
- **Going back stays possible for 14 days,** with the records up to the day of the change.
- **`leafpeek price` goes,** if the owner agrees.

## Capability changes

- **`plugins/market-analyzer`:** while no game was shared yet, its page leaves out "Under the mouse" and "Shop open now".
- **`plugins/write-one`:** authors can compare a database in their tests, and what a plugin deletes from a database is overwritten.
- **`tools/price`** is removed.

## Problem

- The Market Analyzer is the last of LeafPeek's own plugins inside the core's program (`rust/web/src/plugins.rs:17`).
- It has 16,218 lines without tests, the Tracker had 3,005. One step would be too much to check.
- A mistake shows no error, but a wrong price.

## Goals

1. `plugins/market_analyzer/`, with the public kit alone.
2. The same values, labels, panel, card and page as the Rust version, but for what is named.
3. Each step small enough that one reviewer can lay it beside its Rust files.
4. No visit recorded before the change is lost by it, or by going back within 14 days.
5. The limits of section 4 hold.

## Non-goals

- New features, "Character Info" from a browser's pictures, and sharing records.
- The field `own`, `driven/direct.rs` and the crate `plugin`. They go with "Nothing in the core knows LeafPeek's own plugins".

## Design

### 1. The steps

| Step | What | Lines in Rust | After |
|---|---|---|---|
| 1 | The new books, what plays them, the kit's two gaps | – | the kit's database in `main` |
| 2 | The new tables and the comparison (records' steps 1 and 2) | – | 1 |
| 3 | A shop's list: rows, pages, stacks, spots, what sold | 2,213 | 1 |
| 4a | Checks of equipment, and price groups | 1,743 | 3 |
| 4b | Hovers, and the item under the mouse | 1,553 | 4a |
| 5 | Visits, and looks at shops without a name | 1,381 | 4a |
| 6 | The store, on the new tables | 2,677 | 2, 5 |
| 7 | Prices, and the cost to make; **then the time is measured** | 1,667 | 4b, 6 |
| 8 | Summing up, and the change of an old store (records' steps 3 and 4) | – | 2, 6 |
| 9 | The page and the card | 2,035 | 7 |
| 10a | What stands on the game beside a shop, and the panel | 2,234 | 4b, 7 |
| 10b | "To sell" and "Character Info" | 715 | 10a |
| 11 | The whole: proven, in a browser, measured | – | 8, 9, 10b |
| 12 | The change-over (with records' step 5) | – | 11 |
| 13 | The Rust version goes | – | 12 |

**Side by side:** 1 with 3, which is merged after 1; 2 with 4a; 4b with 5; 7 with 8; 9 with 10a and then 10b. Steps 6, 11, 12 and 13 stand alone.

**As with the Tracker:** files follow the Rust files one to one. The manifest is called `plugin.waiting.yaml` until step 12, so nobody sees the plugin before. Every Rust test that goes has a named successor.

**What plays the books of single parts** is work too, some 1,950 lines in Rust (`proof.rs` and its folder). Step 1 writes the common part in `plugins/test/`, and each step adds its own questions.

### 2. How each part is proven equal

| Book | What becomes of it |
|---|---|
| `market-visits`: 664 runs | steps 3 to 5 |
| `market-store`: some 12,000 questions | functions and prices in 7, the store in 6, the page in 9, old files in 8 |
| `market-played`: 272 evenings | 10a: those without "To sell" and "Character Info". 10b: all. Both compare only the panel and what is drawn on the game. 11: everything |
| `market-held`: 58 evenings | in all of them a second program holds the database, which can no longer be. In six a visit is refused as well: Rust writes these anew without that program, and 30 more by chance. Played in 11 |
| `market`, `market-together` | given up. Nearly all of the first is in `market-played`, and two LeafPeeks on one database can no longer be |

**In step 1, while Rust is there:**

1. **Today's answers.** Two books hold those of version 0.3. Rust writes its own into new ones, so TypeScript is compared with what players have.
2. **Two clocks.** LeafPeek's begins near 0, the computer's counts from 1970. In `market-played` both always show the same, so a mix-up would pass, and live a sale would be dated 1970. In the new books and the evenings by chance they are far apart.
3. **Questions by chance** for steps 3, 4a, 4b and 7: numbers, words, dates, and which check or hover belongs to which row. There languages differ, or the books are thin.

**Each of steps 3 to 10b** plays its book without a difference, with 10,000 questions by chance where point 3 names it, and ten planted faults. A fault that nothing notices gets a test, or a written reason.

**The whole** plays the owner's recordings of shops and 1,000 evenings by chance, in both versions. The evenings begin with 60 days of visits, so that days are due to be summed up. In 200 of them states are left out at random, the same for both: a busy plugin in the browser gets only the newest state.

**No comparison may be empty.** Each says how many answers it compared, and fails below a number written beside it.

**A wanted difference** stands in `plugins/test/market-otherwise.json`, with its reason. The test fails for one that is no longer needed.

- **A store that fails while it is asked for a seller's worlds** (step 10a). Where that is more than a refusal, Rust drops the visits that ended with that picture, and does not write them as ended. The next visit can then store the same sales again. The new version keeps them, and deals with the error afterwards. No book has the case; a test of its own has it.

**The new tables** have no book.

- **Reading:** the store of each run is changed into the new form first.
- **Writing:** one query for each old table gives back what TypeScript wrote, in the book's order. What these cannot show is looked at after each run.
- **Summing up:** in none of the 272 evenings, and in at most five of the 113 stores, would a day be due, so the books show nothing of it. The made-up year and the first part's second store are asked in both languages: Rust before they are summed up, TypeScript afterwards. All items and the newest listings, three worlds, noon of six days. Only the seven named exceptions may differ.

### 3. What the kit lacks

Two things, for any author, built in step 1:

1. What a plugin deletes from a database is overwritten (records' section 5).
2. The test that plays a book compares a database too.

All else is there, or becomes a small function of the plugin, such as rounding as Rust does it. Starting without a game and a developer's report are still for LeafPeek's own plugins alone; the item on the core decides about them.

### 4. Time and memory

**First at the end of step 7,** in Chrome on the Mac and on the Windows PC, with the made-up year as step 2 has summed it up: all values of a full shop not seen before, in **35 ms at 95 of 100.** Above that, 9, 10a and 10b do not begin. Statements or tables are changed first; if that is not enough, the numbers go to the owner. On the old tables the trial took 52.5 ms for the labels, and 30 with better indexes, on a fast Mac.

**Then in step 11,** on both, with the four real plugins and a year's records:

| | Limit |
|---|---|
| From the state with a full shop to its labels | 50 ms at 95 of 100, 100 ms at 99 |
| Any other state, in the recorded evenings | 5 ms at 95 of 100 |
| The heaviest question | 150 ms at 95 of 100 |
| Opening the store; one save for the plugin; for the reader | 2 s; 250 ms; 100 ms |
| Picture to finished view, more than with Rust | 20 ms at 95 of 100 |
| Reading to the first drawing, more than with Rust | 300 ms |
| Added to the reader's own work | 2 ms at 95 of 100; where one version differs from itself by more, the mean of five runs each |
| Memory of four plugins and their guards alone, without records: the middle of a run, after the browser cleared up | 120 MB |
| Memory of page, reader and Market Analyzer, at its most, counted as in the first part's section 9 | 300 MB with a year's records; 600 and 1,200 during the change of an old store |

All four with a year's records are measured too, without a limit. If a limit fails, step 12 waits for the owner's decision.

**What may come late.** The view waits 50 ms for a plugin. After that the older drawing stays for a moment.

- **Labels beside rows, and the verdict,** name the row or description and the look they were made from. LeafPeek moves them, and hides them in doubt (`rust/host/src/following.rs`).
- **Lines beside "To sell" are moved by nothing.** They are drawn only once the window stood still in two pictures. When it closes or moves, they stay until the next look, as today, so the drawing for that look has to be in time (criterion 9).

### 5. Records and other files

**The plugin keeps one file, the database.** Settings are the core's. Three cases have an order:

| | Order | After an end in the middle |
|---|---|---|
| A damaged database is set aside | it gets another name, then a new one begins | the next start begins one |
| The old store is changed | as in the first part, a hundred visits at a time | goes on where it was |
| "Delete market records" | **the old file first,** then the new one | no deleted visit comes back. The button works again. Visits that wait go too |

**What counts as damaged:**

- A file that the kit calls "damaged".
- A file in which a row of a table whose numbers SQLite gives (items, worlds, sellers, visits, shops without a name, what was read of a piece) has a number beyond 2 to the power of 52. Nobody wrote it, and nothing more could be written into that table, since SQLite goes on from the highest number.
- Nothing is changed in such a file, or taken out of it. The plugin's log says what was wrong, and under which name the file is kept. If it cannot be given another name, nothing happens to it. The log then has both reasons, and it is tried again every 10 seconds.
- **Not damaged:** a file in which only SQLite's own count of the numbers it gave (`sqlite_sequence`) is wrong. The count is set right, to the highest number that stands in a row or is still named by what was summed up. No record changes. A count beyond 2 to the power of 51 is wrong: so the plugin's own next numbers never come near the limit for rows.
- **Not damaged either:** rows that stand under the number of a visit that is not there yet. They go once a visit gets that number.

**An open shop** is written every 10 seconds and handed over about one later, so at most 15 seconds are lost. The exception is the change of an old store: shops opened meanwhile wait in memory, and the panel says so.

**When the database refuses.** A visit, a shop without a name or one being stocked counts as kept only once the kit's `saved()` says so. Until then it stays in memory too.

| The kit says | The plugin | The player reads | Lost |
|---|---|---|---|
| "full", at a change | keeps that visit and all after it waiting, in order, and tries every 10 seconds | how many are not saved, and which button makes room | what waits, if the page is closed |
| "full", at the hand-over | leaves the database open: it can be read, so prices stay right, but nothing can be changed or deleted in it. New visits wait as above; the kit tries again | the same | what waits or was not handed over, if the page is closed |
| "not saved" | goes on; the kit tries again | how many are not saved | the same |
| "over": the file was changed by others, or SQLite broke | shows no market values, opens it again after the drawing, looks for each waiting visit by number and start, brings it up to date or adds it | that the records cannot be read now | nothing, while the page stays open |
| "too long", "too much" | leaves the value out and asks again after 10 seconds; a visit waits as above, but not for ever (below) | that the records cannot be read now, or how many are not saved | as above, for a visit, or one that is given up |
| "refused", for one visit | drops it and writes the others | that it could not be saved | that visit |

**A visit that alone takes "too long" or "too much" is given up at last,** or it would keep all behind it from being written:

- It was tried three times, 10 seconds apart, and fails once more.
- At that same time a visit or a look behind it can be written. If none can, all wait on. The cause can pass by itself, and then all are written in their order.
- It counts as lost, and the plugin's log says so.
- It cannot wait on while others pass it. It would get a higher number than they have, a later visit would be compared with the wrong one, and sales would be stored twice.
- "full" never gives anything up.
- **It stays given up.** If the same visit goes on, such as a shop that is still open, nothing more of it is written. The shop's next visit is a new one, and the next part of the own shop too.
- **What the next one is compared with:** what was stored of the given up visit before, which counts as ended. Where nothing was, the shop's visit before that.
- **The own shop's opening without a record:** the part after it is compared with nothing and begins the evening, also after a new start. What sold between the two is not counted. The same goes for an opening that the kit refused.

**Started anew while a shop is open,** after a failure or because much memory was used: the shop gets a second record, as with Rust after a new start. The number of visits is one higher, and no price changes.

### 6. "To sell" and "Character Info"

- **"To sell" is for players by now,** since a browser reads the window. It is tested there like the shop.
- **"Character Info" stays in development.** No browser reads it yet. It moves all the same.

### 7. `leafpeek price`, and what else uses the Rust version

**`leafpeek price` goes in step 12.** It reads the old file, so its prices would no longer move, and it would not say so. What is lost is the cost of a piece typed by hand.

**Everything else** is in the lists for builders, section 3. Tests that open old folders stay, with the new plugin. The command that makes the README's pictures needs Rust code of this plugin, so the item on those pictures should come before step 13.

### 8. The day of the change

**What a player notices:**

- The panel says for some seconds how far their records have come over. No market values stand beside a shop meanwhile.
- "Newest listings" ends after 40 days. There is a new setting, and a button "Delete market records".
- The plugin appears a moment after the page. A tab from before the update has to be loaded anew.

**What carries over:** settings, hidden groups, the card's place and folding, and all records.

**Going back:** the site's earlier version is put online again, or the one commit of step 12 is taken back.

- **The old file stays for 14 days,** untouched, and the new version does not look into it again. It costs some 8 MB, and sellers' names stay that much longer.
- **The Rust version goes on with the old file as it was on the day of the change, and what it records is not taken over later.**

### 9. Deleting the Rust version

Step 13, when the new version has been on the site for 7 days, nobody had to go back, and every Rust test has its successor or a reason. `rust/market`, its manifest and the programs that compare go in one commit.

### 10. Decided here, and handed on

- **Empty panels.** Until the first picture of a run, the page leaves out "Under the mouse" and "Shop open now". Later they stay, so that nothing jumps. This comes right after step 12.
- **The scroll planner** waits for step 12.
- **No new features** in this plugin from step 1 to step 12. A mended fault goes into both versions, and into the books.

## Acceptance criteria

On which data each one fails if the code is wrong, stands in the lists for builders, section 5.

1. **Kit alone.** The plugin imports only itself and the kit, compiles without the types of a browser or of Node, and draws the same as a stranger's file.
2. **Parts.** Steps 3 to 10b play their books, as section 2 says, without a difference that is not named. Steps 3, 4a, 4b and 7 also play 10,000 questions by chance.
3. **Faults.** Ten for each of these steps are noticed, or the reason is written down.
4. **Evenings.** `market-played` and those with a refused visit, by the sources and by the built file; 1,000 by chance; the owner's recordings.
5. **Written records** are the book's. No row is without its visit or item.
6. **Summing up** changes only what the first part names, on its two stores. Two planted faults are noticed: a look-back that begins at a whole day, and one that passes over the oldest whole day.
7. **Old files.** The 13 in `market-store` and the folder of 0.4.0 give the same answers as in Rust. One that cannot be read is set aside and kept.
8. **Late drawings.** With an answer held back by 300 ms, the list scrolled, the shop changed or closed, no label stands beside a row that it was not made for. The same with the verdict. Without `follows` the test fails.
9. **"To sell".** In the first look that shows the window closed or elsewhere, the plugin's drawing has none of its lines, and comes within 50 ms at 95 of 100. Measured apart: closed by OK with a new row, closed without, moved, and while a visit is written.
10. **An end at any moment** in an open shop costs at most 15 seconds, where nothing is refused and no old store is being changed. After each case of section 5 the next start is as its table says.
11. **Limits** of section 4, those after step 7 too, with the numbers in the item.
12. **Going back.** After the change the Rust version opens the folder and has every visit from before. The new version leaves the old file as it is, and deletes it after 14 days, as the first part's section 7 says.
13. **Settings,** each changed from its default, hold after the change, and after going back.
14. **Without a game** the two panels are not there, and prices can be looked up. Both come with the first picture. This is tested with its own change, right after step 12.
15. **The owner's own records,** on their computer: both versions give the same values. Only counts leave the computer.
16. **After step 13** nothing in `rust/` uses the plugin's code. All tests pass, the site's full ones too.
17. **Refusals.** Each row of section 5's second table, and a new start while a shop is open, has a test. It compares records and prices afterwards, and once more after another start: what section 5 keeps is there once.

## Risks

- **A wrong price that no test sees.** Against it: each step by itself, books, chance, the owner's recordings, and 7 days with Rust at hand.

## For the owner

Assumed until the owner says something else:

1. **May the old file stay for 14 days after the change?** Recommended: yes. It is the only way back with records.
2. **May `leafpeek price` go?** Recommended: yes. Only developers can use it, and the scroll planner will do more.
