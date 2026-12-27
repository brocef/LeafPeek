# Spec: Party Quester, the player's own count

Revised on 2026-12-26 after three reviews, and again after the two reviews of the code (`implement/round-2.md`, `implement/round-3.md`). It rests on the cuts of the three captures (`tests/fixtures/windows/party-quest/`). Paths of code are from the repository's top. **Players get this only together with part B.**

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

**The map does not settle the name.** "Light for the Road" comes right before the quest that sends the party down this road, so a player can well carry Pollen there.

**OSMS's data has no stages, and does not say how many a stage needs.** So the card does not say it either.

### What was measured for the pictures

OSMS's icon, drawn over an empty slot, was compared with the picture in the game, in the 288 pixels by which LeafPeek tells items apart.

| Compared | Result |
|---|---|
| 17 items whose picture LeafPeek has | all 288 pixels the same, for all 17 |
| Glowing Dust, in the two cuts where the hand is not over those pixels | all 288 the same |
| Glowing Dust under the hand (`-174125`) | 35 differ, so it gets no name there |

- **So an icon can teach LeafPeek a picture,** but not its place in the slot: among the 17, from one pixel left of the middle to one right of it, and from two above the lower edge to one below. Every place in that range has to be tried.
- **From a browser** (the cuts, sent as Chrome sends them): Glowing Dust is the nearest picture at 0 pixels off, the next at 123 or more, and its number reads. (Simulated.)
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
- How many a stage needs. In Kerning City each member needs a different number of Coupons, and no source that we may use has any of the numbers.
- Counting on from the game's messages. No picture shows one for a quest's item, and they tell nothing of what was handed over.
- **A helper for covered slots.** This plugin draws no slot. The helper goes to the item on market values beside the inventory (decided on 2026-12-26).
- The minimap's title on Forgotten Hollow's maps: the branch `minimap-wreath`.

## Design

### The reading

**A slot whose picture several items of the tab share** keeps `name` empty and gets two things more:

- **`could_be`:** the names it can have. Empty for every other slot.
- **`count`:** its number, read by the rules for a named slot.

**The mouse on it gives it its name,** as today in LeafPeek's own pictures (`leafpeek/engine/learning.py`, `_under_mouse`). New is the same for a browser's: the slot under the mouse, by the description's place, gets the description's name when

- the description's name is one of the names it can have, now or in the last look in which the hand did not hide it,
- no other slot fits, and the description was not moved from the picture's edge,
- **the hand hides no other slot under either of the two points,** whatever that slot showed before,
- and two new pictures in a row say so. So the mouse has to rest for about a second.

**Why the last uncovered look:** the pointing hand hides the item that it should confirm. In the cut `-174125` 36 of its pixels are off, where 30 is the limit, so it has no `could_be`.

**Why no hidden slot:** a description does not say whether the mouse is at one point or 24 rows higher (`hovered_points`). With the Dust hidden by the hand, a Glowing Pollen in the slot above would be the only one that fits, and be called Dust. The same rule goes into LeafPeek's own pictures.

**What a slot showed before never proves that it is not the item.** The first rule here was "hidden, and not seen without the hand since the tab was opened". It was too weak: dust dropped under the hand into a slot that was seen empty gave its name to the Pollen above.

**A slot is not hidden** when the hand leaves the part of it free by which items are told apart. The hand reaches up to 9 rows above the place it points at, over the foot of the slot above.

**What was seen uncovered is forgotten** when the window closes or another tab opens, and for the covered slots when several slots show another item than before, as after scrolling.

**The pictures that come with LeafPeek:** Glowing Dust's from the cut `-174140`, with its number cleared as for other pictures. Coupon's and Pass's from OSMS's icons, at each place in the range above. The places of one item count as one item when a browser's picture is compared.

**The owner has been asked** whether LeafPeek may ship Coupon's and Pass's, since it ships none of OSMS's icons today (docs/game-data.md).

- **With a yes** both are counted like Glowing Dust.
- **With a no** they are named only where `leafpeek run` has learned them. On the site the player types their number, and no 0 is read for them. Nothing else changes.

### The plugin: a place that is confirmed

