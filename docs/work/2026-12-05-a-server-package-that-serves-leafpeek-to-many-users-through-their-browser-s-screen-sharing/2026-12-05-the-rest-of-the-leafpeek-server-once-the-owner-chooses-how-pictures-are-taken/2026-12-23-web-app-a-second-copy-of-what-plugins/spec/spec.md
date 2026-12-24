# Spec: a second copy of what plugins keep

Written on 2026-12-23. "The saving" is `2026-12-22-plugins-data-saved-in-the-browser-one`. **Tried** means: tried for this spec, outside the repository, in Playwright's Chromium without a window (build 1255, and where it says so also 1187), on the owner's Mac.

## Capability changes

`official-web-app/kept-between-visits` changes: its gap "When the browser crashes in the middle of a save, it can lose everything" goes. No capability is new, and no taxonomy changes.

## Problem

- **What the reader keeps is one IndexedDB database** (`web/library/src/reader/store.ts`, `opened`). All databases of a site lie in the same files.
- **A kill in the middle of a write can damage them.** Chromium finds that at its next start and deletes all of the site's databases: 14 times in 307 kills (the request).
- **The player then loses everything,** not only the last seconds.

## Goals

1. A killed or crashed browser never costs a save that was confirmed (`savedAt`).
2. Data that were deleted do not come back out of the second copy.
3. A browser that has no second storage works as it does today.

## Non-goals

| Left out | Where it belongs |
|---|---|
| Deleting the data by a button (`keptParts()`, `deleteKept(part)`) | `2026-12-20-server-part-8-kept-between-visits`. Section 5 says what it must do |
| Older saves to go back to | nowhere yet. Both copies hold the newest save |
| A copy outside this browser | the saving's children 10, 11 and 29 |
| A second copy in Firefox and Safari | nowhere. LeafPeek reads the game in Chrome and Edge |

## Design

### 1. What was tried

| Question | Result |
|---|---|
| Does a storage bucket have files of its own? | Yes. In 600 kills during saves of 6 MB, into the ordinary database and a bucket in turn, the browser deleted one of them 9 times: the bucket 6 times, the database 3 times. Never both, and the other was whole each time |
| Is it there in a worker? | Yes, in Chromium. caniuse lists Edge from version 122, and neither Firefox nor Safari. Edge itself was not tried |
| Does clearing the site's data take it? | Yes, with the header `Clear-Site-Data: "storage"`. The browser's own settings page was not tried |
| Does `deleteDatabase` in one leave the other? | Yes |
| The private file system (OPFS) instead? | Works too: 700 kills, 8 databases deleted, the files whole each time. Not taken: it needs a file format of ours, and a file that is open while the site's data are cleared goes on taking writes without an error |

**A trap:** when a page keeps only `bucket.indexedDB` and not the bucket itself, a save never settles after about 60 MB (Chromium 140 and 159, each time). The likely reason is that the browser tidies the bucket's object away. With it held, 999 saves of 6 MB went through, three times.

### 2. The two copies

- **The first** is the ordinary database, as today. **The second** is a database of the same name in the bucket `leafpeek-second`, which holds the second copies of all parts.
- **A new file `pair.ts`** makes one store of the two, behind the interface `Store`. `store.ts` says where the copies lie, and `keeping.ts` hardly changes.
- **Each list gets `count`:** one more than the highest that either copy had. The computer's clock can be set back, so `savedAt` cannot say which copy is newer. A list without a count, as the saving wrote it so far, counts as 0.

### 3. Saving

- **One copy after the other,** never both at once: the second write begins when the first is confirmed.
- **A save counts as done when both have it,** or when one has it and the other has failed.
  *This departs from the task, which wanted it done with the first copy.* Tried: in 2 of 300 kills the browser deleted the very copy that had just confirmed, and the other one was a save behind. That breaks goal 1.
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

- **Whole** means that every listed file is there with its size, and no other. Both copies are read for that.
- **Nothing is written at the start.** So with a newer format, or before the player has answered, nothing changes, as today.
- **The second cannot be opened:** it goes on with the first if that holds something. If the first is empty, nothing is kept (`off`, "Reload the page to try again"), since the second may hold everything. If the first cannot be opened, it is `off` too.
- **No `navigator.storageBuckets`:** only the first copy, as today.

### 5. Deleted or damaged?

**When one copy is gone at the start, that counts as damage,** and the other one is taken. It cannot be told apart then, and it need not be:

| How data are deleted | Why they do not come back |
|---|---|
| The player clears the site's data | The browser takes both |
| `deleteKept(part)`, to be built | It must take both, as below |
| Something deletes one database while LeafPeek runs (`versionchange`) | The reader deletes the other one too, and keeps nothing from then on |
| The browser clears the data while LeafPeek runs | The connections close. A copy that is gone is never made anew during a visit |
| Somebody deletes one database by hand in the developer tools, while LeafPeek does not run | **They do come back.** Nothing tells this from a damage. The tools' "Clear site data" takes both |

**What `keptParts()` and `deleteKept(part)` must do**

1. `keptParts()` gives the names that are in either storage.
2. `deleteKept(part)` runs only when no reader has the part (`hold.ts`).
3. It first saves an empty list into each copy, with a count above both, and then deletes both databases. If the browser is killed in between, whatever is left is newest and empty.
4. It deletes the database in the bucket, never the bucket: the other parts lie there too.
5. It is done only when both are gone.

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

1. 100 kills at random moments of saves without a pause *("random" added while building: right after a save hardly any kill does damage)*: each time what is loaded is one whole save, not older than the last confirmed one. The test says how often the browser deleted a copy. Another test damages each copy by hand *(added while building)*, since 100 kills can go by without a damage.
2. The two writes never overlap, and `savedAt` changes only after the second one, or after its failure.
3. Each row of section 4's first table has a test. So has "a copy that is behind is written first, and whole".
4. When the second copy refuses every save, the state stays `on`, the first copy has each save, and the second is tried again after a minute.
5. A database deleted while the reader runs: the other copy is gone too, the state is `off`, and the next reader begins empty.
6. Without `navigator.storageBuckets` the saving's tests pass as before.
7. With a newer format or a damaged file, neither copy changes before the player's answer.
8. `npm test` in both places, the site's `share.test.ts`, `test_kept_in_browser.py`, `check-rules` and `tcw validate` pass.

## Risks

| Risk | What is done |
|---|---|
| **The browser tidies the first copy's files while the second is written,** and a kill then damages both | Nothing. It is not in our hands. It did not happen in 600 kills of the trial, nor in 900 of the finished code, in which one copy was deleted 29 times |
| **Writing twice wears the disk twice** | Only heavy players after months, as the saving's spec says of a single copy |
| **A write that never settles stops the saving,** and there are now two that could | The page says so after 30 seconds, as today. The one known cause is the trap above, and a test saves more than 60 MB |
| **A power cut** | Not tried. Both copies ask for `strict` |
| **Edge** | Not tried by this item on the Mac. The kill test runs on the Windows PC before the merge |
