# Organizing recordings

Recordings are large, about 375 MB a minute, and only parts of them are useful. They hold at most 5 pictures a second, however many `pictures_per_second` lets LeafPeek read: those between are for showing alone and are not kept. With a setting below 5 they are smaller in the same measure. While "Select a world/channel" is shown there are up to 8 a second. After each one, cut out the key moments, give each a category, and delete the rest.

Recordings are in `recordings/` in the data folder, never in the repository: they show other players' names and chat. What the Development plugin collects for a collection task is in `tasks/` in the data folder instead (below, "Collection tasks"), and the reports filed from its panel are in `reports/` there (below, "Reports"). The same goes for overview pictures. The data folder is `~/LeafPeekData` (or `LEAFPEEK_DATA`), unless `data_folder` in that folder's `settings/core.yaml` names another ([README, "Where LeafPeek keeps its files"](for-developers.md#where-it-keeps-its-files)).

`leafpeek run` records by itself each level-up, death and level it cannot read, from 10 seconds before it, while the core's `record_moments` setting is on, and saves debug pictures (below) while `debug_pictures` is on. Both are on unless turned off in `settings/core.yaml`; `--record` records everything whatever `record_moments` says.
A recording that it makes by itself leaves out the screens before play (the login, the world and channel, the characters), where they are recognised ([design.md](design.md), 6.3a), and all that the game's window showed before its first status bar. It also leaves out a picture that LeafPeek failed on while reading it, and one that is still being read when LeafPeek stops. Captures, a collection task's recording and `--record` hold every picture.

To collect single pictures (for example of each map, for the minimap's letters), use **Capture** rather than a recording: on the Controls page of `leafpeek run`'s web page, or in the overlay's settings window with `leafpeek run --overlay`. Each click saves the picture on screen as a recording of one picture, named `capture-` and the time (`-2`, `-3` … for more in the same second), and the page says the name and the folder, or the overlay the name for a few seconds. The recording's notes say which of the two saved it. To capture what shows only while the mouse is on something, such as an item's description, set a delay (up to 30 seconds; with ▾ and ▴ beside the overlay's button), click Capture, go back to the game, and put the mouse there before the countdown ends; a second click cancels it. Note what each one shows, then sort them like any recording; their tools (`cargo dev minimap-font`, `recording describe`) read them the same way.

LeafPeek keeps at most `screenshots_kept` captures without a category (1000 unless `settings/core.yaml` says otherwise): after each capture, and when `leafpeek run` starts, it deletes the oldest of them by the time in their names, at most 10 at a time, and names each one it deletes in `logs/core.log` in the data folder. Only captures without a category are counted, so **give a category to each capture you want to keep**, and do so before any test, code or work item names it (nothing checks this any more, so look for it in a review). A capture whose folder was renamed, or that holds anything besides its picture (for example labels), is kept too. Captures marked `to-remove` have a category, so they are not counted, and are still deleted by hand (step 6 below). Captures copied in from another computer should be sorted there first, or given a category as soon as they are copied in: unsorted ones are counted, and the oldest deleted at the next capture or start.

`leafpeek …` is the program that a player has. In a working copy of the repository it is `cargo run --release -p leafpeek -- …`, in the folder `rust/`; the commands that make LeafPeek's own letters and labels are `cargo dev …`, there too. In examples, `NAME` is a recording's name.

On Windows, `~` is the user's own folder (`%USERPROFILE%`, for example
`C:\Users\<name>`), so the data folder is `%USERPROFILE%\LeafPeekData` unless `LEAFPEEK_DATA` names another. Recordings made on
Windows stay on that computer, like any other, and are sorted there.

## After each recording

1. **See what is in it.**

   ```bash
   leafpeek recording moments NAME
   ```

   It lists map changes, level-ups, deaths and times without pictures, and makes an overview picture. It does not notice everything: look at the picture for shops, windows, new places and
   anything else that LeafPeek should learn to read.

2. **Cut out each key moment**, with a few seconds before and after. Times are in seconds.

   ```bash
   leafpeek recording cut NAME level-up-42-to-43 --start 305 --end 335 --category level-up --notes "What it shows"
   ```

   The part keeps its labels and full quality. The original is not changed, and the part stays whole when the original is deleted. Until then it takes no extra space, because both use the same picture files:
   **never edit a picture in place**, or it changes in both.

3. **Keep the whole recording** when most of it is useful. Then only give it a category:

   ```bash
   leafpeek recording describe NAME --category shop --notes "What it shows"
   ```

4. **Mark what is left over** with the category `to-remove`.

5. **Check before deleting:**
   - `grep -rn "NAME" tests tools leafpeek` finds nothing that reads it. Recordings that tests use must stay whole and keep their name.
   - Each part that was cut from it plays: `leafpeek events PART`.

6. **Delete the leftovers.** Deleting cannot be undone, so do the checks in step 5 first. An agent does not need to ask the project owner (decided 2026-12-03), and says afterwards what it deleted.

`leafpeek recording list` shows every recording by category, with its length and size. The size is what deleting that recording alone would free, so pictures it shares with a part do not count.

## Fast recordings

`cargo dev record-fast [--seconds 20] [--rate 60] [--to FOLDER] NAME` records the running game with every picture that the system hands over, up to 60 a second, where all other recordings hold 10 at most. It shows how fast LeafPeek could read, and what it misses meanwhile. It works on a Mac and on Windows.

- **Its pictures wait in memory** until it ends, about 190 MB for each second at 1366 × 768. It refuses what takes more than a quarter of the free memory, and says how many seconds fit. On the disk each second takes about 40 to 75 MB.
- **`--to FOLDER`** puts it on another disk. The folder must be there. The commands of this page then take the recording's whole path.
- **Never into a Git repository:** it refuses such a folder before any picture is taken, whether it was chosen by `--to`, by the setting `data_folder`, by `LEAFPEEK_DATA` or by a link.
- **It says beforehand** how much of the disk it may take and how much is free, refuses when that is too little, and stops writing in order before less than 1 GB is left.
- **To bring one to another computer,** copy its whole folder over the local network or on an external disk, into `recordings/` in the data folder there. Never send it through the repository or a web site. What a recording from Windows holds can be read on a Mac, and the other way round.
- **It ends early** at Ctrl+C, or when the game's window changes its size, is minimised or is closed. What came before is kept.
- **It is a recording like any other:** in `recordings/` in the data folder, with names and chat in it, and every command of this page takes it. A picture that equals the one before has an entry `unchanged` and no file.
- `leafpeek events` and `moments` take each of its pictures for a look, although LeafPeek in play has 5 looks a second at most.

## Playing a recording as if the game ran

`cargo dev replay-live NAME [--setting 10] [--handover …] [--plugins …] [--speed 1]` plays a recording at its own speed to the real `leafpeek run`, and tells how fast LeafPeek was. The game does not wait: whenever LeafPeek asks for a picture, it gets the one that the screen shows at that moment. It is meant for a fast recording (above). Any other works too, but holds fewer pictures than LeafPeek reads.

- **`--setting`** is the player's setting for pictures a second: 1 to 20, or -1 for no limit.
- **`--handover`** is how long the system takes to hand over a picture: `none`, `fixed:85` (milliseconds), or `measured`, as long as the recording's own pictures took. Without it, 60 to 110 ms as on a Mac, or 3 ms for a recording made on Windows.
- **`--plugins`** names the plugins that run, with commas between them, or `none`. Without it, those that a player has at first.

Then it plays the recording once more with each look at leisure, and tells where events, sessions and shop visits differ. A difference is no fault by itself: the two runs look at different moments, so a message that shows only briefly can be missed by one of them.

**The times end at the engine's state,** the moment at which what was read could be told to a page or the overlay. Drawing it there comes on top and is not measured.

It prints numbers alone. It has a folder of its own, which goes away with it, and writes nothing into the data folder. If that folder cannot be deleted, its path is printed. A second Ctrl+C ends the program at once and leaves the folder `leafpeek-replay-…` in the computer's temporary folder; it can hold pictures with names, so delete it. The numbers are the best case: the game and the system's own capture take no time from the processor here.

## Counting the messages that LeafPeek misses

`cargo dev messages NAME` takes a fast recording (30 pictures a second or more) and tells how many of the game's messages for EXP, mesos and items LeafPeek misses or tells twice.

- **The reference** is every message that LeafPeek's reader can read in at least one of all the pictures. Each line is followed by its place and its strength.
- **What is lost:** LeafPeek's own engine reads the same recording at 1, 2, 4, 5, 10 and 15 looks a second, each from eight starting points, and once every picture. What it tells is held against the reference.

What the numbers can show, and what they cannot:

- **EXP** has a check of its own: the messages' sum is held against the status bar.
- **Mesos and items** have none. "0 missed" says that whatever the reader can read in some picture is also told. A message that it reads in no picture, or always misreads, is missing on both sides. "Pictures with a fresh line that could not be read" hints at one, but only when the line's closing bracket was clear. Looking at the pictures settles it.
- **Many equal messages at once:** when all six lines say the same, more of it within about 0.13 seconds is not seen. A warning says when six equal lines stood there.
- **Told twice or two messages:** while two equal messages stand there together, one told twice looks like both told once.
- **The looks come evenly,** none late or left out. A busy computer does worse; `replay-live` shows that.

It prints numbers alone.

## Debug pictures

While the core's `debug_pictures` setting is on (the default), `leafpeek run` saves a picture in `debug/` in the data folder when something could not be read for 5 seconds in a row (the time in which a panel is closed does not count), at most one a minute for the same failure, and a picture of the message area alone when a message cannot be read or names an item the table does not have. The `.json` file beside it says what failed and why.
Nothing is a failure before the game's window has shown its first status bar, nor on the screens before play; what still does not read after that is saved 5 seconds later. So a status bar that never reads in a window, as under UI Size Default, gives no picture by itself, whatever else does not read there: use Capture.
They show other players' names, like recordings. Once the cause is known, offer them for deletion.
LeafPeek keeps at most `debug_pictures_kept` of them (100 unless `settings/core.yaml` says otherwise): after each picture, and when `leafpeek run` starts, it deletes the oldest by the time in their names, both files of each, at most 10 at a time, and names each one it deletes in `logs/core.log`. To keep one, move both its files into a folder inside `debug/`.

## Collection tasks

When work needs the project owner to record or capture something in the game, it is asked for as a **collection task**: a file
in the repository's `tasks/` folder, linked to one work item. The owner starts `LEAFPEEK_DEVELOPMENT=1 cargo run --release -p leafpeek -- run --overlay`
(only in a copy of the repository; on Windows, in PowerShell, `$env:LEAFPEEK_DEVELOPMENT = "1"; cargo run --release -p leafpeek -- run --overlay`), and the Development plugin's panel on the game shows the tasks one at a time (without `--overlay`, the same panel is on the web page at http://127.0.0.1:8770), with
Previous and Next, its title with the kind and amount, and "Mac only" or "Windows only" for a task for one computer
(`(Recording x1, Mac only) Shop scrolling: 0 of 1`, green once collected), its
instructions, and **Start Recording** and **Stop Recording**, or **Capture** (with a countdown and **Cancel** when the task has a
delay). A recording runs from the moment Start Recording is pressed until Stop Recording or the task's longest time. It is
refused while another recording is running (one that has ended can still be being written as the next one starts), and with
`--record` (cut the part you need from that recording instead); while it runs, a level-up or death starts no recording of its own. To reread the task files, turn the plugin off and on in the
settings window. The panel lists only the tasks that fit where the game's pictures come from (the computer LeafPeek captures
the game on); a task for the other computer is not listed, and a row such as `Not shown: 1 task for Windows` counts them.
When LeafPeek cannot tell where the pictures come from, every task is listed, and if any of them is for one computer, a row
says that where the pictures come from is not known.
Beside Capture or Start Recording, **Discard Last** appears once the task has a result and nothing is under way (no countdown,
recording, capture still being written, or report). It asks first, in a row such as `Discard shop-scrolling-2 (0:01, 12
pictures)?` with **Yes, Discard** and **Keep**; Yes, Discard moves the task's newest result into `tasks/<id>/discarded/` in the
data folder, where it no longer counts, and shows `Discarding <name>…` until LeafPeek answers. If LeafPeek does not answer in time (30 seconds for a capture or for a
recording to start, the task's longest time, then as long again and at least 2 minutes more, for a running recording, 60
seconds for a discard), the panel stops waiting, shows a red line beginning `No answer from LeafPeek` with what to check, and
gives its buttons back; an answer that comes later is still shown and counted. Each request of the panel has a
number, and only an answer with that number ends its wait, so one meant for an earlier request or an earlier run of the plugin
is shown and ends no wait. LeafPeek never deletes a result.
A row such as `Results with no task file: 2 folders in the data folder (leafpeek recording task-folders lists them)` counts the
result folders left behind by finished tasks; it is worked out when the plugin starts and again after each answer.

