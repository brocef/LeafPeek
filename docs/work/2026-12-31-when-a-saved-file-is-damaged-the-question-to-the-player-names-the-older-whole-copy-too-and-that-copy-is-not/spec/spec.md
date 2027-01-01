# Spec: the older whole copy is offered when a saved file is damaged

"Newest" is the copy with the higher count of saves, and "older" the other one. "Whole" means that each listed file is there with its size, and no other file. Files without a folder are in `web/library/src/reader/`. Line numbers are those of commit 8be9750a8.

## Capability changes

- **Changed:** `leafpeek.capabilities/apps/reader-in-browser`: when a file is damaged, the page is told what is known of the other copy, and can take an older whole one.
- **Changed:** `leafpeek.capabilities/official-web-app/kept-between-visits`: the player can choose that copy.
- No taxonomy term is added.

## Problem

### The case is real

It was brought about with the real `Pair` and `Keeping` and the made-up copies of their tests:

1. Both copies hold a database. The second refuses its saves, while the first takes six more and then loses a part of the database.
2. At the next visit the page is told `damaged`, with the database as lost. Nothing says that the second copy still holds it whole.
3. After "without the lost files" the next save takes the database out of both copies.

Step 3 needs no change by the player: the lost file counts as one to take away (`keeping.ts:298`), and the copy that is behind is written first (`pair.ts:214`).

### Two shorter ways to the same loss, tried too

- **One refused save, then one unreadable file, in one visit.** A copy that is behind is made whole by reading every unchanged file from the newest (`pair.ts:188-197`), which then fails each time. So the second copy stays old, though memory has the file whole.
- **One damaged file, and a second copy that does not open for one visit** (`pair.ts:92-98`). After going on, the next visit finds the first copy whole and overwrites the second, which can be of the very same save.

### What happens in each case

| Newest | Other copy | Today ("asked": without a word of the other copy) | Shall be |
|---|---|---|---|
| whole | the same save, and whole | the first is taken, none is behind (`pair.ts:122`) | the same |
| whole | older, or damaged | newest is taken, the other is made like it | the same |
| damaged | whole, the same save or one older; also an empty save | the other is taken without a question (`pair.ts:120`) | the same |
| **damaged** | **whole, more than one save older** | **asked; going on overwrites it** | **asked, and it is offered if it has a lost file** |
| damaged | an empty save, more than one older | asked | the same: it has none of the files |
| damaged | older, and damaged too | asked; going on overwrites both | the same (Non-goals) |
| damaged | the same save, damaged in another file | the same | the same (Non-goals) |
| damaged | no database there, or it holds nothing | asked | the same: nothing can be offered |
| **damaged** | **did not open** | **asked; lost at the next visit** | **asked, with a warning** |
| damaged | whole, but of a higher format than the newest one | asked | the same (below) |
| files without a list | also without a list, or nothing | asked | the same |
| files without a list, or gone | whole, however old | the other is taken without a question | the same (Non-goals) |
| nothing there | nothing there | LeafPeek begins empty | the same |
| of a format that is too new | any | "from a newer LeafPeek", nothing is changed | the same |

- **A higher format is one above that of the newest copy,** and not one that this LeafPeek cannot read (`mayStandIn`, `pair.ts:119`). So a whole copy of format 2 beside a damaged newest one of format 1 is not offered, though a LeafPeek of format 2 could read it. That needs several rare things together: an older LeafPeek that runs again after an update while the second copy does not open, or a first copy that has refused every save since the update and a clock that was set back. Then a file must be damaged too.
- **The place matters in two cases.** If the first copy does not open, nothing is kept in this visit and nothing is changed. If the first copy is empty because an old page deleted it, the second is deleted too (`pair.ts:104-109`).
- **The save before takes the place of a damaged newest copy without a question,** as today. A file that was made in the very last save is then gone, also if it is whole in the damaged copy, and nobody is told.
- **When one of two lists has no count,** the times decide which is newest, and a damaged newest is never replaced by itself (`pair.ts:114-120`). There the other copy is offered as well, if it is whole.

## Goals

