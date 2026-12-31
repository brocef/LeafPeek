# Spec: LeafPeek in the browser saves only the changed parts of a large file

"Reader" below is LeafPeek's program with the worker that runs it in a page. A "part" is a piece of a file of 4,096 bytes. All numbers were made on 30 December 2026, on the development Mac, with made-up data. "What was tried", at the end, says how.

## Capability changes

- **Changed:** `leafpeek.capabilities/apps/reader-in-browser`: up to 200 MB are kept, and when the browser refuses a save the page says why in plain words.
- **Changed:** `leafpeek.capabilities/official-web-app/kept-between-visits`: the same, for the player.
- No taxonomy term is added. "Part" is a word of the code only.

## Problem

### Saving ends at some 133 MB

`web/library/src/reader/store.ts:243` puts each changed file into the browser's database as one value. Chromium refuses a value above 133,169,152 bytes.

LeafPeek's own limit is 200 MB (`keeping.ts:32`). It is never reached. All changed files go into one transaction, so one refused file also stops the settings and the sessions.

The limit is not sharp. Chromium shortens values first, and what it cannot shorten goes into a file of its own without this limit. Zeros of 134 MB were refused and random bytes of 160 MB were taken. The measured database of 136 MB was refused in LeafPeek, and one with the same content was taken in a trial of mine. Why these two differ was not found out. So nobody can say beforehand which file will still be saved.

### The message hides the reason

`store.ts:248` remembers the browser's error and then calls `change.abort()`. The browser has often ended the transaction already. Then `abort` itself throws, and its error is told in place of the first one.

A full room is told as badly: Chromium's `QuotaExceededError` comes without a text, so the player would read "QuotaExceededError".

### Every save writes everything, twice

The Market Analyzer writes its whole database after each change (`rust/market/src/store/opening.rs:373`). The reader sees another time on the file and saves all of it into both copies (`pair.ts`).

In 157 seconds with an open shop the file was written 224 times. In all these writes together only 19.9 MB of its pages were really other ones.

### Ten times the file's size in memory

Each large piece of memory that the program asked for was written down. With a file of 136 MB:

| What | Times the file |
|---|---|
| The room through which the file came in. It stays (`page_exports.rs:106`, `with_the_room`) | 1 |
| The file in LeafPeek's folder | 1 |
| SQLite's own copy. When it first grows, SQLite asks for twice the size | 2 |
| Holes: places of copies that were given back, from the opening of the database | 2 |
| **After the start: 821 MB** | **6** |
| More holes: each write first makes a whole new copy (`memory.rs:223`). The file has grown by some pages since, so the new copy does not fit into the hole of the last one | 4 |
| **With a shop open: 1,364 MB** | **10** |

A program in the browser never gives memory back, so holes stay until the page is closed.

## Why now

- **The kit allows a store of 180 MB** (its spec, section 6). Such a store cannot be saved today.
- **The kit hands over whole files.** Each time, today's way would write all of the file twice.
- **The kit's steps 5a and 5b change the same code.** After them this change would be made twice.
- **Few people use LeafPeek yet,** so a new form of what is kept troubles few.

**A smaller version was not taken:** the plain words of Design, 9, and a single file above some 125 MB is held back while the rest is saved. The large file would no longer stop the others. But the records themselves would still end there, and each save would still write everything.

## Goals

1. Files are saved up to LeafPeek's own limit of 200 MB, in Chromium, Firefox and WebKit.
2. A save writes what has changed, and no more than a little beside it.
3. The promise of today stays: after the browser was killed, the last confirmed save is there, whole. This is about a kill. A disk that runs full is left out (Design, 10).
4. When the browser refuses a save, the page says why in plain words. When the browser gives no answer, the page says that.
5. Files in LeafPeek's own memory take their size once. The program's memory stays level while a shop is open.
6. The plugin kit's files and database use this way without a second one being built.

## Non-goals

- **What is given up first when there is too much.** Step 5b of the kit's plan holds back a single store. Here the limit of 200 MB for all files together stays as it is.
- **SQLite's own share of the memory,** which is four of the ten with the holes from the opening. It goes into the plugin's worker with the item "The plugin kit has a database". This spec only tells that item what was found (Design, 7).
- **Fewer writes by the Market Analyzer.** It is being written anew.
- **Handing over only changed pages from a plugin.** See Design, 6.
- **`leafpeek run` on the computer.** SQLite writes there itself.
- **Data that outlive a full disk.** That is the item `2026-12-30-the-browser-can-delete-leafpeek-s-data-when-the-disk-is-full-…`.
- **A checksum of what lies on the disk.** Today only sizes are compared, and that stays.