**Use a task or a guide?** A collection guide (`guides/`, `cargo dev collect`) is for labelled frames for templates and tests: it
runs in a terminal, takes the pictures itself, and samples and pre-labels them. A task is for anything one work item needs from
the owner, collected inside `leafpeek run --overlay` with the overlay and the readers live, as recordings or captures.

1. **Adding a task.** When planning work that needs data from the owner, add `tasks/<id>.yaml` in the plan's commit, naming
   the work item in `work`, and say in the item that it waits on the task. Write the instructions as short as they can be: one
   sentence that names the picture wanted, such as "Capture a hovered item with Very Fast attack speed" (the owner, 2026-12-22).
   Leave out how to get there and what the panel's buttons do. Use a numbered list only for steps that are peculiar or must be
   exact and are not obvious; why the picture is wanted goes in the file's comment. The id is the file's name: lowercase letters, digits and `-`, at most 60. Set `platform` when the
   task's pictures must come from one computer: anything that reads system-drawn text (design section 9), and anything whose
   results the session on that computer is waiting for, since each computer's results and `tasks/events.jsonl` stay on it.

   | Field | Required | Meaning |
   |---|---|---|
   | `title` | yes | the task's name, at most 60 letters; the panel shows "(Recording x1) " or "(Capture x5) " before it, with ", Mac only" or ", Windows only" inside the brackets for a task for one computer |
   | `work` | yes | the full reference of the TCW item it is for, `leafpeek.work/...` |
   | `kind` | yes | `recording` or `capture` |
   | `platform` | no, default `any` | which computer's pictures the task is for: `mac`, `windows` or `any`; the panel shows a task only when it fits where the game's pictures come from |
   | `pictures` | no, default `exact` | which pictures will do: `exact`, the game's own pixel for pixel, as `leafpeek run` takes them (whatever letters or templates are cut from, or what a browser's is compared with); `browser`, those of a browser's screen sharing, for a capture only; or `any`. The panel lists what fits, and counts the others by the reason |
   | `amount` | no, default 1 | how many results finish it, 1 to 50 |
   | `seconds` | recordings only, default 120 | the longest one recording lasts, 1 to 600 (600 seconds is about 3.75 GB) |
   | `delay` | captures only, default 0 | seconds counted down on the panel before each picture, 0 to 30 |
   | `instructions` | yes | what to do in the game, as short steps in plain words, at most 1,000 letters. A line that begins with `1.` or `-` starts a new row in the panel; other line breaks are spaces |

   Any other field, a value of the wrong kind or out of range, a `platform` other than `mac`, `windows` or `any`, a `pictures` other than `exact`, `browser` or `any`, `seconds` on
   a capture or `delay` on a recording makes the file wrong: the panel lists it in red with the reason, and the other tasks
   still work. A test of the package `leafpeek` checks that every task file loads and names a work item that exists.

