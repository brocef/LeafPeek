# Spec: the older whole copy is offered when a saved file is damaged

"Newest" is the copy with the higher count of saves, and "older" the other one. "Whole" means that each listed file is there with its size, and no other file. Files without a folder are in `web/library/src/reader/`. Line numbers are those of commit 8be9750a8.

## Capability changes

- **Changed:** `leafpeek.capabilities/apps/reader-in-browser`: when a file is damaged and an older whole copy is there, the page is told of it and can take it.
- **Changed:** `leafpeek.capabilities/official-web-app/kept-between-visits`: the player can choose that copy.
- No taxonomy term is added.

## Problem

### The case is real

It was brought about on 1 January 2027 with the real `Pair` and `Keeping` and the made-up copies of their tests. The steps:

1. Both copies hold a database. Then the second copy refuses its saves, while the first takes six more.
2. One part of the database is taken out of the first copy.
3. At the next visit the page is told `damaged`, with the database as lost. The second copy still holds it whole, and nothing in the message says so.
4. After "without the lost files" the next save takes the database out of both copies.

Step 4 needs no change by the player. The lost file counts as one to take away (`keeping.ts:298`), so a save is made at once. The copy that is behind is written first (`pair.ts:214`).

### One refused save is enough

The second copy need not refuse for minutes. A copy that is behind is made whole by reading every unchanged file from the newest (`pair.ts:188-197`). If the newest has a file that cannot be read, this fails each time it is tried.

So one refused save, and then one unreadable file, keep the second copy old for the rest of the visit. This was tried too, with the same end.

### What happens today in each case

The rows were tried in the same way, but for the two on formats and the one on a first copy that does not open. Those are held by tests of today in `web/library/test/reader/pair.test.ts`. "Asked" is the question without a word of the other copy.

| Newest | Other copy | Today | Shall be |
|---|---|---|---|
| whole | older, whole or damaged | newest is taken, the other is made like it | the same |
| damaged | whole, the same save or one older | the other is taken without a question (`pair.ts:120`) | the same |
| **damaged** | **whole, more than one save older** | **asked; going on overwrites it** | **asked, and the older copy is offered** |
| damaged | older, and damaged too | asked; going on overwrites both | the same (Non-goals) |
| damaged | the same save, damaged in another file | the same | the same (Non-goals) |
| damaged | not there, or an empty save | asked | the same: nothing can be offered |
| damaged | did not open | asked; the other is not written during this visit | the same (Risks) |
| damaged | whole, but of a higher format | asked | the same: this LeafPeek cannot read it |
| gone, or without a list | whole, however old | the other is taken without a question | the same (Non-goals) |
| the first copy does not open, so nobody knows | any | nothing is kept in this visit, and nothing is changed | the same |
| of a format that is too new | any | "from a newer LeafPeek", nothing is changed | the same |

Which of the two places holds the newest makes no difference.

One more row is of old data: when one of the two lists has no count, the times decide which is newest, and a damaged newest is never replaced by itself (`pair.ts:114-120`). There the other copy shall be offered as well, if it is whole.

## Goals

1. The player learns that an older whole copy is there, and from when it is.
2. The player can take it.
3. It is overwritten only after the player has read that this will happen and has pressed a button.

## Non-goals

- **Mixing the two copies.** See Design, 1.
- **Keeping the older copy beside the newest for later.** That would be a third copy, with its own room and its own deletion.
- **Two damaged copies.** An older copy with damage of its own is not offered. The player would have to weigh two lists of lost files. If both are of the same save and damaged in different files, every file could be put together again without mixing ages. Today one is lost all the same. That is a repair without a question, so it needs an item of its own.
- **Telling the player that an older copy was taken because the newest was gone altogether.** Nothing is left to choose there, and nothing more is lost by it.
- **Finding damage that leaves a file's size as it was.** Only sizes are compared, as today.
- **Changes under `web/library/src/share/`.** None are needed.

**Was the same fault looked for elsewhere?** Two copies of a player's files exist only behind `copiesOf` (`store.ts:115`). In the product it is used by the reader (`work.ts:143`) and by the deletion (`store.ts:206`), which deletes both on purpose.

## Design

### 1. The choice is between two whole copies

**The player takes the older copy as it is, or goes on with the newest without the lost files.** Nothing is put together from both.

- **Each copy is one state of its own.** It was saved in one step, so its files fit each other.
- **Single files do not fit across ages.** The Progression Tracker ends a session in three steps over `current.json` and `sessions.jsonl` (`plugins/progression_tracker/saving.ts:3-7`). An old list beside a new `current.json` can lack a session that ended in between.
- **All files of one plugin** would fit each other. This is the best other way: only that plugin would go back in time. But LeafPeek would then need rules for which files belong to whom, for settings that lie elsewhere, and for two formats in one folder. That is much for a rare fault.

**The price:** who takes the older copy also loses what other plugins and the settings got since then. The page says so, with both times.

**Databases in parts need nothing new.** Each copy has its own parts, and a file counts as whole only with all of them. The next save gives the damaged copy every file whole (`pair.ts:188`), never changed parts alone.

### 2. When it is offered

All of these hold:

- the newest is damaged, and the other copy is not taken by itself;
- the other copy is whole, and its format is the same or lower, by the rule of today (`mayStandIn`, `pair.ts:119`);
- it lists at least one of the lost files. Otherwise it would cost something and bring nothing back. This also leaves out an empty save.