## Design

### 1. The choice

**Files above 64 KB lie in the browser's database in parts of 4 KB, and a save writes only the parts whose bytes have changed.** The two copies, the single transaction for each copy, the order of writing and the lock between tabs stay as they are.

| Way | Bytes on the disk for 40 saves, 110 MB, one copy | One save, middle | Killed browser | What speaks against it |
|---|---|---|---|---|
| Today, one value | 1,435 MB | 90 ms | two copies | ends at some 133 MB |
| **Parts of 4 KB** | **19 MB** | **1.7 ms** | **two copies, as today** | the first save takes 1.3 to 2.5 s; opening takes 0.2 to 0.3 s in place of 0.05 |
| Parts of 16 KB | 75 MB | 2.0 ms | the same | writes four times as much |
| Parts of 64 KB | 113 MB | 2.3 ms | the same | six times as much |
| Parts of 256 KB | 94 MB | 14.7 ms | the same | slower, and five times as much |
| The site's private files (OPFS), pages in place | 14 MB | 0.8 ms | would need a journal of our own | below |
| SQLite's own journal on those private files | not tried | | SQLite's | below |
| Only fewer saves | less, by the factor | as today | as today | the end at 133 MB stays |

The rows with parts are of the database's own content. For the private files it was random content, whose rows for parts came out alike.

**Firefox and WebKit** show the same picture: 13 and 41 MB with parts of 4 KB, where one value takes 4,412 and 11,042 MB (random content). A save took 1 and 2 ms.

**Why 4 KB:** it is SQLite's page, so nothing beside the changed pages is written. SQLite's changes lie scattered: a write changed 22 pages in the middle, in 16 different pieces of 256 KB.

### 2. Why not the private files of the site (OPFS)

They are the fastest way, and all three browsers have them. They were turned down in December (`docs/design.md`, "Why not the private file system"), and that still holds:

- **Whole or not at all would be ours to build:** a journal, its order of writing, and what to do with half of one. The browser's database gives that, and 1,800 kills in December tested it.
- **An open file goes on taking writes without an error after the player has cleared the site's data.** LeafPeek promises to notice that.
- **SQLite could not use them where it will run.** The Market Analyzer becomes a plugin that is shut in at an origin of its own, without any storage. Its SQLite can never reach the site's files. So SQLite's own journal does not help either.
- **The gain left is small:** 1 ms and a few megabytes.

### 3. What lies in the browser

In each of the two databases, in the same store "files" as today:

| Key | Value |
|---|---|
| `"settings/core.yaml"`, a path | a file of at most 64 KB, whole, as today |
| `["plugin-data/…/scans.sqlite3", 0]`, a path and a number | one part; each has 4,096 bytes but the last |
| `"/list"` | the list, as today: format, time, count, and each file's whole size |

- **The form follows from what is there, not from the list.** A path with a value under its own name is whole. So a large file that 0.4.0 kept is read as it lies.
- **A file changes its form when it is next written:** above 64 KB all parts are put and the old value is taken away, in the same transaction. A file that shrinks to 64 KB or less goes the other way.
- **A shorter file** loses the parts behind its end, in the same transaction, also when no part of it has other bytes.
- **A file that is gone** loses its value and all its parts.
- **Whole** means: the parts are numbered from 0 without a gap, each has the length that the listed size asks for, and there is none more. Anything else counts as a damaged file, as today.

#### What a save gives to each copy

A save knows the files that changed, and of each large one the parts that changed since the last confirmed save. A file of at most 64 KB is always given whole. What a copy needs depends on what lies in it, so this is decided for each copy by itself:

| The copy | What is put into it |
|---|---|
| It has the last confirmed save, and the file lies there in parts | the changed parts |
| It has the last confirmed save, and the file lies there as one value | all parts of the file, from LeafPeek's folder |
| It is behind | every file whole: what the other copy holds, with the waiting changes over it |

**One value in place of parts.** LeafPeek's folder has the whole file anyway, so the old value need not be read:

1. The store of each copy knows which files lie in it as one value. It asks the browser for their names once, when it is opened, and brings them up to date with each confirmed save.
2. Before the reader takes the state for a save, it asks the store for these names, of every copy that has the last confirmed save.
3. Of a changed file with such a name the reader gives all parts.

