# Spec: the Progression Tracker is written with the plugin kit

"The parent" is the item [one kit for every plugin](../../2026-12-29-leafpeek-s-own-plugins-are-written-with-the-same-kit-that-other-developers-get-apart-from-the-core-and-not/spec/spec.md). "The book" is `rust/books/tracker-played.jsonl.gz`.

## Capability changes

| Capability | Change |
|---|---|
| `plugins/progression-tracker` | The same for a player in the browser. It has a version of its own. `leafpeek run` needs Node 24 for it, as for Party Quester. Ended sessions can lie in more than one file. |
| `plugins/write-one` | The kit gets three small things for every author: a `Presence` whose waiting time can be changed, the reason of a refused file as one word, and a refusal where a folder lies in a file's place. |

No capability is new or goes. No term of the taxonomy changes.

## Problem

- The Tracker is 3,115 lines of Rust in `rust/tracker/`, compiled into the core. Another developer cannot build the same with what they get.
- The core names it in `rust/web/src/plugins.rs:20` and `:204`, and in `rust/leafpeek/src/own_plugins.rs:27` and `:122`.
- It uses its files at once, in the middle of a click or a drawing (`rust/tracker/src/tracker.rs`, `keep` and `write`). In the kit every use of a file gives its answer later.
- It has no limit for the size of `sessions.jsonl`. A plugin with the kit may have 1,000,000 bytes in one file and 5,000,000 in all (`web/plugin-kit/src/files.ts`, `LARGEST` and `ROOM`).

## Goals

1. `plugins/progression_tracker/` in TypeScript, with the public kit alone, answers what the Rust version answers.
2. What a player has kept opens: files, settings and the folder's name stay.
3. No ended session is lost, also when the list of sessions reaches 1 MB.
4. The Rust version and every use of it go in one step. A player never has two.

## Non-goals

- No new feature and no other counting rule. Monsters killed in a session are the item that waits for this one.
- No page that shows ended sessions.
- No change of the limits of 1 MB and 5 MB.
- The core still has a list of LeafPeek's own plugins. That goes in the item "nothing in the core knows LeafPeek's own plugins".
- The Debugger and the Market Analyzer.

## Design

### 1. The answer book is there already

It was made from the Rust version on 30 December 2026, in the item "answer books of the Progression Tracker and the Market Analyzer", before this item. It is not made again, and no line of it changes.

| | |
|---|---|
| Runs | 491, each with an empty plugin and an empty folder |
| Messages | 19,744: 13,945 states, 4,057 events, 758 clicks, 513 starts, 429 ends, 42 changes of a setting |
| Beside them | what was laid into the folder (56 lines), what the plugin changed in its files (1,629), what it wrote into its log (31) |
| Made by | `cargo dev write-played tracker`, from made-up evenings in `rust/dev/src/played/tracker/` |

`rust/books/tracker.jsonl` has two kinds of entries. Its 91 entries `tracker` are also in the book. Its 375 entries `tracker_bag` ask the counting rule alone, and a test in TypeScript plays them.

**What neither book covers.** `rust/books/faults-played.md` tells of 736 faults planted in the Rust version, of which 618 were noticed by the book and 9 more by `tracker_bag`. The others change no answer. These tests in Rust say something that no book says, so each is written again in TypeScript:

| Today | What it says |
|---|---|
| `rust/tracker/tests/files.rs`, 14 tests | a crash at each moment between the two files, a file that is no text, an editor's mark before a line, a line that was written by half, a file that may not be opened or moved |
| `bag/told.rs:141` | the running sums are the sums |
| `session.rs:289` | an event that the state at the click already held |
| `kept.rs:57` | numbers that are too large |
| `panel.rs:263`, `texts.rs:52`, `texts.rs:60` | names of tabs, numbers and lengths of time as texts |
| `rust/dev/tests/what_they_read.rs`, 4 tests | what is bought in a player's shop is not gained, and the plugin does not read the shop |
| `rust/dev/src/on_and_off.rs`, 2 of its tests | nothing else that is turned on or off changes a number of the Tracker |

