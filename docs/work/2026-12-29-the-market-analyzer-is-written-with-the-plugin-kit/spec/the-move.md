# Spec, second part: the Market Analyzer moves to TypeScript

1 January 2027. The first part, [spec.md](spec.md), says how the records are kept. "Records' step 2" means a step there. More stands in [the lists for builders](../resources/2027-01-01-the-move-for-builders.md).

## In short

- **Thirteen steps.** Players stay on the Rust version until step 12. Each step before it is compared with Rust by itself and merged by itself.
- **The same prices, labels and page,** but for differences that are named with their reason.
- **The kit lacks three small things.** Every plugin gets them.
- **Going back stays possible for 14 days,** because the old file of records is kept that long.
- **`leafpeek price` goes,** if the owner agrees.

## Capability changes

- **`plugins/market-analyzer`:** while no game was shared yet, its page leaves out "Under the mouse" and "Shop open now".
- **`plugins/write-one`:** authors can compare a database in their tests, and what a plugin deletes from a database is overwritten.
- **`tools/price`** is removed.

## Problem

- The Market Analyzer is the last of LeafPeek's own plugins inside the core's program (`rust/web/src/plugins.rs:17`). It is not written as another author would have to write it.
- It is the largest: 16,218 lines without tests. The Tracker had 3,005. One step and one review, as there, would be too much to check.
- A mistake shows no error. It shows a wrong price.

## Goals

1. `plugins/market_analyzer/`, with the public kit alone.
2. The same values, labels, panel, card and page as the Rust version, but for what is named.
3. Each step small enough that one reviewer can lay it beside its Rust files.
4. No recorded visit is lost by the move, or by going back and forward within 14 days.
5. The limits of section 4 hold with the four real plugins.

## Non-goals

- New features, "Character Info" from a browser's pictures, and sharing records.
- The field `own`, `driven/direct.rs` and the crate `plugin`. They go with "Nothing in the core knows LeafPeek's own plugins".

## Design

### 1. The steps

Lines are those of the Rust files without tests.

