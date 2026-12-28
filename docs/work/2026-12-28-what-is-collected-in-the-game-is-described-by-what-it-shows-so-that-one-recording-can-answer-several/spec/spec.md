# Spec: what is collected is described by what it shows

Written 2026-12-28 for the version after 0.4.0. All code is Rust; paths are under `rust/` unless they say otherwise.

## Capability changes

- **New:** `tools/find-recordings`. A developer asks which recordings show something, and gives one moment of a recording to a task as its result.
- **Changed:** `tools/development-tasks`. A task says what it needs to see, and the panel says which other tasks a result may count for.
- **Changed:** `tools/cut-recordings`. A part keeps the words of its own seconds.
- **Taxonomy:** new `frame/recording/sight`, a thing that a picture can show, named by one word of a fixed list. Changed `frame/recording/collection-task`: it names the sights it needs.

## Problem

A result counts for one task only, by its folder and its notes `task <id>` (`host/src/collecting/results.rs:41-72`). A task's fields say nothing of what must be seen, except in free text (`leafpeek/src/development/tasks.rs:10`). A recording has one category and free notes (`frames/src/cutting.rs:240-249`). So nobody can ask "do we have this already?" but by reading notes and looking at pictures.

On 2026-12-28 one recording answered two tasks, and older cuts on the Windows computer answered most of a third. Both were found by hand.

## Goals

1. The owner's example works: one recording counts for tasks A, B and C.
2. Before a task is written, a command says which recordings may answer it, on this computer and on the other.
3. No task is closed without somebody having looked at the picture. That is an agent, never the owner.
4. LeafPeek finds most words by itself.
5. Nothing that a finished task rests on is lost when a recording is deleted.

## Non-goals

Left out, since the example and the trial below do not need them:

- **Searching for names** (a map, an item). A task for a map often exists because its name does not read yet.
- **Pictures from a browser** (`browser-check/`). They are no recordings.
- **Words for the mouse, a cooldown, a dragged item, level-ups and deaths.** `besides` (below) says the first three; the categories `level-up` and `death` find the last two.
- **Reading while the owner records**, so that the panel could say at once what a recording shows.
- **Moving recordings into other folders**, and any change to labels, guides or reports.
- **Copying pictures between the two computers.**

## Design

### The words

`tasks/words.txt` holds one line for each word: the word, `read` or `added`, and its meaning. **Read** means that LeafPeek finds it in the pictures. **Added** means that an agent says it after looking.

| Word | Who | The picture shows |
|---|---|---|
| `own-shop` | read | the player's own shop, being set up or open, with an item in its list |
| `player-shop` | read | another player's shop |
| `npc-shop` | read | a shop of the game |
| `inventory` | read | the inventory |
| `description` | read | an item's description |
| `equipment` | read | the item described, or being put up for sale, is equipment |
| `to-sell` | added | the game's window To sell |
| `bundles` | read | a shop's row with two or more bundles of several items |
| `long-list` | read | a player's shop with more rows than fit |
| `minimap` | read | the minimap, open |
| `gain-message` | read | a message about EXP, mesos or an item gained |
| `before-play` | read | the login, the world and channel, or the characters |
| `channel-window` | read | the window Change Channel |

An agent may add a `read` word too, where LeafPeek misses it. With `to-sell`, `equipment` is always added by the agent, because the description is gone by then.

**Who adds a word to the list:** the agent that writes a task which needs it, in the same commit. A word that no task needs is not added. When a reader for the window To sell exists, its line changes from `added` to `read`.

### What a recording shows

A recording's `about.json` gets a field `shows`: for each word, the seconds from and to which it is seen, with LeafPeek's own words and the added ones apart. Reading a recording again replaces only LeafPeek's own.

A **moment** is a time at which several words are true together.

### What a task needs

A task file gets three new fields:

| Field | Meaning |
|---|---|
| `shows` | a list; each line is the words that **one picture** must show together |
| `besides` | one sentence: what the words cannot say, such as "a Pass in the Etc tab" or "the mouse is off the inventory" |
| `size` | the game's picture, such as `2560x1440`; left out for any size |

`platform` stays as it is. Every task in the repository has `shows`, `besides` or both; a test checks that and refuses a word that is not in the list. The program still loads a file without them.