2. **Using the results.** In Claude Code, `.claude/agents/collected-data-processor.md` is an agent for this: give each result to one of its own (the owner, 2026-12-28). They are in `tasks/<id>/` in the data folder, each a recording named `<id>-1`, `<id>-2`, … whose notes
   are `task <id>`, or `task <id>, pictures browser` when a browser took them; `readings.json` of a report and the lines of `events.jsonl` say `exact` or `browser` in `pictures`. A browser's never stands for an exact one. When a task file's `pictures` is changed while the panel is open, the next result's line may still count by what it said before; the panel is right from then on. A number is never used again, even after its result is deleted: the highest number given so far is kept in
   `tasks/<id>/.last`, written before each result is started, and the next is one more than the largest of that, the highest
   result there and the highest in `tasks/<id>/discarded/`. The screenshot limit never counts or deletes them. A recording that fails part way (a full disk, for example)
   is kept with the pictures written before the failure, the panel counts it like any other once it holds a picture, and the
   core's log names its folder ("the task recording ... failed part way; what was written before is kept in ..."): check any
   result named there, and use it only if what it holds is enough. Turning the Development plugin off, or its crashing, ends a
   task recording it started, which is then saved as usual. Every recording tool takes their path:
   `leafpeek recording moments ~/LeafPeekData/tasks/<id>/<id>-1` (on Windows, in PowerShell,
   `leafpeek recording moments "$env:USERPROFILE\LeafPeekData\tasks\<id>\<id>-1"`). Follow "After each recording" as for any recording:
   cut the key moments with `recording cut <path> <new name>` (the part goes to `recordings/`, with a category), and note in the
   work item which results and parts were used. The panel counts a result once it has at least one picture, unless it is
   discarded; taking more than `amount` is allowed, and the agent picks which to use.
   **Discarded results** (Discard Last on the panel) are in `tasks/<id>/discarded/<id>-<n>`: never counted, their numbers never
   given again, and never deleted by LeafPeek; they go with the task's folder in step 3. To bring one back by hand, move it back
   to `tasks/<id>/<id>-<n>` while LeafPeek is not collecting for that task; it counts again at the panel's next start (no line is
   written for that). Discard comes after the fact: for a task with `amount: 1`, an accidental Start and Stop counts at once and
   writes the task's `complete`, and a later discard is a correction, so check each saved result with `recording moments`
   before using it, as below.