**One comparison more, while both versions exist.** `cargo dev write-played tracker --tries <first> <last> <file>` writes a book of evenings by chance. The Rust version plays 3,000 that no book has, and the new plugin answers them. They are about the bag, the messages of items and the end, and not about pauses or EXP.

Whole evenings by chance, with EXP, deaths, mesos, shops and pauses, come from another function, `long` in `rust/dev/src/played/tracker/evenings.rs`. `--tries` does not reach it today, and only its numbers 1 to 6 are in the book. So `--tries` learns to play it too, and both versions play 400 of these evenings beside the 3,000.

The files are not committed. This cannot be done later.

### 2. How the book is played

- `playBook` of the kit refuses a book with files (`web/plugin-kit/src/book.ts`). A new function beside it, `playBookInTurn`, waits after each message until the plugin has done what it began, as `playInTurn` does.
- **Files.** It lays what the book lays. A folder in a file's place is a file that LeafPeek refuses with "failed". A `.json` is compared by its value, a `.jsonl` by the value of each line and by whether the last line has an end, as the book's own description asks. What is no JSON never counts as JSON of the same letters.
- **Lines that were laid there** stay letter for letter, for they are what a player has kept.
- **The numbers of runs and messages** in the book's first line have to be those that were played.
- **Old rows.** The Rust version sends 106,982 rows in the form from before parts, `{"parts", "colour"}`. The kit has no such form. The core turns each into a `row` part that is monospaced, without a mark, with a tone for its colour (`rust/types/src/ui/check/parts.rs:117`). The function does the same to the book's answer before it compares. A test holds the two to each other.
- **The system's own words** in a notice about a file do not count, as the book's description says: behind `could not save the session: ` and in the brackets of `could not be opened (…)`. They are left out only in the rows of the panel and of the Overview, which shows the same notice, and not in `data`. What was left out is handed to the test, which holds it to the words of section 5.
- **Answers that are otherwise** stand one by one in `plugins/test/tracker-otherwise.json`, each with its line, reason and new answer, as Party Quester has them. A test finds an entry that is not needed any more. Expected are only these:

| Runs | What is otherwise | Why |
|---|---|---|
| "a session that cannot be saved" | the notice comes and goes one drawing later; a click on Start or Clear that saves takes effect one drawing later; there is no `current.json.new` any more | a file's answer comes later, and the kit replaces a file in one step |
| "another session in the same moment has numbers of its own" (line 308), "evening 435" (line 1087) | the click on Start is answered one drawing later | the session before it is saved at this click (section 5) |
| "the kept session is the last line, which ends in two line ends" (168), "… in CR and LF twice" (172), "… in LF and CR" (176) | the session is not added a second time | the Rust version looks at the last line alone, which is empty there; the new one looks at every line (section 5) |

- **"A kept session that cannot be opened"** was expected among them, and is not: it differs in the system's own words alone.
- **In the evenings by chance** the date goes on by a second with each message. In the book it stands still, so that all sessions of an evening begin in the same second. With such a clock 9 of 400 evenings came to the row of section 5's table about a clock that was set back.
- **There** a click on Start or Clear can save too. The Rust version's line says so itself: it is a click on one of the two, and its `files` have `sessions.jsonl`. There, and only there, the answer may come with the next message.

Any other difference is a fault, or comes back to this spec.

### 3. What the kit lacks

Each is a change for every author, in a step of its own, with its text in `docs/plugins.md`.

1. **`Presence.awayAfter` can be set.** Today it is fixed when a `Presence` is made (`helpers/presence.ts`). A player can change "minutes until you are away" in the middle of a silence, and the Tracker must not forget since when it lasts. The Rust helper allows it (`rust/helpers/src/presence.rs:47`).
2. **An error of `leafpeek.files` has a `reason`,** one of the words that the kit has inside already: `"no room"`, `"too large"`, `"failed"` and so on, and a new one, `"no text"`. Today the reason stands only in a sentence for authors. A plugin cannot tell its player in a few words what is wrong. An error of the disk under `leafpeek run` has a reason too: "no room" when the disk is full, and else "failed". A wrong argument stays a `TypeError` without one: it is the author's mistake.
3. **A folder or a link in a file's place is refused with "failed"**, by `read`, `readBytes` and `remove` too, and by `move` at either end. Today these take it for a file that is not there, on the disk (`web/plugin-kit/src/files-on-disk.ts`) and in the page (`rust/web/src/shut_in/own_files.rs`). The Tracker would believe that no session was kept.
4. **For tests: `playBookInTurn`,** above.

