# Progression Tracker: the player shows their inventory at the start of a grind, so that the drops are counted from it

The owner on 24 December 2026: "The progression tracker should ask the user to show their whole inventory at the start of a grind (equip, use, and etc tabs) so that we can have an accurate idea of what drops we gained. If the user opens up their inventory we can update in realtime. There will be some wonkiness for use items in that the player might be collecting and also using the same potions during their training."

**Wanted**

1. **At the start of a session** the tracker asks the player to open the inventory and show the tabs equip, use and etc, and shows which of them it has seen. It can be passed over: the session runs without it as today.
2. **During the session,** whenever the inventory is open, the counts of what is in sight are brought up to date at once.
3. **At the end** it asks once more, so that the difference between start and end is whole.
4. **Potions and other things that are gained and used at the same time** are told apart as well as can be.

**To settle in the spec**

- **Two sources exist.** Today items are counted from the game's messages ("You have gained…"), and those are missed when they pass while covered or not read. The inventory has the true count and does not say how it came about. Together they may answer the owner's potions: what was used is the count at the start, and what was gained by the messages, less the count at the end. That is only as good as the messages.
- What is shown where the two disagree, and which one counts.
- **What the inventory's reader cannot say yet:** which slots have no name (2026-12-06-name-every-inventory-item-by-its-picture-…), slots that are not in sight when a tab holds more than the window shows, and in a browser's pictures at the interface's normal size nothing at all.
- **What changes the inventory without being a drop:** selling, buying, the storage, trades, dropping something, crafting, quests, death. An item that was sold at an NPC's shop is no loss of the grind.
- Equipment has no count: each piece is a slot of its own, and two pieces of one name differ in their stats.
- Items moved to another slot, and tabs that are shown again in the middle.
- A pause, and a session that is kept over a restart of LeafPeek.

## Origin

An idea of the owner in chat.

## References

- `leafpeek/plugins/progression_tracker/main.py` — `Session.items` counts from the messages today
- `leafpeek/builtin/inventory.py` — the tabs, slots and counts
- 2026-12-06-name-every-inventory-item-by-its-picture-using-osms-data-explorer-s-item-icons — without names a slot cannot be counted
- 2026-12-23-the-market-analyzer-and-the-progression — how the tracker keeps its sessions on the official site
- 2026-12-23-plugins-keep-showing-what-was-read-before-while-something-covers-it-… — a tab that was seen is remembered

No blockers.

## Added 2026-12-24

**The owner:** "I think you're ignoring one key detail which is that we know we underreport EXP and collected items as measured through the game messages especially when in a party due to the limited space and short time messages are on screen."

So the way of telling gained from used that stands above is wrong as an exact count, and must not be shown as one:

- **The messages give a lowest number and never the true one,** and in a party they miss the most. Used, worked out as start + messages − end, comes out too low by just as many as were missed.
- **What is certain** is the difference between two sights of the inventory. For things that are only collected (etc, equipment, scrolls) that is the number of drops, whatever the messages missed. The inventory therefore corrects the messages, and not the other way round.
- **For things that are also used,** only the difference is certain. Gained and used can each be given as "at least": the messages for gained, and from them for used.
- **While the inventory is open** each change is seen by itself: a count that falls was used, one that rises was gained. That narrows it.
- **Another source to look into:** the quick slots, which are always in sight. If the game shows a potion's count there, each use and each gain could be followed the whole time. To be found out from stored pictures; LeafPeek does not read the quick slots today.
- **The count of missed messages** should be measured by the way: the difference of the inventory against what the messages said, for things that are only collected, alone and in a party. Nobody has a number for a party yet.

**EXP:** the tracker counts it from the status bar (`exp_progress`) and not from the messages, so messages that are missed take nothing from its total. What is counted from messages, such as the party's bonus, is too low in the same way. To be checked in the spec, with a recording of a party.

**How much the messages miss is measured already, by EXP:** the sum of the EXP messages against the rise of the EXP in the status bar (the owner's reminder of 24 December 2026). Two numbers that exist: 57 % in a browser's pictures (5,550 of 9,726; the item of 2026-12-18 on gain messages from a browser's pictures, implement round 1), and 431 of 604 messages when one picture a second is read (`docs/design.md`).

**So the comparison can be made in each session as it runs,** and say how far the items from messages can be trusted: "the messages showed about 60 % of what you gained". To settle in the spec:

- Whether the share of missed EXP messages also holds for items. Both stand in the same few lines and are pushed out in the same way, but an item's line is harder to read. The inventory of things that are only collected gives the second number to compare with.
- The number of items is not multiplied by it: a guess never stands as a count. It is said beside it, and it is a reason to ask for the inventory.
- In a party the bonus has a line of its own for each kill, so more lines are pushed out. The recordings say how much more, if one with a party exists.

## Decided by the owner, 2026-12-24

"The messages are a good way to track gains in realtime while the inventory is closed and we can re-sync the true counts once the inventory is open."

So the design begins here:

1. **Inventory closed:** each message adds to the count at once.
2. **Inventory open:** each tab in sight sets the counts of what lies in it to the true ones, up or down. From there the messages count on.
3. A count says whether it was seen in the inventory since the last message, or rests on messages after it.

What is left to the spec: a tab that was not shown keeps its count from the messages; a gain whose message comes while the tab is in sight is not counted twice; and what a re-sync does to things that are also used, sold or put away (above).

**How it is decided from here** (the owner, 2026-12-24): "You can plan and implement it without my input, just get multi reviews for the spec." So the open points above are settled in the spec, each with its reason, and the spec has its reviews before anything is built. How it works in play is still for the owner to try at qa.
