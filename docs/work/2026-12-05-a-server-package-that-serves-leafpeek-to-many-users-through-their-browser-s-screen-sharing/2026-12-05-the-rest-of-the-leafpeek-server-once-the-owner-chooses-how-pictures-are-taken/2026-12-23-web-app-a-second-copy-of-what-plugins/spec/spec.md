# Spec: a second copy of what plugins keep

Written on 2026-12-23. "The saving" is `2026-12-22-plugins-data-saved-in-the-browser-one`. **Tried** means: tried for this spec, outside the repository, in Playwright's Chromium without a window (build 1255, and where it says so also 1187), on the owner's Mac.

**What the review changed** (2026-12-23, by team-lead and Codex)

| Section | Change |
|---|---|
| Goals | 1 holds while both copies work. 2 has an exception |
| 1 | The kills in a table of their own. Clearing the site's data was tried again, over the browser's debugging port |
| 2 | The condition for lists without a count. The bucket that must be held has a test |
| 3 | What holds with one working copy, and what `finish()` waits for |
| 4 | A question that the browser never answers. After the review of the code: a browser that refuses buckets, and a second copy that was ahead and is silent |
| 5 | `keptParts()` and `deleteKept(part)` in full. Later the same day they were built here too, as the version with one copy had gone online |

## Capability changes

`official-web-app/kept-between-visits` changes: its gap "When the browser crashes in the middle of a save, it can lose everything" goes. No capability is new, and no taxonomy changes.

## Problem

- **What the reader keeps is one IndexedDB database** (`web/library/src/reader/store.ts`, `opened`). All databases of a site lie in the same files.
- **A kill in the middle of a write can damage them.** Chromium finds that at its next start and deletes all of the site's databases: 14 times in 307 kills (the request).
- **The player then loses everything,** not only the last seconds.

## Goals

1. While both copies work, a killed or crashed browser never costs a save that was confirmed (`savedAt`). With one working copy it can, as with the saving alone.
2. Data that were deleted do not come back out of the second copy. **The one exception:** somebody deletes one of the two databases by hand, between two visits, or during one when the browser is killed before the reader has deleted the other.
3. A browser that has no second storage works as it does today.

## Non-goals

| Left out | Where it belongs |
|---|---|
| The pages and buttons that delete the data | `2026-12-20-server-part-8-kept-between-visits`. What they call is in section 5 |
| Older saves to go back to | nowhere yet. Both copies hold the newest save |
| A copy outside this browser | the saving's children 10, 11 and 29 |
| A second copy in Firefox and Safari | nowhere. LeafPeek reads the game in Chrome and Edge |

## Design

### 1. What was tried

| Question | Result |
|---|---|
| Does a storage bucket have files of its own? | Yes: the browser never deleted both copies, and the other was whole each time (the kills are below) |
| Is it there in a worker? | Yes, in Chromium 159, and in Edge 159 on Windows (tried by the session there). caniuse lists neither Firefox nor Safari |
| Does clearing the site's data take it? | Yes. `Storage.clearDataForOrigin` over the debugging port, in a new, empty profile: with `indexeddb` it empties the usual storage and the bucket, and with `all` it takes the bucket itself too. The header `Clear-Site-Data: "storage"` takes both as well. Only the click in the browser's settings page was not tried |
| Does `deleteDatabase` in one leave the other? | Yes |
| When is the page's mark in `localStorage` on the disk? | About 5 seconds after it was set. A browser killed 4.5 seconds after had lost it 3 of 3 times, and 6 seconds after never. A strict save beside it was there each time |
| Does a damage always take all databases of a storage? | Today yes. Chromium 159 also has a way to keep each database in a SQLite file of its own (`IdbSqliteBackingStore`, `IdbSqliteOnDiskRollout`), which is off. Turned on, with the first copy's file damaged by hand: the first copy was gone and the small database of section 5 was still there, 2 of 2 times |
| Can an opening stay without an answer? | Yes: when a deletion waits for an open connection, Chromium answered no opening in 15 seconds |
| The private file system (OPFS) instead? | Works too. Not taken: it needs a file format of ours, and a file that is open while the site's data are cleared goes on taking writes without an error |

**The kills,** all with Chromium 159 without a window on the owner's Mac, during saves of 6 MB without a pause

