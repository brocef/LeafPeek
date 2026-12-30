# Spec: LeafPeek in the browser saves only the changed parts of a large file

"Reader" below is LeafPeek's program with the worker that runs it in a page. A "part" is a piece of a file of 4,096 bytes. All numbers were made on 30 December 2026, on the development Mac, with made-up data. "What was tried", at the end, says how.

## Capability changes

- **Changed:** `leafpeek.capabilities/apps/reader-in-browser`: up to 200 MB are kept, and a failed save says why in plain words.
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

## Goals

1. Files are saved up to LeafPeek's own limit of 200 MB, in Chromium, Firefox and WebKit.
2. A save writes what has changed, and no more than a little beside it.
3. The promise of today stays: whenever the browser is killed, the last confirmed save is there, whole.
4. A failed save says why, in plain words.
5. Files in LeafPeek's own memory take their size once. The program's memory stays level while a shop is open.
6. The plugin kit's files and database use this way without a second one being built.

## Non-goals

- **What is given up first when there is too much.** Step 5b of the kit's plan holds back a single store. Here the limit of 200 MB for all files together stays as it is.
- **SQLite's own share of the memory,** which is four of the ten with the holes from the opening. It goes into the plugin's worker with the item "The plugin kit has a database". This spec only tells that item what was found (Design, 7).
- **Fewer writes by the Market Analyzer.** It is being written anew.
- **Handing over only changed pages from a plugin.** See Design, 6.
- **`leafpeek run` on the computer.** SQLite writes there itself.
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
- **A shorter file** loses the parts behind its end, in the same transaction.
- **Whole** means: the parts are numbered from 0 without a gap, each has the length that the listed size asks for, and there is none more. Anything else counts as a damaged file, as today.

### 4. How it is known what has changed

**The files in LeafPeek's memory keep that themselves** (`rust/files/src/memory.rs`). Each part has the number of the change that last gave it other bytes. The numbers count up through the whole folder.

- **A write compares** the new bytes with the old ones, part by part, and takes over only those that differ. So a program that writes a whole file again, as the Market Analyzer does, costs only its real changes.
- **There is one place for this.** Every way to change a file goes through it: write, append, rename, take back. A rename over another file compares too.
- **The reader remembers the highest number at the last confirmed save,** and asks for the parts above it. A failed save leaves the number as it was, so the next one contains it all.
- **This replaces today's comparison by size and time** (`keeping.ts:284`), with its special case for two changes in one millisecond.
- **After a fault of the program** a new program takes the files over and its numbers begin again. The folder then says so, and all files count as changed. That is one large save for each fault.

Comparing 136 MB in the program takes no longer than copying it did: the middle look took 15.9 ms against 15.6, and 95 of 100 took at most 40 ms against 39. The comparison has to look at many bytes at once; one by one it took up to 98 ms.

### 5. Memory

- **Files lie in pieces of 64 KB** and not in one. A file that grows gets one more piece. Nothing is moved, and no hole is left.
- **Kept files come in and go out piece by piece,** at most 1 MB at a time. So the room for them never has the file's size, and the worker holds no second copy of a file while it opens or saves.

A trial with both had 686 MB after the start, in place of 821, and still 686 after 50 seconds with a shop open, in place of 1,364. What is left is one file, SQLite's two, and holes of two from opening the database.

**So five of the ten belong here,** because the same lines are rewritten anyway. One is the file itself, and four are SQLite's.

### 6. How it fits the plugin kit

**This item comes first, then the kit's steps 5a and 5b.** They change the same lines, and would otherwise be built on the old way and changed again.

| Step of the kit's plan | What it uses from here |
|---|---|
| 5a, a plugin's files | A file that a plugin hands over is taken in piece by piece, with the function that takes kept files back. The comparison happens there. The kit needs to know nothing of parts |
| 5b, room | To hold back one store means to leave out its parts and to list the size that was kept last. The list and the save know files one by one, as today |
| 5c | nothing |
| The kit's database | It hands over the whole file at most every 5 seconds, as planned |

