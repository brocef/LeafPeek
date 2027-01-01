# Spec: the Progression Tracker is written with the plugin kit

"The parent" is the item [one kit for every plugin](../../2026-12-29-leafpeek-s-own-plugins-are-written-with-the-same-kit-that-other-developers-get-apart-from-the-core-and-not/spec/spec.md). "The book" is `rust/books/tracker-played.jsonl.gz`.

## Capability changes

| Capability | Change |
|---|---|
| `plugins/progression-tracker` | The same for a player in the browser. It has a version of its own. `leafpeek run` needs Node 24 for it, as for Party Quester. Ended sessions can lie in more than one file. |
| `plugins/write-one` | The kit gets two small things for every author: a `Presence` whose waiting time can be changed, and the reason of a refused file as one word. |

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

**One comparison more, while both versions exist.** `cargo dev write-played tracker --tries <first> <last> <file>` writes a book of evenings by chance. The Rust version plays 3,000 that no book has, and the new plugin answers them. They are about the bag, the messages of items and the end, and not about pauses or EXP. The file is not committed. This cannot be done later.

### 2. How the book is played

- `playBook` of the kit refuses a book with files (`web/plugin-kit/src/book.ts`). A new function beside it, `playBookInTurn`, waits after each message until the plugin has done what it began, as `playInTurn` does.
- **Files.** It lays what the book lays. A folder in a file's place is a file that LeafPeek refuses with "failed". A `.json` is compared by its value, a `.jsonl` by the value of each line, as the book's own description asks.
- **Old rows.** The Rust version sends 106,982 rows in the form from before parts, `{"parts", "colour"}`. The kit has no such form. The core turns each into a `row` part that is monospaced, without a mark, with a tone for its colour (`rust/types/src/ui/check/parts.rs:117`). The function does the same to the book's answer before it compares. A test holds the two to each other.
- **The system's own words** at the end of a notice about a file do not count, as the book's description says.
- **Answers that are otherwise** stand one by one in `plugins/test/tracker-otherwise.json`, each with its line, reason and new answer, as Party Quester has them. A test finds an entry that is not needed any more. Expected are only these, all in the two runs "a session that cannot be saved" and "a kept session that cannot be opened":
  - the notice comes one drawing later, since the refusal does;
  - a click on Start or Clear that succeeds after a refusal takes effect one drawing later;
  - there is no `current.json.new` any more.

  Any other difference is a fault, or comes back to this spec.

### 3. What the kit lacks

Each is a change for every author, in a step of its own, with its text in `docs/plugins.md`.

1. **`Presence.awayAfter` can be set.** Today it is fixed when a `Presence` is made (`helpers/presence.ts`). A player can change "minutes until you are away" in the middle of a silence, and the Tracker must not forget since when it lasts. The Rust helper allows it (`rust/helpers/src/presence.rs:47`).
2. **An error of `leafpeek.files` has a `reason`,** one of the words that the kit has inside already: `"no room"`, `"too large"`, `"failed"` and so on, and a new one, `"no text"`. Today the reason stands only in a sentence for authors. A plugin cannot tell its player in a few words what is wrong.
3. **For tests: `playBookInTurn`,** above.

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

- **At the start** the plugin's function is asynchronous. It reads `current.json` before it is ready, sets a damaged one aside, and finishes an end that was cut off. So the first drawing is that of the Rust version.
- **`current.json`** is written every 10 seconds, at Pause, at End and at the plugin's end, as today. While one write is under way, a newer one takes the place of any that waits.
- **An ended session** goes this way: read `sessions.jsonl`; if its last line is this session already, leave it; else add the line, with a line break before it if the last line was cut off; then remove `current.json`. It is the order of today, so a crash between two steps loses nothing and writes nothing twice.
- **Start and Clear while the ended session is being saved** take effect at once. The ended session stays in memory until its line is there, and the new one's `current.json` is not written before that.
- **When it is refused,** the ended session comes back to the panel with the notice, and a session that was just begun is dropped. The Rust version would not have begun it. It is tried again after 10 seconds and at each click on Start or Clear. Such a click takes effect once the line is there.
- **Words for the player,** by the reason: "no room" gives `could not save the session: there is no room`, and every other gives `could not save the session: LeafPeek could not write the file`. The notice is one line.
- **At the plugin's end** it writes what is not saved and gives the promise back. The kit has 2 seconds for that.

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
- **The rule:** when the list and the new line together have more than 1,000,000 bytes, the plugin first moves `sessions.jsonl` to the next free name, `sessions-1.jsonl`, `sessions-2.jsonl` and so on. Then it begins a new `sessions.jsonl`. A higher number is newer.
- **A crash between the two** leaves `current.json` with its end, and the next start writes the line.
- **A list from before that is larger than 1 MB** is moved in the same way at the first end. Moving has no limit of size.
- **Why not another way:** a file that may grow beyond 1 MB would need a new rule in the core for every plugin. Writing the file smaller would mean to throw sessions away.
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