| What was written in turn | Kills | First copy deleted | Second one deleted | Both |
|---|---|---|---|---|
| Database, then bucket (trial) | 600 | 3 | 6 | 0 |
| Database, then a private file (trial) | 400 | 6 | 0 | 0 |
| A private file, then the database (trial) | 300 | 0 | 2 | 0 |
| **The finished code,** before the time limit of section 4 | 900 | 17 | 12 | 0 |
| **The finished code,** with it and the mends of the code's review | 900 | 19 | 20 | 0 |
| **The finished code,** with the page's mark gone each time | 1,800 | 55 | 43 | 0 |

**Edge 159 on Windows** lost no database in 360 kills of the saving's own test, with one copy (tried by the session there). So the fault was seen with Chromium on the Mac only.

**A trap:** when a page keeps only `bucket.indexedDB` and not the bucket itself, a save never settles after about 60 MB (Chromium 140 and 159, each time). The likely reason is that the browser tidies the bucket's object away. With it held, 999 saves of 6 MB went through, three times. `held` in `store.ts` does that, and a test makes 30 such saves.

**In Edge `bucket.durability()` is missing,** so nothing calls it. The option `durability: "strict"` of `open` is taken there.

### 2. The two copies

- **The first** is the ordinary database, as today. **The second** is a database of the same name in the bucket `leafpeek-second`, which holds the second copies of all parts.
- **A new file `pair.ts`** makes one store of the two, behind the interface `Store`. `store.ts` says where the copies lie, and `keeping.ts` hardly changes.
- **Each list gets `count`:** one more than the highest that either copy had. The computer's clock can be set back, so `savedAt` cannot say which copy is newer. A list without a count, as the saving wrote it so far, counts as 0.
- **The version with one copy is online** since the evening of 2026-12-23, so its lists without a count are the usual case at the first start after the update. They are taken over whole, and the first save writes the second copy before anything else.
- **A tab can still have that version and save later,** after this one did. So when one of two lists has no count, the time of the save decides, and a damaged one of them is not replaced by the other without the player's answer. Only a clock that was set back in between can mislead that.

### 3. Saving

- **One copy after the other,** never both at once: the second write begins when the first is confirmed.
- **A save counts as done when both have it,** or when one has it and the other has failed.
  *This departs from the task, which wanted it done with the first copy.* Tried: in 2 of 300 kills the browser deleted the very copy that had just confirmed, and the other one was a save behind. That breaks goal 1.