- **Confirmed** is a place whose slot had the item's name. The player points at the item once.
- **It stays confirmed** while its slot can be that item, or does not read. Closing the window does not end it.
- **The number** is the sum over the item's confirmed places. Its age is that of the place that was read longest ago.
- **Only a number read since the mouse named the item counts.** One read before can be of an item that lay there earlier.
- **A new number counts only from a look in which every place that can be the item reads, and the mouse hides no slot,** neither with its hand nor with a description. Until then the one from before stays, with its age: the change can be half of a swap whose other half is hidden. A number that is the same as before stays current.
- **A slot that never reads, though the mouse does not hide it, is not waited for.** On the site most items are such.
- **Another place that could be the item** is never added.

**Places count in one part of the tab only,** the one in which the player pointed last (`inventory_part`). Else one stack would count twice after scrolling by a row.

- In another part the number stays as remembered, and the card asks for nothing.
- Pointing at the item there forgets the places of the part before.
- **Which part it is, the scroll bar must say in the same look as the slots,** as in the Progression Tracker (`looks.py:55`). The description can cover the bar. Then the pointing waits for the first look in which the bar reads, and counts if every slot that reads in both looks is the same. Any other look without the bar changes nothing.

**It ends, and the card asks again,**

- when the place is empty or shows something else;
- **when its number and another place that can be the item have both changed** since the last look in which both read. That is what swapping or sorting dust and Pollen looks like. The first number of a place counts as a change too. So whoever opens the tab with the mouse already on the dust, and a look-alike hidden, points once more;
- **when several places show another item at once,** which is what sorting looks like. In a tab that scrolls it can bring a look-alike from out of sight onto the confirmed place. Two changes count as at once when they can have happened between the same two looks. What changed while the window was closed does not count, since nothing can be sorted then;
- **when the part comes back into sight,** after closing, scrolling or another tab, and another place that can be the item is there, or was there before. This holds until every place has read once, since the hand can hide such a place in the first look. What the mouse named since then stays.

**One picture without the inventory counts as closing it.** Its title can be covered for a moment, perhaps while the window is dragged (never seen). A short wait before it counts was turned down: a real closing would then count as none, and a look-alike that took the item's place meanwhile would be counted.

**Everything ends, numbers too,** when the player leaves the quest's maps (80000000 to 80000600 and 80004000 to 80004900), with another character, and with the run.

**The plugin does not look at `covered`,** which is empty for the item clicked last, with its orange frame. The item's picture and number say whether the place reads.

### A 0 that is read

Whoever hands everything over has an empty slot. The number is 0 when, in one look, the whole tab is in sight (`inventory_part` is `"whole"`) and each slot is empty, has another item's name, or has a `could_be` without the item. A slot without a name and without `could_be` prevents it. The 0 ends as soon as a slot can be the item.

**In a tab that scrolls there is no 0,** only no number. On the site a 0 is rare: one item whose picture LeafPeek does not know prevents it, and it knows about 40 of the 435 Etc items. The button "I have none" is for that.

### What the player types

On the plugin's web page the player can type, for each item of the stage, the number held. It is no setting and is not kept: **it ends where the confirmed places all end.** The next number that is read takes the place of the one typed.

**The button "I have none"** beside it, and on the card while it asks, is the same as typing 0. It is for whoever handed everything over, and for a leader without Coupons.

This is the way for whoever's game is not read, such as from a browser with the game at normal size. No map reads there, so the page then offers all three items.

### What the player sees

| When | The card says |
|---|---|
| Nothing confirmed, read or typed | `Open the Etc tab, point at your Glowing Dust and hold the mouse still` |
| The description was moved from the game's right or bottom edge, so it does not say which slot is meant (`learning.py:82`; the box is 282 wide) | `Move the inventory away from the edge, then point again` |
| The mouse named the item, and its number has not read since | `Glowing Dust: open the Etc tab with the mouse off the inventory, so that its number can be read` |
| The number reads in the newest picture, however far apart pictures come (up to 3 seconds) | `Glowing Dust: 12` |
| Covered, or not in sight | `Glowing Dust: 12`, in the tone for what is remembered, and `seen 40 s ago` |
| The same for more than 60 seconds | also `Open the Etc tab to renew` |
| Typed | `Glowing Dust: 12`, and `typed 40 s ago` |
| Confirmed no longer | `Not sure any more which is your Glowing Dust. Point at it again and hold the mouse still` |
| Another place in the same part looks the same | also `Another item looks the same. Point at it too` |

