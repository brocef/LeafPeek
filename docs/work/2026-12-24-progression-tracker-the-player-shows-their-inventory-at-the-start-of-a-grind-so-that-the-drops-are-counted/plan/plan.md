# Plan: drops counted from the inventory the player shows

Each step can be merged by itself, with its tests passing. Until step 4 the tracker shows nothing new. "Criterion" is the spec's number.

## Step 1: the reader tells which part of a tab is in sight

**Files:** `leafpeek/builtin/inventory.py`, `tests/test_inventory.py`, `web/library/src/read/panels.json`, `leafpeek/plugins/debugger/main.py`, `tests/test_debugger.py`,
and what `npm run build:app` writes in `leafpeek/host/web/app/`.

- `InventoryWindow.areas` gets a second area, `scroll_bar`: `AreaSpec(180, 44, 14, 206)`. The area `window` stays as it is.
- A new reader `InventoryPart` (area `scroll_bar`) produces `inventory_part`, not announced: `"whole"`, `"top"`, `"middle"` or `"end"`.
- `"whole"`: both arrows are grey and there is no handle. Otherwise both arrows are blue and the handle's upper edge is found at one place: row 15 is the top,
  row 166 the end, any place between is the middle. The handle is 21 rows high; at least its upper 8 must show.
- Anything else reads nothing, with the reason `covered`. A browser's colours are put onto the bar's own with `snapped`, as `_tab` does.
- `panels.json` gets the key under `inventory`. The Debugger's inventory row says the part.

**Proof** (criterion 12): made pictures of the four parts, of a handle half under the hand, of a description over the bar, and of a window whose bar lies outside the picture
(then `inventory` still reads). The same through `chrome_like`. On the owner's recording `auto-session-20261204-105026`: frames 1 (top), 410 (middle), 456 (end), 273 (whole).
`tests/test_web_library.py`, `tests/test_built_app.py`, and `tests/test_reader_in_browser.py` with `-rs`, not skipped. `npm test`.

## Step 2: the counting rule, by itself

**Files:** new `leafpeek/plugins/progression_tracker/bag.py`, new `tests/test_progression_bag.py`.

- `Bag` holds one tab: what is settled (`gained`, `gone`), the counts at the last settled sight, the newest sight (when its oldest place was read, when it was made,
  the counts), and the messages since with their times.
- `told(time, name, count)`, `sight(oldest, time, counts, unnamed)`, `forget()` for beginning anew, and `now()`: for each name gained, gone, and whether it was seen since its last
  message.
- `AFTER = 2`: the seconds of the spec's "Not counted twice" and of "settled".
- The first sight adds the messages told up to its oldest place to `gained`, and changes nothing else.
- While the tab has unnamed slots, a name never seen in it is not said to be gone.
- No clock, no panel and no file: times come with each call.

**Proof** (criteria 1 to 4, and the second half of 7): one test each, the sources given in both orders. A test of 300 made-up grinds with fixed seeds (gains, uses, missed and late messages,
the tab opened and closed) checks that gained less gone is always the true difference, and that gained is never above the truth for a tab seen in one picture.

## Step 3: from pictures to sights

**Files:** new `leafpeek/plugins/progression_tracker/sights.py`, new `tests/test_progression_sights.py`.

- `Sights.look(looked_at, inventory, part)` is given each new `inventory` value and gives a sight when the tab is whole, else None. `progress(tab)` says `not seen`, `in part` or `seen`.
- A place counts at its second equal reading in a row with a later `looked_at`, and for `STAYS = 10` seconds. The place keeps the time of its last reading.
- Views join by names alone, at the one shift of 1 to 5 rows that fits, with `COMMON = 3` named slots in common. `top` is row 0; a tab is whole from there to an `end` view.
- A place in plain view without a name (`covered` false) keeps the item last read there, or is counted as unnamed. Any other place without a name is not read.
- Only the tabs equip, use and etc are looked at. Another tab, or none, ends the joining.

