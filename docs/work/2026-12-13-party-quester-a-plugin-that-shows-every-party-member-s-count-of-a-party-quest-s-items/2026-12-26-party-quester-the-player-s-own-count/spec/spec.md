# Spec: Party Quester, the player's own count

Revised on 2026-12-26 after the owner's answers and the cuts of the three captures (`tests/fixtures/windows/party-quest/`). Paths of code are from the repository's top. **Players get this only together with part B.**

## Capability changes

- **New:** `plugins/party-quester`, the plugin.
- **Changed:** `reading/inventory`: an item whose picture several items share has its number and the names it can have, and the mouse on it names it, also in a browser's pictures.
- **Taxonomy, new:** the term Party quest, and the feature Party quest count.

## Problem

A party quest's stage asks for items, and LeafPeek cannot say how many the player holds.

**The items have neither name nor number in the inventory,** for two reasons that are each enough alone:

- **Their pictures are not known.** None is in `leafpeek/tables/pictures.json`. The reader then gives an empty slot before it looks at the number (`leafpeek/builtin/inventory.py:114`), though the number would read: 2 in all three cuts.
- **Their pictures are shared.** Where another item of the tab has the same one, a picture gives no name (`leafpeek/tables/icons.py:71`).

| Item | Others in the Etc tab with its picture | What OSMS's data says of those |
|---|---|---|
| Glowing Dust (4001024) | Glowing Pollen (4031189), Fairy Dust (4031098) | The quest "Light for the Road" asks for 3 Pollen. No quest asks for Fairy Dust |
| Coupon (4001001) | Ticket to Ellinia (Basic) (4031084) | A ticket for the ship |
| Pass (4001002) | Tickets to Construction Site B1, B2, B3 (4031036 to 4031038) | Tickets for Kerning City's subway |

**The map does not settle the name.** "Light for the Road" comes right before the quest that sends the party down this road, so a player can well carry Pollen there. The tickets that look like a Pass belong to Kerning City's own subway.

**OSMS's data has no stages and no numbers needed.** It has the items, the maps, and which monsters are where.

### What was measured for the pictures

OSMS's icon, drawn over an empty slot, was compared with the picture in the game, in the 288 pixels by which LeafPeek tells items apart.

| Compared | Result |
|---|---|
| 17 items whose picture LeafPeek has | all 288 pixels the same, for all 17 |
| Glowing Dust, in the two cuts where the hand is not over those pixels | all 288 the same |
| Glowing Dust under the hand (`-174125`) | 35 differ, so it gets no name there |

- **So an icon can teach LeafPeek a picture.** What it does not tell is where the game puts it in the slot: from one pixel left of the middle to one right of it, and from two above the lower edge to one below, among the 17. Every place in that range has to be tried.
- **From a browser** (the cuts, sent as Chrome sends them): Glowing Dust is the nearest picture at 0 pixels off, the next at 123 or more, and its number reads. This is simulated.
- **Coupon** was named in all 8 ways that Chrome can send it, **Pass** in 4 of 8. Both are drawn from their icons, at a guessed place.

## Goals

1. On the maps in the table below, the player sees how many of the stage's items they hold, and how old that number is.
2. No number counts that was not read from an item known to be the right one, or typed by the player.
3. It works on both computers, and from a browser with the game at double size.
4. On every other map the plugin shows nothing on the game.

| Quest | Maps with a card | Items |
|---|---|---|
| Forgotten Hollow | The Dimlit Path (80004400) | Glowing Dust |
| Kerning City | first stage (80000000), last stage (80000400) | Coupon, Pass |

## Non-goals

- Anything sent anywhere, other members' counts and a total (part B).
- **Counting on from the game's messages.** No picture shows one for a quest's item, and they tell nothing of what was handed over. Later, if `tasks/dust-picked-up.yaml` or `tasks/coupon-picked-up.yaml` shows one.
- Reading Zelya, Cloto, the quest's clock, the "CLEAR" banner or the party list.
- **A helper for covered slots.** The parent's section of 2026-12-24 gives it to the first of two items that is built. This plugin draws no slot and has no such rules to share. The helper falls to the item on market values beside the inventory. **Whoever accepts this spec accepts that departure.**
- The minimap's title on Forgotten Hollow's maps: the branch `minimap-wreath`.

## Design

### The reading

**A slot whose picture several items of the tab share** keeps `name` empty and gets two things more:

- **`could_be`:** the names it can have. Empty for every other slot.
- **`count`:** its number, read by the rules for a named slot.

**The mouse on it gives it its name,** as today in LeafPeek's own pictures (`leafpeek/engine/learning.py:177`). New is the same for a browser's: the slot under the mouse, by the description's place, gets the description's name when

- the description's name is one of its `could_be`,
- no other slot fits, and the description was not moved from the picture's edge,
- and two new pictures in a row say so.

**The pictures that come with LeafPeek:** Glowing Dust's from the cut `-174140`, with its number cleared as for other pictures. Coupon's and Pass's from OSMS's icons, at each place in the range above. The places of one item count as one item when a browser's picture is compared.

**This needs the owner's yes** for Coupon and Pass, since LeafPeek ships none of OSMS's icons today (docs/game-data.md). Without it they are named only where `leafpeek run` has learned them, and on the site the player types their number.

### The plugin: a place that is confirmed

