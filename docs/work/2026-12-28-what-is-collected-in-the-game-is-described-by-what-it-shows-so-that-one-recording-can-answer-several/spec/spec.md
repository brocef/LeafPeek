# Spec: what is collected is described by what it shows

Written 2026-12-28 for the version after 0.4.0, and made smaller the same day after two reviews. All code is Rust; paths are under `rust/` unless they say otherwise.

## Capability changes

- **New:** `tools/find-recordings`. A developer asks which recordings show something, and in which pictures.
- **Changed:** `tools/development-tasks`. A task says what it needs to see. The panel lists the task that answers most first, and says which others its result answers.
- **Changed:** `tools/cut-recordings`. A recording says what rests on it.
- **Taxonomy:** new `frame/recording/sight`, a thing that a picture can show, named by one word of a fixed list. Changed `frame/recording/collection-task`: it names the sights it needs.

## Problem

A task says what must be seen only in free text (`leafpeek/src/development/tasks.rs:10`), and a recording has one category and free notes (`frames/src/cutting.rs:240-249`). So nobody can ask "do we have this already?" but by reading notes and looking at pictures, and the panel cannot tell the owner that one recording would do for two tasks.

## Goals

1. The owner's example works: one recording does for tasks A, B and C, and the panel says so before it is made.
2. Before a task is written, a command says which recordings may answer it.
3. No task is closed without somebody having looked at the picture. That is an agent, never the owner.
4. A recording that a closed task rests on is not deleted by mistake.

## Non-goals

- **Writing into the data folder's `tasks/`.** Counting, discarding and `events.jsonl` stay as they are.
- **A list of recordings in the repository.** One session asks the other to search.
- **Words for what no task needs**, such as the minimap, which 76 of the 95 recordings on the Mac show.
- **Searching for names** of maps or items, and any change to categories, labels, guides or reports.
- **Recordings of a browser's pictures.** A header does not say that pictures came through a browser, so `shows` reads every recording as the game's own pictures and finds few words or none in these. They are not found by words, unless an agent adds some.

## Design

### The words

`tasks/words.txt` holds one line for each word: the word, `read` or `added`, and its meaning. **Read:** LeafPeek finds it in the picture. **Added:** an agent says it after looking.

| Word | Who | The picture shows |
|---|---|---|
| `own-shop` | read | the player's own shop, being set up or open, with an item in its list |
| `player-shop` | read | another player's shop |
| `inventory` | read | the inventory |
| `description` | read | an item's description |
| `equipment` | read with a description, added with To sell | the item described, or being put up for sale, is equipment |
| `to-sell` | added | the game's window To sell |
| `bundles` | read | a shop's row with two or more bundles of several items |
| `long-list` | read | a player's shop with more rows than fit |
| `before-play` | read | the login, the world and channel, or the characters |

**`equipment`** is read only from an item's description. While To sell is open the description is gone, so there LeafPeek never finds it and the agent adds it. In `words.txt` it counts as `read`.

An agent may add any other `read` word too, where LeafPeek misses it.

**A new word** is a common noun for something on the game's screen, never the name of an item, a map or a person. It is added with the task that needs it. A test allows at most 12 words, so that a longer list is somebody's decision.

### What a recording shows

`about.json` gets a field `shows`. For each word that was looked for, it holds the numbers of the pictures that show it, as ranges. LeafPeek's own words and the added ones stand apart, with the version of LeafPeek that read them.

- **Looked for and not seen** is a word with no pictures. **Not looked for** is a word that is missing.
- **Several words are shown together** when one picture has them all. A time between two pictures never counts.
- **A cut part needs no change:** its pictures keep their names (`frames/src/cutting.rs:194-201`), so the numbers stay true.

### What rests on a recording

`about.json` also gets `needed_by`: the work items and tests that rest on the recording. `leafpeek recording describe NAME --needed-by REFERENCE` adds one, and `--not-needed` removes all and prints them; `--category` may then be left out. A cut part starts without any.

`list` and `find` show it. The check before deleting in docs/recordings.md asks for it: **a recording with such a line is not deleted.** So what a closed task rests on stays.

### What a task needs

| New field | Meaning |
|---|---|
| `shows` | a list; each line is the words that one picture must show together |
| `besides` | one sentence: what the words cannot say, such as "a Pass in the Etc tab", "1920 x 1080" or "the mouse is off the inventory" |