**More exact answers more general.** A moment answers a line when it shows all its words. Further words do no harm. "Any item being put up" is `own-shop to-sell`; "equipment being put up" is `own-shop to-sell equipment`, and so answers both. No order of words has to be kept anywhere.

**One moment is enough for a capture.** A task for a recording needs a stretch with at least two pictures that holds a moment for each of its lines. A capture never answers a task for a recording.

**An amount above 1** needs that many results. Each moment given to the task is one, and the agent sees that they differ as the task asks.

### Three commands

All three are actions of `leafpeek recording`.

**`shows [NAME]`** reads every picture of the recording, keeps the words and prints them with their seconds. Then it names the open tasks that the recording may answer, with the seconds and their `besides`, and apart from them the tasks that it cannot judge, because they have no `shows`. Without a name it does this for every recording and task result.
`shows NAME --add "to-sell equipment" --start 12 --end 21` keeps words that an agent saw.

**`find "own-shop to-sell"`** or **`find --task ID`** searches before a task is written. It prints three lists:

1. **Shows it:** recording, seconds and size.
2. **Nobody has looked:** recordings without an `added` word that is asked for, which show the other words. `equipment` is not required there, since with `to-sell` an agent has to add it too.
3. **The other computer:** how many recordings there show it, from its list in the repository.

**`answer TASK NAME --start S [--end E]`** gives a moment to a task, once the agent has looked at the picture. It cuts the moment into the task's own folder as its next result: for a capture the one picture nearest to S. It refuses when the words, the computer, the size or the kind do not fit, and says which.

An answer is therefore an ordinary result. The panel counts it, and `task-folders` lists it. No second way of counting is needed.

Its line in `tasks/events.jsonl` has the `kind` `answer`, not `capture` or `record`. Each other saved `result` line starts an agent that processes it; an answer was looked at already, so it starts none. A `complete` line follows as usual.

### Who confirms

- **LeafPeek** only proposes. Neither `shows` nor `find` changes a task.
- **The agent `collected-data-processor`** (`.claude/agents/collected-data-processor.md`) is started for each result. It gives the words that LeafPeek cannot read, looks at the picture, reads `besides` and the instructions, and confirms with `answer`. It then closes the tasks, or narrows them to what is missing.
- **The owner** confirms nothing. Discard Last still takes back a wrong answer.

### Closing and narrowing

| What the result shows | What the agent does |
|---|---|
| All that a task needs | `answer`, then it deletes the task's file |
| Some of the amount, such as 3 of 5 | `answer` for each. The task stays as it is, and the panel says `3 of 5` |
| Some of the lines of `shows`, or a part of `besides` | no `answer`, which would refuse a missing line. A new task with a new id asks for the rest, and the old file goes |
| Nothing certain | the task stays |

**A narrowed task keeps what was answered** in two places: the part that shows it stays in `recordings/` under a name of its own, with its words, and the comment in the new task's file and in the work item name that part. The new task counts from 0, for the rest only.

**The results of a closed task stay until its file is gone from the owner's copy of the repository**, that is, until the merge. If they went earlier, the panel would fall back to `0 of 1` and ask again. Answers take no extra space meanwhile, since they share their pictures. After the merge `task-folders` lists the folder as one without a task file, and it is deleted as docs/recordings.md says.

### What must change in the agent's file

Once this is built, in `.claude/agents/collected-data-processor.md`:

| Its step | Change |
|---|---|
| Description | one agent for each saved `result` line, **but none for the `kind` `answer`** |
| 3, LeafPeek's readers | add: run `leafpeek recording shows <path>`, compare its words with the pictures, and add with `--add` what it misses, `to-sell` above all. A `read` word that is missing is also a finding |
| 5, the other tasks | begin with the tasks that `shows` names, then read those that it says it cannot judge. For what is still missing, `leafpeek recording find --task <id>` in place of reading the notes in `recording list`. Its third list says whether to ask the other computer |
| 8, sorting | after the words are given, since the cut part keeps them. The note no longer has to repeat them |
| 10, tidying up | its rule, to leave the result folder until the task's file is gone from the owner's copy, holds for the folders of the other tasks it answered too |
| Closing | run `answer` for each other task before deleting its file, so that the panel shows it at once |
| Narrowing | not for an amount that is partly there: `answer` what there is, and keep the task. The new task's file has `shows`, `besides` and `size` for what is missing only |
| Every condition counts | `answer` checks the words, the computer, the size and the kind. The agent still checks `besides`, the instructions, and that several results differ |
| Finishing | commit `tasks/shown-<computer>.txt` with the rest, after reading it |

