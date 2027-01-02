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

## Added 2027-01-02: the architecture

The owner: "I think we should just be careful about the architecture and design of the solution, in that the game screen analysis is stateless, but the core can have a non-stateless component of it. Perhaps the core itself is stateful, and we simply apply a new stateless game snapshot to the already stateful core to resolve the current state of the game."

So the spec keeps to this:

1. **Reading the screen remembers nothing.** One picture gives one snapshot: what is seen, what is covered, what does not read. The same picture gives the same snapshot, whatever came before. Kept answers that only save time are no state, since they are what would be worked out again.
2. **The core has the state.** `new state = apply(old state, snapshot, time)`: one step, at one place, that can be tested without pictures by a list of snapshots. Nothing else changes the state.
3. **Plugins get the resolved state, and can get the snapshot beside it.** The Debugger's setting chooses between the two, and nothing is worked out twice.

What is there already: the engine's state layer (docs/design.md, section 7; `rust/engine/src/state.rs`) takes in each look this way, but by whole values. An inventory with one slot covered is one new value, so nothing in it is held slot by slot. The work is to let lists such as the inventory and shops be resolved by their parts there.

What does not keep to it today, and is to be looked at in the spec:

- The reader is told where the player's shop was in the picture before (`shop_was`, `rust/engine/src/engine.rs`), to tell a hidden coin from a closed shop. That is a question for the state.
- A description's edge is judged by an earlier picture that is nearly alike (`while_alike`, `rust/reader/src/kept.rs`).
- The name of a slot under the mouse is worked out from several pictures beside the state (`Pointing`, `rust/engine/src/learning.rs`).
- Each of LeafPeek's plugins remembers lists by rules of its own, with a helper of the plugin kit (`covered.remember`).

## Added 2027-01-02: how the design is made

The owner: "I want you to brainstorm with a variety of agents the proper design such that we don't have exceptions to this rule unless absolutely necessary. This is the most fundamental and critical part of the whole project, and we need to get it right, and we need to do it in such a way that it is intuitive and easy to build upon."

- **The rule:** reading the screen is stateless, the core has the state, and a snapshot is applied to it. An exception stands only where it is shown that there is no other way, and is named with its reason.
- **The way:** a map of the facts first; then several designs made apart from each other, by different models; then one design from them, which others try to break; then the owner decides. Nothing is built before that.
- **The measure:** that it is right, and that somebody who builds a reader or a plugin finds it obvious.

## Added 2027-01-02: plugins and the core can be worked on at the same time

The owner: "if we have one agent working on plugins and, let's say, user-facing capabilities, and you're working on the underlying core architecture, we should be able to do both at once if we have good API and abstraction layers. If we find that we cannot work on features and plugins while you change the core architecture and state representation, then we didn't do a good job creating an interface."

So this is a measure of the design too:

- **What plugins see is an interface of its own,** apart from how the core reads, keeps and represents what it knows. The core's inside can change without a change in any plugin.
- **Each design shows it:** which of today's plugins would have to change, and why; and how a plugin written against the interface goes on working while the core's state is rebuilt behind it.
- **It is tried in practice.** Plugins are worked on while the core is rebuilt. Each time that one has to wait for the other is written down here, as a sign of a gap in the interface.

**Known so far:** the plugins' part of the full item table waits. Its rules for an item that is not certain exist in the Progression Tracker and Party Quester alone, since the core does not keep what it knew.

## Added 2027-01-02: for applications too, and not for plugins alone

The owner wants people to use LeafPeek's core in an application of their own, without a plugin (`2027-01-02-other-applications-use-leafpeek-s-core-to-read-the-game-without-writing-a-plugin`). So what is known is an interface of the core itself, which applications and plugins get in the same form. Plugins are one way to use it. Nothing in it may need a plugin's frame, settings or drawing.