- **The card claims nothing about the stage.** The player still held 2 after it was cleared.
- **On other maps** the panel is empty, so there is no card and no chip (`leafpeek/host/screen.py:442`). The web page names the stages where the card appears.

### What part B gets

The plugin's `data`, which the page gets with each view, holds this and nothing else:

```json
{"party_quest": {"asked": [4001024], "counts": [
  {"item": 4001024, "name": "Glowing Dust", "count": 12, "age": 40, "how": "read", "at_least": true},
  {"item": 4001001, "name": "Coupon", "count": null, "age": null, "how": null, "at_least": false},
  {"item": 4001002, "name": "Pass", "count": null, "age": null, "how": null, "at_least": false}]}}
```

- **`counts`** always has the three items, in this order. `count` null means "none": there is no number.
- **`age`** is in whole seconds, 0 for a number that reads now. The view has no clock, so the plugin works it out.
- **`how`** is `read` or `typed`.
- **`at_least`** is true while the card says "Another item looks the same": the player may hold more.
- **`asked`** has the items of the stage in sight, is empty on every other map, and null while no map was read.

The plugin names `inventory` (which brings `inventory_part`), `shop` and `descriptions` in `reads`. It is off until part B is there, and on at first from then on.

### What rests on a guess

| Guess | If it is false | How the player notices |
|---|---|---|
| Coupon and Pass look in the slot as their icons say, at a place within the range | They get no number. A wrong name is unlikely: no picture LeafPeek has is nearer than 60 pixels | The card goes on asking. Typing works |
| Coupon and Pass lie in the Etc tab, and are asked for in the first and the last stage | No number, or a card in a stage that needs none | The same |
| Kerning City's titles read. Drawn from the measured letters, the first stage reads on both computers; the last stage reads on the Mac, and not on Windows with the minimap fully open | No card in that stage | The card is missing. A minimized minimap shows the name in other letters, all known |
| The mouse on Glowing Dust names it. Seen with other shared pictures, never with this item | No number | As the first |
| The game's descriptions name the three items as OSMS writes them. Seen for Glowing Dust alone | No number | As the first |
| A real browser sends the slot as the simulation does | No number on the site | As the first |

**Kerning City as a whole is such a guess:** no picture of it exists. None of these gives a wrong number.

**Nothing waits for pictures.** `tasks/dust-picked-up.yaml`, `tasks/coupon-picked-up.yaml` and `tasks/pass-in-bag.yaml` stay open.

## Acceptance criteria

Tests use the cuts, OSMS's IDs, and pictures that they make.

