# Spec: what plugins keep, saved in the browser

Written on 2026-12-23. Child 9 of the official web app; "the parent" is `../../spec/spec.md`, "child 31" is `../2026-12-23-web-app-two-tabs-slow-computers-and-a/`, "Share the game" is child 7.
The reader is the branch `browser-reader` at `576c4538`. **Tried** means: tried for this spec, outside the repository, in Playwright's Chromium (build 1255) without a window, on a busy Mac.

**What was built differently** (2026-12-23; the sections below are as they were accepted)

| Section | Here | Built | Why |
|---|---|---|---|
| 2 | The pause is ten times the last save's length | The same, but 30 seconds at most. A save that has not ended after 30 seconds counts as `failing` | A computer that slept in the middle of a save would have saved nothing more for hours |
| 3 | A changed setting is lost for at most 2 seconds and one save | So it is on a computer with time to spare. On a busy one it was 4 to 7 seconds, and it can be 30 | The end of a save is heard only between two steps of LeafPeek, so a long step makes the save seem long, and the pause is ten times that. Not mended here |
| 6 | Nothing on data that are deleted while LeafPeek runs | State `off`, and nothing is written back | The player may have cleared the site's data on purpose |
| 6 | Nothing on a connection that the browser closes | The reader opens the database again without making one, and goes on if the newest save is there | The browser also closes it after one failed write of its own |
| 6 | Files that cannot be read are damaged | So are files that are not in the list, and all files when there is no list | None may be deleted without the player's answer |
| 6 | An unreadable list or database: no word | `off`, also when Python's folder took only a part of the files | A part must never replace the whole |
| 5 | Python loads while the lock is asked for | First the lock, then Python | Two tabs that share at once would load the same files at once, and the browser can break one off (child 31) |
| 5 | `finish()` gives the reason when the save fails | Also when that save finds that nothing can be kept any more | Null would say that all is safe |
| 5 | `empty`: nothing was there | Only until the first save | A page that looks later would take it for a loss |
| 6 | The sentences for `full` and `off` | Worded otherwise | Both can begin during a visit, and the number of files can be the limit too |
| 3, criteria 1 and 2 | A killed browser loses a few seconds at most | Or everything: after 14 of 307 kills during saves without a pause Chromium found its database damaged and deleted it | Found by the full run before the merge. **Mended by `2026-12-23-web-app-a-second-copy-of-what-plugins`:** everything lies there twice, and 1,800 kills lost no confirmed save |
| 8 | **Try again** and **Leave without saving** together | "Try again" only after a save that failed | The first try of a silent reader still runs |

## Capability changes

| | Capability | What it says |
|---|---|---|
| new, partial | `official-web-app/kept-between-visits` | My settings, shop visits and sessions are there when I come back in this browser. Gaps: not on another computer, no copy in a file, no button that removes them. |
| changed | `apps/reader-in-browser` | A page can have the reader keep its files in the browser. Its gap "forgets everything" goes. |
| changed | `official-web-app/share-screen`, `official-web-app/profile` | The gap "nothing is kept after a reload" goes. The profile says what signing out does to reading and to what is kept. |

## Problem

- **The reader forgets everything at its end.** Python's files are a copy in memory (`BrowserReader('/leafpeek-data', …)` in `web/library/src/reader/worker.ts`), and nothing copies them out.
- **So a reload costs the player** settings, the Market Analyzer's records (`scans.sqlite3`) and the Progression Tracker's sessions (`sessions.jsonl`, `current.json`).

## Goals

1. After a reload, a closed or killed browser, and a new version of LeafPeek, everything is there up to a few seconds before.
2. A save is whole or did not happen. No save ever replaces data that this LeafPeek could not read, unless the player says so.
3. The page says so whenever something is not kept. A developer's own page gets all this with one option.

## Non-goals, and who brings them

| Left out | Child |
|---|---|
| "Use it here", a slow computer, a stuck plugin | 31, after this one |
| Settings and history with the account; data to a file and back; "Remove my data from this browser" | 11 and 29; 10; 15 |
| Values and records in place of files; Privacy Mode; the overlay; converting an older format | 18 and 27; 28; 22; whoever first raises the number |

