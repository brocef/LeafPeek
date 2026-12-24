# Spec, part 2: read what is needed

**Not decided yet: whether this is worth building.** With both plugins on, as a player has them at first, it saves nothing. The measurements come first, then the smallest version, then what would have to hold. There is no plan before the decision.

Part 1, the Debugger off by default, is another branch and does not wait for this.

## What was measured

On the Windows computer on 2026-12-24, on main c01266f4, with nothing else running: the engine over 78 to 150 stored pictures of 2560 x 1440 in each row, one after another, mean milliseconds of one picture. The columns took turns on the same pictures. Without helpers, plugins, learning and drawing.

| What is on the screen | Both plugins | Tracker alone | Market Analyzer alone | Neither | Neither, and no minimap | Both, without the gain messages |
| --- | --- | --- | --- | --- | --- | --- |
| grinding, all closed | 11.4 | 11.5 | 7.6 | 6.2 | 5.1 | 8.8 |
| grinding, messages coming | 14.0 | 14.0 | 8.0 | 6.6 | 5.3 | 9.2 |
| the inventory open | 14.6 | 14.9 | 8.9 | 6.9 | 5.2 | 13.0 |
| an NPC's shop | 14.4 | 14.6 | 8.3 | 7.0 | 5.2 | 12.7 |
| a player's shop | 14.7 | 10.3 | 11.3 | 6.2 | 5.2 | 12.4 |
| a player's shop, with an item's details | 15.6 | 12.0 | 11.0 | 6.2 | 5.2 | 12.2 |
| browser: grinding, inventory open | 21.7 | 21.8 | 14.5 | 12.0 | 7.9 | 19.2 |
| browser: players' shops | 28.0 | 21.1 | 25.2 | 11.6 | 7.9 | 26.3 |

Differences under half a millisecond are chance. A first measurement, while another program used the computer, gave more than twice the times and the same shares.

- **Both plugins on: no saving.** Together they need every panel.
- **The Tracker alone saves nothing while grinding,** and a quarter in players' shops, where a player with the Market Analyzer off spends little time.
- **The Market Analyzer alone saves a third to two fifths while grinding,** since the gain messages are the dearest part there, a quarter in players' shops, and a tenth in a browser's.
- **Neither saves half.**
- **What that is for a player:** at 4 pictures a second, 14 ms are 5.6 % of one processor, and 8 ms are 3.2 %. A web page that reads by itself takes 2.5 to 3.5 times as long for each (design), at 2 pictures a second, so there it counts most.
- **Reading less of the screen** is the other half of the owner's wish, and holds whatever the milliseconds are.

## Who needs what

| Panel | Progression Tracker | Market Analyzer |
| --- | --- | --- |
| gain messages | yes | no |
| inventory | yes: the drops are counted by it | no |
| NPC shop | yes: see the trap | no |
| player shop | **only whether one is open** | yes |
| item descriptions | yes: see the trap | yes |
| minimap | no | yes: the map of a visit |

- **The Tracker has to know that a shop is open** (`looks.py`): what is sold or bought there would count as used or gained. So a player's shop is looked for but not read.
- **The trap is real, on the desktop.** This computer has learned 104 pictures of items in play, and 58 of them have a name. A picture gets its name from an NPC's shop or a description, never from players' shops, and none from a browser's pictures (`engine/learning.py`). So the Tracker keeps NPC shops and descriptions. Without them it would save time in an NPC's shop and nothing while grinding, and name fewer items for good.
- **The minimap** takes 1 to 2 ms, and in a browser about 4. The Overview shows the map, so it is needed while a page is open.

## The smallest version, if it is built

1. **`plugin.yaml` says `reads:`,** a list of panels, each read or only looked for. Whoever does not say gets everything, as plugins of other authors do today.
2. **The host puts together** what the running plugins need, what an open page shows ("What is read" itself needs nothing: it tells what is read anyway), the Debugger while it is on, and development mode's recordings. It tells the engine when that changes. A program that uses `Engine` by itself gets everything.
3. **The status bar is always read.** No finer choice within a panel, and none by event or value.
4. **A panel that is no longer needed has no value any more.** Today a panel that was not looked for "is still where it was" (`unseen` in `engine/state.py`), which is right for pictures sent in parts. Here a shop open at the moment of turning off would stay open for ever. So it needs a reason of its own, "not wanted".
5. **Turning on makes nothing up.** The gain messages' helper begins as at the start of a stint: the lines on the screen at that moment are told to nobody. Without that, lines that came while it was off would count as gained now.
6. **"What is read" says "not read, since nothing that is on needs it",** and not "not open".
7. **A browser that sends parts** is not asked for panels that nobody needs, which saves its sending too.

## Recommendation

Build it only in this smallest form, and not before `away-pause` and the Overview's cards. It helps whoever turns the Tracker off, mostly in a browser, and it keeps the promise that LeafPeek reads what somebody asked for. It makes nothing faster for a player who leaves both on. For them the gain messages would have to become cheaper: they take a third of the time while grinding, which is an item of its own if wanted.
