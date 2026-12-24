# Spec: drops counted from the inventory the player shows

## Capability changes

`plugins/progression-tracker`: the inventory sets items right, and the tracker asks to see it. `reading/inventory`: tells whether the window shows a
tab whole, its top, its middle or its end.

## Problem

Items are the sum of `item_gained` (`leafpeek/plugins/progression_tracker/main.py:124`), so a missed message is lost. Plugins already get the
`inventory` value, but it holds 30 places (`leafpeek/builtin/inventory.py:26`) and does not say which part of a tab they are.

**Measured on 2026-12-24** on stored pictures: few different inventories, all the owner's.

| | LeafPeek's own capture | Chrome, double size |
|---|---|---|
| Slots named, window uncovered | equip 6,076 of 6,121; use 5,187 of 5,205; etc 6,039 of 6,087 | 568 of 575 |
| Slots named, all pictures | 85%, 93%, 88% | 342 of 625 (one recording) |
| Counts read on named slots | 19,447 of 19,619 (use, etc); none seen wrong | 575 slots: none unread |

- **An unnamed slot** looks the same from picture to picture in LeafPeek's own capture, not from a browser. The value holds no picture of it.
- **Tabs scroll by whole rows.** The owner's use and etc tabs have 40 places: never whole in one picture. The scroll bar tells the top and the end
  exactly, in Chrome too, and is grey when all fits. Views joined by their names were never joined wrongly.
- **Slot and message change in the same picture:** 2 of 2 cases. Messages were first read at most about 1.3 seconds old.
- **Buying gives no message:** 4 purchases, 0 messages.
- **EXP by messages against the status bar,** at about 4, 2 and 1 pictures a second. Party: 99, 97, 68% (211 s); 97, 92, 40% (30 s). Alone:
  100, 100, 90% (30 s). Items fell alike or further (65, 63, 43 and 11, 8, 4 in the party). No recording gives the items' own missed share.

## Goals

1. Messages add at once. A tab seen whole sets its items right, up or down.
2. No gain counts twice, whichever source is read first.
3. What was not seen never counts as gone, and a lowest number is shown as one.

## Non-goals

- The quick slots: closed in all 10 recordings sampled. The owner's earlier program read counts there (`docs/findings-m0-situations.md`), so they are
  worth an item of their own, which needs a recording.
- Correcting from part of a tab, following unnamed slots, telling pieces of one name apart, reading the storage or trades.

## Design

**A sight** is a tab with every place read.

- A place is read when two different pictures in a row agree (`State.looked_at`). It stays read for 10 seconds.
- A tab is whole when the scroll bar says so, or when views from top to end join: exactly one shift of 1 to 5 rows fits, with 3 named slots in common.
- A covered place is not read. An unnamed one in plain view keeps the item last read there, or is left out.
- Only the sum for each name counts, so moving things changes nothing. A piece of equipment counts as one.

**The first sight** changes no number: counting from the inventory begins there. After it, for each item:

- *difference* = the count now, less the count at the last settled sight;
- *gained* = the larger of the messages in between and the difference;
- *used or gone* = gained less the difference.

**Not counted twice:** the sources are compared, never added. A message told

- up to the moment the sight's oldest place was read is one of those compared;
- after that, until 2 seconds after the sight, adds nothing: the inventory has that gain, now or at the next sight;
- later adds at once.

A sight is settled once the tab is out of sight for 2 seconds. Until then a newer one replaces it, so a passing misread leaves nothing. In 2,400 made-up grinds
the difference was always exact. Gained was never above the truth, but for 1 too many in 4 of the 1,200 with a scrolled tab.

**Beginning anew.** A pause, a restart, a new stint, or a shop in sight settles what was seen; the next sight is a first one.

**What the player sees,** on the web page and the overlay:

- After Start and Resume, one plain line: `Show your inventory for true counts: equip, use, etc`, and `Not now`. A seen tab gets a ✓, one seen in part
  `scroll to its end`. It goes when all are seen, on `Not now`, or after 5 minutes. A tab shown later still counts from then on.
- `20 × Horny Mushroom Cap ✓`: its tab was seen since the last message.
- `12+ × Blue Potion ✓   used or gone 50+`: `+` means "at least". Things of the use tab always have it once seen.
- At End, if a tab was seen in the session, the clock stops and `Show them once more, or Finish` waits up to 60 seconds.

**EXP as a hint.** `exp_received` is added up and compared with the EXP counted. After 30 messages and below 90%: `Messages showed 60% of your EXP: items may be missing
too`. Rises over 5 times the largest message, such as a quest's, are left out. No count is multiplied.

**Saving.** Items may also have `gone` and `by_messages`, sessions `exp_by_messages`; these will show how much is missed. Old sessions load as they are.

**Cost and browsers.** The window takes 12 ms a picture today (2560 × 1440), 3 ms from Chrome; the scroll bar adds 14 × 206 pixels. The official site runs the same tracker,
so it gets this with its next deployment, at double size. At normal size only messages count.

## Decided

- **A fall never lowers gained.** Things leave the bag in many ways; a message told twice is rare. "Down" shows as `used or gone`.
- **Part of a tab changes nothing.** A message could belong to the part in sight or to the rest. The price: a 40-place tab is set right only when scrolled through.
- **Shops are left out,** as purchases have no message. Loot must be shown before it is sold.
- **In doubt the lower number:** the next sight sets it right.
- **`inventory_part` is a value of its own,** so `inventory` and its area stay as they are.

## Acceptance criteria

Tests with made-up messages and inventory values.

1. A tab seen, 12 messages or none, then 20 more in the bag: 20 with ✓.
2. One gain, told 1 second before, with, or 1 second after the sight that shows it: 1, also at the next sight.
3. 100 potions, 12 messages, then 62: `12+`, used or gone `50+`.
4. A message 3 seconds after a sight adds at once and removes the ✓.
5. A covered slot, the top alone, views that do not join, a slot that lost its name: no count changes.
6. A moved stack changes nothing. Nor do purchases in a shop, or changes in a pause or over a restart.
7. A count misread in one picture, or an item missing for 1 second in an open tab, leaves no trace.
8. With no sight, the item rows are as before.
9. The asking line goes in each of its three ways. The wait at End ends by all three tabs, Finish, Start, closing or 60 seconds, and each saves.
10. The EXP hint shows at 60%; not at 95%, below 30 messages, or for a quest's reward.
11. Old sessions load. Wrong new fields set a session aside, as today.
12. `inventory_part` is right on made pictures (whole, top, middle, end, covered, off the edge), also as a browser sends them, and on the owner's recordings.

## Risks

- Things put on or taken off, stored or traded count as gone or gained. The README says so.
- A tab with few things may not join, and a new player may have more unnamed items. Those stay on messages.
- Two cases are little proof that slot and message change together. If a slot changed later, the next picture would put it right.

## QA plan

For the owner on the Mac, then once on the official site at double size.

1. **Start, show equip, use and etc,** scrolling to the end: each gets a ✓, and the line goes.
2. **Hunt 10 minutes in a party, inventory closed,** using potions: items count at once. Shown again, collected things match the bag and potions say `+`.
3. **Hunt with etc open:** no drop counts twice.
4. **Show the tabs, then sell and buy:** gained stays, and nothing bought is added.
5. **Pause, store things, resume:** nothing changes.
6. **`Not now`:** all as before. **End** after a shown inventory: it asks once, and Finish saves.

Not tested: Windows, trades, a browser at normal size.