**A plugin goes on handing over whole files.** That costs 16 ms for 100 MB, measured by the kit's spec, and the comparison about as much as a copy. If the kit's trial shows that this is too slow, the kit can hand over changed pages later. The way from the reader to the disk stays the same then.

**One sentence of the kit's spec changes:** `KEPT_FORMAT` becomes 2 and does not stay 1.

### 7. For the item on the kit's database

- SQLite asks for twice the file's size when a database opened from bytes first grows.
- Opening from one piece of bytes leaves holes of twice the file.

A store of SQLite's pages in pieces would avoid both. Whether the kit does so is for that item.

### 8. Older and newer versions

- **0.4.0's data open** without a step of their own. Nothing is moved until a file changes. The first save after that writes the large file once whole, in parts: 1.3 to 2.5 s for 110 MB, during which the reader goes on but for some 0.13 s.
- **`KEPT_FORMAT` becomes 2,** since an older LeafPeek would take a file in parts for a damaged one. It then says "newer", as it does today, and changes nothing.
- **An older page can still count and delete** what is kept: the names of the databases and the sizes in the list stay.
- **Two copies of different format:** a tab with 0.4.0 can have saved one after this version did. That case is as today: the higher count wins, and a format that is too new is not opened.

### 9. When a save fails

- **The first reason is told,** whatever `abort` says afterwards.
- **In plain words:**

| The browser says | The player reads |
|---|---|
| `QuotaExceededError` | "there is no more room for this site: the disk is nearly full, or the browser allows no more" |
| a value or key that is too large | "a file is too large for this browser" |
| anything else | the browser's own words, or if it has none, "the browser gave no reason" and the error's name |

- **One copy that fails** does not stop saving, as today.
- **A browser that never answers** is told after 30 seconds, as today. That happened on a disk with less than 100 MB free.

### 10. A nearly full disk

**On a disk that runs full Chromium can delete confirmed data by itself.** This was found in the trials. It is a matter of the browser and not of parts, so today's version most likely has it too; that was not tried.

A disk of 300 MB was filled with databases of 40 MB, in both places in turn:

| Run | What happened |
|---|---|
| 1 | One save got no answer. Afterwards nothing was left of either place |
| 2 | At 90 MB free one save got no answer. The three databases of the usual place were gone, those of the bucket stayed |
| 3, with the browser asked not to delete anything (`navigator.storage.persist()`, granted) | At 49 MB free the same as in run 2 |

- **Asking the browser to spare the data did not help,** so this change does not do it.
- **The second copy helps in most cases,** as after a kill. In run 1 it did not. Why was not found out.
- **What this change does:** the player is told in plain words that there is no room, and less is written, so the disk fills more slowly.
- **What it does not promise:** that data outlive a full disk. That needs a look of its own, and I propose a separate item.

### 11. Rejected beside these

| Way | Why not |
|---|---|
| Checksums of parts in the list, in place of numbers in memory | All 110 MB would have to be read for each save |
| The list names for each part the save that wrote it | It would only guard against a transaction that is not whole. 150 kills showed none |
| SQLite tells which pages it wrote | It needs a file layer of our own inside SQLite, for the plugin in Rust that is about to go |
| Files up to 1 MB stay whole | A session's file is only added to, and gains as well |

## Acceptance criteria

Numbers 1 to 8 are tests in Chromium in `tests/browser/`, unless they say otherwise. Times hold on the development Mac with nothing else running, and are looked at by hand; the tests check bytes and content. "Made-up database" is an SQLite file with made-up names that the test makes, whose pages do not repeat each other.