1. The player learns that an older whole copy is there, from when it is, and which of the lost files it has.
2. The player can take it.
3. On the official site and on the small page, a copy that could bring a lost file back is overwritten only after the player has read so and has pressed a button. Apps of others are told the same by the reader, which cannot know what they show.
4. A file that cannot be read during a visit no longer keeps the second copy old, as long as LeafPeek has the file in memory.

## Non-goals

- **Mixing the two copies** (Design, 2).
- **Keeping the older copy for later.** That would be a third copy.
- **Offering an older copy with damage of its own:** two lists of lost files would have to be weighed.
- **Two copies of the same save, damaged in different files.** An item of its own: `leafpeek.work/2027-01-01-two-copies-of-the-same-save-that-are-damaged-in-different-files-are-put-together-without-a-question`.
- **Telling from when a copy is that was taken because the newest was gone.** An item of its own: `leafpeek.work/2027-01-01-the-page-says-from-when-the-older-copy-is-that-was-taken-because-the-newest-one-was-gone`.
- **Finding damage that leaves a file's size as it was.** Only sizes are compared, as today.

**No other place has this fault.** Two copies exist only behind `copiesOf` (`store.ts:115`), which the reader uses (`work.ts:143`), and the deletion (`store.ts:206`), which deletes both on purpose.

## Design

### 1. The repair from memory, during a visit

When the copy that is behind is made whole, all its files are tried. Each that the newest cannot give is noted. The next save gets those files with all their parts from the folder in memory, as it does today for a file of one value (`asOneValue`). That repairs the newest copy, and a minute later the second is made whole.

- **Nothing of different ages is mixed.** Each save takes all its files from the folder at one moment (`keeping.ts:283-284`).
- **Databases in parts** come with all parts.
- **Files that are held back are left out.** What is kept of them can be older than what is in memory. If one cannot be read, the second copy stays behind, as today.
- **A connection that ended, or a browser that is silent,** says nothing of a file. Then none is noted.

### 2. The choice is between two whole copies

**The player takes the older copy as it is, or goes on with the newest without the lost files.**

- **The files of one copy fit each other,** since they were saved in one step. Single files do not fit across ages: the Progression Tracker ends a session in three steps over `current.json` and `sessions.jsonl` (`plugins/progression_tracker/saving.ts:3-7`). An old list beside a new `current.json` can lack a session.
- **All files of one plugin** would fit each other. But LeafPeek would then need rules for which files belong to whom, for settings that lie elsewhere, and for two formats in one folder.

### 3. What the page is told

`keeping` gets one more field, `other`. Outside the state `damaged` it is null.

| `other` | When |
|---|---|
| `{ savedAt, newest, has }` | The other copy is whole, was not taken by itself, has the same format or a lower one (`mayStandIn`, `pair.ts:119`), and lists at least one lost file. Both times are in milliseconds since 1970. `has` names the lost files that it lists |
| `"did not open"` | The second copy failed or gave no answer. Not in a browser that refuses storage buckets, which is told apart as today (`isMissing`, `pair.ts:74`) |
| `null` | Nothing is known that could help |

`goOn` takes one more answer, `"the older copy"`. It does nothing unless `other` is the first of these.

**The other copy is also kept in mind while the newest looks whole** (added after the code review). When the newest lies in the second place, its files are read for the comparison and once more for the folder. One that failed only then was asked about without a word of the older copy.

### 4. What each answer does

| Answer | At once | With the next save |
|---|---|---|
| `"the older copy"` | LeafPeek's folder is emptied and gets the files of the older copy. Nothing is written | The damaged copy is made whole first, then the other gets the same save, with a count above both |
| `"without the lost files"` | as today | as today: both copies are without these files. One that did not open is overwritten at the next visit |
| `"keep nothing"` | as today | none: both stay as they are |
| no answer | nothing is written (`keeping.ts:275`) | the next visit asks again |

- **The end after "the older copy".** After a kill before a save both copies are as they were, and the next visit asks again. When LeafPeek ends in order, its last save (`keeping.ts:253-261`) writes the older copy into both.
- **A connection that closes before the first save.** Today's search would find the damaged copy by its higher count, and end the keeping with "the browser has deleted what was kept" (`keeping.ts:351-376`). So `Pair` remembers the chosen copy until a save is made, and the search takes that one.
- **If the older copy cannot be read after all,** nothing is kept in this visit and nothing was changed. The page says: "LeafPeek keeps nothing in this browser now: the older copy could not be read. LeafPeek has changed nothing of what was kept before. Reload the page to try again."

