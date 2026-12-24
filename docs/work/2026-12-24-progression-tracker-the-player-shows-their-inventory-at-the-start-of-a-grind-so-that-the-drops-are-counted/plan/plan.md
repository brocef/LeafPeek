# Plan: drops counted from the inventory the player shows

Each step can be merged by itself, with its tests passing. The tracker shows nothing new before step 4. "Criterion" is the spec's number.

**Before step 4:** 2026-12-24-items-that-share-one-picture-get-no-name-from-it-in-the-inventory-and-when-learning is merged. Steps 1 to 3 do not wait for it.

## Step 1: the reader tells which part of a tab is in sight

**Files:** `leafpeek/builtin/inventory.py`, `tests/test_inventory.py`, `web/library/src/read/panels.json`, `leafpeek/plugins/debugger/main.py`, `tests/test_debugger.py`, and what `npm run build:app` writes in
`leafpeek/host/web/app/`.

- `InventoryWindow.areas` gets a second area, `scroll_bar`: `AreaSpec(180, 44, 14, 206)`. The area `window` stays as it is.
- A new reader `InventoryPart` (area `scroll_bar`) produces `inventory_part`, not announced: `"whole"`, or the row of the bar at which the handle begins. 15 is the top, 166 the end. The owner's 40 places also gave 90.
- `"whole"`: both arrows are grey and there is no handle. A number: both arrows are blue, and a handle is found at one place. Anything else reads nothing, with the reason `covered`.
- Both arrows are asked for because a description over the bar has blue in it too: in `gains-bright-2` that looked like handles at 101 to 120 beside a tab that fits the window.
- A browser's colours are put onto the bar's own with `snapped`, as `_tab` does.
- `panels.json` gets the key under `inventory`. The Debugger's inventory row says the part.

**Proof** (criterion 7): made pictures of whole, top, middle and end, of a handle half under the hand, of a description over the bar, and of a window whose bar lies outside the picture (then `inventory` still reads).
The same through `chrome_like`. On the owner's recording `auto-session-20261204-105026`: frames 1 (top), 410 (middle), 456 (end), 273 (whole). `tests/test_web_library.py`, `tests/test_built_app.py`,
`tests/test_reader_in_browser.py` with `-rs`, not skipped, and `npm test`.

## Step 2: the counting rule, and the made-up grinds as its test

**Files:** new `leafpeek/plugins/progression_tracker/bag.py`, `tests/test_progression_bag.py`, `tests/made_up_grinds.py`.

`bag.py` is `model/rule.py`, and `made_up_grinds.py` is `model/grinds.py`: both move, so that the model and the tests run the program's own code. In `model/` stay the joining (`joined.py`), until step 6
puts it into `bag.py`, and the command that scores the scenes (`model.py`). The rule knows no clock, no panel and no file. `Bag(tab, start)` holds one tab:

- `told(time, name, count)`: a message.
- `look(time, part, places)`: one new picture. Each place is empty, a name with its count, in plain view without a name, or not read.
- `closed()`: the tab is out of sight. `forget()`: comparing begins anew, and what was found stays.
- `count(name)` gives gained and used, `checked(name)` whether the mark stands, `looked()` since when each part was read whole, `unnamed()` how many things of the newest look have no name.

The rule in the order in which it works, with what each part is for:

1. **Two pictures in a row agree** on a place, or it keeps what it held, with the old time. A thing that loses its name keeps it for 2 seconds.
2. **Something may have been moved** when a place changes its item or its count falls, compared with the last thing read there, also if that was read only once. Then every place not read just now is
   forgotten, so that the tab is not whole until it is read again. When only a count rose, the covered places of that item are forgotten.
3. **A look** needs all 30 places. An item's time is that of its own oldest place. A thing that was not in the first look is new from the time of that look's oldest empty place.
   While a place shows a change that waits for its second picture, the look is as old as the last picture before it.
4. **The first look** is replaced by newer ones for 2 seconds, or until its part goes out of sight.
5. **A message and a rise find each other,** whichever comes first: a gain told after the item's oldest place was read, and by the time of the look that shows it, or within 4 seconds after that look, gets
   the look's time, or the older one of the part and the joined tab. This also holds for a look from before a shop.
6. **A new name** in a tab that had unnamed things begins at its present count. So does a stack in a place that had no name before and, in a part of a larger tab, any stack in a place new to it.
   In a part no rise counts of an item that was seen to leave a place, or one of more than 5 above twice what was told of it.
   When a thing without a name left its place, no rise is a gain unless a message tells of it within those 4 seconds.