The rest of the file stays: looking at the pictures itself, leaving a task when in doubt, and what it never does.

### In the panel

For the task shown, up to two rows are added. They are worked out from the task files alone, so they are there before the owner records:

- `Also counts for: Items in your own shop`, for each open task whose needs this one covers.
- `With equipment it also counts for: Price window with equipment`, for a task that needs more words at the same moment.

A task with `besides` is never named in these rows, because the words do not say all that it needs. The same holds for a task whose computer or size is not sure to fit.

On a task that another one covers, a row says `A result of "Adding an item" may answer this: an agent checks it`, once that other task has a result.

Every 10 seconds, while nothing is under way, the panel reads the task files again and counts the results of the task shown; it also counts on Previous and Next. So an answer shows without a restart, and so does a task that was closed or narrowed, once the owner's copy of the repository has the change. The panel stays on its task while that task exists.

### The other computer

`shows` also writes `tasks/shown-mac.txt` or `tasks/shown-windows.txt`, which are committed. A line has a size, words seen together, and how many recordings and captures show them:

    1366x768 | own-shop inventory description equipment | 2 recordings, 0 captures

**Only these may be in it:** words of the list, sizes and counts. No recording's name, time, map, item, character or note. A test refuses any other text.

To get such a picture, the agent writes a comment on the work item. The session on the other computer runs `find` and `answer` there, and says in the item what it saw.

### What becomes of what there is

| Today | Afterwards |
|---|---|
| Categories | stay, for what they do now: a capture with one is kept, and `to-remove` marks leftovers. They no longer have to say what is seen, so no new ones are made for that |
| Notes | stay, for people |
| Labels | stay; they hold exact values for tests |
| Folders by task, `events.jsonl` | stay as they are |
| Deleting | stays as it is. An answer is a cut, and a cut keeps its pictures when the original is deleted (`frames/src/cutting.rs:3-4`) |

A part cut from a recording keeps the words of its own seconds, counted from its new start.

### The recordings there are

An agent runs `shows` without a name once on each computer. Then it looks at the recordings without any word and at those with a shop, adds what is missing, and commits the list.

On the Mac that is about 95 recordings, 10 of them without a word. Reading every sixth picture of all took 47 seconds with version 0.3 on 2026-12-28, so all pictures take a few minutes.

## The owner's example

Tried on the recording `to-sell-equipment` with the readers of version 0.3.

| Task | Kind | `shows` |
|---|---|---|
| A, any item put up | recording | `own-shop to-sell` |
| B, items in your shop | capture | `own-shop` |
| C, price window with equipment | capture | `own-shop to-sell equipment` |

1. The panel shows A, and under it: `Also counts for: B` and `With equipment it also counts for: C`.
2. The owner records themself putting up a piece of equipment. A says `1 of 1`.
3. B says that a result of A may answer it, and that an agent checks.
4. The agent runs `shows`. LeafPeek finds `own-shop` in the whole recording. The agent sees the window from about 12 to 21 seconds and adds `to-sell equipment` there.
5. `shows` now names B and C. The agent runs `answer` for each, at 12.2 seconds.
6. Within 10 seconds B and C say `1 of 1`. The owner did nothing for them.

## Trial on tasks and recordings

The words were read by the readers of version 0.3 from every sixth picture of the 95 recordings on the Mac; `to-sell` was seen by eye. "Matches" counts today's recordings, so some were made after the task.