1. In the cuts `-174133` and `-174140`, on the Etc tab, Glowing Dust's slot gives `name` None, `count` 2 and `could_be` with exactly Glowing Dust, Glowing Pollen and Fairy Dust. In `-174125` it gives neither name nor `could_be`.
2. The same for both cuts sent as Chrome on the Mac and on Windows sends them, lined up.
3. A slot made from Coupon's or Pass's icon at any place in the range gives its own group's names and no other. In a browser's pictures it gives those or none.
4. For each stored picture that the inventory's tests read today, every field of every slot is as before, but `could_be`, and `count` where `could_be` is not empty.
5. The Progression Tracker's tests pass unchanged, and such a slot adds nothing to its count from the inventory.
6. In a browser's pictures, a description named Glowing Dust over a slot that could be it gives that slot the name from the second new picture on. With the name of an item that it cannot be, with two slots that fit, or moved from the edge, it gives none.
7. Before a slot had the item's name and nothing was read or typed, the card has no digit, also with a look-alike of 12 in the tab.
8. After the name, and then a state in which that slot can be it with 12, the card says 12 and no age. With the window closed for 40 seconds it says 12, `seen 40 s ago`, in the tone `remembered`, and after 61 seconds also `Open the Etc tab to renew`. The same with an orange frame around the slot.
9. With a look-alike of 3 at another place the card still says 12 and asks to point at it. After that one had the name Glowing Pollen it asks no more. After the name Glowing Dust the card says 15, with the age of the older of both.
10. When the confirmed place is empty or has another item's name, the card has no number from it and asks again.
11. **Scrolling:** dust of 12 is confirmed, the tab scrolls by a row, and the stack stands a row higher. The card says 12 and asks for nothing. After pointing there it says 12, never 24.
12. **The covered bar:** pointed at while the bar does not read, the place counts from the look in which it reads, if the slots are the same. If they changed meanwhile, it does not count.
13. **Swapping:** with 12 confirmed and a look-alike of 3, the next look has 3 and 12. The card has no number and asks again, also when one of the slots was covered in between. When only the 12 becomes 13, it says 13.
14. **Coming back:** after closing, scrolling away or another tab, a look-alike that is or was in sight makes the card ask again, also when the hand hid it in the first looks. Without one, the number is read on.
15. **The 0:** in a whole tab where the last dust is gone, the card says 0. With one slot covered, one that can be dust, one without name and `could_be`, or a tab that scrolls, it has no number. When a slot that can be dust appears, the 0 goes.
16. A description at the edge that names the item, or a look-alike, gives the sentence about the edge.
17. A typed 7 shows as typed with its age, until a number is read. Anything but a whole number from 0 to 9,999 is refused with a line that says so.
18. On each map of the table without a card the panel has no parts. After leaving the quest's maps, with another character, and in a new run, no number is there, read or typed.
19. Without Coupon's and Pass's pictures, their slots give no name, no 0 and no wrong number, and typing works.
20. Drawn titles of 80000000 read as that map with both sets of letters.
21. **The hand drawn over the item:** in pictures of the game and of a browser, with the mouse on Dust that was seen uncovered before, that slot gets the name. With a Pollen under the higher point, neither slot gets a name when the tab was opened under the hand, nor when the Dust came under the hand to a slot that was seen empty or with another item.
22. **Sorting in a tab that scrolls:** when two or more places show another item at once, the card asks again, also when the confirmed place still can be the item.
23. `data` holds what "What part B gets" says, in each state, and `at_least` is true exactly while the card says that another item looks the same.
24. "I have none" gives a typed 0.
25. **Half of a swap:** with 12 confirmed and a look-alike of 3, a look with 3 in the first place and the other covered leaves the 12, with its age. A number read before the mouse named the item never counts.
26. At 1 picture a second, a number that reads has no age.
27. **A swap after the pointing,** with the hand left on the other place: the look-alike's number is never shown, whether the scroll bar read while the mouse was on the item or not, and whether either place had read before or not.
28. **Ordinary play:** after pointing, the first look without the mouse gives the number, also with a slot that never reads. While the hand rests on another slot an unchanged number has no age, and a new one waits.

Run against the code of today: 20 holds. 4 and 5 guard what holds. The others fail, or have no plugin to test.

## Risks

- **Five wrong numbers stay possible.** Only pointing afresh each time would prevent them all, and make the card useless.
  - **While the window is closed,** all dust goes, and Pollen that was never in sight comes to lie at the same place.
  - **Dust and Pollen with the same number** are swapped.
  - **There and back:** the dust is dragged onto the Pollen, pointed at there, and dragged back before its number read there. Pictures can come in between, if the hand hides the Pollen's old place in each. The Pollen's number then shows until the player points again.
  - **On to a third place:** the dust is dragged onto Pollen in a slot that has not read since the tab was opened, and on from there before that slot has read. Its first reading then shows an empty slot, which says nothing of the Pollen.
  - **Pollen that does not read though the mouse does not hide it,** as under another window or under a description whose name does not read, is swapped with the dust.
- **Two stacks that are never in sight together are not added.** The card then shows the one pointed at last.
- **Whoever carries a look-alike points often:** after each opening of the inventory, and twice when it was opened with the mouse on the item.
- **With the mouse left on a slot of the inventory** newly picked up dust does not show until the mouse is away. The number from before stays, with its age.
- **A look-alike that stays covered,** as by another window, leaves "open the Etc tab with the mouse off the inventory" standing, or the number from before. Uncovering it or typing the number helps.
- **Two new kinds of items picked up between two looks** count as several changes at once, so the card asks again.
- **Sorting among items that LeafPeek does not know goes unnoticed,** since one unknown item looks like the next. On the site most Etc items are unknown.
- **With a look-alike right above or below,** the mouse has to be at the slot's lower edge, where only one slot lies under it.
- **Leaving the stage goes unnoticed** where the next map's name does not read. The card then stays, with its age growing.
- **The three pictures are the game's artwork,** as the 100 that LeafPeek ships already. Two would come from OSMS's files.