7. **A count that fell while more things have no name** than at that item's last look is not taken.
8. **Equipment:** when a piece left in the same look, or the tab stayed in sight since the last one, what rose beyond the messages is no gain.
9. **An item seen to fall,** in the tab or in a part of it, takes the larger of messages and rise from then on. A message within 3 minutes tells of the same ones, picked up again: one of a single
   piece after one left (not in the use tab, where one was used), one of several after a stack left its place. In the use tab a stack was thrown down only as the spec says. A whole tab of things that are collected
   that has fewer than were told says the same of those (changed after the reviews of round 2).
10. **The correction,** with the rise since the first look and the messages between the two looks: collected and whole, the rise less the messages; otherwise the rise less the messages, at least 0.
    Of several parts the largest counts, and a part seen after the whole tab can only raise a count.

**Proof** (criteria 1 to 5): one test for each of criteria 2 to 5, with message and look given in both orders. The first look after messages; a gain in the gap before `forget`; a name learned; a stack moved, split and
put onto another under the hand; a stack that runs over into a second one; a piece put on and one taken off; what is handed in, and what is thrown down and picked up; the mark in each case that takes it away.
Then 6 grinds, seeds 5000 to 5005, of these scenes, for a collected and for a use tab: plain, 40 places, stacks run over, moves, "40, hand, covers, moves", "5 unnamed, 3 learned", 60% missed,
a shop with its coin covered, handed in, "everything, 40"; equipment that is put on and taken off, only taken off, and thrown down; and the kinds of play of the second review (`PLAY`). At most 10 seconds of one processor. The limits at the end of each grind:

| Scenes | Limit |
|---|---|
| Plain, stacks run over and 60% missed, collected | every count is right and has the mark |
| All others | no count is more than 2 above the truth, also at no moment on the way, and used is never above it |
| Kinds of play in which no picture can show what was done (`UNSEEN` in the test) | at most 2 counts of the 24 or so are too high, and none of them has the mark |
| Moves with a rule that never forgets covered places; unnamed and learned with one that counts a new name from 0 | the test's own check: a count is more than 20 too high |

A limit that fails on these seeds is a fault to look into, not a limit to loosen. After any change of the rule, run all scenes with 400 grinds by hand (`PYTHONPATH=.:tests python …/plan/model/model.py 400`, 8 minutes on four processors)
and compare with the spec's table.

## Step 3: from the game's pictures to looks

**Files:** new `leafpeek/plugins/progression_tracker/looks.py`, `tests/test_progression_looks.py`.

`Looks.see(state)` is called before each drawing. It gives each new picture to the bag of its tab, once, and says what was seen of each tab: nothing, a part, the top without the end, or all.

- A new picture is one with a later `state.looked_at("inventory")`. The same picture sent again is no second reading.
- **Places:** a piece of equipment counts as 1. In use and etc, a name without a count is not read. Without a name, `covered` False is a thing in plain view, and True is not read.
- **`covered` None** is not read either, except that a single such place, with nothing else covered for 2 seconds, is a thing in plain view. Some items reach over their slot's frame, and would keep the tab from being whole for ever.
- **Without `inventory_part`** no look is made, and nothing is forgotten.
- **A shop is open** while `state.areas` has an entry for `shop` or `player_shop`, whatever its reason, and for 5 seconds after the newest picture that had one: the host leaves the entry out when the
  shop's coin is covered. `forget` is called on all three bags at each drawing in which a shop counts as open, and no look is made.

**Proof:** made states for each point, among them the same picture twice, a shop covered for three pictures, and an item that reaches over its frame. The recording `gains-bright-2` through the engine (criterion 6), skipped
where the data folder lacks it, as other tests of recordings are.

## Step 4: the session counts from both

**Files:** `leafpeek/plugins/progression_tracker/main.py`, `tests/test_progression_tracker.py`.

- `Session` gets three bags, and one `Counter` for all other categories. `Session.add` sends an `item_gained` to the bag of its `category`; an event without a category counts as today.
- `Tracker.rows` calls `Looks.see` first, while a session runs.
- The Pause button, `stint_started` and a shop call `forget`. Not `Session.pause`: `Tracker.end` calls that too, and the bag shown after End would then be a first look. A kept session is loaded without looks.
- `Session.items` stays readable as a dict of names and counts, as `tests/test_progression_tracker.py` reads it.
- `to_json` writes each item's `tab`, and `used` and `by_messages` where there was a look. `_check` takes them when they are right, or absent.
- **An item saved without a tab** gets it from the item table when all items of that name are in one category, else from its next message. Until then it only keeps its count.
- **A message's shortened name** stays only where it could be several items (`items.identify`). If exactly one name in the bag begins so, both are one row.
- The rows get the sentences 2, 3 and 4 of the spec once the session has had a look. The `items` row says `at least` when one of its counts does.

**Proof** (criteria 2 to 5, 8 and 9): through `Tracker` with states and events, a state before its event and after it. Leaf, which is in two tabs, from an old session. The existing tests pass unchanged, and so do
`tests/test_same_drawings.py` and `tests/test_kept_in_browser.py`.