Every task in the repository has one or both; a test checks that and refuses an unknown word. The program still loads a file without them.

**More exact answers more general.** Further words do no harm: "equipment being put up" is `own-shop to-sell equipment`, and so answers "any item being put up", `own-shop to-sell`.

**A recording** answers a task when it has a picture for each line. A capture never answers a task for a recording.

### The commands

**`leafpeek recording shows NAME`** reads every picture, keeps the words, and prints them with picture numbers and seconds. Then it names the open tasks that the recording may answer, with their `besides`, and apart from them the tasks without `shows`, which it cannot judge. Without a name it reads all recordings.

- `--add "to-sell equipment" --pictures 49-84` keeps what an agent saw.
- `--not-seen "to-sell"` keeps that an agent looked and it is not there.
- It keeps words only for a recording in `recordings/` that has a category. For a task's result, and for a capture without a category, it only prints: a further file in the capture's folder would exempt it from the limit for ever (`frames/src/keeping.rs`).

**`leafpeek recording find "own-shop to-sell"`**, or **`find --task ID`**, changes nothing and prints three lists:

1. **Shows it:** the recording, the pictures, their size, the computer, and what rests on it. It says when a newer LeafPeek than the one that read it is running, since that one may see more.
2. **Nobody has looked:** an asked word was not looked for, and the others are there. `equipment` beside `to-sell` counts as not looked for until somebody says it.
3. **Not read yet:** recordings, captures and results of tasks without words.

**The other computer:** each session searches its own. One asks the other to run `find`, in a comment on the work item.

### In the panel

- **Order:** a task whose result answers more of the others comes first; equal ones by name.
- **On a task that another one's result answers:** `A result of "Any item put up" answers this too`, from the start. If one word more is needed: `A result of "Any item put up" answers this too, if equipment is in the same picture`.
- **On the wider task**, for that one word: `With equipment in the same picture it answers "Price window with equipment" too`.

With several lines in `shows`, it is said only where each line of the wider task has what the other one asks for.

A task with `besides`, or for another computer, is never said to be answered by another.

Every 10 seconds, while nothing is under way, the panel reads the task files again. A closed task leaves it and a new one appears, without a restart, once the owner's copy of the repository has the change. The panel stays on its task while that exists.

### Who closes a task

The agent `collected-data-processor` (`.claude/agents/collected-data-processor.md`), as its file says: by the task's file in `tasks/`. **A narrowed task**, also one whose amount is partly there, asks for the rest under a new id. The owner confirms nothing.

What changes in the agent's file once this is built:

| Its step | Change |
|---|---|
| 5, the other tasks | `shows` names those to begin with; it reads those that `shows` cannot judge itself. For what is still missing, `find --task` in place of the notes in `recording list` |
| 8, sorting | after cutting, run `shows` on the kept part, compare its words with the pictures, and add what is missing or was not seen. A missing `read` word is a finding |
| Closing and narrowing | add the work item to the kept recording with `describe --needed-by`. A new task's file has `shows` or `besides` |
| Never delete | nor a recording with `needed_by` |
| `tests/test_tasks.py` | goes with Python. Instead, in `rust/`: `cargo test -p leafpeek --lib development::tasks`. If the switch has changed that line already, nothing is left to do |

### The recordings there are

On each computer an agent gives a category to what has none and shall stay, runs `shows` without a name, and looks at the recordings with a shop and at `own-shop-open`. It adds `needed_by` where a test or a work item names the recording.

## The owner's example

Tried by hand on the recording `to-sell-equipment`, with the readers of version 0.3 and the window To sell found by eye.

| Task | Kind | `shows` |
|---|---|---|
| A, Any item put up | recording | `own-shop to-sell` |
| B, Items in your shop | capture | `own-shop` |
| C, Price window with equipment | capture | `own-shop to-sell equipment` |

1. The panel opens on A, the first of the three, though its name may come last. It says: `With equipment in the same picture it answers "Price window with equipment" too`.
2. The owner looks at B and C with Next. B says `A result of "Any item put up" answers this too`; C says the same, `if equipment is in the same picture`. So the owner makes neither.
3. They record themself putting up a piece of equipment. A says `1 of 1`. B and C still say `0 of 1`, with their rows.
4. The agent looks at the recording, keeps it, runs `shows` and adds `to-sell equipment` for the pictures with the window. Picture 49, at 12.2 seconds, shows all three words. `shows` names A, B and C.
5. The agent writes the three work items on the recording's `needed_by` line and deletes the three task files.
6. Once the owner's copy has that change, A, B and C leave the panel within 10 seconds. The owner did one recording and confirmed nothing.

