# Organizing recordings

Recordings are large (about 300 MB a minute), and only parts of them are useful. After each one, cut out the key moments, give each a category, and delete the rest.

Recordings are in `recordings/` in the data folder, never in the repository: they show other players' names and chat. The same goes for overview pictures. The data folder is `~/LeafPeekData` (or `LEAFPEEK_DATA`), unless `data_folder` in that folder's `settings/core.yaml` names another (README, "Where recordings go").

`leafpeek run` records by itself each level-up, death and level it cannot read while the core's `record_moments` setting is on, and saves debug pictures (below) while `debug_pictures` is on. Both are on unless turned off in `settings/core.yaml`; `--record` records everything whatever `record_moments` says.

To collect single pictures (for example of each map, for the minimap's letters), use the overlay's **Capture** button in `leafpeek run` rather than a recording: each click saves the picture on screen as a recording of one picture, named `capture-` and the time (`-2`, `-3` … for more in the same second), and the overlay says the name for a few seconds. To capture what shows only while the mouse is on something, such as an item's description, set a delay with ▾ and ▴ beside the button (up to 30 seconds), click Capture, and put the mouse there before the countdown on the game ends; a second click cancels it. Note what each one shows, then sort them like any recording; their tools (`leafpeek minimap-font`, `recording describe`) read them the same way.

LeafPeek keeps at most `screenshots_kept` captures without a category (1000 unless `settings/core.yaml` says otherwise): after each capture, and when `leafpeek run` starts, it deletes the oldest of them by the time in their names, at most 10 at a time, and names each one it deletes in `logs/core.log` in the data folder. Only captures without a category are counted, so **give a category to each capture you want to keep**, and do so before any test, code or work item names it (`tests/test_capture_names.py` checks that every capture the repository names exists and has one). A capture whose folder was renamed, or that holds anything besides its picture (for example labels), is kept too. Captures marked `to-remove` have a category, so they are not counted, and are still deleted by hand (step 6 below). Captures copied in from another computer should be sorted there first, or given a category as soon as they are copied in: unsorted ones are counted, and the oldest deleted at the next capture or start.

Run the commands from the repository, as `.venv/bin/leafpeek …`. In examples, `NAME` is a recording's name.

## After each recording

1. **See what is in it.**

   ```bash
   .venv/bin/leafpeek recording moments NAME
   ```

   It lists map changes, level-ups, deaths and times without pictures, and makes an overview picture. It does not notice everything: look at the picture for shops, windows, new places and
   anything else that LeafPeek should learn to read.

2. **Cut out each key moment**, with a few seconds before and after. Times are in seconds.

   ```bash
   .venv/bin/leafpeek recording cut NAME level-up-42-to-43 --start 305 --end 335 --category level-up --notes "What it shows"
   ```

   The part keeps its labels and full quality. The original is not changed, and the part stays whole when the original is deleted. Until then it takes no extra space, because both use the same picture files:
   **never edit a picture in place**, or it changes in both.

3. **Keep the whole recording** when most of it is useful. Then only give it a category:

   ```bash
   .venv/bin/leafpeek recording describe NAME --category shop --notes "What it shows"
   ```

4. **Mark what is left over** with the category `to-remove`.

5. **Check before deleting:**
   - `grep -rn "NAME" tests tools leafpeek` finds nothing that reads it. Recordings that tests use must stay whole and keep their name.
   - Each part that was cut from it plays: `.venv/bin/leafpeek events PART`.

6. **Delete the leftovers.** Deleting cannot be undone, so do the checks in step 5 first. An agent does not need to ask the project owner (decided 2026-12-03), and says afterwards what it deleted.

`.venv/bin/leafpeek recording list` shows every recording by category, with its length and size. The size is what deleting that recording alone would free, so pictures it shares with a part do not count.

## Debug pictures

While the core's `debug_pictures` setting is on (the default), `leafpeek run` saves a picture in `debug/` in the data folder when something could not be read for 5 seconds in a row, at most one a minute for the same failure, and a picture of the message area alone when a message cannot be read or names an item the table does not have. The `.json` file beside it says what failed and why.
They show other players' names, like recordings. Once the cause is known, offer them for deletion.
LeafPeek keeps at most `debug_pictures_kept` of them (100 unless `settings/core.yaml` says otherwise): after each picture, and when `leafpeek run` starts, it deletes the oldest by the time in their names, both files of each, at most 10 at a time, and names each one it deletes in `logs/core.log`. To keep one, move both its files into a folder inside `debug/`.

## Categories

| Category | For |
|---|---|
| `messages` | EXP, meso and item messages |
| `status-bar` | level, HP, MP, EXP, name and job, in different sizes and settings |
| `level-up`, `death` | the moment, with 10 seconds before it |
| `map-change` | the minimap and the map's name |
| `shop` | NPC shops and players' shops |
| `inventory` | the inventory and item descriptions |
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

When the level shows a digit LeafPeek has no picture of yet, the level cannot be read, and neither can the EXP gained.
`leafpeek run` records that moment by itself (a recording named `auto-new-level-digit-…`). To add the digit:

1. Pick a frame of it after the level-up, and label its level (`leafpeek label NAME`), or have it labelled and check the
   label yourself: the label must be checked by a person.
2. Add the digit, keeping every other template:

   ```bash
   .venv/bin/leafpeek build-templates --levels-only NAME:FRAME
   ```

   It uses a frame as it is when the status bar shows at its own size, and otherwise halves a tall frame of a doubled interface
   when the badge is an exact double. It refuses a digit that differs from one already stored, and when anything is wrong it
   says what in one line and writes nothing.
3. Keep the recording, with the category `new-level-digit`, since the template came from it.