**Memory is the limit that can be missed.** `gate.mjs` measures the real plugin before the change-over, with a session running, for the Tracker does little without one.

### 9. What is not the same for a player

1. In the browser the Tracker appears a moment after the page, as Party Quester does.
2. `leafpeek run` needs Node 24 for it. Without it the Tracker is off and its page says why.
3. When the browser ends the part in which the plugins run, the Tracker starts again by itself. The session is then paused, with "kept from before; click Resume to go on", and up to 10 seconds of it are missing. Until now the Tracker was a part of the reader, and had no such end of its own.
4. The words after "could not save the session".
5. In local development alone: where a host starts LeafPeek with a time zone written as `AAA-14:00`, Node takes it for another one, so the time in the file is wrong there. Names such as `Asia/Tokyo` are right. Party Quester keeps no time, so this was not seen before.

### 10. Questions for the owner

Each has an assumption, and nothing waits for the answer.

1. **What happens when all 5 MB are full?** Assumed: nothing is deleted. The notice says that there is no room, and Start and Clear do nothing until there is some. A larger limit, or a page on which a player deletes old sessions, would be an item of its own, with more than a year of time.
2. **Should a session go on by itself after the browser ended the plugin (section 9, number 3)?** Assumed: no. It waits for Resume, as after every other interruption.

## Acceptance criteria

1. Every answer of the book is given, by the sources and by the built file, but for those in `tracker-otherwise.json`. These are all in the two runs that section 2 names.
2. All 375 `tracker_bag` entries of `rust/books/tracker.jsonl` agree.
3. 3,000 evenings by chance that no book has are answered alike by both versions. The numbers used and the date stand in the item.
4. No line of a file in `rust/books/*.jsonl` or `*.jsonl.gz` differs from `main`.
5. Each test in the table of section 1 has one in TypeScript, and the plan's review finds it by name.
6. The parent's three tests for a plugin pass: it imports from its folder and the kit alone; it is checked without the types of the browser and of Node; its built file under another name draws the same in a real browser. Each fails when a line that breaks it is put in.
7. What is bought while a player's shop is open does not count, with a manifest that does not name `player_shop`.
8. The folder in `tests/from_0_4_0/folder/` opens in a real browser and under `leafpeek run`: the session shows with "Resume", and the setting "4 minutes" counts. After End the old line of `sessions.jsonl` is there unchanged, the new one after it, and `current.json` is gone.
9. With a list of 999,900 bytes an ended session is saved in a new `sessions.jsonl`, the old one lies in `sessions-1.jsonl` to the last byte, and the next session starts. The same with a list of 1,300,000 bytes.
10. For each step of saving: when the plugin ends right after it, the next start has the session once, neither lost nor twice.
11. When saving is refused, an ended session is never lost by Start or Clear, and it is saved once saving works again.
12. `grep -rn "tracker::" rust --include=*.rs` finds nothing, and no `Cargo.toml` names `leafpeek-tracker`.
13. A page lists four plugins, one of them "Progression Tracker", and so does `leafpeek run`.
14. All limits of section 8 hold in `gate.mjs`, with a running session, on the Mac. The numbers, the computer and the date stand in the item.
15. `cargo dev test`, `npm test`, `npm run test:browser` and the web app's `npm run test:full` pass on the Mac. On Windows `cargo dev test`, `npm test` and `npm run test:browser` pass.
16. No package from outside is new.

## Risks

- **The counting rule is subtle.** It is 1,400 lines, and a wrong order of names or a wrong rounding shows only in rare evenings. Against it: it is written first and alone, with a book of its own, and the 3,000 further evenings.
- **Saving that answers later is new behaviour,** which no book holds. Criteria 10 and 11 are tests of their own, and the class that saves is reviewed by itself.
- **Memory** is near its limit before a line is written. If it is missed: do without the table of items, by showing a kept item without its tab, which touches only files of an older version. That would be a difference for the owner to allow.
- **The Debugger moves at the same time,** and both change many of the same files. The plan names them. The second to change over merges `main` first and runs everything again.
- **Developers' programs lose the Tracker,** because they run no JavaScript: the README's pictures of its card stay as they are until somebody makes them another way. Party Quester has the same gap.