| Task | Needs | Matches | Result |
|---|---|---|---|
| `own-shop-two-bundles` | `own-shop bundles` | 4 | **saves the capture**: `to-sell-bundle` answers it |
| `to-sell-equipment` | `own-shop to-sell equipment` | itself, and `to-sell-items` | **saves most of it**: the Windows list would have named the cuts there. Throwing stars need `besides` |
| `market-value-item` (5 captures) | `own-shop inventory description` | 3 | **would save it today**: they show several items |
| `to-sell-items` | `own-shop inventory description`, `own-shop to-sell` | 3 | no saving: it was the first of its kind |
| `before-play-2560` | `before-play`, size 2560x1440 | 0 | right: the 3 at another size are not offered |
| `shop-scrolling` | `player-shop long-list` | 2 | no saving: when it was asked there were only captures, which are rightly not offered |
| `worn-item-taller-description` | `player-shop description equipment` | 1 | **a wrong offer**: the box is not near the bottom. `besides` says so, and the agent turns it down |
| `coupon-picked-up` (open) | `inventory minimap` | 19 | **fails**: all wrong. Only the names would tell |
| `win-minimap-letters` (open) | `minimap` | 76 on the Mac | **fails**: the word is too common to help |
| `win-player-away` (open) | `besides` only | none | **no help**: nothing special is seen |
| `shop-hovers-browser-windows` (open) | `besides` only | none | **no help**: it needs a browser's pictures |

What the recordings taught:

- **`own-shop-open` gets no word at all**, though it plainly shows the own shop: its picture is slightly blurred. So an agent must be able to add `read` words, and looks at recordings without any.
- **`bundles` is seen in all three `to-sell-` recordings from their first picture**, since the shop held such rows before. A word says what is seen, not what the player just did.

The design helps with windows and scenes, above all shops. It does not help where a task is about one name, one letter or one setting.

## Acceptance criteria

1. With the three task files of the example and a test's recording of an own shop, `shows` names task B, and neither A nor C. After `--add "to-sell equipment"` over at least two pictures it names all three.
2. After `answer` for B and C, each has the result `<id>-1` with one picture and the notes `task <id>`; the panel's count is 1 for both; `events.jsonl` has a `result` line with the `kind` `answer` and a `complete` line for each.
3. When the original recording is deleted after that, both results can still be read.
4. `answer` changes nothing and exits 1, naming the reason, for each of: a missing word, the wrong computer, the wrong size, a one-picture recording for a recording task.
5. `find "own-shop to-sell"` lists a recording with only `own-shop` under "Nobody has looked", and not under "Shows it".
6. A part cut from seconds 10 to 20 has a word seen from 12 to 25 as 2 to 10.
7. Reading a recording again keeps the added words. `describe` keeps all of them.
8. The panel shows `Also counts for` and `With … it also counts for` as in the example, and names no task that has `besides`.
9. A test fails for a task in `tasks/` with an unknown word, or with neither `shows` nor `besides`; and for each `read` word without code that finds it.
10. A test fails when a `tasks/shown-*.txt` holds anything but sizes, words of the list and counts.
11. On the Mac, `shows` for `to-sell-equipment` finds `own-shop` at 12.2 seconds, and `find "own-shop bundles"` lists `own-shop-two-bundles`, `to-sell-bundle`, `to-sell-equipment` and `to-sell-items`.
12. Every recording on both computers was read once, and both lists are committed.
13. `shows` names a task that has only `besides` under those it cannot judge.
14. With the panel open, a task file that is deleted is no longer listed within 10 seconds, and a new one is, without a restart; not while a recording, a countdown or a discard is under way.
15. The Development plugin cannot ask for the `kind` `answer`: the host refuses it.
16. The agent's file has the changes listed above.

## Risks

- **Words that are too general** make many offers. `besides` keeps such tasks out of the panel, and `find` shows how many match before the task is written.
- **An agent answers without looking.** The command cannot know. docs/recordings.md says it first, and the result is there for a reviewer to open.
- **No agent is running.** B and C then stay open, and the row says what they wait for. The owner may still collect them.
- **Two agents process two results at once.** Both may answer the same task. Each answer gets its own number, a name that is taken is refused, and one result too many does no harm. Both also write the computer's list: whoever merges second runs `shows` again.
- **A list in the repository is old.** It is only a hint: the other computer searches its own recordings before it answers.
- **A repeated `complete` line.** A running LeafPeek remembers its own count, so after an answer by the command it can write `complete` once more at the next result. It does no harm: by then the task is finished, or its file is gone.
- **The public lists say what kind of scenes the owner recorded.** The task files and work items in the repository say more than that already.