- **Nothing in the save's transaction waits for an answer.** All its writes and deletions are asked for at once, as today, so the browser cannot end it too early.
- **A refused save** leaves the names as they are, so the next try is a whole one again.
- **A file that grows beyond 64 KB** lay there as one value too, and a browser with one copy asks the same store. Neither needs a rule of its own.
- **Two copies in different forms** both get all parts, once.
- **A copy that is behind does not count here.** It is made whole anyway. If it counted, the good copy would get the whole file with each save for as long as the other one refuses.
- **As a guard,** a store that is given only some parts of a file that it holds as one value refuses the save before it puts anything.

**A copy that is behind.** `pair.ts` sees it and makes it whole, as today. An example shows why the changed parts are not enough:

1. A save changes part X. Copy A takes it, copy B refuses.
2. The next save changes only part Y.
3. With Y alone, B would have the right list and the right lengths, and the old X.

So B gets the whole of A, and over it all that waits: changed parts, new lengths, new files and deletions. The size that A's file must have is the one in A's own list, since the new list already has the new size. B is written before A, as today, so A still holds the last confirmed save then. All reading from A ends before the transaction for B begins, as today.

### 4. How it is known what has changed

**The files in LeafPeek's memory keep that themselves** (`rust/files/src/memory.rs`). The folder has one counter, which goes up with each change. Its numbers are kept in three places:

| Number of | What it says |
|---|---|
| each part | the change that last gave it other bytes, or another length |
| each file, "changed" | the last change of any kind: of a part, or of the size alone |
| each file, "made" | the change that brought a file to this path |

**The parts alone are not enough.** Four changes give no part other bytes: a file cut off exactly at the end of a part, a file that is emptied, a deletion, and a new name. So:

- **A file is saved when its "changed" is newer than its last save,** even if no part is. Then the list gets the new size and the parts behind the end go.
- **All its parts are saved when its "made" is newer.** That holds for a new file, an empty one too, for one that was deleted and made again, and for one that got a new name, also through its folder.
- **A deletion** is seen as today: a path that was saved is not in the folder any more.

#### How the numbers are set

- **The counter goes up first,** and the change gets the number that it then has. So "newer than a save" means greater, and never equal.
- **A write compares** the new bytes with the old ones, part by part, and takes over only those that differ. So a program that writes a whole file again, as the Market Analyzer does, costs only its real changes. A write of the same bytes changes no number. It does move the file's time, as today, but the time no longer decides anything.
- **There is one place for this.** Every way to change a file goes through it: write, append, rename, take back. A rename over another file compares too, and that path keeps its "made".

#### Which number counts as saved

- **It belongs to the state that was taken for the save.** At the beginning of a save the reader takes in one go: the list of files, the folder's counter, and copies of the changed parts. LeafPeek goes on while the browser writes. So the counter at the end of the save can already hold changes that were not saved.
- **When the save is confirmed,** that counter is remembered for each file of the save.
- **A failed save changes nothing of it,** so the next one contains it all.
- **A save that failed and yet reached the disk** is found as today, after the browser has ended the connection (`Keeping.isNewest`). Then everything is written anew, whole.
- **After a fault of the program** a new program takes the files over and its numbers begin again. The folder then says that it is another program, and all files count as changed. Which program it was is taken together with the counter, so a save that began before the fault and ends after it does not count for the new one. That is one large save for each fault.

This replaces today's comparison by size and time (`keeping.ts:284`), with its special case for two changes in one millisecond.

Comparing 136 MB in the program takes no longer than copying it did: the middle look took 15.9 ms against 15.6, and 95 of 100 took at most 40 ms against 39. The comparison has to look at many bytes at once; one by one it took up to 98 ms.

### 5. Memory