**Proof** (criterion 5, and the first half of 7): made inventory values for each rule: 30 places, 40 with two views, 65 with three, views that fit at two shifts, rows of
one potion, a hand over a slot, a count read wrongly once, the same picture sent again.

## Step 4: the session counts from both

**Files:** `leafpeek/plugins/progression_tracker/main.py`, `tests/test_progression_tracker.py`.

- `Session.items` gives way to one `Bag` for each tab. A message goes to the tab its `category` names; one of any other category is counted as today.
- `Tracker.rows` gives `Sights` each new `inventory` value, before it draws. Only a running session takes sights here; the wait at End comes in step 5.
- `Session.pause`, `stint_started`, and a visible `shop` or `player_shop` call `forget` on each bag. A kept session is loaded without sights.
- `to_json` writes `gone` and `by_messages` for an item only when there was a sight. `_check` takes them when they are whole numbers, or absent.
- Item rows get `✓`, `+` and `used or gone N+`, as the spec says.

**Proof** (criteria 6, 8 and 11): through `Tracker` with states and events. A state that arrives before its event, and after it, gives the same. The existing tests pass unchanged,
and so do `tests/test_same_drawings.py` and `tests/test_kept_in_browser.py`.

## Step 5: the asking line, and the wait at End

**Files:** the same two as step 4.

- After Start and Resume the asking line and `Not now` stand under the buttons, until one of the three ways ends it: `ASK_FOR = 300` seconds, all seen, or the button.
- `end()` sets `_write_at` to 60 seconds ahead when a tab was seen, and to `LATE` as today otherwise. In the wait, sights still count and events after the click do not.
- `Finish`, or all three tabs seen after the click, sets `_write_at` to `LATE` after the click or to now, whichever is later. `start`, `clear` and `close` write at once, as they do today.

**Proof** (criterion 9): each way of ending the line and the wait, with the saved session read back. A stop in the middle of the wait still saves the session as ended.

## Step 6: the EXP hint

**Files:** the same two, and `leafpeek/plugins/progression_tracker/plugin.yaml` (`exp_received` under `events`).

- The session adds up `exp_received`, and the rises of `exp_progress` that are at most 5 times the largest message so far. It saves the first as `exp_by_messages`.
- The hint shows after `ENOUGH = 30` messages, below `SHARE = 0.9`, and while an item rests on messages.

**Proof** (criterion 10): 60%, 95%, 29 messages, a quest's rise of 7,560. The recording `party-exp-missed` (97% at its full rate) shows no hint.

## Documentation Sync

One commit at the end:

- `README.md` [Public-API]: the Progression Tracker's part: showing the inventory, what ✓ and `+` mean, and that things stored, traded or put on count too. The table of values gets
  `inventory_part`.
- `docs/design.md` [Design-Decision]: section 6 (the part of a tab), and the tracker's counting rule in section 8.4.
- `docs/compatibility.md` [Compatibility]: the tracker's and the inventory's rows, for LeafPeek's own capture and from a browser.
- `docs/release-notes/upcoming/2026-12-24-progression-tracker-the-player-shows-their-inventory-at-the-start-of-a-grind-so-that-the-drops-are-counted.md` [User-Visible].
- The records of the two capabilities in `capabilities.yaml`.
- Not touched, as nothing they describe changes: `docs/plugins.md`, `docs/displays.md`, `examples/`, `docs/items.md`, `docs/game-data.md`, `docs/recordings.md`, `CONTRIBUTING.md`, `AGENTS.md`.

## Verification

- After each step: the named tests, `check-rules leafpeek/`, `tcw validate`. Before the merge into main, one full run on the Mac and one on Windows.
- **Time:** the reading of 40 frames of `auto-session-20261204-105026` before and after step 1. It was 12 ms a picture; more than 1 ms on top is looked into.
- **What tests cannot show:** whether a slot always changes with its message, and how many item messages a party misses. The owner's QA round gives both: compare `count` and
  `by_messages` in `sessions.jsonl` for things of the etc tab.
- **The official site** gets this with its next deployment, which the owner is asked about first.