## Design

### 1. In short

| Question | Answer |
|---|---|
| **What** | every file below `/leafpeek-data`, whole, but for `logs/`: settings, each plugin's folder, `items/` |
| **Where** | IndexedDB, the browser's own database: one database for each account, `leafpeek:<part>` |
| **When** | after a step that changed a file, at most once a second |
| **Who** | the reader's worker alone. It needs step 1 of child 31 first: the lock, the account's part, and "LeafPeek runs in another tab" |

### 2. Saving

- **After each step of the host the worker looks at its files** (name, size, time of change). That takes 0.1 ms. If something changed and a save is due, it copies the changed files and hands them to one transaction, with the names of deleted ones and **the list**: format number, time, and each file's name and size. (A file changed in the very millisecond of the look counts as changed at the next one too.)
- **A save is due** a second after the last one began, and at least ten times as long as the last one took. One is under way at a time.
- **All copies are taken between two steps,** so they are of one moment. Reading goes on while the browser writes.
- **The transaction asks for `durability: "strict"`:** the browser says "saved" only after the disk has it. [Without it](https://developer.chrome.com/blog/indexeddb-durability-mode-now-defaults-to-relaxed) a power cut can take the last seconds. It costs about 1 ms.

| Files together *(tried)* | Reading stands still | Until it is on the disk |
|---|---|---|
| 55 KB: a new player | 0.5 ms | 1 to 2 ms |
| 1.2 MB: 2,000 shop visits | 2 ms | 6 ms |
| 24 MB: a heavy player's 90 days | 9 ms | 50 ms |
| 190 MB: the limit | 80 ms | 360 ms |

Loading takes 8 ms for 24 MB and 60 ms for 190. The owner's own files are 0.1 MB today.

**Not Pyodide's own way (`syncfs`),** which the parent names. By its code (`IDBFS.reconcile`), when one file is refused the others are stored all the same: half a save. It also cannot ask
for `strict`, holds no list, and would keep `logs/`, which can hold names. Ours is about 150 lines, and no package.

### 3. What can be lost

- **A changed setting, a finished shop visit, an ended session:** at most 2 seconds and one save. With 190 MB, 4 seconds.
- **What was new in a shop still open, and in a running session:** at most 12 seconds, since the plugins write these every 10 (`market_analyzer/visits.py:35`, `progression_tracker/main.py:15`).
- **It is the same** for a closed tab, a reload, a killed browser and a power cut. For the last, as far as the disk keeps its word; it was not tried. Stopping properly loses nothing (section 5), but a closing page gets no time for that.
- **Tried:** the browser killed 23 times while it saved without a pause: each time all files were of the same save, and never of one before the last confirmed.

### 4. SQLite

- **The write-ahead log is not used.** SQLite in Pyodide begins with its default, `delete`: a `-journal` file exists only while a transaction is open *(tried)*. The Market Analyzer closes each one before its step ends (`store.py`, `write`).
- **An open transaction would do no harm either:** the journal is saved in the same moment, and SQLite takes the unfinished part back when it opens the file. Tried with `delete`, `truncate` and `wal`, with more changes than its memory holds.
- **Only `journal_mode=memory` breaks this** *(tried: half a transaction stayed)*, and `off` surely too. `docs/plugins.md` says so, and a test holds that LeafPeek's plugins leave no journal between two steps.

### 5. The reader's life with kept data

1. Python and the packages load. The lock is asked for at the same time (child 31, section 2).
2. **With the lock,** the worker reads the list and all files, puts them into Python's folder, and only then makes the host. From then on it saves as in section 2.
3. **`finish()`:** the share ends, each plugin saves (`BrowserReader.close` in `in_browser.py`), one last save is made whatever the time, the lock is let go, and the page is told. If that save fails, the lock stays, the page says why, and `finish()` can be called again. `end()` ends the worker at once, as today, and the lock then frees itself.

*(Tried 20 times: a worker ended, a tab closed or reloaded while it saves, with another waiting for the lock. That one found whole files, and nothing was written after it had read them.)*

**What the library gets**

| Addition | What it is |
|---|---|
| `new BrowserReader(address, { keep: "<part>" })` | From child 31's step 1. With it, files are kept from now on. Without it nothing changes |
| `current().keeping` | null without `keep`, else `state`, `why`, `lost` (names of files), `empty` (nothing was there), `files`, `bytes`, `savedAt` |
| `reader.finish()` | settled with null once all is saved, else with the reason |
| `reader.goOn("without the lost files" or "keep nothing")` | the player's answer in the states `damaged` and `newer` |

`state` is `opening`, `elsewhere`, `newer`, `damaged` (in these four no host runs yet), `on`, `failing`, `full` or `off`.

### 6. When something is wrong

| What | What the reader does | What the page says |
|---|---|---|
| **A save fails:** the disk is full, or a file is refused | The state before stays. It tries again after 10 seconds, and at `finish()` | Strip: "LeafPeek cannot save: `<why>`. What is new is lost when this page closes. Free some space on the disk." |
| **150 MB or 1,500 files** | saves on | Strip: "LeafPeek keeps `<n>` MB in this browser. At 200 it can save no more." |
| **200 MB or 2,000 files** | saves nothing more until it is less | "… is full: 200 MB. Nothing new is kept." |
| **A newer format** | opens and changes nothing | Card: "What is kept here is from a newer LeafPeek. Reload this page." Buttons **Reload** and **Go on, and keep nothing** |
| **Some files cannot be read** | changes nothing | Card: "LeafPeek cannot read `<n>` of the `<m>` files that it keeps here: `<names>`." Buttons **Try again** and **Go on without them** |
| **Nothing is there, but this account's mark is** | begins empty, and keeps | Strip: "This browser has deleted what LeafPeek kept here. It begins with nothing." With **OK** |
| **IndexedDB does not open** | begins with nothing, state `off` | Strip: "This browser keeps nothing: `<why>`." |

- **"Go on without them" is a press,** because another program can hold a file for a moment, and the next save replaces what was there.
- **Tried:** a real full disk gives a `DataError` ("Failed to write blobs"), a full quota a `QuotaExceededError`. So any failed transaction counts, whatever its name. Once there was room, the next save worked.
- **Tried, with the browser's files damaged by hand:** a missing or damaged one gives `NotReadableError` when it is read; a ruined list gives an empty database without a word. Hence the list of names and sizes, and the mark.
- **A damaged SQLite or settings file inside a whole save** is handled by its owner already (`store.py`, `Damaged`; `settings.py`, `_refresh`).
- **A private window** works, and forgets all at its end. A page cannot tell that it is in one, so the card says it to everybody (section 8). **`navigator.storage.persist()`** is asked for after the first save. Chrome decides without a question, and here it said no.

**The format number** is 1, and stands in `leafpeek/host/in_browser.py`. It is raised when an older LeafPeek could no longer read what a newer one keeps, also when that is a plugin of ours. A plugin that only adds what an older one passes over does not raise it.

### 7. Whose data

- **Each account of a browser has its own part.** Its name comes from the server: 22 characters of a SHA-256 checksum of `discord:<id>`, or `name:<name>` where one signs in by name. So a deleted account that is made anew finds its data, and so does the sign-in of child 34.
- **Signing out keeps them.** Who uses the same browser profile can reach them. Until child 15, clearing the site's data in the browser is the way to remove them.
- **The mark** that an account has data here is an entry `leafpeek-kept-<part>` in the browser's `localStorage`, made by the page after the first save.

**Two departures from the parent, both to have less that can go wrong**

| The parent | Here | Why |
|---|---|---|
| A random key in the database goes into the part's name | no key, so no migration | The name never leaves the browser, where whoever reads it can read the data too. With a key, a new database, as child 34 brings for local use, would lose everybody's data |
| The mark is a cookie | `localStorage` | Chrome clears neither when the disk is full: its limit [covers](https://chromium.googlesource.com/chromium/src/+/refs/heads/main/storage/browser/quota/quota_client_type.h) IndexedDB, caches and files. A cookie would go to the server each time, and child 34 promises that `document.cookie` is empty |

### 8. What changes in "Share the game"

| Its text or rule | Becomes |
|---|---|
| Second privacy sentence: "So far the site gets nothing …" | "The site gets nothing of what is read. Settings, shop visits and sessions are kept in this browser, for this account. A private window forgets them when it is closed." |
| "LeafPeek's reader has stopped, and what it held is gone: …" | "LeafPeek's reader has stopped: `<why>`. What it had saved is kept. Share the game to start it again." |
| Beside both sign-out buttons | "Reading the game ends too. What LeafPeek keeps for you stays in this browser." |
| The browser asks before a reload or a closed tab | **Only while something is not kept:** in the states `failing`, `full` and `off`. Else a reload costs seconds, and a question each time teaches players to press it away |
| `leave()`, and "Sign out" | `finish()` first, then the page goes |

**Leaving,** because the player signs out, or the page learns that another account or nobody is signed in:

1. At once the page draws nothing of the game any more, only the card "LeafPeek is saving". When `finish()` is done, well under a second later, it goes on.
2. **After 10 seconds without an answer,** or when the save failed, the card says so and offers **Try again** and **Leave without saving**. A reader is never ended without that press.
   (The parent leaves this to child 31's spec. It is settled here, since this item is built first.)

## Acceptance criteria

Data are made up. "Browser" is Chromium without a window, pictures come from a canvas, and a kill is SIGKILL to the whole browser.

1. **(Parent 11)** With less than 1 MB, a setting and a finished shop visit from 2 seconds before a reload, a closed tab and a kill are there afterwards. So is the visit of an open shop, and a running session, as they were 12 seconds before.
   With 190 MB, all is there that `savedAt` confirmed.
2. **(Parent 12)** 20 kills at random moments of saves without a pause: each time all files are of one save, not older than the last confirmed one.
3. **(Parent 12)** With one refused file among three, nothing of that save is stored, the state is `failing`, and the page says so. The same with a quota of 5 MB; with the quota gone, the next try saves and the sentence goes.
4. With one file taken out of the database, or cut short, the state is `damaged` and names it. Nothing in the database changes before a press. Each button does what section 6 says.
5. With the database deleted and the mark there, the page says so. Without the mark it says nothing.
6. **(Parent 14, in part)** With format 2 in the list, no host starts and the database is byte for byte the same, also after "Go on, and keep nothing" and a changed setting.
7. **(Parent 24, in part)** Data kept by one version of the reader's files are used by another version.
8. **(Parent 13, in part)** While `finish()` waits for its save, the lock is held. Killing a worker in a save lets another one load whole files.
9. Two accounts in one browser, one after the other, see nothing of each other. The first, signed in again, finds its own, also after its row was deleted and made anew.
10. `logs/` is never in the database. Without `keep` no database is made.
11. The browser asks before a reload in the three states of section 8, and not in `on`.
12. Signing out during a share keeps a setting changed just before. With a reader made silent, "Leave without saving" comes after 10 seconds, and nothing ends the worker before the press.
13. LeafPeek's plugins leave no `-journal` or `-wal` between two steps, over a sequence with shops and a session.
14. No request goes out for any of this (criterion 5 of "Share the game" still passes, and no body holds the part). `npm test` in both places, `test:full`, `check-rules` and `tcw validate` pass.

## Risks

| Risk | What is done |
|---|---|
| **A changed file is written whole.** At 24 MB, an open shop writes 24 MB every 10 seconds: over 8 GB for an hour in shops | Only heavy players after months. Child 27 replaces that file by records, and should come before they get there |
| **Until child 29 the browser's copy is the only one,** and a plugin's bug that breaks its data is saved too | The page says where it is kept. No older saves are kept, as on the desktop |