- **Files lie in pieces of 64 KB** and not in one. A file that grows gets one more piece. Nothing is moved, and no hole is left. Only a file's first piece can have less room, and it grows up to 64 KB: 2,000 small files, as many as are kept, would else take 131 MB (found while building step 2).
- **Files are handed over piece by piece,** at most 1 MB at a time, to and from the program and the browser's database. So the room for them in the program never has the file's size, and the worker holds no second copy of a file while it opens. One exception: the browser gives out what 0.4.0 kept as one value only whole, as today.
- **A new file is laid beside the old one** and takes its place in one step, with its last piece. Any call can end the program when its memory is full, also one for a later piece. Then the old file is still there, whole, and the next program and both copies get that one. Until its last piece a file is in no list. An empty file has one piece without bytes. A file that is never finished is given back: when its sender ends, when another one begins, or when the same one begins again.
- **64 KB are left free behind a file's bytes.** Before the program locks the folder it sees that there is memory for names and lists. The bytes, which are asked for under the lock, could take that very memory, and then writing a new name would end the program with the folder still locked: no file could be read any more. So whoever asks for a file's bytes also asks whether 64 KB more are there, and is refused otherwise, with the file as it was. This was found by reading while step 2 was built. No test brings the fault about.
- **For that time an old file and the new one both take room.** That happens only when a plugin of the kit hands a file over. The pieces are all of one size, so the next file uses the room again. Whether that is too much is for the kit's step 5a to measure.
- **Each part that is stored has memory of its own.** The browser stores all the memory that lies behind a piece of bytes: a part that is only a view of a piece of 64 KB would take 64 KB.
- **While it saves, the worker holds copies of what is written,** outside the program's memory, until both copies have it. The second copy is written after the first, and the folder can have changed by then. For most saves that is a few parts. It is the file's whole size when a file is written whole, as today.

A trial with both had 686 MB after the start, in place of 821, and still 686 after 50 seconds with a shop open, in place of 1,364. What is left is one file, SQLite's two, and holes of two from opening the database.

**So five of the ten belong here,** because the same lines are rewritten anyway. One is the file itself, and four are SQLite's.

**A file that proves damaged while it is loaded** never gets its last piece, so it is never in the folder. The store gives the last piece only when it knows that the file is whole. What came of it before is given back when the next file begins, and at the latest when all files have been read or the folder is emptied. The whole files of the first copy are taken out again when the second copy is taken. The good files are in the folder by then, but nothing is written into the browser before the player has decided. If the player chooses to keep nothing, or if loading stops, the folder is emptied.

### 6. How it fits the plugin kit

**This item comes first, then the kit's steps 5a and 5b.** They change the same lines, and would otherwise be built on the old way and changed again.

| Step of the kit's plan | What it uses from here |
|---|---|
| 5a, a plugin's files | A file that a plugin hands over is taken in piece by piece, with the function that takes kept files back. It compares, and lets the file take its place, with the last piece. The kit needs to know nothing of parts |
| 5b, room | To hold back one store means to leave out its parts, to list the size that was kept last, and to leave the number of its last save as it was. The list, the save and those numbers know files one by one |
| 5c | nothing |
| The kit's database | It hands over the whole file at most every 5 seconds, as planned |

**A plugin goes on handing over whole files.** That costs 16 ms for 100 MB, measured by the kit's spec, and the comparison about as much as a copy. If the kit's trial shows that this is too slow, the kit can hand over changed pages later. The way from the reader to the disk stays the same then.

**One sentence of the kit's spec changes:** `KEPT_FORMAT` becomes 2 and does not stay 1.

### 7. For the item on the kit's database

- SQLite asks for twice the file's size when a database opened from bytes first grows.
- Opening from one piece of bytes leaves holes of twice the file.

A store of SQLite's pages in pieces would avoid both. Whether the kit does so is for that item.

### 8. Older and newer versions