## Trial on tasks and recordings

Read from every sixth picture of the 95 recordings on the Mac. "Matches" counts today's recordings, so some were made after the task.

| Task | Needs | Matches | Result |
|---|---|---|---|
| `own-shop-two-bundles` | `own-shop bundles` | 4 | **the search saves nothing, the panel would have:** the owner made this capture 35 seconds before they began `to-sell-bundle`, which contains it. With `own-shop bundles` among its own lines that task would have come first, and this one would have said so |
| `to-sell-equipment` | `own-shop to-sell equipment` | itself and `to-sell-items` | its equipment is in `to-sell-items` too, and the panel would have said so, had the task asked for equipment alone. It also asked for throwing stars, which need `besides`, and then the panel says nothing. The Windows session's older cuts would be found there, if somebody had added `to-sell` |
| `market-value-item`, 5 captures | `own-shop inventory description` | 3 | would be saved today |
| `to-sell-items` | `own-shop to-sell` | itself and 2 others | no saving: it was the first of its kind |
| `shop-scrolling` | `player-shop long-list` | 2 | no saving: only captures existed then, and they are rightly not offered |
| `before-play-2560` | `before-play`, `besides` 2560 x 1440 | 3 | 3 wrong offers; the size printed beside them shows it at once |
| `worn-item-taller-description` | `player-shop description equipment`, `besides` | 1 | 1 wrong offer; the agent sees it in the picture |
| `coupon-picked-up` (open) | `inventory`, `besides` | 24 | **fails:** too many offers, all wrong |
| `win-minimap-letters`, `win-player-away`, `shop-hovers-browser-windows` (open) | `besides` only | none | **no help** |

It helps with windows and scenes, above all shops. It does not help where a task is about one name, letter or setting. Of the nine tasks open today it would save none.

Two things the recordings taught: `own-shop-open` plainly shows the own shop, but gets no word, since its picture is slightly blurred. And `bundles` is seen in three recordings from their first picture, because the shop held such rows before: a word says what is seen, not what the player just did.

## Acceptance criteria

1. With the example's three task files, the panel lists A before B and C and shows the rows above. It says of no task with `besides`, and of none for another computer, that another answers it.
2. A task file that is deleted leaves the open panel within 10 seconds, and a new one appears; neither happens during a recording, a countdown or a discard.
3. For a test's recording of an own shop, `shows` names task B. After `--add "to-sell equipment"` for some of its pictures it names A, B and C.
4. Two words shown only in different pictures are not shown together: `find` for both does not list the recording under "Shows it".
5. `find "own-shop to-sell"` lists a recording with only `own-shop` under "Nobody has looked"; after `--not-seen "to-sell"` it lists it nowhere.
6. A recording without words is under "Not read yet". One read by an older version is marked so.
7. `shows` on a capture without a category, and on a task's result, writes nothing; the limit still deletes that capture. `find` writes nothing at all.
8. A part cut from a recording shows the same words in the same pictures, and has no `needed_by`.
9. Reading again keeps added words. `describe` keeps the words and `needed_by`, and `list` and `find` show the latter.
10. A test fails for a task with an unknown word or with neither `shows` nor `besides`, for more than 12 words, for a word that is the name of an item or a map in the tables, and for a `read` word that no code finds.
11. On the Mac, picture 49 of `to-sell-equipment` shows `own-shop`, and `find "own-shop bundles"` lists the four recordings of the trial.
12. On both computers every recording with a category was read, and those that tests or open work items name have `needed_by`.
13. The agent's file has the changes listed above.

## Risks

- **It may save little.** The trial is honest about that. The panel's rows and order cost least and help first, so they are built first.
- **`needed_by` is only as good as who writes it.** The search for the name in the repository stays part of the check before deleting.
- **A closed task leaves the panel only after the merge** and once the owner's copy has it. Until then its row still says what answers it.
- **A reader changes within one version** in a working copy, and the version kept does not tell. Whoever changes a reader runs `shows` again.