**Nothing is missing** for the clock (`clock.date()`), settings, `areas`, the rows of the panel, rates, stretches of time that do not count, the log, the asynchronous start, and the end.

### 4. The plugin

- **Files:** `index.ts` (what the kit calls), `tracker.ts` (the session's course), `session.ts`, `things.ts`, `looks.ts`, `panel.ts`, `card.ts`, `texts.ts`, `kept.ts` (what a kept session must look like), `saving.ts` (all use of files), and `bag/` with the counting rule. They follow the files in Rust, so that a reviewer can lay them side by side.
- **The manifest** has the name, title, short title, events, `reads` and settings of today's `plugin.yaml`, and besides `version: 1.0.0`, `kit: 1` and `tables: [items]`.
- **A player's shop** is known by its place alone, `state.areas.player_shop`. The manifest does not name that panel.
- **`data` is asked before `draw`.** The book was recorded so, and there `data` tells of the state before. The plugin's `data` therefore takes in nothing of the state that it is handed.
- **The same button on the card and on the Overview** has the very same function, which the kit demands.
- **Numbers.** Rust rounds a half to the even neighbour, and `toFixed` does not. `texts.ts` has a function of its own.
- **Whole numbers above 2^53** in a kept file cannot be told exactly in JavaScript. Such a file counts as damaged and is set aside. No line of the books has one.
- **The table of items** is used only for a kept item that has no tab, from an old file. The kit reads a table when it is first asked, so most players never pay for it.

### 5. Saving, with answers that come later

All of it lies in `saving.ts`, which does one thing after the other.

**At the start** the plugin's function is asynchronous. It reads `current.json` before it is ready, sets a damaged one aside, and finishes an end that was cut off. So the first drawing is that of the Rust version.

**`current.json`** is written every 10 seconds, at Pause, at End and at the plugin's end, as today. While one write is under way, a newer one takes the place of any that waits. From End on, each that is written has `ended`.

**An ended session is put away** in three steps:

1. Its `current.json` with `ended` is written, and waited for. What is under way is waited for first, and what waits is dropped, for this one is newer. **When it is refused, step 2 follows all the same.**
2. Its line is added to `sessions.jsonl`, with a line break before it if the last line was cut off. A full list is moved first (section 6).
3. `current.json` is removed.

So an ended session is in the list as soon as the list can be written, whatever happens to `current.json`. No write of the old session can come after step 3, since none waits after step 1 and none is made meanwhile.

**In one run nothing is looked for in the list:** the plugin knows by itself whether it added the line. So two short sessions with the same beginning and the same end both stay. The book has two such in line 15010.

**At the plugin's start** a session in `current.json` can be in the list already. The plugin looks for it in `sessions.jsonl` and in the lists that were moved:

| In `current.json` | It is put away already when a line | What happens to `current.json` then |
|---|---|---|
| a session with `ended` | is the same in every value | it is removed |
| a session with `ended` | has the same `started` and the same `ended`, and other values | as in the next row: it is moved and never removed |
| a session without `ended` | has the same `started` and is not shorter: its `seconds` are as many or more | it is moved to `current-in-the-list.json`, or `current-in-the-list-2.json` and so on, and never removed |

If there is no such line, a session with `ended` goes on with step 2, and one without is shown, paused.

- **The same beginning and end with other values** is what version 0.4.0 left when it was ended within a minute after End: it wrote `current.json` at the click, and added the line later, with what was told and seen meanwhile. The line is the newer one. Added after the review of step 6.
- **The same in every value** is asked twice: of the session as it lies in `current.json`, and as this version writes it. An item that an old version kept without its tab gets one when it is written.
- **When `sessions.jsonl` cannot be read at the start,** the line can be there. A session with `ended` then stays on the panel as one whose step 2 was refused, and each further try looks again before it adds the line. One without `ended` is shown, for nothing may be lost: it can then be there twice.
- **Step 1 is left out for a session with `ended` from the start,** also at a further try: it lies there with its end already, and nothing changes it any more. Written anew it could not be known again after a crash.

**Why the length and no moment:** `current.json` holds no moment but `started`. There is no time of the last save, and a pause leaves no trace. It holds `seconds`, the time that counted until then, rounded (`rust/tracker/src/session.rs`, `as_kept`). `started` with `seconds` added is earlier than the last moment by all the pauses. A session that had pauses, came back although it was in the list, and went on would therefore be taken for put away, and what was gained since would be lost. The length cannot err so: whoever plays on has more seconds than the line. It also does not change when the clock is set or the time zone is another.

**Where the length can be wrong,** and why the file is moved and not removed:

- **Two sessions that began in the same second.** The first has ended by then, so it lasted less than a second, and only a second session of less than a second is mistaken. A longer one has more seconds than the line.
- **A clock that was set back** to the very second in which an earlier session began. That one can be longer, and then the new one is not shown after a crash. The two files cannot tell this. The session is in `current-in-the-list.json`, whole.
- **A kept session from 0.4.0** has the same values in the same form, and `seconds` is there in every version. One below 0, which old versions could write, counts as 0.
- **Time that was taken back** because the player was away. The line can then be shorter than the last `current.json`, if that could not be written since. The session is then shown although it is in the list: twice, and not lost.

**A list that is no text** does not keep anything from working. It is then read with `readBytes`, line by line, and a line that is no text is passed over. A moved list that cannot be read at all is passed over too. If `sessions.jsonl` itself cannot be read, nothing can be added to it either: that is a refused step 2, as below.

**When step 3 is refused,** the session counts as put away all the same, for it is in the list. Nothing may wait for a file that perhaps can never be removed.

- The panel says so in words of its own: `the last session is saved, but its copy (current.json) could not be removed yet`. It does not say that the session could not be saved.
- A new session that begins writes its own `current.json` over the old one, at once and not only after 10 seconds. Once that is done the notice goes, and nothing is removed any more.
- Until a new session begins, removing is tried again after 10 seconds, at each click on Start or Clear, and at the plugin's end.
- It is the same where the file is to be moved to `current-in-the-list.json`. It is moved also when a later session ends before that worked, and never removed.
- Once a later session has ended and is not in the list yet, nothing is removed: it is written over the copy.

**What is still lost or there twice.** Everything that is not in this table is in the list once, or shown once.

| What happens | What is lost or doubled |
|---|---|
| The plugin is ended without a goodbye while a session runs | Lost: what came since the last save, 10 seconds at most and the time that a save takes. While saves are refused, all since the last one that worked |
| The same after the click on End, before the save that this click begins is done | The session comes back paused, without what came since the last save. Nothing is there twice |
| The same once that save is done, and before step 1 is | Lost: what was told of the session after the click on End. The session itself goes into the list at the next start, and does not come back paused |
| A gain is told within 2 seconds after the click on Pause, and the plugin is ended before the session goes on or ends, with a goodbye or without | Lost: that gain. It was shown, but a paused session is not saved again. It is so today |
| The same while step 1 and step 2 are both refused, or while step 2 goes on after step 1 was refused | The same: what the last `current.json` has comes back, and the rest is lost. There is no third place |
| Step 1 is refused, the line is added, and the plugin is ended before step 3 is done | Twice only if the last `current.json` has no `ended` and time was taken back. Else it is found |
| `current.json` may not be touched in this run, since it could not be opened or moved | Lost: a session that runs when the plugin ends, with a goodbye or without, and an ended one whose line could not be added. It is so today |
| Two sessions have the same beginning and the same end, and the plugin is ended between step 1 and step 2 of the second | Both lasted less than a second. Lost: the second, when they are the same in every value. Else it is in no list, and kept in `current-in-the-list.json` |
| The clock was set back to the second in which an earlier, longer session began, and the plugin is ended while the new one runs | Not shown, and kept in `current-in-the-list.json`. Lost if it can never be moved there and another session is written over it |
| At the start a list cannot be read: `sessions.jsonl` for a session without `ended`, or one that was moved for either, and the session is in it | Twice |
| The list was changed or taken away by a person while `current.json` still has the ended session | Twice |
| A new session begins while the old `current.json` cannot be removed nor written over, and the plugin is ended | Lost: the new session. The old one is found in the list |
| A click on Start waits, and the plugin is ended | The new session had not begun. Lost: what was gained since the click |
| The goodbye takes longer than the 2 seconds of the kit | As without a goodbye, from the step that was reached |

**Start and Clear take effect only when the ended session is put away,** so after step 2 and one try of step 3.

- Until then the panel shows the ended session, and no new one runs. So none can be lost.
- The new session counts from the time of the click. Events and states that come between the click and that moment are kept in their order and given to the session that stands then: the new one, or the old one when saving was refused.
- None of them is left out, also no state that shows nothing new: what an event means goes by the pictures before it. Silent from second 0 and away after 60, a player is found to be away by the picture of second 60. A gain of second 60.5 that is told late comes after that. Were that picture left out, the next one would show the absence, and the same gain would seem to be from before it and take it back.
- Each state that waits keeps the two settings for the player's absence as they were when it came. An event needs none of its own: it goes by what the states before it had.
- **Nothing in the plugin or the kit bounds how much waits.** The kit never gives up a use of a file while LeafPeek runs. LeafPeek in a browser answers each from memory in the step in which it takes it, and its states come from the same worker, so one without the other does not come. Under `leafpeek run` a file that another program holds is refused after some 2 seconds.
- Once a click has waited for more than 2 seconds, the panel and the card say `saving the last session…`. A notice about a file goes before it on the card, which has one line for both.
- Of several clicks that wait the last one holds, and the new session gets only what came after that one.
- A click that was made on the old drawing after the new session had begun does nothing. Else a second click on Start, or one on Clear, would take the new session away.
- Only then can a `current.json` of the new session be written, and after it no removal for the old one is begun. So cleaning up never removes the new one.
- When nothing has to be put away, they take effect at once.

**When step 2 is refused,** the ended session stays on the panel with the notice, and a click that waited is forgotten. It is tried again after 10 seconds and at each click on Start or Clear. Each try begins with step 1, since a message that came late can have changed the session, and the next start compares every value. A line that was added is never added again.

**When a save of the session that goes on is refused,** it is tried again after 10 seconds, also while the session is paused, and once more at the goodbye. Until now a paused one was not saved again until it went on.

**Where `current.json` must not be touched,** because it could not be opened or set aside at the start, steps 1 and 3 are left out, as today.

**Words for the player,** by the reason: "no room" gives `could not save the session: there is no room`, and every other gives `could not save the session: LeafPeek could not write the file`. A word that the plugin does not know counts as one of the others. In the brackets of the two notices about a kept session stands `LeafPeek could not read the file`, and `LeafPeek could not move the file` where it could not be set aside. Each notice is one line.

**At the plugin's end** it puts an ended session away, or keeps a running one, paused, and gives the promise back. A click that waits is forgotten: its session had not begun. The kit has 2 seconds for that. If it is ended before, the next start goes on from the files.

### 6. When the list of sessions reaches 1 MB

The size of a year, worked out with the form that the plugin writes and with names from the game's table:

| Kinds of items in a session | One session a day | Three a day | 1 MB is reached with three a day after |
|---|---|---|---|
| 5 | 0.23 MB | 0.69 MB | 526 days |
| 10 | 0.41 MB | 1.23 MB | 297 days |
| 30 | 1.12 MB | 3.37 MB | 108 days |
| 60 | 2.19 MB | 6.58 MB | 55 days |

The Rust version writes blanks between the values and needs about a tenth more. LeafPeek's first version is of December 2026, so such a file is hardly there yet.

- **Without a rule** the kit refuses the line, the session stays unsaved, and Start and Clear do nothing any more, for good.
- **The rule:** when the list and the new line together have more than 1,000,000 bytes, the plugin first moves `sessions.jsonl` to `sessions-1.jsonl`, `sessions-2.jsonl` and so on. Then it begins a new `sessions.jsonl`. The number is one above the highest there is, and not the next free one: so a higher number is newer, also after a player has removed a list.
- **A crash between the two** leaves `current.json` with its end, and the next start writes the line.
- **A list from before that is larger than 1 MB** is moved in the same way at the first end. Moving has no limit of size.
- **Why not another way:** a file that may grow beyond 1 MB would need a new rule in the core for every plugin. Writing the file smaller would mean to throw sessions away.
- **An older version of LeafPeek** reads `sessions.jsonl` alone. Going back to one is not supported, so nothing is done or tested for it.
- **All 5 MB used** is a year and a half away with 30 kinds of items three times a day. What happens then is question 1 below.

### 7. What goes, in one step

These change together, in one commit:

- **The browser:** `rust/web/src/plugins.rs` (the list and `made`), `web/library/src/reader/plugins/own.ts`, and the built file `plugins/built/progression_tracker.js`.
- **`leafpeek run`:** `rust/leafpeek/src/own_plugins.rs`. Its manifest moves from `OWN` to `WITH_THE_KIT`. The Tracker stays in `KEEP_DATA`, so it is off where the folder cannot be locked.
- **Gone:** `rust/tracker/`, `leafpeek/plugins/progression_tracker/`, and the package in `rust/Cargo.toml` and in those of `web`, `leafpeek` and `dev`.
- **Developers' programs:** what runs the Rust plugin or writes its book. The plan names each file.

**Before that step** the new plugin must not be found by LeafPeek. Every tool takes a folder with a `plugin.yaml` for a plugin that is in use. So the manifest is called `plugin.waiting.yaml` until then, and no built file is committed.

**A player's own file in the place of the Tracker** goes on working: the core goes by the plugin's name, and that stays.

### 8. Time and memory

The parent's limits, and what is known now:

| | Limit | Known |
|---|---|---|
| The plugin's own time for a state, 95 of 100 | 5 ms | 0.28 ms, 0.24 in the middle |
| The reader's work for a picture | 2 ms more | not measured |
| From a picture to the finished view | 20 ms more | not measured |
| Memory of one plugin with the item table | 45 MB | 40.7 for Party Quester, which has the same table |
| Memory of four plugins | 120 MB | 84 to 85 for four copies of Party Quester |
| From reading to the first drawing | 300 ms more | not measured |

The 0.28 ms are of a stand-in, not of the Tracker. It uses the kit's helpers, compares every slot with the last look, counts 60 names over 20 stretches at every picture, and draws a card of 13,393 letters. 3,000 states of the book were handed to it in Node on a Mac, at a load of 2.7. So there is room for a Tracker that is ten times slower.

**Memory is the limit that can be missed.** `gate.mjs` measures the real plugin before the change-over, with a session running, for the Tracker does little without one. It measures once more after a long session with many kinds of items.

There is no way out that is decided beforehand. If 45 MB are missed, the work stops and the numbers go to the owner.

### 9. What is not the same for a player

1. In the browser the Tracker appears a moment after the page, as Party Quester does.
2. `leafpeek run` needs Node 24 for it. Without it the Tracker is off and its page says why.
3. When the browser ends the part in which the plugins run, the Tracker starts again by itself. The session is then paused, with "kept from before; click Resume to go on", and up to 10 seconds of it are missing. Until now the Tracker was a part of the reader, and had no such end of its own.
4. The words after "could not save the session", and those in the brackets of a notice about a kept session. There is also a notice that did not exist: `the last session is saved, but its copy (current.json) could not be removed yet`. Until now it said "could not save the session" there too, although it was saved.
5. In local development alone: where a host starts LeafPeek with a time zone written as `AAA-14:00`, Node takes it for another one, so the time in the file is wrong there. Names such as `Asia/Tokyo` are right. Party Quester keeps no time, so this was not seen before.
6. When the plugin ends again and again, LeafPeek waits before it starts it again: not at all after the first end, then 5, 15, 30 and 60 seconds (`docs/browser-reader.md`). What is gained meanwhile does not count.
7. Start and Clear can show a moment late when the session before them is saved at that click. The new session still counts from the click. After 2 seconds the player reads `saving the last session…`. Added on 1 January 2027: the new session is not drawn during that wait, so afterwards items with equal counts can stand in another order than with a folder that answers at once, also in `sessions.jsonl`, while names and counts are the same. For the same reason two lines of the panel can differ after a long wait: the one that asks for the inventory, which goes by how long it has asked, and `EXP waits: level not read`.
8. When the Tracker is busy it gets only the newest state, and not each one between. Events and clicks all reach it, in their order.

### 10. Questions for the owner

Each has an assumption, and nothing waits for the answer.

1. **What happens when all 5 MB are full?** Assumed: nothing is deleted. The notice says that there is no room, and Start and Clear do nothing until there is some. A larger limit, or a page on which a player deletes old sessions, would be an item of its own, with more than a year of time.
2. **Should a session go on by itself after the browser ended the plugin (section 9, number 3)?** Assumed: no. It waits for Resume, as after every other interruption.

## Acceptance criteria

1. Every answer of the book is given, by the sources and by the built file, but for those in `tracker-otherwise.json`. These are all in the runs that section 2 names.
2. All 375 `tracker_bag` entries of `rust/books/tracker.jsonl` agree.
3. 3,000 bags and 400 whole evenings by chance, none of them in a book, are answered alike by both versions, but for the clicks that section 2 allows. The numbers used and the date stand in the item.
4. No line of a file in `rust/books/*.jsonl` or `*.jsonl.gz` differs from `main`.
5. Each test in the table of section 1 has one in TypeScript, and the plan's review finds it by name.
6. The parent's three tests for a plugin pass: it imports from its folder and the kit alone; it is checked without the types of the browser and of Node; its built file under another name draws the same in a real browser. Each fails when a line that breaks it is put in.
7. What is bought while a player's shop is open does not count, with a manifest that does not name `player_shop`.
8. The folder in `tests/from_0_4_0/folder/` opens in a real browser and under `leafpeek run`: the session shows with "Resume", and the setting that the player changed there, 3 minutes until they are away, counts. After End the old line of `sessions.jsonl` is there unchanged, the new one after it, and `current.json` is gone.
9. With a list of 999,900 bytes an ended session is saved in a new `sessions.jsonl`, the old one lies in `sessions-1.jsonl` to the last byte, and the next session starts. The same with a list of 1,300,000 bytes. Where `sessions-1.jsonl` was removed and `sessions-2.jsonl` is there, the next is `sessions-3.jsonl`.
10. For each step of saving: when the plugin ends during it or right after it, whether the step was still done or not, the next start has the session once, neither lost nor twice, but for what the table in section 5 names. The same where End was clicked while an earlier save was under way, and where the old `current.json` cannot be written or removed.
11. When saving or cleaning up is refused or takes long, an ended session is never lost by Start, Pause, End or Clear, and neither is the new one. The old one is saved once saving works again. Once its line is in the list, a `current.json` that can never be removed does not keep Start and Clear from working.
12. `grep -rn "tracker::" rust --include=*.rs` finds nothing, and no `Cargo.toml` names `leafpeek-tracker`.
13. A page lists four plugins, one of them "Progression Tracker", and so does `leafpeek run`.
14. All limits of section 8 hold in `gate.mjs`, with a running session, on the Mac. The numbers, the computer and the date stand in the item.
15. `cargo dev test`, `npm test`, `npm run test:browser` and the web app's `npm run test:full` pass on the Mac. On Windows `cargo dev test`, `npm test` and `npm run test:browser` pass.
16. No package from outside is new.

## Risks

- **The counting rule is subtle.** It is 1,400 lines, and a wrong order of names or a wrong rounding shows only in rare evenings. Against it: it is written first and alone, with a book of its own, and the 3,000 further evenings.
- **Saving that answers later is new behaviour,** which no book holds. Criteria 10 and 11 are tests of their own, and the class that saves is reviewed by itself.
- **Memory** is near its limit before a line is written. If it is missed, the numbers go to the owner (section 8).
- **The Debugger moves at the same time,** and both change many of the same files. The plan names them. The second to change over merges `main` first and runs everything again.
- **Developers' programs lose the Tracker,** because they run no JavaScript: the README's pictures of its card stay as they are until somebody makes them another way. Party Quester has the same gap.