- **0.4.0's data open** without a step of their own. Nothing is moved until a file changes or a copy is behind.
- **The first save after that** writes the large file once whole, in parts: 1.3 to 2.5 s for 110 MB, during which the reader goes on but for two pauses, one for each copy: 0.14 and 0.17 s for the first in two measured rounds, and 0.08 and 0.09 s for the second (corrected on 31 December 2026; it said some 0.13 s). No old value is read for it, and the worker holds the file once beside the program, as with each save today. It was tried only with new data, so it is measured with a file of 0.4.0 before the change is done.
- **Each copy changes its form by itself** (Design, 3). If the browser ends after only one copy was changed, or refuses one of them, both forms lie side by side in the two copies. Each is read as it lies, and the next save makes the one that is behind whole.
- **`KEPT_FORMAT` becomes 2, always:** also for a player without a single large file. That was decided on 30 December 2026. Only the empty save that comes before a deletion keeps its 1 (`deleteKept` in `store.ts`): it holds no file, and every version can read it.
- **Why another number:** an older LeafPeek would take a file in parts for a damaged one. With the number it says "newer", as it does today, and changes nothing.
- **An older page can still count and delete** what is kept: the names of the databases and the sizes in the list stay.
- **One gap in that:** before it deletes the databases, an older page puts an empty save into them, and that does not take away files in parts. If the browser is killed just then, the next visit finds parts that no list names, and asks the player as for damaged files. It never puts them back by itself.
- **Two copies of different format:** a tab with 0.4.0 can have saved one after this version did. That case is as today: the higher count wins, and a format that is too new is not opened.
- **One double fault cannot be mended here:** the first copy has refused every save of the new version and is still of format 1, and the second one, of format 2, does not open while an old page is used. 0.4.0 then goes on with the older first copy, saves with a count far ahead, and later overwrites the newer second one. That is 0.4.0's own rule for a second copy that it cannot reach, and no new code changes a page that is already open.
- **A damaged newest copy and a whole one of a lower format:** the lower one takes its place if it is at most one save older, as one of the same format does. That was decided on 31 December 2026. The reason: if the browser ends between the two copies of the first save after the update, the formats are 2 and 1. If a file of the new copy is damaged and its database still opens, the player would else be asked, and "Without the lost files" would later overwrite the good copy too. The older copy is one whole state of its own, and every LeafPeek opens older data. A higher format never stands in. And a newest copy whose format is too new for this LeafPeek is never replaced, since only a newer one can say whether it is damaged.

### 9. When a save fails

- **The first reason is told,** whatever `abort` says afterwards.
- **In plain words,** when the browser refuses:

| The browser says | The player reads |
|---|---|
| `QuotaExceededError` | "there is no more room for this site: the disk is nearly full, or the browser allows no more" |
| a value or key that is too large | "a file is too large for this browser" |
| anything else | the browser's own words, or if it has none, "the browser gave no reason" and the error's name |

- **One copy that fails** does not stop saving, as today.
- **A browser that never answers** gives no reason, so none can be told. After 30 seconds the page says "the browser has not finished the last save", as today. That happened on a disk with less than 100 MB free, so a player with a full disk may read this and nothing of the room.

### 10. A nearly full disk

**On a disk that runs full Chromium can delete confirmed data by itself.** This was found in the trials. It is a matter of the browser and not of parts, so today's version most likely has it too; that was not tried.

A disk of 300 MB was filled with databases of 40 MB, in both places in turn:

| Run | What happened |
|---|---|
| 1 | One save got no answer. Afterwards nothing was left of either place |
| 2 | At 90 MB free one save got no answer. The three databases of the usual place were gone, those of the bucket stayed |
| 3, with the browser asked not to delete anything (`navigator.storage.persist()`, granted) | At 49 MB free the same as in run 2 |

- **Asking the browser to spare the data did not help,** so this change does not do it.
- **The second copy was still there in two of the three runs.** In run 1 both were gone, and why was not found out. Three runs do not say how often it helps.
- **What this change does:** less is written. When the browser refuses a save for want of room, the player is told so in plain words. When it gives no answer, the player reads only that the save has not ended.
- **What it does not promise:** that data outlive a full disk. That has an item of its own, `2026-12-30-the-browser-can-delete-leafpeek-s-data-when-the-disk-is-full-…`.

### 11. Rejected beside these

| Way | Why not |
|---|---|
| Checksums of parts in the list, in place of numbers in memory | They save no reading: a file that is written whole is read through once either way. They cost more beside it: a file that is only added to would be read through too, and the list, which each save writes, would have a checksum for each of up to 48,829 parts. And two different parts can have the same checksum, while comparing the bytes cannot be wrong in that way |
| The list names for each part the save that wrote it | It would only guard against a transaction that is not whole. 150 kills showed none |
| SQLite tells which pages it wrote | It needs a file layer of our own inside SQLite, for the plugin in Rust that is about to go |
| Files up to 1 MB stay whole | A session's file is only added to, and gains as well |

## Acceptance criteria

Numbers 1 to 8 are tests in Chromium in `tests/browser/`, unless they say otherwise. Times hold on the development Mac with nothing else running, and are looked at by hand; the tests check bytes and content. "Made-up database" is an SQLite file with made-up names that the test makes, whose pages do not repeat each other.

