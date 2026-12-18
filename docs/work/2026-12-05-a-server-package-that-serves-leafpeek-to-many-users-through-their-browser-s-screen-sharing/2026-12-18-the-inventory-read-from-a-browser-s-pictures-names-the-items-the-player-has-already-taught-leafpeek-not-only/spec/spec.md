# Spec: learned items are named in the inventory read from a browser's pictures

## Capability changes

- `reading/inventory` (changed): from a browser's pictures, items are also named by the pictures learned in play on this
  computer. A slot that is neither empty nor named says whether it is in plain view, covered, or not certain.
- `reading/learned-items` (changed): what `leafpeek run` learned is also used by `leafpeek browser-app`. Nothing is
  learned from a browser's pictures, as before.
- `tools/overlay` (changed): the Debugger says "unknown", "covered" or "unknown or covered" for such a slot.

## Problem

`leafpeek run` learned 121 item pictures into `~/LeafPeekData/items`. `leafpeek browser-app` uses none of them:

- Its host learns in its own folder, `browser-app/items` (`leafpeek/tools/browser_app.py:44`, `leafpeek/host/host.py:95`),
  which holds names from messages and no pictures.
- The step that adds learned names leaves a browser's pictures alone (`leafpeek/engine/learning.py:49`).
- A browser's colours are near the game's, never exact, so a slot there is named by the nearest of the 100 pictures
  shipped with LeafPeek (`leafpeek/builtin/inventory.py:74`, `leafpeek/tables/items.py:259`).

The rule for "nearest" (`leafpeek/tables/items.py:241`) compares the upper right part of the slot, 18 × 16 pixels. A pixel is "off"
when a colour channel differs by more than 32. The nearest picture names the slot when at most 30 pixels are off and the next
nearest picture has at least 15 more off.

The Debugger writes "unknown or covered" for every unnamed slot (`leafpeek/plugins/debugger/main.py:124`), because a slot does
not say which it is.

### Measured on 2026-12-18 with that rule

On the owner's evidence picture, with the 100 shipped pictures and the 121 learned ones together:

| Slot | Nearest picture (pixels off) | Next (pixels off) | Result |
|---|---|---|---|
| 18 | Amethyst, learned (0) | 121 | named |
| 19 | Aquamarine, learned (0) | 117 | named |
| 20 | Emerald, learned (1) | 120 | named |
| 21 | Lupin Doll, learned (0) | 205 | named |
| 30 | Processed Leather, learned (0) | 192 | named |
| 7 | learned, no name (0) | Silver Ingot, shipped (75) | stays unnamed |
| 17 | learned, no name (0) | 114 | stays unnamed |
| 22, 23 | none near (186) | 195 | stays unnamed |

The other 21 slots keep today's names. The request's 7.0 for slot 7 was an average difference, not this rule's measure: at 75
pixels off, the shipped picture does not name slot 7 today either.

A wider check used 49 pictures with 1,285 filled slots: 9 of Chrome's own, and 40 recorded frames changed as a browser changes
them. Named slots rose from 1,104 to 1,156. No name was wrong where the exact picture told the right one, and no name was lost.
Many learned pictures came from these same recordings, so this shows safety more than it shows how often a new picture matches.

### A learned picture that would do harm

Eight of the 32 unnamed learned pictures show "Return Scroll to My Home" under the dark band of a cooldown (the time before an item
can be used again). They were kept before LeafPeek knew that band. One has 0 pixels off from the shipped picture of the same
scroll. Used as it is, it would take today's name away from the scroll: this happened in 2 slots of the wider check.

## Goals

1. `browser-app` names items that `leafpeek run` learned on the same computer, also while both run.
2. A learned picture never causes a wrong name, and a learned picture without a name prevents one.
3. No player's learned items reach another player on a server.
4. The Debugger says "unknown" for an item in plain view and "covered" for a covered one, where that is certain.

## Non-goals