| Step | What | Lines | After |
|---|---|---|---|
| 1 | Yardsticks and the kit's three gaps | – | the kit's database in `main` |
| 2 | The new tables and the comparison (records' steps 1 and 2) | – | 1 |
| 3 | A shop's list: rows, pages, stacks, spots, what sold | 2,213 | 1 |
| 4a | Checks of equipment, and price groups | 1,743 | 3 |
| 4b | Hovers, and the item under the mouse | 1,553 | 4a |
| 5 | Visits, and looks at shops without a name | 1,381 | 4a |
| 6 | The store, on the new tables | 2,677 | 2, 5 |
| 7 | Prices, and the cost to make | 1,667 | 4b, 6 |
| 8 | Summing up, and the change of an old store (records' steps 3 and 4) | – | 2, 6 |
| 9 | The page and the card | 2,035 | 7 |
| 10a | What stands on the game beside a shop, and the panel | 2,234 | 4b, 7 |
| 10b | "To sell" and "Character Info" | 715 | 4b, 7 |
| 11 | The whole: proven, in a browser, measured | – | 8, 9, 10 |
| 12 | The change-over (with records' step 5) | – | 11 |
| 13 | The Rust version goes | – | 12 |

**Side by side,** three agents at most, reviewers included:

- 1 with 3, which is merged after 1; then 2 with 4a
- 4b with 5
- 7 with 8
- 9 with 10a and 10b, where reviews then wait for a free place
- 6, 11, 12 and 13 stand alone

**Taken over from the Tracker and the Debugger:** the files follow the Rust files one to one. The manifest is called `plugin.waiting.yaml` until step 12, so nobody sees the plugin before. Every Rust test that goes has a named successor.

**What does not fit because of the size:** they were proven mostly by whole evenings. Here an evening would say that a price is wrong, and not in which of fifty files. So each part answers its own questions first.

### 2. How each part is proven equal

| Book | What becomes of it |
|---|---|
| `market-visits`: 664 runs | played in steps 3 to 5 |
| `market-store`: some 12,000 questions | functions and prices in 7, the store in 6, the page in 9, old files in 8 |
| `market-played`: 272 evenings, 17,345 messages | played whole in 11 |
| `market-held`: 58 evenings | those with a refused write, in 11. Those in which a second program holds the database are given up: there is none any more |
| `market`: 223 evenings | given up. 222 of them are in `market-played`, with today's answers. The last has a price of 2 to the power of 70 |
| `market-together` | given up: two LeafPeeks on one database can no longer be |

**Before a run is given up,** step 1 looks at what else it shows, such as a shop being stocked or a sale that must not count twice. What no kept book shows is played as an evening with Rust first.

**Three things come first, in step 1:**

1. **Today's answers from Rust.** `market-visits` and `market-store` hold the answers of version 0.3, and a list says where Rust differs today. Rust writes its own answers to the same questions into new books. So TypeScript is compared with what players have. The old books stay as they are.
2. **Questions by chance, for each part.** Rust writes as many as are wanted, as `write-played market --tries` already does for evenings. This cannot be done once Rust is gone. The books alone are not enough: of eight faults planted in the trial below, `market-visits` noticed five.
3. **Numbers.** One line of `market-store` holds `Infinity`, which JavaScript cannot read, and seven lines of two books hold numbers above 2^53. The new books write the first as a word. The others are named.

**For each step:** its book without a difference, at least 10,000 questions by chance, and at least 30 planted faults. A fault that nothing notices gets a test, or a written reason why nobody could see it.

**For the whole:** 1,000 evenings by chance, and the owner's recordings of shops, played by both versions.

**A wanted difference** stands in `plugins/test/market-otherwise.json`, with line, reason and new answer. The test fails for one that is no longer needed.

**What rests on the new tables** has no book of its own. The yardstick is records' step 2, in which today's Rust code reads the new file.

- **Reading:** the store of each run is changed into the new form first.
- **Writing:** one query for each old table gives back what TypeScript wrote, in the book's order. The numbers of single rows are left out, since the new tables have none. The trial's views are not enough for this: they also show what is left of summed-up visits, and lack your stocked shops.
- **What these queries cannot show** is looked at by itself after each run: no row without its visit or item, and the tables that only the new form has.
- **Summing up is kept apart:** the books are played with `keep_visits_days` at 365, and again with 40. What differs only in the second must be one of the seven named exceptions.

**Tried for this spec:** `stocking.rs`, 249 lines, written in TypeScript in 114. All 987 steps of its 32 runs were right at once. The mean was another matter. JavaScript lacks one operation that Rust uses there, and the plain way gave another last digit in 140 of 702 questions. An exact way gave none.

### 3. What the kit lacks

The whole table is in the lists for builders. In short:

| | What |
|---|---|
| **There** | the shop's values, descriptions, "To sell", events, areas, drawings that follow a row, groups, settings, item tables with NPC prices, scrolls and equal pieces, the page's tables and search, the database, a test that plays messages in turn |
| **Missing** | 1. What a plugin deletes from a database is overwritten (records' section 5). 2. The test that plays a book compares a database too. 3. It also takes a book of single questions |
| **Done differently** | rounding, sums, and the order and folding of letters as Rust has them: small functions in the plugin. Waiting for a database that another program holds: falls away |

- **All three are for any author** and are built in step 1.
- **Two rights are still for LeafPeek's own plugins alone:** starting without a game (`without_game`), and a developer's report. The item on the core decides whether everybody gets them.

### 4. Time and memory

Measured in step 11 with the four real plugins, in Chrome on the Windows PC and on the Mac, with a year's records.

| | Limit |
|---|---|
| From the state with a full shop to its labels | 50 ms at 95 of 100, 100 ms at 99 of 100 |
| Any other state, in the recorded evenings | 5 ms at 95 of 100 |
| The heaviest question | 150 ms at 95 of 100 |
| Opening the store; one save for the plugin; one save for the reader | 2 s; 250 ms; 100 ms |
| Picture to finished view, more than with Rust | 20 ms at 95 of 100 |
| Reading to the first drawing, more than with Rust | 300 ms |
| Added to the reader's own work | 2 ms at 95 of 100. Where the same version differs from itself by more, as on Windows, the mean of five runs each |
| Memory, four plugins without records | 120 MB |
| Memory with records | as in the first part: 300, 600 and 1,200 MB |

- **The trial took 52.5 ms for a full shop,** and 30 with better indexes. The new tables are ordered by item for this reason.
- **If a limit fails,** the numbers go to the owner before step 12. Nothing is switched meanwhile.

**What may come late.** The reader never waits for a plugin, and the view waits 50 ms. After that the older drawing stays for a moment.

| | What keeps it right |
|---|---|
| Labels beside a shop's rows, and the verdict beside a description | each names the row, or the description, and the look it was made from. LeafPeek moves it, and hides it in doubt (`rust/host/src/following.rs`) |
| Lines beside "To sell" | **nothing moves them.** They are drawn only once the window stood still in two pictures. When it moves or closes, the shop is still the same and its prices are known, so the drawing without them comes quickly (criterion 9) |
| The panel, the card and the page | nothing has to: they may be a moment old |

### 5. Records and other files

**The plugin keeps one file, the database.** So no step has to change two files that belong together. Settings are the core's. Three cases remain:

| | Order | After an end in the middle |
|---|---|---|
| A damaged database is set aside | it gets another name, then a new one begins | the next start finds none, and begins one |
| The old store is changed | as in the first part, a hundred visits at a time | goes on where it was |
| "Delete market records" | **the old file first,** then the new one | no deleted visit can come back. What is left shows on the page, and the button works again |

**A second tab** changes nothing of this: one LeafPeek at a time runs plugins on one folder (`web/library/src/reader/hold.ts`).

**An open shop** is written every 10 seconds and handed over within about one more. So at most 15 seconds are lost, as the parent's spec asks. The one exception is the change of an old store: shops opened meanwhile wait in memory, and the panel says so (first part, section 7).

### 6. "To sell" and "Character Info"

- **"To sell" is for players by now.** The parent's spec says that it stays in development, but since 31 December a browser reads the window, and the owner's try is still to come. So it is tested in a browser like the shop.
- **"Character Info" stays in development.** No browser reads it yet. It moves all the same and is tested by its book and by `leafpeek run`.

### 7. `leafpeek price`, and what else uses the Rust version

**`leafpeek price` goes in step 12.** It reads the old file with the Rust rules. After the change-over its prices would no longer move, and it would not say so. What is lost: the cost of a piece typed by hand. The verdict beside a hovered piece stays, and the scroll planner will bring more than the command had.

| What | What becomes of it |
|---|---|
| The plugin inside the page and inside `leafpeek run` | 12: the built file takes its place, as with the other three |
| Programs that compare the books, and write evenings by chance | used until 13, then deleted. The new books stay |
| `replay-live`, which counts visits | 12: counts in the new file |
| Tests of the core that need some plugin with a shop or a database | 12: they get a small plugin of their own, as others have already |
| Tests of the page, the overlay and the site that name it | 12: they go on, with the new one |
| The README's pictures | they stay. The command that makes them needs Rust code of this plugin, so the item on those pictures should come before 13. If not, the command says that it can make none |

### 8. The day of the change

**What a player notices:**

- The panel says for some seconds how far their records have come over. No market values stand beside a shop meanwhile.
- "Newest listings" ends after 40 days. There is a new setting, and a button "Delete market records".
- The plugin appears a moment after the page, and LeafPeek starts it again by itself if it fails.
- A tab from before the update has to be loaded anew.

**What carries over:** all settings, hidden groups, the place and folding of its card, and all records.

**Going back.** The site's earlier version is put online again, or the one commit of step 12 is taken back.

- **The Rust version finds the old file as it was on the day of the change.** What was recorded since stays in the new file, unseen by it.
- **For that, the old file is kept for 14 days,** longer than the change itself needs it. It costs some 8 MB, and sellers' names stay that much longer.
- **Forward again:** as long as the old file is there, each start looks into it for visits, and for shops without a name, with a higher number than the last of their kind that came over (`came` notes both). They come over like the others, under new numbers, before anything new is written. Your shops that are being stocked have no number, so their list is compared. The 14 days then begin anew.
- **Not exact after that:** the Rust version did not know what was recorded in between, so a sale seen in both times can count twice.
- **After 14 days** the Rust version would begin with no records. The new file is not touched by it.

### 9. Deleting the Rust version

Step 13, when the new version has been on the site for 7 days, nobody had to go back, and every test in Rust has its successor or a reason. `rust/market`, its manifest and the programs that compare go in one commit.

### 10. Decided here, and handed on

- **Empty panels.** Until the first picture of a run has come, the page leaves out "Under the mouse" and "Shop open now". Any plugin can tell by `picture_time`. Later they stay, so that nothing on the page jumps. This is a commit of its own right after step 12, so that the proof stays without it.
- **The scroll planner** waits for step 12. It needs the files of step 7 (`scrolling.ts`, `prices.ts`) and the page of step 9.
- **No new features** in this plugin from step 1 to step 12. A mended fault goes into both versions, and into the books.

## Acceptance criteria

1. **Kit alone.** The plugin imports only itself and the kit, compiles without the types of a browser or of Node, and draws the same when it is loaded as a stranger's file.
2. **Parts.** Steps 3 to 10 each play their part of the new books without a difference that is not named, and 10,000 questions by chance.
3. **Faults.** At least 30 for each of these steps. Each is noticed, or its reason is written down.
4. **Evenings.** `market-played`, and the rest of `market-held`, by the sources and by the built file; 1,000 evenings by chance; the owner's recordings of shops.
5. **Written records** are the book's, by the queries of section 2, for every run. No row is without its visit or item.
6. **Summing up** changes only what the first part names: 365 days against 40.
7. **Old files.** Each of the 13 in `market-store`, and the folder of 0.4.0, give the same answers as in Rust. A file that cannot be read is set aside and kept.
8. **Late drawings.** With an answer held back by 300 ms, the list scrolled, the shop changed and the shop closed, no label stands beside a row that it was not made for. The same with the verdict, when its description moves, changes or closes.
9. **"To sell".** When the window closes or moves, its lines are gone within 5 ms at 95 of 100, and within 50 where a visit is written in the same moment.
10. **An end at any moment.** After it in an open shop, at most 15 seconds are missing, but for shops opened while an old store is changed. After it in each case of section 5, the next start is as the table says.
11. **Limits** of section 4, with the numbers in the item.
12. **Back and forward.** The new version, then the Rust version, then the new one again, on one folder: the Rust version has every visit from before, and the new one then has every visit, every shop without a name and every shop being stocked of all three times once. One run records only a shop without a name while back, and one only stocks a shop. Then the old file goes after 14 days.
13. **Settings.** A settings file of today, with changed values, holds after the change, and after going back.
14. **Without a game.** The two panels are not there, prices can be looked up, and both come with the first picture.
15. **The owner's own records,** on their computer: both versions give the same values. Only counts leave the computer.
16. **After step 13** nothing in `rust/` uses the plugin's code. All tests pass, the site's full ones too.

## Risks

- **A wrong price that no test sees.** The largest one. Against it: four kinds of proof, each step by itself, and 7 days with Rust still at hand.
- **New tables and a new language come at once.** So the tables are proven with the Rust code first (step 2).

## For the owner

Assumed until the owner says something else:

1. **May the old file stay for 14 days after the change?** Recommended: yes. It is the only way back with records. Names of sellers stay in it that much longer.
2. **May `leafpeek price` go?** Recommended: yes. Only developers can use it, and the scroll planner will do more.