1. **Size.** A made-up database and a small settings file that together have exactly 200,000,000 bytes are saved in both copies, and a new reader gets the same bytes. With one byte more nothing is saved: the state is `full`, `why` says so, and what was kept stays. In Firefox and WebKit the same by hand, with one copy.
2. **What is written.** With a file of 110 MB of which 40 scattered pages change, one save puts exactly those 40 parts and the list into each copy. Counted at `IDBObjectStore.put`, with the memory behind each value (`value.buffer.byteLength`), which is no larger than the part.
3. **A shop.** With the made-up database of 110 MB and the 157 seconds of the recorded shop, at most 25 MB are handed to each copy (today 3,756). By hand, since the recording stays out of the repository.
4. **Time.** In number 3 a save into both copies takes at most 20 ms in the middle and 60 ms at 95 of 100 (today 501 and 542).
5. **Killed at any point.** 100 kills at moments left to chance, during saves of a file in parts. Beside them one kill at each of the moments in the table below, for which the page itself asks. Each time the last confirmed save or a later one is there. The test fails for certain with each of two planted faults: one part is left out; the list is written in a transaction of its own. In the second the planted code stops between the two transactions and asks for the kill there.
6. **Both copies.** Today's tests of two copies pass, with files in parts. A copy that is missing or empty when a visit begins is made whole by the next save. One that is deleted during a visit is not made anew, on purpose (`pair.ts`): the player may just be clearing the site's data. A copy that has refused a change of part X, a cut and a deletion, and then gets a save that changes only part Y, is afterwards the same as the other one.
7. **Two tabs.** A tab that asks for the player's part gets the first one's last save, with a file in parts. Without the lock nothing is written. In one test a tab of 0.4.0 saves, the new version takes over, changes a part and saves, and the old tab asks again: it says `newer`, and both copies stay as they were.
8. **No room.** This is about a browser that refuses, not about one that deletes or gives no answer (Design, 10). With the site's room limited by the browser's test interface, and with copies that refuse: the state before stays whole, the state is `failing`, and `why` is the sentence of Design, 9, with neither "abort" nor "QuotaExceededError" in it. When there is room again, the next save is made and holds everything.
9. **The reason** (Vitest). When the browser has ended the transaction by itself, its own error is told. What a call threw is told only when there is none. The reason: in Chromium 159 a call after that end throws only "The transaction has finished", and why it ended stands in the transaction's `error`. Each row of the table in Design, 9, has its case, with and without words of the browser's own. A save that gets no answer says after 30 seconds that it has not ended, and when it ends after all, the state is `on` again.
10. **0.4.0's data.** What 0.4.0 wrote as one value opens with the same bytes, with a file of 5 MB and with one of 130 MB. After one change it lies in parts and no longer as one value, in both copies, and no old value was read for that save. With the file of 5 MB the same holds after the browser ended when only one copy was changed, and after one copy refused its change: its next try is again a whole one. It holds with one copy alone, too. When the new copy of the first save after the update is damaged and the other one is still whole as 0.4.0 left it, that one is taken, nobody is asked, and the next save makes both alike (Vitest). 0.4.0's reader on the new data says `newer` and changes nothing.
11. **What has changed is never missed.** What the memory files name, put over the state of the last save, gives the whole folder: which files there are, their sizes and their bytes. This holds for 10,000 random writes, appends, cuts, renames and removals (Rust, with a set start for the random numbers). It also holds for each of these by itself: a cut at the end of a part, an emptied file, a cut that is grown again with the same bytes, a deletion, a file deleted and made again with the same bytes, a new name for a file and for its folder, a rename over a file. A write of the same bytes names nothing, though the file's time moves.
12. **After a fault.** The program breaks during an open shop. The next save holds all files, and a new reader gets them whole. The same when the program breaks while a save is under way. When it breaks between two pieces of a file that is to replace an old one, the old file is whole in the next program, and in both copies after the next save.
13. **Memory.** With a file of 136 MB the program has at most 750 MB after the start, and after 50 seconds of the recorded shop not more than 20 MB above that. By hand. In Rust: a file that grows 1,000 times by one page never asks for a piece of memory above 1 MB. In the tests of 1, 12 and 18 no piece of a file that is handed over is larger than 1 MB: into the program, out of it, or in one answer of the browser. Only the one value of 0.4.0 is.
14. **Opening.** A reader with 110 MB in two copies has its files at most 1.5 s after it holds the lock. By hand. The first save after the update, of a file of 110 MB that 0.4.0 kept, is measured too: its time, the pause of the reader, and the memory.
15. **A small player.** With files of at most 64 KB a save puts the same values as 0.4.0 did, but for the format's number.
16. **Only what was taken counts as saved.** A file changes while the browser writes the first copy, and again between the two copies. Both copies then have the state that was taken, and the next save brings the changes. The same with a cut at the end of a part and with a deletion (Vitest, with a store that waits until the test lets it go).
17. **A failed save loses nothing.** A file is cut at the end of a part and another one is deleted, the save fails, and the next try brings both. When the failed save did reach the disk, everything is written anew.
18. **The whole chain.** The real program, `Keeping` and `Pair` make 200 partial saves in Chromium: writes, appends, cuts, deletions, renames, a file that goes from large to small to large, and one replaced by a shorter one with the same beginning. After each save each copy is read by itself and is the same as the program's folder, byte by byte. No part is put that was not touched since the save before, but where a file gets another form or name. A planted fault in the boundary of `page_changed` fails it both ways: "newer or equal" puts too much, and one number too far loses a change. A fixed sequence makes sure of both: of two parts one has exactly the number of the last save, and then only the other one changes.
19. **Damage that shows late.** A file in parts whose last part has a wrong length, in both copies: the page names that file alone, the good ones are kept, and nothing is written before the player has decided. "Without the lost files" goes on with the good ones, and the next save takes the damaged one away. "Keep nothing" leaves the folder empty and the browser's data as they are.