### 3. What the page is told

`keeping` gets one more field, `older`. It is null, or in the state `damaged` `{ savedAt, newest }`: when the older copy was saved and when the newest was, in milliseconds since 1970.

`goOn` takes one more answer, `"the older copy"`. It does nothing when `older` is null.

### 4. What each answer does

| Answer | At once | With the next save |
|---|---|---|
| `"the older copy"` | LeafPeek's folder is emptied and gets the files of the older copy. Nothing is written | The damaged copy is made whole first, then the other gets the same save |
| `"without the lost files"` | as today | as today: both copies are without these files |
| `"keep nothing"` | as today | none: both stay as they are |
| no answer, or the page is closed | nothing is written (`keeping.ts:275`) | the next visit asks again |

If the browser is closed after "the older copy" and before the first save, both copies are still as they were, and the next visit asks again. The new save has a higher count than both, so it wins from then on.

**If the older copy cannot be read after all,** nothing is kept in this visit and nothing was changed. The page says: "LeafPeek keeps nothing in this browser now: the older copy could not be read. LeafPeek has changed nothing of what was kept before. Reload the page to try again." This is today's sentence with a new reason.

### 5. What the player reads

On the official site, for example:

> LeafPeek cannot read 1 of the 1,200 files that it keeps here: plugin-data/market_analyzer/scans.sqlite3.
>
> There is an older copy in which nothing is damaged. It was saved on 2026-12-31 14:05, and the newest one on 2026-12-31 16:20.
>
> If you use the older copy, all settings and records are as they were then. Everything newer is lost.
>
> If you go on without the files that cannot be read, the older copy is overwritten too, and what was in them is lost for good.
>
> Nothing changes until you choose.

The buttons: **Try again**, **Use the older copy**, **Go on without them**.

- **The first sentence is today's.** The path names the plugin's folder.
- **The four others are one function of the library,** so that the site and the small page say the same, as with `heldBackWords`. The times are in the player's time zone, written by `clockText`.
- **One press is the clear word.** What it destroys stands above the buttons. There is no second question.
- **Without an older copy** the page looks as it does today.

### 6. Where it is asked

- **The official site:** `official-web-app/app/(player)/ShareCard.tsx:62-74`. `sharing.ts:602-607` hands on the fields by name, so `older` has to be added there.
- **The small page of the repository:** `web/local-app/reader/strip.tsx:101-106`. It also keeps its button "Go on and keep nothing".
- The library's other pages ask nothing.

### 7. Size

The reader's part was tried out and taken away again: some 40 lines in `pair.ts`, `keeping.ts`, `store.ts` and `messages.ts`. All tests of the pair and of the deletion passed with it. One of `keeping.test.ts` failed, because it lists every field of `keeping`.

## Acceptance criteria

Tests 1 to 8 use the made-up copies, with the real `Pair` and `Keeping`.

1. **The case of the request.** The second copy refuses its saves, the first takes six more, and a part of a database above 64 KB is taken out of the first. The next visit tells `damaged` with this database in `lost`, and `older` with the times of both saves. No copy is written before an answer.
2. **The older copy is taken.** After `"the older copy"` the folder holds exactly the older copy's files, byte for byte, and `keeping` is `on` with that copy's time and `older` null. A file that only the newest had is not there. After the next save both copies hold the same files, with a count above both old ones. This holds with the newest in the first place and in the second.
3. **Going on without the files** works as today, and `older` is null afterwards.
4. **No answer.** When the reader ends while it waits, both copies are unchanged, and the next visit tells the same. The same holds when it ends after `"the older copy"` and before a save.
5. **Nothing is offered** when the other copy is damaged, is gone, did not open, is an empty save, has a higher format, or lists none of the lost files. `older` is then null, and `goOn("the older copy")` changes nothing: the question still stands.
6. **The silent cases stay:** an other copy that is whole and at most one save older is taken without a question.
7. **A list without a count:** the damaged newest is not replaced by itself, and the whole other copy is offered.
8. **The older copy fails after it was chosen:** a file of it cannot be read any more. `keeping` is `off` with the reason of Design, 4, the folder is empty, and no copy was written.
9. **The words.** The library's function gives the four texts of Design, 5, for two given times and a given time zone. The site shows them and the three buttons when `older` is set, and today's text and two buttons when it is null. The small page shows them too. Each button sends its own answer.
10. **In Chromium,** with the real program and the real databases: the newest copy lacks the Market Analyzer's settings, and the other is whole and three saves older. The reader tells of it, takes it, has the setting of that copy, and both copies are alike after the end.
11. **On the official site in Chromium:** the same with the press on "Use the older copy", and the setting stands on the page.

## Risks

- **A wrong choice loses data.** Who takes the older copy for one small settings file loses newer sessions. The two times and the sentence on what is lost are all that guards against it.
- **The times come from the computer's clock.** If it was set back, the "older" copy can show a later time. Which one is older is decided by the count, as today.
- **A second copy that does not open for one visit** is not seen, so it cannot be named. If the player goes on without the files, the next visit finds the first copy whole and overwrites the second. That takes three faults. "Try again" opens both once more.
- **A site with its own page** that does not know `older` goes on asking as today. The guide says what it has to show.