### 5. What the player reads

The first sentence is today's. Each button has its consequence beside it. **An older whole copy:**

> LeafPeek cannot read 1 of the 1,200 files that it keeps here: plugin-data/market_analyzer/scans.sqlite3.
>
> It holds the Market Analyzer's records.
>
> There is an older copy, and LeafPeek can read every file in it. It is from 2026-12-31 14:05, 2 hours older than the newest one (2026-12-31 16:20).
>
> Nothing changes until you choose.
>
> - **Try again:** LeafPeek looks at both copies once more. Nothing is lost by it.
> - **Use the older copy:** Everything is as it was then: settings, records, and which plugins you had loaded and turned on. What is newer is lost, and what you have deleted since then is back.
> - **Go on without them:** What was in the files that cannot be read is lost for good, since the older copy is overwritten too. Everything else stays as it is in the newest one.

**If it has only some of them,** the third text goes on: "It has only 1 of these 2 files. Not in it: plugin-data/market_analyzer/scans.sqlite3." And "Use the older copy" ends with: "The files that it does not have stay lost."

**If the second copy did not open,** the third text and the buttons change:

> LeafPeek may have a second copy here, but could not look into it now. What cannot be read may still be whole there.
>
> - **Try again:** as above.
> - **Go on without them:** What was in the files that cannot be read is lost for good, also if it is whole in the second copy. Everything else stays as it is.

How the words are made:

- **"LeafPeek can read every file in it",** and not that nothing in it is damaged: only sizes are compared (Non-goals).
- **What is lost** comes from the path: "LeafPeek's settings", "the Market Analyzer's settings" or "… records", "pictures of items", else "something else of LeafPeek's". Each is named once, and five at most.
- **A plugin's title is not known yet,** since LeafPeek starts only after the answer. For LeafPeek's own plugins it is made from the folder's name, which gives their real titles (`web/library/src/read/held-back.ts:4`). Of a plugin from a file the name itself is shown, in marks: `something of the plugin "kill_counter"`.
- **The age** is in whole minutes, hours or days, rounded down, or "less than a minute". If the older copy does not have the earlier time, the text is: "It says 2027-01-03 14:05, and the newest one 2026-12-31 16:20. The computer's clock may have been changed, so its age is not known."
- **Times** are written by `clockText`, in the player's time zone.
- **Loaded plugins do start again** if they were on: their code, the player's agreement and the note of those that were stopped lie in the kept files (`rust/host/src/plugins/loaded.rs:3-11`).
- **One function of the library gives all of it,** for the site and the small page. One press is enough.
- **When `other` is null or absent,** the page looks as it does today. An older reader does not send the field, and would take any unknown answer for "go on" (`keeping.ts:179-180`). So the button for the older copy is there only with its times.

### 6. Where it is asked

- **The official site:** `official-web-app/app/(player)/ShareCard.tsx:62-74`. `sharing.ts:602-607` hands on the fields by name, so `other` has to be added. An old page never meets a new reader here, since the worker's address holds the version (`sharing.ts:462`).
- **The small page of the repository:** `web/local-app/reader/strip.tsx:101-106`. With `other` it also gets "Try again", which makes a new reader. It keeps "Go on and keep nothing", with "Both copies stay as they are, and nothing new is kept." beside it.

### 7. Size

Both parts of the reader were tried out in a copy of the code. The repair adds 20 lines and takes 5 away, the offer 64 and 19. Of today's tests in `test/reader` one failed, which lists every field of `keeping`.

### 8. A reading that fails is tried once more

Added after the code review, from runs by chance in which single readings failed. One such failure counted as damage, though the next reading would have been good:

- **Of the newest copy:** the save before took its place without a question, and a file made in the last save was gone.
- **Of the older copy:** it did not count as whole, so a question about the newest one did not offer it.

So `Pair` tries a reading that failed once more, at once, in the one place through which all readings go (`patient`). A file that is missing or has another size is not read again, since that is an answer and no failure. After a silence of the browser, or when the connection has ended, the second try fails at once. A file that really cannot be read costs one more reading of it.

Whether a browser ever fails one reading and not the next is not known. Nothing was measured with real damage.

