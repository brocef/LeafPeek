# LeafPeek keeps what it knows of the game, and the Debugger shows that in place of what the newest picture shows

The owner, on 2 January 2027: "One thing that's bugged me for a while is that the debugger shows the game state red at that exact frame, but does not show what game values are known. For example, if I look at my inventory, you cannot tell what type of scroll is in a particular inventory slot until I hover over it. But once I do, we know what's in that slot. I think it would be better if we showed the values that the core knows rather than showing what we are parsing from the screen. I would imagine we could apply that same rule to many other debugger values."

## How it is today

- **The core keeps little.** In a browser's pictures a scroll is named while the mouse is on it (`Pointing`, `rust/engine/src/learning.rs`), since scrolls of one tier share a picture. With the mouse gone the slot can again be any of them.
- **Each plugin keeps its own.** Party Quester remembers what the mouse named (`plugins/party_quester/stacks.ts`), the Progression Tracker a tab's things, the Market Analyzer a shop's rows, and the Debugger only what the mouse covers now (`plugins/debugger/memory.ts`).

So "what the core knows" does not exist yet as one thing that a plugin could show.

## What should change

- **The core keeps what it learned** and hands it to every plugin beside what the newest picture shows: the value, since when it is known, and from what (read now, read before, pointed at). Then plugins need no memories of their own that can disagree.
- **A slot that was pointed at keeps its name** after the mouse has gone, for as long as nothing says that another thing may lie there.
- **The Debugger shows what is known.** What is not read in the newest picture is marked so, with its age.
- **The same for other values:** to be gone through one by one, such as the character's name, job and level, the map, the mesos, the other tabs of the inventory, shops, the world and the channel.

## What must stay

- **Nothing wrong is shown as known.** For each value the spec says what ends it: another picture in the slot, a tab that was sorted or scrolled, another character, another map, time. In doubt it is no longer known. A count that can have changed unseen is not shown as if it were certain.
- **What is read now must still be seen,** since it is how faults in reading are found and reported: a way to switch to it, and the reports hold both.
- No state of the game is asked for in any other way than from pictures.

## To settle in the spec

- Whether the known values are a part of the state for plugins or a helper of the plugin kit, and what older plugins see.
- What is kept over a closed inventory, a new start of LeafPeek and another character. (A first proposal: over a closed inventory, yes, with its age; over a new start, no.)
- Which plugin takes its memory from there, and when: Party Quester first, since it has just this rule for pointed items.
- The work can be cut: first pointed items in the inventory and the Debugger, then the other values.

## Origin

The owner in chat, 2 January 2027.

## References

- leafpeek.work/2026-12-13-debugger-overlay-keep-drawing-what-was-read-before-when-the-mouse-covers-it-from-the-game-state: what the Debugger remembers today, and its rules
- leafpeek.work/2026-12-03-read-more-of-the-game-s-screen-shops-minimap-inventory-item-details-chat-and-gain-messages/2026-12-06-name-every-inventory-item-by-its-picture-using-osms-data-explorer-s-item-icons: names every item whose picture is its own. Scrolls of one tier stay "one of some 52", so for them this item is what gives the name

## Added 2027-01-02: a setting of the Debugger

The owner: "Actually, maybe it makes sense to allow both to be shown depending on the configuration, but the default debugger configuration should show the remembered values reconciled against the visible ones. And if we flip a setting, it'll just show what screen parsing identifies."

Decided with it:

- **By default** the Debugger shows what is known: the remembered values, brought into agreement with what is visible now. Where the two disagree, what is visible now counts, and the remembered value goes.
- **A setting of the Debugger** shows only what reading the newest picture gives, with nothing remembered. Then it also leaves out what the Debugger remembers today under the mouse.