3. **Finishing.** Delete `tasks/<id>.yaml` in the commit that uses the results. After the checks of step 5 of "After each
   recording", delete the folder `tasks/<id>/` in the data folder, discarded results with it, and say what was deleted (no need
   to ask the owner, as for recordings). Then run `leafpeek recording task-folders --task-files <this checkout>/tasks`
   (on Windows `leafpeek recording task-folders --task-files <this checkout>\tasks`; an agent in a worktree
   names its own `tasks/`) and check that the task is no longer listed. The command
   lists every folder in the data folder's `tasks/` with its counted and discarded results and the space deleting it would free
   (pictures hard-linked into a cut part are not counted), says which checkout and branch the task files came from, and marks
   each folder with `no task file in this checkout`, the branches that have its task file today, and `not made by LeafPeek`
   for a name LeafPeek never makes. It changes nothing. When a folder it must list cannot be read, it says which in one line
   and exits 1. A folder with no task file that is not this agent's own: check the
   branches it names, and any not yet pulled, before deleting it; one not made by LeafPeek was made by hand: ask first.

4. **What may enter the repository**: never a whole frame or a task result; only cropped panel areas with other players' names
   blurred (design section 14.5), and never anything built from the game's own JPEG screenshots (design section 10). A
   picture that shows players' names and must sit inside the repository's folders (beside a test, for example) is named
   `<name>.untracked.png`: Git ignores that ending, a test fails if such a file is tracked, and a test that uses one
   says that it was left out, and why, where the picture is absent. Whole frames still
   stay in the data folder. The README's pictures are the one exception: they may show the real game with every name and all
   chat under full black, and only `cargo dev readme-pictures` makes them ([its rules](screenshots/README.md#names)).

5. **Watching for results.** LeafPeek adds one line of JSON to `tasks/events.jsonl` in the data folder for each result of a
   capture or recording (saved, failed or refused), one for each discard, and one more when a task's count of results reaches
   its `amount`. An
   agent waiting on a task watches that file instead of asking the owner or polling the results folder.

   - **Watching.** While a task waits for the owner, and whenever the owner plays in development mode (below, "Reports"), run in the background `tail -n 0 -F ~/LeafPeekData/tasks/events.jsonl`
     (with the data folder as at the top of this file: `LEAFPEEK_DATA`, or the core's `data_folder`), as a watch that wakes the
     agent on each new line (in Claude Code, the Monitor tool). `-F` keeps following when the file does not exist yet. A tool
     that wakes only when a command ends uses a loop that ends once the file has more lines than were already handled, and then
     prints the new ones, started again after each wake with the new number of lines handled `N`:
     `F=~/LeafPeekData/tasks/events.jsonl; N=<lines handled>; until [ "$(cat "$F" 2>/dev/null | wc -l)" -gt "$N" ]; do sleep 5; done; tail -n +$((N + 1)) "$F"`.
     (`tail -F | head -n 1` is not used: it does not end until a second line arrives.) A watch started late reads the lines it
     missed with `tail -n +1` and skips those already handled.
   - **On Windows**, Git Bash runs the same `tail -n 0 -F` and loop as written, with `~` its user's own folder. In PowerShell,
     `Get-Content -Wait -Tail 0 "$env:USERPROFILE\LeafPeekData\tasks\events.jsonl"` follows the file, but only once it exists: it
     fails at once when it does not. Until then, a watch waits for the file first, or uses a few lines of a script that wait for
     it and print each new line.
   - **The lines.** A result line holds `time` (local time with its offset), `event` `result`, `task`, `kind` (`capture` or
     `record`), `status` (`saved`, `failed` or `refused`), `name` (the result's name, `""` when refused), `folder` (the result's
     absolute path when that folder exists afterwards, otherwise `""`), `text` (what the panel was told, at most 300 letters),
     `count` (the task's results after this one, counted as the panel counts) and `amount` (the task's, as the panel sent it;
     `null` when the request was refused for it). A complete line holds `time`, `event` `complete`, `task`, `folder` (the task's
     results folder), `count` and `amount`. A report line (below, "Reports") holds exactly `time`, `event` `report`, `about`
     (the kind reported, such as `level`), `status` (`saved`, `failed` or `refused`), `name` (the report's, `""` when refused),
     `folder` (the report's absolute path when that folder exists afterwards, otherwise `""`; never cut), `text` (what the
     panel was told, at most 300 letters) and `pictures` (`exact` or `browser`). A discard line holds exactly `time`, `event` `discard`, `task`, `status`
     (`discarded`, `failed` or `refused`), `name` (the result asked for), `folder` (its new absolute path,
     `.../tasks/<task>/discarded/<name>`, when it was moved, otherwise `""`), `text` (what the panel was told, at most 300
     letters, never a path), `count` (the task's results after it) and `amount` (as the panel sent it; `null` when refused for
     it). A capture or recording of a task asked for while a discard of that task is being done is refused, and a discard is
     refused while a result of its task is still being written, so no saved or failed result line comes between a discard's
     checks and its line. No line holds a player's name or a picture. Every line is whole, and a task's result line
     and its complete line are never parted by another line.
   - **Only one program collects into a data folder,** `leafpeek run` or the local site's keeper, since two could give two results
     the same number. It holds `tasks/collecting.lock` there. A second one saves nothing and adds no line, and its panel says
     that another LeafPeek collects into this folder. Once the first has ended, turn the plugin of the second off and on again.
   - On Windows lines end in CRLF (`\r\n`): readers strip line ends.
   - **On each line**, with `task` naming `tasks/<task>.yaml`, whose `work` names the work item:
     - `result` `saved`: check the result (`leafpeek recording moments <folder>`), follow "After each recording" for
       it, and note in the work item (`tcw work comment`) the result's name and what it shows.
     - `result` `failed` with a `folder`: a recording that failed part way; check what it holds as above, and note whether it
       is usable. Without a `folder`: nothing was kept; note it if it repeats.
     - `result` `refused`: nothing was made, and the owner saw the reason on the panel. Note it in the work item only if it
       shows the task file is wrong (for example its `amount`).
     - `complete`: the task has all its results. Go on with the work item that waits on it, and finish the task as in step 3.
     - `report`: the owner filed a report; it names no task. Handle it as "Reports" below says: `saved` with its `folder`;
       `failed` with a `folder` is a half-written report that could not be removed, to delete; `refused` made nothing, and the
       owner saw the reason on the panel.
     - `discard` `discarded`: the owner discarded that result; do not use it. If it was already used (cut into `recordings/`,
       or named in the work item), note in the work item (`tcw work comment`) that the owner discarded it, and whether what was
       cut from it should go too (ask the owner only if the parts cannot tell). If the task's file still exists and `count` is
       below `amount`, the task is not finished: wait for its next `complete`. `failed`: the result is still there and counted;
       nothing to do unless it repeats. `refused`: nothing changed.
   - **Catching up.** An agent that reads several new lines at once (a watch started late, or one that woke after a while)
     first looks ahead through all of them for `discard` `discarded` lines, and skips each `result` `saved` whose `name` a
     later line discarded: its `folder` is gone by then. A `complete` followed by a `discard` that leaves `count` below `amount`
     is not acted on.
   - LeafPeek never trims or rewrites the file, only appends to it. Leave it as it is, so that watchers' line counts stay right.
     A `complete` is written each time a task's count goes from below its amount to its amount or more while LeafPeek runs; that
     happens again only after a discard took it below. A restart of LeafPeek does not write it again, since the count is read
     from the results on disk.

How it works inside (design section 12.5): the plugin sends the host `collect` (`task`, `kind` `capture`, `record` with
`seconds`, `stop`, or `discard` with `name`, the result to discard; `amount`, 1 to 50, the task file's, with `capture`,
`record` and `discard`; or `kind` `report` with `about` and `readers` and no task, below; each with a `number` of its own), and the host answers `collected`
(that `number`, `task`, `kind`, `status` `started`, `saved`, `discarded`, `refused` or `failed`, `name`, `text`). The host does a discard on
a thread of its own, one at a time, and answers when it ends; its `hello` holds `tasks_folder` and, when the
host can tell from its frame input, `pictures_from` (`mac` or `windows`), from which the plugin picks the tasks it lists. What the plugin shows
of the tasks and their results comes from the host too, in the message `tasks` (design section 12.5): the plugin reads no disk. The host honours
these only for the Development plugin. The host's collector also adds each result, each discard, and each task reaching its
amount, to `tasks/events.jsonl` before it answers.

## Reports

When the owner sees LeafPeek fail to recognize something while playing (a level badge that is not read, an item without a
name), they file a **report** from the Development plugin's panel: the game's picture saved together with everything LeafPeek
read from that same picture, for an agent to look into.

- **Development mode whenever the owner plays.** The Report button is there only in development mode, so the owner starts
  LeafPeek this way on both computers whenever they play: on the Mac `LEAFPEEK_DEVELOPMENT=1 cargo run --release -p leafpeek -- run --overlay`; on
  Windows, in PowerShell, `$env:LEAFPEEK_DEVELOPMENT = "1"; cargo run --release -p leafpeek -- run --overlay`. `--overlay` puts the panel on
  the game. Without it, the panel is on the web page at http://127.0.0.1:8770, and the 5-second countdown below is the time to
  go back to the game and put the mouse in place.
  **In the browser** `npm run dev` in `official-web-app/` is development mode, and saves reports and captures into the same folders. Its pictures come through the browser's sharing, which the field `pictures` says. A page makes no recordings.
- **To see on the game what does not read,** turn on the Debugger, which is off at first: Run on its page of the web page, or Start in the
  overlay's settings window.
- **Filing one.** The panel's first row is **Report** (above the tasks, also when there are none). Report, then **Unrecognized
  element**, then what was not recognized: **Item**, **Map**, **Level**, **HP or MP**, **EXP**, **Mesos**, **Job**, **Name**,
  **Gain message** or **Something else**; **Back** goes up one level. Or Report, then **Hover not counted**: a piece in a player's shop
  that still says `hover to check` after its row was hovered. Keep the mouse on that row, as it was, until the report is saved. A countdown of 5 seconds follows, with **Cancel**, to put
  the mouse where it should be (over an item, so its description shows). Then the panel says `Saving the report…`, and then
  `saved report-<kind>-<time>: N values read, M not read`, or in red why it was refused or failed. With no answer within 60 seconds, the panel stops waiting and says so in red. While a report counts down
  or is being saved, the task's Capture and Start Recording wait; while a task capture counts down, Report does nothing.
- **Where it is.** `reports/report-<about>-<YYYYMMDD>-<HHMMSS>/` in the data folder (`-2`, `-3` … for more in the same
  second), `<about>` the kind's id (`item`, `map`, `level`, `hp-mp`, `exp`, `mesos`, `job`, `name`, `gain`, `other`, or `hover`). It is a
  recording of one picture (notes `report <about>`), which every recording tool reads by its path, with `readings.json` beside
  it. The picture is the newest one LeafPeek read, at most 2 seconds old, without the overlay's drawings; with none that
  recent (the game minimised, say), the report is refused.
- **`readings.json`**, fields in this order: `format` (1); `about` and `readers` (the kind and the readers it concerns, as
  the panel sent them); `created` (local time with its offset); `leafpeek` (the version); `font_set` and `pictures_from` (the
  letters it was read with, and the computer the pictures come from, `null` when not known); `picture` (`width`, `height`);
  `values` (every reading by value name: `value` and `reason`, the reason it has none); `completed` (the readings that
  learning items changed, with their new `value`); `areas` (where each reader looked: `x`, `y`, `width`, `height`, `reason`,
  `scale`); the reason is `not_needed` where no plugin that is on needs the panel, and `N values read, M not read` counts no such value; `accepted` (the values LeafPeek held at that moment: `value`, `seconds_old`, `visible`); `withheld` (the fields
  left out, below); `plugins` (what LeafPeek's own plugins say for a report, by the plugin's name; only these fields, and no text of theirs: `SAID` in rust/telling/src/readings_file.rs). The Market Analyzer says it of the hover in its newest
  picture: `seconds_old` against the saved picture; `reason`, a code; `stats_read`; `mouse` (`hand`, `box` or `edge`: what tells where the mouse is); `page`; and the numbers of `rows_in_question`, `rows_not_read` and `rows_with_text_in_view`, from 1. Without a hover in a shop whose seller is read it is missing.
- **Other players' words are withheld.** A player shop's title and its seller's name are `"withheld"` in `readings.json`
  (`WITHHELD` in rust/telling/src/readings_file.rs; a reader of other players' text adds its fields there). The picture still
  shows them, so a report folder never enters the repository: only crops cut from it, with names blurred (design 14.5).
- **Kept until handled.** LeafPeek never deletes a report and the screenshot limit never counts one. At most 100 may wait: the
  101st is refused until some are handled. A folder in `reports/` without `readings.json` that is more than a minute old is a failed report: delete it (a younger one may still be being saved).
- **What an agent does.** Agents watch `tasks/events.jsonl` (above, "Watching for results") whenever the owner plays in
  development mode, not only while a task waits, and at the start of each session list `reports/` in their computer's data
  folder and handle any report they missed. The session on the computer where the report was made handles it: look at the
  picture and `readings.json`, find why the kind's readers did not read it, note it in the work item that covers that reader
  (`tcw work comment`) or file a new one, cut any crop a test needs (names blurred), then delete the report's folder and say so.
  A `hover` report says why the Market Analyzer made no check: `plugins.market_analyzer.reason`, one of the codes in `rust/market/src/hovers.rs`, or `one_picture`, `no_row_can_be_it`, `row_never_seen`, `needs_no_check` or
  `row_has_its_check`, where the player is told nothing. For a report from before 2026-12-26, or to try a change, give its picture to the analyzer three times, a moment apart, and see `Places.why`. Where the picture alone makes a check,
  what came before it mattered, and a recording is needed.
  A report to keep for later is moved into `recordings/` and given a category there instead.

How it works inside (design section 12.5): in development mode the engine keeps its newest picture with what was read from it
(`Engine(keep_last_picture=True)`), only because the host has a collector. The panel sends `collect` with `kind` `report`,
`about` and `readers`; the collector (rust/host/src/collecting.rs) checks the request, makes the report's folder, writes it on
a thread of its own, adds the report line to `tasks/events.jsonl` and answers `collected`.

## Categories

| Category | For |
|---|---|
| `messages` | EXP, meso and item messages |
| `status-bar` | level, HP, MP, EXP, name and job, in different sizes and settings |
| `level-up`, `death` | the moment, with 10 seconds before it |
| `map-change` | the minimap and the map's name |
| `shop` | NPC shops and players' shops |
| `inventory` | the inventory and item descriptions |
| `party-quest` | a party quest's stages: their maps, items and the party list |
| `game-start` | the game opening, closing or restarting |
| `capture-test` | how taking pictures behaves |
| `to-remove` | leftovers waiting to be deleted |

Add a category here when none fits.

## What to keep

Keep a moment when it shows something that

- LeafPeek reads now, in a place, size, background or amount that no other recording has;
- LeafPeek read wrongly or missed;
- LeafPeek should read later (the list is in the work item "Read more of the game's screen");
- is rare, such as a level-up, a death or an unknown digit.

Of many similar minutes, keep the best 10 to 30 seconds.

## A new level digit

When the level shows a digit LeafPeek has no picture of yet, the level cannot be read. The EXP gained is still counted.
`leafpeek run` records that moment by itself (a recording named `auto-new-level-digit-…`). To add the digit:

1. Pick a frame of it after the level-up, and label its level (`cargo dev label NAME`), or have it labelled and check the
   label yourself: the label must be checked by a person.
2. Add the digit, keeping every other template:

   ```bash
   cargo dev build-templates --levels-only NAME:FRAME
   ```

   It uses a frame as it is when the status bar shows at its own size, and otherwise halves a tall frame of a doubled interface
   when the badge is an exact double. It refuses a digit that differs from one already stored, and when anything is wrong it
   says what in one line and writes nothing.
3. Keep the recording, with the category `new-level-digit`, since the template came from it.
4. The level's digits are artwork, the same however the game is run, so `build-templates` writes the shared files from any
   computer and takes no font set. A digit added from Windows pictures (or any other change to a shared artwork file made from
   them) must pass the Mac identity check before it is merged: the readers, run with every built-in extension over the Mac's
   named recordings before and after, give the same values and reasons frame by frame, except levels that now read with the
   new digit.

## Letters measured on Windows

The text the operating system draws (names, jobs, prices, gain messages, the minimap's title) looks different when the game
runs on Windows, so LeafPeek keeps a `windows` font set beside the shared one (design section 9). Its files are overlays in
`leafpeek/builtin/templates/windows/`. Each holds only the letters that differ from the shared file, and those that Windows
does not have.

- **Measure them only from Windows pictures**: recordings or captures made on Windows, losslessly, never the game's JPEG
  screenshots. A collection task for them says `platform: windows`.
- **The tools that learn letters say which set they write.** On Windows they refuse without `--font-set`, so that Windows
  pictures never change the Mac's letters by mistake:

  ```bash
  cargo dev minimap-font --font-set windows ...
  ```

  With `--font-set windows`, `minimap-font` starts from the windows overlay alone (or from nothing), and lists every shared
  letter it did not learn as left out. On a Mac without `--font-set`, or anywhere with `--font-set crossover`, they write the
  shared files as before. The shared letters were drawn with FreeType by a tool of version 0.3, which gives the shared letters even from Windows' own Arial
  (checked 2026-12-12). Its windows overlay would hold only the J, undoing the shared J's correction by hand, so do not run it
  for Windows: the differing letters are measured from pictures.
- **Letters that touch.** Windows draws some title letters with no empty column between them (the W and a of "Warning").
  `minimap-font` learns such a pair as one entry of two characters, when no grouping of single letters fits the word and
  exactly one pair does, and says which pair it learned from which title. A word that more than one grouping fits is
  reported as not settled yet: name another title that holds its letters. A word that nothing fits even with a pair stops
  the run, and nothing is written: check the title you named.
- **The bold letters of descriptions' names** (`windows/bold14.json`) are learned by `cargo dev description-font` from
  pictures that name their own item (the shop row or slot under the mouse; design section 9). Its sources are recordings,
  captures, task results, report recordings and the samples folder; the committed name lines in
  `tests/fixtures/windows/bold14/` are always read too, so every run solves the spacing from every line:

  ```powershell
  cargo dev description-font --font-set windows --dry-run <data folder>\samples\bold14 report-item-...
  ```

  It prints the letters learned and, for each picture, the name taken or why not (no description, touching letters,
  several fit, none fits, not in the table, no row under the mouse shows its text, the pointer's row depends on the owner's
  line, not in the frame before too, or an unreadable sample). A description is paired with a row only when the row is the
  same with and without a line naming the item's owner above the name, which begins the box 24 rows higher: the point the
  mouse is on then and the one without it must give the same text. Two letters that touch (the tt of Attack) are learned as one entry, as minimap-font learns them, when
  no name fits the line without them; it prints each such pair learned, and sets aside a line taken that way when what it
  teaches would change what the other lines teach (it says so). In a recording a line counts only when the frame before showed it over the same row's text. It also
  prints the letters the overlay would lose; then it writes nothing unless given `--allow-fewer`. Check each name taken against its
  picture by eye, then run it without `--dry-run`, and add the name line of each new picture taken to the committed crops
  (its white ink only, two colours, with its name in `names.json`). For equipment only one gender can wear, the line shows
  "(M)" or "(F)" after the name though the row does not; the tool tries the name that way (the item's ID says which), and
  `names.json` holds the name without it. An improved item's orange line, with "(+N)" at its end, is never taken from a source, as no row
  shows the N: commit its ink with the name and the "(+N)" typed from the picture, after checking that N is at most the slots used. A source that is not found, or holds nothing that can be read (no samples, no
  pictures, no frames; or single pictures, which these letters are not learned from), is named with why among the outcomes
  and the other sources are read; a `samples` folder not made yet (LeafPeek makes it at the first sample) is said as that.
  The run stops, writing nothing, only when every source gave nothing, or at a task's folder (`tasks/<id>/`), which is
  refused with its results named, since each result is a recording of its own: give those.
- **Samples kept in play.** In development mode on Windows, LeafPeek keeps in `samples/bold14/` in the data folder the name
  line of each description it could not read whose item the row under the mouse names, with the same rule for the owner's
  line as above: a black-and-white picture of the
  name's white ink and a JSON file with the row's text and the names it can be (at most 500; they stay until deleted). The
  owner does nothing; after the owner plays, an agent runs `description-font` over that folder as above. When a sample
  cannot be written (the data folder is full or cannot be written), LeafPeek says so once in its log and tries no more
  samples of those letters until it starts again.
- **The small bold letters of equipment stat values** (`windows/bold12.json`) are learned by `cargo dev description-font
  --letters bold12`. Each stat line labels itself: its Type from the item's ID (when the name reads), a changed stat's total
  as its base plus its change (the base checked against `equipment.json`), an unchanged stat as the table's standard for the
  named item, the five attack speeds; Remaining Enhancements and Knockback Chance get no label. A letter is kept when lines
  of two different texts show it, or when two different items show it in a text that came from the tables, or in an
  Attack Speed that the letters known tell from the other four. Its sources are
  single pictures, folders of pictures (the debug pictures), recordings, task results and `samples\bold12`; the committed
  value lines in `tests/fixtures/windows/bold12/` (`lines.json`) are always read too:

  ```powershell
  cargo dev description-font --letters bold12 --font-set windows --dry-run <data folder>\samples\bold12 <data folder>\debug
  ```

  It prints, for each line, the text taken or why not (several fit, none fits, no label, a base that is not the table's,
  the box at the frame's edge). A box at the frame's edge is used only when its Remaining Enhancements line shows and no
  value touches the edge. Add each new line taken to the committed lines (white ink only, two colours) and pin the letters in
  the answer book `descriptions`. In development mode LeafPeek also keeps the labelled value lines of each equipment
  description it could not read in full, in `samples/bold12/` (the value's white ink and a JSON with its texts; at most 500).
  A missing or empty `samples\bold12` (none kept yet, or all deleted after a clash) is noted and the debug pictures are
  still read, as for bold14 above.
  A kept sample that makes a run clash (a pointer over its value, say) is named by its path: delete its `.png` and `.json`.
- **A letter whose spacing was predicted** (from Windows' own drawing of Arial) rather than seen in a picture is marked
  `"predicted": true` in the overlay, until a picture shows it.
- **Reading a recording** uses the letters of the computer it was made on (its header's `platform`). `--font-set` on
  `leafpeek read` or `events` forces a set, for example to compare the two.
- **Shared files.** A change to a shared file (such as a corrected letter) reaches every set. Artwork has no Windows copy:
  see "A new level digit", step 4.