**The moments of criterion 5.** Each row is killed before the first write, during it, between the two copies, and during the second write:

| What is being saved |
|---|
| a large file of 0.4.0 that goes from one value to parts |
| a file in parts that gets shorter, at the end of a part, and another one that is deleted |
| a copy that was behind and is written whole |

**What is compared** in 5, 6, 10, 16 and 17: in each copy by itself, every file with the state that belongs to the save named by that copy's list, with its length, and that a deleted file is absent. The parts are not asked for the number of that save, since a part that did not change rightly comes from an earlier one.

## Risks

- **A changed part that is not saved** would damage a database without a sound, in both copies. Three things guard against it. The numbers are kept in one place and set by comparing the bytes themselves (criterion 11). Only the state that was taken counts as saved (16, 17). And a copy gets changed parts alone only if it has the last confirmed save, in parts (6, 10). Criterion 18 tries all of them together.
- **Very many entries:** 200 MB are 48,829 parts. Opening is slower than today: 0.2 to 0.3 s for one copy of 110 MB. At the start each copy is read once to see whether it is whole. The better one was read once more, and opening 110 MB in two copies took 1.42 to 1.52 s, too near to the limit of criterion 14. So since 31 December 2026 the first copy's files go into LeafPeek's folder while it is looked at, and are taken out again when the second one is taken: 1.02 to 1.05 s. Reading both copies at the same time saves nothing, since each then takes twice as long. When the second copy is the better one, opening takes as long as before.
- **A damaged database after a kill was not seen with parts.** In 150 kills Chromium deleted nothing. In December it did so in 68 of 1,800. So the second copy did not have to prove itself in my trial. Criterion 6 has a damage done by hand for that.
- **A copy that is behind is written whole,** which takes 1.3 to 2.5 s at 110 MB. It happens after a kill between the two copies, and at most once a minute while one copy fails. For that time the worker holds all files in its own memory, as today.
- **Chromium's database tidies up later.** In a longer trial of 600 saves it wrote 365 MB, which is 0.6 MB for each save, where 40 saves gave 0.5. Longer than that was not tried.
- **The first save after the update on a computer with little memory** was not tried. It needs no more than a save of the same file today. If the browser refuses it, what was kept stays, and it is tried again.
- **Windows was not measured.**

## What was tried

The scripts lie outside the repository, in the scratch folder `store-parts` of that day.

- **Storage:** 40 saves with the pages that a recorded shop had really changed, joined for each second. Chromium 159, Firefox and WebKit as Playwright gives them out, without a window. Bytes are what the system counted for the browser's processes. Once each, so small differences mean nothing.
- **600 saves** at 110 MB, and 100 at 200 MB, in Chromium; 100 at 200 MB in WebKit. All were read back whole in size.
- **150 kills** of Chromium during 1,048 saves of 20 parts out of 5,000, in two copies. Each part carried the number of its save. None was mixed, and no confirmed save was missing.
- **Memory:** a scratch build that tells each piece above 20 MB, and a second one with files in pieces.
- **A small disk** of 300 MB as the browser's folder, three runs.
- **Other work ran on the Mac,** but the heavy runs took turns.