- **Learning from a browser's pictures**, by pointing at an item or beside a shop's name. It is an item of its own (decision 5).
- Naming items this computer has never seen, or giving names to the 32 unnamed pictures.
- Sharing learned items between a server's players. The parent item's spec already leaves this out.
- Adding learned pictures to those shipped with LeafPeek.
- The inventory at normal interface size from a browser, which is not supported.
- `leafpeek browser-check`, which reports what the readers alone see. It keeps its result.
- The same words for shop rows ("unreadable or covered"): only the inventory was reported, and shop rows follow other rules.

## Design

### Decision 1: browser-app reads the main folder and never writes there

`browser-app` is given `<data folder>/items` as a folder to read learned pictures from. It goes on writing only in its own folder.

A shared folder was rejected. Each program holds the whole list in memory and writes all of it (`leafpeek/tables/seen.py:157`), so
two programs running together would undo each other's entries. A browser's near copy could also be saved there as an exact
picture.

Reading must change nothing. Today's loading code moves a damaged list aside (`leafpeek/tables/seen.py:79`), so the new use needs
its own loading that only reads:

- A missing folder or list means there are no learned pictures, and is not an error.
- A damaged list, or one that cannot be read, is left where it is. The pictures read before stay in use, and the log says so once.
- A picture that cannot be read is left out, and tried again with the next picture of the game.
- A read that fails for a moment is tried again, though the file has not changed since. (Plan review, instruction 3.)
- When `leafpeek run` saves something new, it is used from the next picture with an open inventory, with no restart.

### Decision 2: the folder must be named by the program that starts the host

Only `browser-app` names it. A host started without it uses shipped pictures only, as today.

`leafpeek host-process`, which a server starts once for each player, does not name one and gets no option for it. A server's
players therefore never see each other's learned items, nor those of the person who runs the server.

### Decision 3: shipped and learned pictures are compared together, by today's rule

The slot is compared with all of them at once, with the limits unchanged (32, 30 and 15):

- The nearest is a named picture: the slot gets that name, its count and its ID.
- The nearest is a learned picture without a name, or one that two items share: the slot stays unnamed.
- No picture is clearly nearest: the slot stays unnamed. If the shipped pictures alone had named it, that name is removed.
- The slot's colours are exactly a shipped picture's: it keeps that name, whatever else is near. (Plan review, instruction 5.)

So a learned picture can add its own name or remove a name. It can never make a shipped picture name a slot it would not name
today. A missing name is accepted as the price of never giving a wrong one.

One kind of learned picture is left out: one that shows a cooldown's band, as `slots.cooldown_top` finds it. It shows the item in a
passing state. The rule finds exactly the eight pictures above, and none of the 213 others.

A learned picture is also left out when its file is not the picture its name (a fingerprint) says, or when LeafPeek ships that picture
itself. An item that is only listed in LeafPeek's table, with no picture shipped, such as Bazlud, is used. (Instructions 4 and 5.)

The check that the mouse does not cover the item applies to learned pictures as it does to shipped ones.

The comparison happens after the readers, in the step that already adds learned names to the game's own pictures. Readers then
still depend on the picture alone, and a report still shows separately what was read and what was added.

### Decision 4: a slot says whether it is covered

A slot that is neither empty nor named gets a new field, `covered`:

| Value | When | Debugger |
|---|---|---|
| true | the pointer's hand is found over the slot | "covered" |
| false | no hand, and the slot is surely in plain view (all the conditions below) | "unknown" |
| none | anything else | "unknown or covered" |

A slot is surely in plain view when all of these hold:

- Every visible pixel of its one-pixel frame is the frame's colour, black or a shadow.
- At least half of each visible side is the frame's own colour. Otherwise a black, dark or grey box over the whole slot would pass for
  an outline or a shadow. (Plan review, instruction 1.)
- In a browser's pictures, "the frame's colour" means within 5 of it, not 12: white differs by 8 to 10. (The same instruction.)
- At least 40 pixels of the slot have the empty slot's colour. A window's blank body has the frame's own colour, so over the whole
  slot it would pass every condition above. (Found while building.)