- **Confirmed** is a place whose slot had the item's name. The player points at the item once.
- **It stays confirmed** while its slot can be that item, or does not read. Closing the window does not end it.
- **It ends** when the place shows something else or is empty, when the player leaves the quest's maps, and with another character. The quests' maps are 80000000 to 80000600 and 80004000 to 80004900. A place counts together with the part of the tab in sight.
- **The number** is the sum over the item's confirmed places.
- **Another place that could be the item** is never added.

**The item clicked last has an orange frame,** and its `covered` is then empty, not False. That will be common here. The plugin does not look at `covered`: the item's picture and number say whether the place reads.

### A typed number

On the plugin's web page the player can type a number for each item of the stage. It is shown as typed, with its age. The next number that is read takes its place. This is the way for whoever's game is not read, such as from a browser with the game at normal size.

### What the player sees

| When | The card says |
|---|---|
| Nothing confirmed or typed | `Open the Etc tab and point at your Glowing Dust` |
| The number reads now | `Glowing Dust: 12` |
| Covered, or the window is closed | `Glowing Dust: 12`, in the tone for what is remembered, and `seen 40 s ago` |
| Typed | `Glowing Dust: 12`, and `typed 40 s ago` |
| The place shows something else, or is empty | `Not where it was. Point at your Glowing Dust again` |
| Another place looks the same | also `Another item looks the same. Point at it too` |

- **No 0 is shown** unless it was typed.
- **A number above 0 does not mean that the stage goes on.** In the cuts the player still held 2 after the stage was cleared. So the card claims nothing about the stage.
- **How many are needed** is a setting for each item, empty at first. With a number in it the card says `12 of 25`. No number comes with LeafPeek, since no source that we may use has one.
- **On other maps** the panel is empty, so there is no card and no chip (`leafpeek/host/screen.py:442`). The web page names the stages where the card appears.

The plugin names `inventory`, `shop` and `descriptions` in `reads`. It is off until part B is there, and on at first from then on.

### What rests on a guess

| Guess | If it is false | How the player notices |
|---|---|---|
| Coupon and Pass look in the slot as their icons say, at a place within the range | They get no number. A wrong name is unlikely: no picture LeafPeek has is nearer than 60 pixels | The card goes on asking to point at them. Typing works |
| Coupon and Pass lie in the Etc tab, and are asked for in the first and the last stage | No number, or a card in a stage that needs none | The same |
| Kerning City's titles read. Drawn from the measured letters, the first stage reads on both computers; the last stage reads on the Mac, and not on Windows with the minimap fully open | No card in that stage | The card is missing. A minimized minimap shows the name in other letters, all known |
| The mouse on Glowing Dust names it. Seen with other shared pictures, never with this item | No number | As the first |
| A real browser sends the slot as the simulation does | No number on the site | As the first |

**Kerning City as a whole is such a guess:** no picture of it exists. None of these gives a wrong number.

### Pictures asked for

`tasks/dust-picked-up.yaml`, `tasks/coupon-picked-up.yaml` and `tasks/pass-in-bag.yaml` stay open. Nothing waits for them.

## Acceptance criteria

Tests use the cuts, OSMS's IDs, and pictures that they make.

1. In the cuts `-174133` and `-174140`, on the Etc tab, Glowing Dust's slot gives `name` None, `count` 2 and `could_be` with exactly Glowing Dust, Glowing Pollen and Fairy Dust. In `-174125` it gives neither name nor `could_be`.
2. The same for both cuts sent as Chrome on the Mac and on Windows sends them, lined up.
3. A slot made from Coupon's or Pass's icon at any place in the range gives its own group's names and no other. In a browser's pictures it gives those or none.
4. For each stored picture that the inventory's tests read today, every field of every slot is as before, but `could_be`, and `count` where `could_be` is not empty.
5. The Progression Tracker's tests pass unchanged, and such a slot adds nothing to its count from the inventory.
6. In a browser's pictures, a description named Glowing Dust over a slot that could be it gives that slot the name from the second new picture on. With the name of an item that it cannot be, with two slots that fit, or moved from the edge, it gives none.
7. Before a slot had the item's name and nothing was typed, the card has no digit, also with a look-alike of 12 in the tab.
8. After the name, and then a state in which that slot can be it with 12, the card says 12 and no age. With the window closed for 40 seconds it says 12, `seen 40 s ago`, in the tone `remembered`.
9. The same with an orange frame around the slot.
10. With a look-alike of 3 at another place the card still says 12 and asks to point at it. After that one had the name Glowing Pollen it asks no more.
11. When the confirmed place is empty or has another item's name, the card has no number and says `Not where it was`.
12. A typed 7 shows as typed with its age, until a number is read. Anything but a whole number from 0 to 9,999 is refused with a line that says so.
13. On each map of the table without a card the panel has no parts. Leaving the quest's maps and coming back needs a new pointing.
14. Drawn titles of 80000000 read as that map with both sets of letters.

Run against the code of today: 14 holds. 4 and 5 guard what holds. The others fail, or have no plugin to test.

## Risks

- **One wrong number stays possible.** With the window closed, the player gets rid of all their dust, and Pollen or Fairy Dust comes to lie at the same place. Its number stands as dust until the player points at it. Pointing afresh after each closing would prevent it, and make the card useless.
- **Leaving the stage goes unnoticed** where the next map's name does not read, as with the minimap at its smallest. The card then stays, with its age growing.
- **The mark for a wrong place of an icon is silence.** If Coupon and Pass are never named, somebody has to report it.
- **The three pictures are the game's artwork,** as the 100 that LeafPeek ships already. The difference is that two would come from OSMS's files.