## Step 5: the asking line, and the wait at End

**Files:** the same two as step 4, `bag.py`, `looks.py`, `tests/made_up_grinds.py`, `tests/test_progression_asking.py`, and `tests/test_overlay_layout.py`, whose tracker says `Not now`.

- **A resting hand at End** (`Bag.ending`): what it covers is taken from the look before when nothing may have been moved; at most 10 covered places. `looked` gives when a part was last seen, not when its oldest place was read.
- After Start, Resume, a shop and another character the line of the spec stands under the buttons, with what was seen and `Not now`. `ASK_FOR = 300` seconds. `Not now` holds until the next Start, Resume or shop, and for the whole session
  when no tab was ever shown.
- The line at End names only the tabs that the wait still needs.
- Another character (`stint_started`) in the wait ends it before anything of that character counts, looks included.
- `end()` sets `_write_at` to 60 seconds ahead when a tab was seen in the session, and to `LATE` as today otherwise. In the wait looks still count, and events later than the click do not.
- `Finish`, or each tab seen before End being seen once more, sets `_write_at` to `LATE` after the click or to now, whichever is later. A tab never shown is not asked for.
- `start`, `clear` and `close` write at once, as today.
- `current.json` holds, from the click on End, `ended` with its time. When it is loaded, such a session is written to `sessions.jsonl` as ended and not offered again.

**Proof** (criteria 8 and 9): each way of ending the line and the wait, with the saved session read back. A stop in the middle of the wait, then a new start of the plugin.

## Step 6: join the top and the end of a larger tab

**Files:** `leafpeek/plugins/progression_tracker/bag.py`, `tests/test_progression_bag.py`; `model/joined.py` is gone, as its code moved into `bag.py`; `model.py --apart` still tries the rule without it.

- After a look at the top (15) or the end (166), with a look at the other at most 10 seconds old: the end is laid 1 to 5 rows further down than the top. A fit has 3 different names in common and no place that differs in its item;
  a thing without a name may be any thing. If exactly one fits, the rows of both make one whole look.
- How far down the end lies is then kept for the session, also over a shop or a pause, and later halves must fit that way again.
- A gain told between the readings of the two halves counts once (part 5 of the rule).
- Two halves between which something was moved do not fit, and wait for the next look.
- A part seen later than the last whole look can still raise a count, never lower it.
- **Settled:** what a part had more before the first whole look is kept with that look (`Sight.before`) and added to what the whole tab finds from then on.

**Proof** (criteria 1 and 2): the scenes with 40 places, where every count is now right in the plain one. Two halves that fit in two ways, that have two things in common, and between which a stack was moved. A tab of 65
places, which stays in parts. On the owner's recording `auto-session-20261204-105026`: the etc tab becomes whole, with 2 rows between the halves.

## Documentation Sync

One commit at the end:

- `README.md` [Public-API]: the Progression Tracker's part: showing the inventory, what `checked in your bag` and `at least` mean, and that things thrown away, stored or traded count too. The mark
  speaks of the difference in the bag: what came and went between two looks cannot be told apart.
- `docs/design.md` [Design-Decision]: section 6 (the part of a tab), and the counting rule where the tracker is described, with the model's table.
- `docs/plugins.md` [Public-Plugin-API]: the new value `inventory_part`.
- `docs/compatibility.md` [Compatibility]: the tracker's and the inventory's rows, for LeafPeek's own capture and from a browser.
- `docs/release-notes/upcoming/2026-12-24-progression-tracker-the-player-shows-their-inventory-at-the-start-of-a-grind-so-that-the-drops-are-counted.md` [User-Visible].
- The records of the two capabilities in `capabilities.yaml`.
- Not touched, as nothing they describe changes: `docs/displays.md`, `examples/`, `docs/items.md`, `docs/game-data.md`, `docs/recordings.md`, `CONTRIBUTING.md`, `AGENTS.md`.

## Verification

- After each step: the named tests, `check-rules leafpeek/`, `tcw validate`. Before the merge into main, one full run on the Mac and one on Windows.
- **Time:** reading 40 frames of `auto-session-20261204-105026` before and after step 1. It was 12 ms a picture; more than 1 ms on top is looked into.
- **What tests cannot show:** whether both ends are read in time when a player is asked for them, and how many item messages a party misses. The owner's QA round gives both: `seen:` on the page, and `count` beside
  `by_messages` in `sessions.jsonl`.
- **The official site** gets this with its next deployment, which the owner is asked about first.

## What comes later

Each is an item of its own, not filed yet:

- The hint that compares EXP with its messages.
- The potions' counts in the quick slots; this needs a recording with them open.
- Following each rise and fall while the use tab is open, which would bring used and gained nearer to the truth.
- All items named by their icons (2026-12-06-name-every-inventory-item-by-its-picture-…, already planned).