1. **Size.** A made-up database of 195 MB beside a small settings file is saved in both copies, and a new reader gets the same bytes. In Firefox and WebKit the same by hand, with one copy.
2. **What is written.** With a file of 110 MB of which 40 scattered pages change, one save puts exactly those 40 parts and the list into each copy. Counted at `IDBObjectStore.put`.
3. **A shop.** With the made-up database of 110 MB and the 157 seconds of the recorded shop, at most 25 MB are handed to each copy (today 3,756). By hand, since the recording stays out of the repository.
4. **Time.** In number 3 a save into both copies takes at most 20 ms in the middle and 60 ms at 95 of 100 (today 501 and 542).
5. **Killed at any point.** 100 kills during saves of a file in parts, among them kills while a file goes from whole to parts, while it shrinks, and while a copy that was behind is written whole. Each time the last confirmed save or a later one is there: every part is of the save that the list names. The test fails when a planted fault leaves out one part, or writes the list in a transaction of its own.
6. **Both copies.** Today's tests of two copies pass, with files in parts. When one copy is deleted by the browser, the next save makes it whole from the other.
7. **Two tabs.** A tab that asks for the player's part gets the first one's last save, with a file in parts. Without the lock nothing is written.
8. **No room.** This is about a browser that refuses, not about one that deletes (Design, 10). With the site's room limited by the browser's test interface, and with copies that refuse: the state before stays whole, the state is `failing`, and `why` is the sentence of Design, 9, with neither "abort" nor "QuotaExceededError" in it. When there is room again, the next save is made and holds everything.
9. **The reason.** A put that throws after the browser has ended the transaction tells the put's reason (Vitest).
10. **0.4.0's data.** What 0.4.0 wrote, with a file of 5 MB as one value, opens with the same bytes. After one change it lies in parts and no longer as one value. 0.4.0's reader on the new data says `newer` and changes nothing.
11. **What has changed is never missed.** For 10,000 random writes, appends, cuts, renames and removals, the parts that the memory files name, put over the state of the last save, give the file's bytes (Rust, with a set start for the random numbers). A write of the same bytes names none.
12. **After a fault.** The program breaks during an open shop. The next save holds all files, and a new reader gets them whole.
13. **Memory.** With a file of 136 MB the program has at most 750 MB after the start, and after 50 seconds of the recorded shop not more than 20 MB above that. By hand. In Rust: a file that grows 1,000 times by one page never asks for a piece of memory above 1 MB.
14. **Opening.** A reader with 110 MB in two copies has its files at most 1.5 s after it holds the lock.
15. **A small player.** With files of at most 64 KB a save puts the same values as 0.4.0 did, but for the format's number.

## Risks

- **A changed part that is not saved** would damage a database without a sound, in both copies. That is why the numbers are kept in one place, are set by comparing the bytes themselves, and have criterion 11.
- **Very many entries:** 200 MB are 48,829 parts. Opening is slower than today: 0.2 to 0.3 s for one copy of 110 MB. At the start each copy is read once to see whether it is whole, and the better one once more.
- **A damaged database after a kill was not seen with parts.** In 150 kills Chromium deleted nothing. In December it did so in 68 of 1,800. So the second copy did not have to prove itself in my trial; criterion 5 and 6 together do that.
- **A copy that is behind is written whole,** which takes 1.3 to 2.5 s at 110 MB. It happens after a kill between the two copies, and at most once a minute while one copy fails.
- **Chromium's database tidies up later.** In a longer trial of 600 saves it wrote 365 MB, which is 0.6 MB for each save, where 40 saves gave 0.5. Longer than that was not tried.
- **Windows was not measured.**

## What was tried

The scripts lie outside the repository, in the scratch folder `store-parts` of that day.

- **Storage:** 40 saves with the pages that a recorded shop had really changed, joined for each second. Chromium 159, Firefox and WebKit as Playwright gives them out, without a window. Bytes are what the system counted for the browser's processes. Once each, so small differences mean nothing.
- **600 saves** at 110 MB, and 100 at 200 MB, in Chromium; 100 at 200 MB in WebKit. All were read back whole in size.
- **150 kills** of Chromium during 1,048 saves of 20 parts out of 5,000, in two copies. Each part carried the number of its save. None was mixed, and no confirmed save was missing.
- **Memory:** a scratch build that tells each piece above 20 MB, and a second one with files in pieces.
- **A small disk** of 300 MB as the browser's folder, three runs.
- **Other work ran on the Mac,** but the heavy runs took turns.