- **With one working copy** a confirmed save can be lost, as with the saving alone. The player is not told; the reader's log says it.
- **`finish()` waits for both too,** since a page that leaves says that all is safe. A write that never settles has no time limit, as no other write may begin beside it. So `finish()` stays open, and after 10 seconds the page asks: "Leave without saving" ends the reader (the saving's spec, section 8).
- **A copy that is behind is written first, and whole.** It is behind when it was empty, damaged or older at the start, or when its last write failed. So the copy that is being written is never the only whole one.
- **It is brought up at the first look after the start,** also when no file has changed. After a failure it is tried again after a minute, and the other copy goes on alone meanwhile. The reader's log says so once.
  A reader that ends within that minute leaves it behind, and the next start brings it up *(added while building)*.

### 4. The start

| What lies there | What is taken |
|---|---|
| Two whole copies | the one with the higher count, and with the same count the first |
| The newer one is damaged, the other is whole and one save behind | the other one. The last save is lost, as with a kill a moment earlier |
| The newer one is damaged, the other is older than that | the newer one, and the player is asked, as today: who knows how old the other is |
| One is empty or not there | the other one |
| Both are damaged | the newer one, and the player is asked |
| Both are empty | begins empty |
| The second does not open or answer, the first holds something | the first. If the second was ahead by some saves, those are lost: the first one's count jumps ahead by a million, so what the player saw last wins at the next start |
| The second does not open or answer, the first is empty | nothing (`off`), since the second may hold everything. But when a look says that no second one is there, as in a browser that refuses buckets, it begins empty with the first alone |
| The first does not open or answer | nothing (`off`), since it may be the newer one |

- **Whole** means that every listed file is there with its size, and no other. Both copies are read for that.
- **Nothing is written at the start.** So with a newer format, or before the player has answered, nothing changes, as today.
- **No `navigator.storageBuckets`:** only the first copy, as today, with the time limit below.

**When the two differ by a save,** the newer whole one is taken. The other one is brought up to it in the first save, before that one counts as done.

**A question that the browser never answers**

- **Each question has 10 seconds:** the opening, the list, the paths. One file has 30, as it can be large. After that the copy counts as one that cannot be opened, and it is not asked again.
- **The second one's silence costs the player 10 seconds, once,** or 30 at a file, and it goes on with the first. **The first one's gives `off`,** though the second may be whole: the first may be the newer one.
- **An answer that comes late is not used,** and its connection is closed.
- **It is the same while a lost store is looked for,** and with one copy alone.
- **Not known:** whether Edge is silent about a damaged database at every start. Then a damaged first copy would give `off` each time. The test that damages each copy by hand shows it, once it runs on the Windows PC.

### 5. Deleted or damaged?

**When one copy is gone at the start, that counts as damage,** and the other one is taken. It cannot be told apart then, and it need not be:

| How data are deleted | Why they do not come back |
|---|---|
| The player clears the site's data | The browser takes both |
| `deleteKept(part)`, which the site's buttons call | It takes both, as below |
| Something deletes one database while LeafPeek runs (`versionchange`) | The reader deletes the other one too, and keeps nothing from then on |
| The browser clears the data while LeafPeek runs | The connections close. A copy that is gone is never made anew during a visit |
| Somebody deletes one database by hand in the developer tools, while LeafPeek does not run | **They do come back,** since the page's mark is still there. The tools' "Clear site data" takes both |

**`keptParts()` and `deleteKept(part)`** (in `store.ts`; only `storages()` there knows where copies lie)

- **The names:** the database is `leafpeek:<part>` in both storages. The bucket is `leafpeek-second`, one for all parts.
- **`keptParts()`** asks each storage for its own databases, since `indexedDB.databases()` does not list a bucket's. Each part comes once, and its bytes are those of the newer copy, not of both.
- **`deleteKept(part)`** does this:
  1. It looks for both copies, without making any, and reads their counts.
  2. It saves an empty list into each, with a count a million above both. When one did not say its count, the jump is 2^40, about a million times as far: the silent copy can be ahead by many jumps of a million (section 4).
  3. When both have confirmed that, it deletes both databases. It never deletes the bucket, where other parts lie.
  4. It is done when both are gone, and fails when the browser refuses one.
- **A copy that cannot take the empty list,** or gives no answer for 10 seconds, is deleted all the same, and before the other one. Until it is gone the other one keeps its empty list, which is the newer one. So nothing comes back, also when the browser refuses to delete it.
- **The deleting itself has no time limit.** It waits for a tab that holds on, and the page tells the player after 10 seconds, as before.

**A reader may still run** while `deleteKept` does this, in this tab or another: it needs no lock.

- The deletion lets such a reader know (`versionchange`). It ends its save, lets both copies go, asks for the other one's deletion too, and writes nothing more.
- Between the empty lists and that moment, a few milliseconds, it can save over an empty list. The deletion that follows takes that away as well. Only if the browser is killed in that very moment is something left: some files with a list that does not fit them, about which the player is asked. The player was not told by then that the data are gone.

**A page of the version with one copy** can stay open for long, and its button deletes only the first copy and then the page's mark in `localStorage`. The reader deletes the second copy at its next start, and begins with nothing, when all four hold:

1. The page says that its mark is gone (`marked`, a new option beside `keep`: a function). **The reader asks only when the other three hold.** Loading Python takes seconds, in which the old page can delete, so an answer from the beginning would be too old. No answer within 3 seconds, a page without a mark, and one that cannot read `localStorage` all count as "nobody can say".
2. The first copy is empty or not there.
3. The second one holds something.
4. **The first storage remembers** that the first copy held something: a small, empty database `leafpeek-had:<part>` beside it, made after the first save into the first copy.

- **Why the fourth:** the mark is on the disk only 5 seconds after it was set, also when it is set before the first save. So a crash in the first visit can lose the mark and damage the first copy at once, and the only whole copy would be deleted. When Chromium finds damage it deletes all databases of the storage, the small one too. A page that deletes takes only `leafpeek:<part>`.
- **Why the first:** in the browser's coming way to keep databases (section 1), a damage can take the first copy and leave the small database. Without the page's word the only whole copy would be deleted. What stays then: a crash in the first 5 seconds after the mark was set, which loses the mark and damages the first copy alone.
- **When one is missing** the second copy is taken, as with a damage. If the browser refuses the deletion, nothing is kept (`off`), and the next start tries again.
- **A small database that is left over** would later make a damage look like a deletion. So `deleteKept` takes it away, and goes on if the browser refuses that. A reader that finds neither copy takes it away at its start.
- **The order in `deleteKept`** after the empty saves, each step only once the one before is done:
  1. The second copy, if it did not take the empty save. Until it is gone, the small database may be all that tells of a deletion by an old page. If the browser refuses, the rest is not done, and the next start can end the deletion.
  2. The small database.
  3. The first copy, if it did not take the empty save. The small database must not outlive it.
  4. The copies that hold the empty save.
- A reader that deletes the second copy takes the small database away last, so that a deletion that broke off is told at the next start. `keptParts` does not count it.

**Known, and not mended:**

- After a damage, a return of the site to the version with one copy (5926d27a) and forward again: the small first copy without a count wins by its time over the whole second one. The operators' guide says not to go back behind the version with two copies.
- The first copy refused saves for a while, and an old tab then saves into it: the later time wins, over what only the second one has.
- `keptParts()` compares only the counts. After a later save by an old tab it gives the size of the second copy, though the reader takes the first one by its time.
- An old page that is closed between its deletion and the taking of its mark, before it told the player that it was done: the data come back.

### 6. The cost (tried; the middle of 5 to 21 saves, two rounds)

| Files together | One copy | Both | Of that, reading stands still | Reading all at the start: one, both |
|---|---|---|---|---|
| 55 KB | 0.7 to 0.9 ms | 1.4 to 1.7 ms | 0.1 ms | 0.5, 1 ms |
| 1.2 MB | 0.5 to 0.8 ms | 1.0 to 1.4 ms | 0.2 to 0.3 ms | 0.7, 1.3 ms |
| 24 MB | 7 to 9 ms | 14 to 15 ms | 8 to 9 ms | 6, 12 ms |
| 190 MB | 33 to 52 ms | 69 to 83 ms | 58 to 71 ms, in two parts | 39 to 51, 79 to 103 ms |

The room on the disk doubles too: 400 MB at the limit. The pause after a save is ten times its length, so it doubles as well. These times are shorter than the saving's own; the files here are of one repeated byte, and the Mac was less busy.

## Acceptance criteria

"Browser" is Chromium without a window, and a kill is SIGKILL.

1. 100 kills at random moments of saves without a pause *("random" added while building: right after a save hardly any kill does damage)*: each time what is loaded is one whole save, not older than the last confirmed one. The test says how often the browser deleted a copy. Another test damages each copy by hand *(added while building)*, since 100 kills can go by without a damage. In all of them the page's mark counts as gone, so they also show that the browser takes the small database of section 5 with a damaged copy.
2. The two writes never overlap, and `savedAt` changes only after the second one, or after its failure.
3. Each row of section 4's first table has a test. So has "a copy that is behind is written first, and whole".
4. When the second copy refuses every save, the state stays `on`, the first copy has each save, and the second is tried again after a minute.
5. A database deleted while the reader runs: the other copy is gone too, the state is `off`, and the next reader begins empty.
6. Without `navigator.storageBuckets` there is one copy, and it works as before.
7. With a newer format or a damaged file, neither copy changes before the player's answer.
8. A question of the second copy that is never answered costs 10 seconds once (30 for a file), and one of the first ends in a failure after that time. A store that comes late is closed, and nothing is written into it.
9. What the version with one copy kept is taken over whole and gets its second copy. What it saves after that, from a tab that is still open, wins.
10. After `deleteKept` neither storage has the part, also while a reader saves without a pause. At no moment in between would the next start find anything but an empty save.
11. When a page of the version with one copy has deleted, the next start finds nothing, and the second storage holds nothing, also when it deleted while the new page's reader was still loading. With any one of the four conditions missing, the second copy is taken. No small database is left after a deletion that broke off, or where neither copy holds anything.
12. `npm test` in both places, the site's `share.test.ts`, `test_kept_in_browser.py`, `check-rules` and `tcw validate` pass.

## Risks

| Risk | What is done |
|---|---|
| **The browser tidies the first copy's files while the second is written,** and a kill then damages both | Nothing. It is not in our hands. It did not happen in 600 kills of the trial, nor in 3,600 of the finished code, in which one copy was deleted 166 times |
| **Writing twice wears the disk twice** | Only heavy players after months, as the saving's spec says of a single copy |
| **A write that never settles stops the saving,** and there are now two that could | The page says so after 30 seconds, as today, and asks when the player leaves (section 3). The one known cause is the trap above, and a test saves more than 60 MB |
| **A power cut** | Not tried. Both copies ask for `strict` |
| **Edge** | Its buckets were tried on the Windows PC, but no kill in the middle of a write into both copies, no full disk and no private window. The tests run there before the merge |