## Acceptance criteria

Tests 1 to 11 use the made-up copies, with the real `Pair` and `Keeping`.

1. **The repair.** The second copy refuses one save, then a part of a database above 64 KB and a small file cannot be read from the first. After two more tries of the second copy both hold all files as the folder has them, and `keeping` stays `on`. Later saves have only changed parts again. A held-back file that cannot be read never gets its bytes from memory.
2. **The case of the request.** The second copy refuses its saves, the first takes six more, and a part of a database is taken out of the first between two visits. The next visit tells `damaged` with the database in `lost`, and `other` with both times and the database in `has`. No copy is written before an answer.
3. **The older copy is taken.** The folder then holds exactly its files, byte for byte, and `keeping` is `on` with that copy's time and `other` null. What was deleted since is back. After the next save both copies hold the same files, with a count above both old ones. This holds with the newest in the first place and in the second, as do 4 to 7.
4. **Going on without the files** works as today, and `other` is null afterwards.
5. **The end.** A reader that is cut off while it waits, or after `"the older copy"` and before a save, leaves both copies unchanged, and the next visit asks the same. One that ends in order saves nothing while it waits, and after the choice brings the older copy's files into both.
6. **The connection of either copy closes** after the choice and before the first save: `keeping` goes on, and both copies then hold the older copy's files. So too when the damaged copy can be read again meanwhile. Another tab that takes over reads the last save: after a save what was saved last, and before any the older copy's files, which the last save brought into both.
7. **The first save after the choice is refused** by the damaged copy, by the older one, or by both. The next visit finds the chosen state where one took it, and asks again where none did.
8. **The data are deleted** in another tab while the question stands, or during the second reading: `off`, "the browser has deleted what was kept, or lost it", an empty folder, and nothing is written.
9. **The older copy cannot be read after it was chosen:** `off` with the reason of Design, 4, an empty folder, and no copy was written.
10. **The second copy does not open,** by a failure or by silence: `other` is `"did not open"`. When it opens at the next try and is of the same save, the files are back without a question. In a browser that refuses buckets `other` is null.
11. **Nothing is offered** when the other copy is damaged, is not there, has a higher format, or lists none of the lost files. `goOn("the older copy")` then changes nothing and the question still stands. A whole copy that is one save older at most is still taken without a question, and a copy beside a list without a count is offered.
12. **The words.** The library's function gives the texts of Design, 5, for all three situations, a clock that was set back, a plugin from a file, and a given time zone. It gives none for null, an absent field or an unknown value. With `other` the site and the small page show each text beside its button, "Try again" first. Without it they look as today.
13. **Real presses.** On the small page each button is pressed in a test and sends its own answer. On the official site this is done in Chromium.
14. **In Chromium,** with the real program and databases: the newest copy lacks the Market Analyzer's settings, and the other is whole and three saves older. The reader tells of it, takes it and has that copy's setting, and both copies are alike after the end.
15. **On the official site in Chromium:** the same with a press on "Use the older copy", and once more with "Go on without them".

16. **A reading that fails once** changes nothing: not in the comparison, whichever copy it is in, and not when the folder is filled. No question comes, and nothing of the last save is lost. A file that fails twice counts as lost. One that is not whole is read once.
17. **A file of the newest copy that fails only when the folder is filled:** an older whole copy is offered. One that was taken without a question is never offered in place of itself.

## Risks

- **A wrong choice loses data.** Only the words guard against taking days-old records back for one small settings file.
- **The older copy can be written while it is the only whole one.** When the damaged copy refuses the first save, the older one gets it all the same (`pair.ts:214-225`). A review asked to wait for the damaged copy. That is not done: if it refuses for good, nothing would be kept at all. Each save is one transaction (`store.ts:354`), so a refused one leaves the older copy as it was. What remains is a kill during that very write, as in each visit with one working copy.
- **The repair copies a whole database** out of the program's memory once, up to 180 MB.
- **A file that stays unreadable even after it was written anew** would be written whole about once a minute, up to 180 MB for a full database, for as long as the second copy is behind. No case is known in which that happens, and nothing is built against it.
- **An app of somebody else** that does not know `other` can destroy the copy without a warning, as today. The guide says what it has to show.