- The slot does not hold many pixels of the hand's colours, by the rule counts already use. A hand is smaller than a slot, so one of a
  form never recorded can lie inside the frame without touching it. (Found while building.)

False does not say that LeafPeek does not know the item, only that it could not name it. In a browser's pictures a known item can stay
unnamed in plain view: under a cooldown's band, or when it looks too much like another item, as Fire Boar's Tooth and Wild Boar Tooth
do. (Code review.)

For every other slot it is none. It works for the game's own pictures (exact colours) and for a browser's (near colours).

The third answer is needed. A description's box gives no hand over the slot, but neither does the blue frame of the throwing stars
in use, the orange frame of a new item, or an item that reaches over its frame (the Maplemas Ham).

Measured: slots 7, 17, 22 and 23 of the evidence picture are in plain view. Over the 40 recorded frames, 116 slots held a picture
LeafPeek does not know: 30 were "covered", 82 "not certain" and 4 "in plain view". Those 4 were checked by eye and are in plain
view.

### Decision 5: learning a name by pointing, from a browser, is an item of its own

It is not small. It needs three things that do not exist:

- item names read from descriptions in a browser's pictures, which is "Untested" (`docs/compatibility.md:200`);
- a match between a description's see-through double-size picture and a slot, where today's code needs exactly equal pixels;
- a separate store for near copies, with its own rules, so that none is ever taken for an exact picture.

Until then, pointing at the item once while `leafpeek run` reads the game on the same computer teaches its name, and `browser-app`
then uses it.

## Acceptance criteria

1. With the learned folder named, the evidence slots read: 18 Amethyst 7, 19 Aquamarine 14, 20 Emerald 13, 21 Lupin Doll 200,
   30 Processed Leather 37. Slots 7, 17, 22 and 23 have no name. (Learned pictures as they were on 2026-12-18.)
2. The other 21 slots of that picture have the same name, count and ID with and without the learned folder.
3. A slot whose nearest picture is learned without a name stays unnamed, also when a shipped picture alone would have named it.
4. "Return Scroll to My Home" is named from a browser's picture while a learned picture of it under a cooldown's band is present.
5. While a browser's pictures are read, no file in the named folder is created, changed, renamed or removed, also when its
   `seen.json` is damaged. No picture is written in the host's own `items` folder.
6. A name saved in the named folder while the host runs is used for the next picture with an open inventory, with no restart.
7. `browser_app.host_for` names `<data folder>/items`. A `Host(browser=True)` or a `leafpeek host-process --browser` started
   without it gives the same names, counts and IDs as before this change, whatever is in `<data folder>/items`.
8. For an unnamed, filled slot the Debugger's row is "unknown" in plain view, "covered" with the hand over it, and "unknown or
   covered" under a description's box; each is tested on an exact and on a browser-like picture.
9. The game's own pictures give the same names, counts and learned pictures as before: the existing tests of learning and of the
   inventory pass, changed only where they state the new field or words.
10. With 221 pictures, reading one picture with a full inventory takes at most 30 ms longer than before on the owner's Mac.
    (Comparing 30 slots takes 5 ms today and 11 ms with all 221; finding the hand takes 11 ms.)
    Built: about 20 ms longer. Comparing 30 slots with all the pictures takes 4 ms, since the comparison was made quicker.

## Risks

- **An item never kept that looks like a learned one** would be named as it. This limit exists today for shipped pictures and was
  accepted by the owner (docs/items.md). More pictures make it a little more likely for new lookalikes, and less likely for items
  whose own picture is now present.
- **A wrong name in the learned list** now shows in `browser-app` too. It already shows in `leafpeek run`.
- **A learned copy without a name of a shipped, named picture**, other than one under a cooldown, would remove that name. None of
  today's 121 does.
- **On Windows**, replacing `seen.json` can fail while another program has it open. The saving code tries again with the next
  picture, and the file is open only for the moment it is read.
- **The Windows interface** was measured on one real picture only. The owner's check covers more.
